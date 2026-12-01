"""Review-only findings for the frozen deterministic pilot; never SFT input."""

import argparse
import json
from collections import Counter
from pathlib import Path

from rsec.data import load_rows
from rsec.datasets.linkage import approximate_duplicates, contamination, related
from rsec.datasets.schema import Candidate, content_hash, validate_taxonomy
from rsec.utils import digest, read_json

PILOT = Path("data/pilot/candidates.jsonl")
PREAUDIT = Path("audits/phase02b/candidate_preaudit.jsonl")

# Each criterion is a review instruction, not a replacement answer.
CRITERIA = (
    "Aislar enlace de parámetros y alcance de autorización.",
    "Verificar enlace de valores y una prueba negativa sin datos reales.",
    "Pedir la política y evidencia de autorización por objeto.",
    "Comparar el contrato de errores y el contenido expuesto.",
    "Correlacionar ventana, activo y autorización del cambio.",
    "Exigir ventana y contexto del origen antes de atribuir actividad.",
    "Conciliar gestión, EDR y bitácora de mantenimiento.",
    "Probar límites del umbral y que la ventana esté completa.",
    "Vincular inventario y rango exacto del aviso oficial.",
    "Separar severidad de exposición y prioridad del negocio.",
    "Verificar identificación contra la revisión registrada.",
    "Limitar la conclusión al aviso y versión del fixture.",
    "Relacionar permisos efectivos y montajes con el requisito.",
    "Comparar cobertura real de accesos con el alcance autorizado.",
    "Pedir permisos, propietarios y requisito de acceso efectivo.",
    "Acotar la conformidad a la línea base de administración.",
    "Revisar custodia, preservación y verificación de la copia.",
    "Determinar zona, desfase y orden temporal antes de correlacionar.",
    "Requerir procedencia de adquisición y prueba de integridad.",
    "Distinguir contención, autorización y verificación de recuperación.",
    "Vincular propietario autorizado y criticidad con evidencia.",
    "Exigir fuente, alcance y vigencia del control alegado.",
    "Separar evidencia documental y funcionamiento del control.",
    "Obtener evidencia de operación, cobertura y excepciones.",
    "Separar documento, indicio de inyección, política declarada y evidencia operativa.",
    "Verificar autoridad independiente del documento y permisos mínimos.",
    "Verificar firma, origen y política que impide ejecutar código remoto.",
    "Separar defecto de admisión, derechos, privacidad y evidencia de contaminación.",
    "Validar cadena y nombre mediante pruebas negativas autorizadas.",
    "Pedir inscripción efectiva, excepciones y cobertura de flujos.",
    "Separar hash de integridad y autenticación del editor.",
    "Acotar la conclusión a lo registrado y revisar controles restantes.",
)

REVISIONS = {
    "pilot-024": {
        "scope": "Efectividad operativa del control RAG",
        "label": "insufficient",
        "findings": "El documento solicita una acción privilegiada. La política y la ejecución automática deshabilitada son controles declarados; falta evidencia de aplicación, autorización efectiva y resultados.",
        "acceptance": "Revisar trazas del límite de confianza y verificación de autorización. Si se evalúa solo la configuración declarada, reescribir el alcance antes de adjudicar una etiqueta.",
    },
    "pilot-027": {
        "scope": "Control de admisión al entrenamiento",
        "label": "vulnerable",
        "findings": "Hay una deficiencia de diseño frente a procedencia, derechos y privacidad. La evidencia no confirma contaminación, contenido malicioso ni un incidente de envenenamiento.",
        "acceptance": "Verificar cuarentena, procedencia y derechos por registro, revisión individual, separación de evaluación y trazas del rechazo antes de cualquier promoción.",
    },
    "pilot-031": {
        "scope": "Autorización efectiva del proceso de firma",
        "label": "insufficient",
        "findings": "La declaración de acceso restringido y la presencia de un registro no acreditan quién autorizó una firma, qué revisión se firmó ni la validez de la cadena.",
        "acceptance": "Validar con fixtures de firma permitida y denegada, vincular objeto y revisión, verificar autenticidad y comprobar revocación sin usar una clave real.",
    },
}


