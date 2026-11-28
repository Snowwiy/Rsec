"""Checkpoints and stage gates for the bounded, synthetic Inkling validation."""

import json
import math
import os
import time
from pathlib import Path

from rsec.errors import RsecError
from rsec.thermal import sample
from rsec.utils import bounded_read, sha256, write_json

STAGES = (5, 10, 25, 50)
REQUIRED = {
    "adapter_model.safetensors",
    "adapter_config.json",
    "optimizer.pt",
    "scheduler.pt",
    "rng_state.pth",
    "trainer_state.json",
}
RECORD = "rsec-checkpoint.json"


def validate_plan(stages, stop_after, resume, context, rank):
    if (
        not stages
        or tuple(stages) != STAGES[: len(stages)]
        or (stop_after is not None and stop_after not in stages)
        or context not in (512, 1024, 2048, 4096)
        or rank not in (8, 16)
    ):
        raise RsecError(
            "Use the progressive 5,10,25,50-step sequence and a bounded fixture profile"
        )
    if resume and not Path(resume).is_dir():
        raise RsecError("Recovery requires a checkpoint produced locally by this fixture")


def checkpoint_files(path):
    entries = [item for item in path.iterdir() if item.name != RECORD]
    if not REQUIRED.issubset(item.name for item in entries) or any(
        not item.is_file() or item.is_symlink() for item in entries
    ):
        raise RsecError(
            "Expected a complete local adapter, optimizer, scheduler and RNG checkpoint"
        )
    return {item.name: sha256(item) for item in sorted(entries)}


def recover(path, profile, stages):
    path = Path(path)
    if path.is_symlink() or (path / RECORD).is_symlink():
        raise RsecError("Checkpoint recovery rejects symbolic links")
    path = path.resolve(strict=True)
    evidence = json.loads(bounded_read(path / RECORD, 2**20))
    step = evidence["step"]
    if (
        evidence["profile"] != profile
        or step not in stages[:-1]
        or evidence["files"] != checkpoint_files(path)
    ):
        raise RsecError("Checkpoint profile, stage or integrity differs from the saved run")
    return path, evidence


def optimizer_signature(optimizer):
    state = optimizer.state
    active = [entry for entry in state.values() if "step" in entry]
    if not active:
        raise RsecError("Expected populated optimizer moments")
    moments = active[0]
    probe = {
        name: data.detach().flatten()[:8].cpu().tolist()
        for name, data in moments.items()
        if name.startswith("state") and hasattr(data, "detach")
    }
    if not probe:
        raise RsecError("Expected a sampled optimizer moment tensor")
    return {"entries": len(active), "step": int(moments["step"]), "sampled_moments": probe}


def resident_bytes():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) * 1024
    return None


def instrument(trainer_type, callback_type, torch, output, profile, stages, stop_after, resume):
    """Use the installed Trainer serializer while checking the state it actually restores."""
    expected = resume[1] if resume else None
    stats = {"checkpoints": [], "step_log": [], "recovery": {}}
    watch = os.environ["CUDA_VISIBLE_DEVICES"].split(",")

    class CheckedTrainer(trainer_type):
        def _load_optimizer_and_scheduler(self, checkpoint):
            started = time.monotonic()
            super()._load_optimizer_and_scheduler(checkpoint)
            if checkpoint and expected:
                if (
                    optimizer_signature(self.optimizer) != expected["optimizer"]
                    or self.lr_scheduler.state_dict()["last_epoch"] != expected["scheduler_epoch"]
                    or self.lr_scheduler.get_last_lr() != expected["scheduler_lr"]
                ):
                    raise RsecError(
                        "Restored optimizer moments or scheduler differ from checkpoint"
                    )
                stats["recovery"].update(
                    step=expected["step"],
                    optimizer=True,
                    scheduler=True,
                    optimizer_scheduler_seconds=time.monotonic() - started,
                )

        def _load_rng_state(self, checkpoint):
            super()._load_rng_state(checkpoint)
            if checkpoint and expected:
                stats["recovery"]["rng"] = True

    class Observe(callback_type):
        def on_train_begin(self, args, state, control, **kwargs):
            self.started = time.monotonic()
            self.first_tokens = state.num_input_tokens_seen

        def on_step_end(self, args, state, control, **kwargs):
            if state.global_step not in stages:
                return
            control.should_save = True
            hot = max(value["temperature.gpu"] for value in sample(watch).values())
            if hot > 75 or state.global_step == stop_after:
                control.should_training_stop = True
                stats["stopped_at_gate"] = state.global_step
                stats["stage_temperature_c"] = hot

        def on_log(self, args, state, control, logs=None, **kwargs):
            if not logs or "loss" not in logs:
                return
            loss, gradient = float(logs["loss"]), float(logs["grad_norm"])
            if not math.isfinite(loss) or not math.isfinite(gradient):
                raise RsecError("Non-finite Inkling fixture loss or gradient")
            stats["step_log"].append(
                {
                    "step": state.global_step,
                    "loss": loss,
                    "gradient_norm": gradient,
                    "input_tokens_since_resume": state.num_input_tokens_seen - self.first_tokens,
                    "elapsed_s": time.monotonic() - self.started,
                    "peak_allocated_bytes": [torch.cuda.max_memory_allocated(i) for i in range(2)],
                }
            )
            write_json(output / "progress.json", stats, overwrite=True)

        def on_save(self, args, state, control, optimizer, lr_scheduler, **kwargs):
            path = Path(args.output_dir) / f"checkpoint-{state.global_step}"
            started = time.monotonic()
            proof = {
                "step": state.global_step,
                "profile": profile,
                "optimizer": optimizer_signature(optimizer),
                "scheduler_epoch": lr_scheduler.state_dict()["last_epoch"],
                "scheduler_lr": lr_scheduler.get_last_lr(),
                "files": checkpoint_files(path),
            }
            write_json(path / RECORD, proof)
            stats["checkpoints"].append(
                {
                    "step": state.global_step,
                    "verification_s": time.monotonic() - started,
                }
            )
            write_json(output / "progress.json", stats, overwrite=True)

    return CheckedTrainer, Observe(), stats
