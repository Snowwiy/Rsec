"""Local-only technical triage of bound Raven revisions and Python candidates."""

import ast
import json
import re

from rsec.errors import RsecError
from rsec.local_knowledge import index, obsidian, review, toolkit
from rsec.utils import bounded_read, digest, write_json

CHECKSETS = (
    (
        ("Observación e inferencia", r"\bobserva|\binterpret|\bhypothes|\bhipótes"),
        ("Corroboración independiente", r"\bcorrobor|\bother artifact|\botro artefacto"),
        ("Marca de modificación", r"\blast[\s-]+modif|\bmodificaci[oó]n|modified time"),
        (
            "Límite de Shimcache",
            r"(?:does not|cannot|not prove|no demuestra|no prueba).{0,65}(?:execut|ejecu)",
        ),
        ("Versión del sistema o parser", r"\bwindows\s+\d|\bparser\b|\bversi[oó]n"),
    ),
    (
        ("SHA-256", r"sha[- ]?256"),
        ("Vinculación de manifiestos", r"\bchain\b|\bencaden|\bprevious"),
        ("Autenticidad independiente", r"\bauthentic|\bautentic|\bsignature|\bfirma"),
        ("Límites de MD5 o SHA-1", r"\b(?:md5|sha[- ]?1)\b"),
        ("Cadena de custodia", r"\bcustod"),
    ),
    (
        ("Evento original", r"\b(?:raw|original)\b"),
        ("Procedencia e identificador", r"\b(?:source|provenance|procedencia)\b"),
        ("Versión y esquema", r"\bversion|\bversión|\bschema"),
        ("Validación", r"\bvalidat|\bvalidaci"),
        ("Interoperabilidad ECS u OCSF", r"\b(?:ocsf|ecs)\b"),
    ),
    (
        ("Semántica temporal", r"\bcreation|\bmodifi|\bacquisition|\badquisici|\bprocessing"),
        ("UTC y zonas", r"\butc\b|\btimezone|\btime zone|\bzona horaria\b"),
        ("Desfase de reloj", r"\bskew\b|\bclock drift|\bdesfase"),
        ("Precisión", r"\bprecision|\bprecisi[oó]n|\bgranularity"),
    ),
    (
        ("Fuente de datos", r"\bdata source|\bfuente de datos"),
        ("Fixture positivo", r"\bpositive|\bpositivo"),
        ("Fixture negativo", r"\bnegative|\bnegativo"),
        ("Cambios versionados", r"\bversion|\bgit\b"),
        ("Validación y despliegue", r"\bdeploy|\bdespliegu"),
    ),
    (
        ("Entrada inválida", r"\binvalid|\binválid|\bvalidation"),
        ("Errores parciales", r"\bpartial|\bparcial"),
        ("Trazabilidad de errores", r"\btrace|\btraza|\blogging"),
        ("Código de salida", r"\bexit code|\bcódigo de salida"),
    ),
    (
        ("Reproducibilidad", r"\breproduc"),
        ("Integridad", r"\bintegrity|\bintegridad|\bhash\b"),
        ("Hechos e inferencias", r"\binference|\binferencia|\binterpret"),
        ("Manejo de errores", r"\bhandling|\berrores"),
    ),
)

TECHNICAL_REPORT = "priority-technical.json"
TOOLKIT_REPORT = "toolkit-contracts.json"


def check_note(position, text):
    return [
        {"check": label, "signal": bool(re.search(pattern, text, re.I))}
        for label, pattern in CHECKSETS[position]
    ]


def contract(text):
    tree = ast.parse(text)
    defs = [node for node in tree.body if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)]
    inputs = [
        f"{node.name}({', '.join(p.arg for p in node.args.posonlyargs + node.args.args + node.args.kwonlyargs)})"
        for node in defs[:16]
    ]
    outputs = sum(
        isinstance(node, ast.Return) and node.value is not None for node in ast.walk(tree)
    )
    errors = sorted(
        {
            ast.unparse(node.type)[:80]
            for node in ast.walk(tree)
            if isinstance(node, ast.ExceptHandler)
            and isinstance(node.type, ast.Name | ast.Tuple | ast.Attribute)
        }
    )
    return {
        "inputs": inputs,
        "return_sites": outputs,
        "exceptions": errors[:12],
        "test_definitions": sum(node.name.startswith("test_") for node in defs),
        "license_signal": bool(
            re.search(r"SPDX-License-Identifier|copyright|licen[cs]e", text[:1600], re.I)
        ),
    }


def write_reports(source):
    monitor = index.MemoryMonitor()
    monitor.check(force=True)
    directory = index.private_root(index.DEFAULT_DB.absolute()).parent
    with index.connect(index.DEFAULT_DB) as conn:
        root = review.verify_scope(conn, source)
        notes, records = {}, {}
        limit = min(len(review.priorities(conn)), len(CHECKSETS))
        selected = [x for x in review.queue(conn) if x["priority"] < limit]
        for item in selected:
            monitor.check()
            raw = review.read_original(root, item["path"], item["sha"])
            notes[item["id"]] = {
                "sha": item["sha"],
                "checks": check_note(item["priority"], review.decode(raw)),
            }
        for item in toolkit.candidates(conn):
            if not item["review_first"]:
                continue
            monitor.check()
            raw = review.read_original(root, item["path"], item["sha"])
            dossier = contract(review.decode(raw))
            records[digest(item["path"])] = {**dossier, "sha": item["sha"]}
    monitor.check(force=True)
    write_json(directory / TECHNICAL_REPORT, notes, overwrite=True)
    write_json(directory / TOOLKIT_REPORT, records, overwrite=True)
    return {
        "priority_notes_checked": len(notes),
        "signal_counts": [
            sum(check["signal"] for check in report["checks"]) for report in notes.values()
        ],
        "priority_tools_checked": len(records),
        "explicit_license_signals": sum(r["license_signal"] for r in records.values()),
        "peak_working_set_mib": monitor.peak_working_set_mib,
    }


def local_report(filename):
    path = index.DEFAULT_DB.parent / filename
    if not path.exists():
        return {}
    try:
        value = json.loads(bounded_read(obsidian.local_path(path), 96 * 1024))
    except (OSError, ValueError, RsecError):
        return {}
    return value if isinstance(value, dict) else {}