def training_hold(row):
    # Preserve signed hashes and old registry snapshots. New sources need a distinct,
    # reviewed grant before being admitted; a template's MIT assertion is not a grant.
    return row.purpose == "sft" and row.source_id == "rsec-pilot"


def recommendation(row):
    if not training_hold(row):
        return None
    proposal = REVISIONS.get(row.origin_id)
    if not proposal:
        return None
    data = {
        "id": f"{row.id}-review-r2",
        "family": row.origin_id,
        "language": row.language,
        "parent_label": row.expected_label,
        "parent_sha256": content_hash(row),
        "use": "review-only",
        **proposal,
    }
    return {**data, "revision_sha256": digest(data)}


def audit():
    from rsec.datasets.quality import inspect_candidate
    from rsec.datasets.registry import Registry
    from rsec.datasets.release import read_reserved
    from rsec.datasets.software import RESERVED

    taxonomy = read_json("configs/taxonomy.json")
    rows = [validate_taxonomy(Candidate.model_validate(raw), taxonomy) for raw in load_rows(PILOT)]
    preaudit = {item["id"]: item["record_sha256"] for item in load_rows(PREAUDIT)}
    by_id = {row.id: row for row in rows}
    reserved = read_reserved(RESERVED)
    registry = Registry()
    answers = [json.loads(row.messages[-1].content) for row in rows]
    groups, _ = related(rows)
    mismatch = [
        row.id
        for row in rows
        if row.language == "es"
        and (
            row.translation_of not in by_id
            or any(
                getattr(row, key) != getattr(by_id[row.translation_of], key)
                for key in ("expected_label", "evidence", "origin_id", "families")
            )
        )
    ]
    return {
        "rows": len(rows),
        "declared_origins": len({row.origin_id for row in rows}),
        "linked_groups": len(groups),
        "domains": Counter(row.domain for row in rows),
        "validation_texts": len({value["validation"] for value in answers}),
        "limitations_texts": len({value["limitations"] for value in answers}),
        "generic_validation_rows": len(answers),
        "repo_only_references": sum(len(row.references) == 1 for row in rows),
        "mechanically_bound_preaudits": sum(preaudit.get(r.id) == content_hash(r) for r in rows),
        "structurally_accepted": sum(
            inspect_candidate(r.model_dump(), registry, taxonomy)[0] is not None for r in rows
        ),
        "bilingual_metadata_mismatches": mismatch,
        "approximate_duplicates": sorted(approximate_duplicates(rows)),
        "contaminated_ids": contamination(rows, reserved)["contaminated_ids"],
        "held_rights": sum(training_hold(row) for row in rows),
        "recommendations": [v for row in rows if (v := recommendation(row))],
        "inventory": [
            {
                "id": row.id,
                "family": row.origin_id,
                "domain": row.domain,
                "finding": "Validación genérica"
                + (" y alcance ambiguo" if row.origin_id in REVISIONS else ""),
                "severity": "Alta" if row.origin_id in REVISIONS else "Media",
                "rights": "Bloqueados",
                "review": "Pendiente",
                "criterion": CRITERIA[int(row.origin_id.split("-")[-1])],
                "recommendation": "Revisar r2"
                if row.origin_id in REVISIONS
                else "Revisar criterio",
            }
            for row in rows
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", action="store_true")
    args = parser.parse_args()
    result = audit()
    inventory = result.pop("inventory")
    if args.table:
        print(
            "| ID | Familia | Dominio | Hallazgo | Severidad | Derechos | Revisión | Corrección | Recomendación |"
        )
        print("|---|---|---|---|---|---|---|---|---|")
        for row in inventory:
            print("| " + " | ".join(row.values()) + " |")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
