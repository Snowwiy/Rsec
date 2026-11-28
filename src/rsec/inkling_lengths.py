"""Bounded synthetic bilingual conversations for physical sequence-length fixtures."""

from contextlib import contextmanager
from pathlib import Path

from rsec.errors import RsecError

TARGETS = (128, 256, 512, 1024, 2048)


@contextmanager
def checkpoint_pread(modeling, checkpoint):
    """Use the upstream Safetensors pread backend for this checkpoint only."""
    original = modeling.safe_open
    root = Path(checkpoint).resolve()

    def open_checkpoint(path, *args, **kwargs):
        filename = Path(path)
        if (
            kwargs.get("backend") == "mmap"
            and filename.suffix == ".safetensors"
            and filename.resolve().parent == root
        ):
            kwargs["backend"] = "pread"
        return original(path, *args, **kwargs)

    modeling.safe_open = open_checkpoint
    try:
        yield
    finally:
        modeling.safe_open = original


def plan(lengths, accumulation, attention_only):
    if tuple(lengths) != TARGETS[: len(lengths)] or not lengths:
        raise RsecError("Use a prefix of the supported representative lengths")
    if accumulation not in (1, 2) or not attention_only:
        raise RsecError(
            "Representative fixtures require attention-only LoRA and accumulation 1 or 2"
        )
    return tuple(2 * i // accumulation for i in range(1, len(lengths) + 1))


def conversation(count, spanish):
    operands = [(i + 2, i + 5) for i in range(count)]
    queries = ", ".join(f"{a} + {b}" for a, b in operands)
    answers = "; ".join(
        (f"{a} más {b} da {a + b}" if spanish else f"{a} plus {b} equals {a + b}")
        for a, b in operands
    )
    if spanish:
        return f"Calcula cada suma y explica el resultado en orden: {queries}.", answers
    return f"Calculate each sum and explain the result in order: {queries}.", answers


def fixtures(lengths, render, tokenize):
    texts = []
    pairs = []
    for target in lengths:
        for spanish in (False, True):
            low, high = 1, target // 4
            while low < high:
                count = (low + high + 1) // 2
                if len(tokenize(render(*conversation(count, spanish)))) <= target:
                    low = count
                else:
                    high = count - 1
            pair = conversation(low, spanish)
            text = render(*pair)
            if not target * 0.85 <= len(tokenize(text)) <= target:
                raise RsecError("Synthetic fixture tokens are outside the requested band")
            texts.append(text)
            pairs.append(pair)
    return texts, pairs
