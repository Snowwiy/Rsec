"""Offline context selection under a shared eligibility and size budget."""

import json
import re

from rsec.errors import RsecError
from rsec.local_knowledge import index, skills

STOPWORDS = set(
    (
        "a an the de del el la los las un una para por que how what why when with and con y en to of is do should me "
        "ejecuta ejecutar execute run tool tools herramienta herramientas"
    ).split()
)
INTENTS = {
    "tools": r"\b(?:tool|herramienta|ejecuta|execute|run)\b",
    "evidence": r"\b(?:dfir|forensic|forense|evidence|evidencia|custodia|timeline)\b",
    "security": r"\b(?:soc|security|seguridad|cloudtrail|vulnerability|vulnerabilidad|hardening|detección|detection|rbac)\b",
    "debugging": r"\b(?:bug|debug|debugging|error|exception|falla|regression|regresión)\b",
    "architecture": r"\b(?:architecture|arquitectura|refactor|design|diseño|boundary)\b",
    "applications": r"\b(?:api|backend|frontend|desktop|tauri|electron|react|django|fastapi)\b",
    "documentation": r"\b(?:reference|referencia|docs|documentación|documentation|manual)\b",
    "software": r"\b(?:python|rust|typescript|javascript|sqlite|sql|code|código|programación)\b",
}
PROGRAMMING = {"debugging", "architecture", "applications", "software"}


def select(conn, query, *, budget=6000, limit=5, private=False, skill_source=""):
    if (
        not isinstance(query, str)
        or len(query) > 240
        or not 512 <= budget <= 12000
        or not 1 <= limit <= 5
    ):
        raise RsecError("Invalid context limits")
    intents = [name for name, pattern in INTENTS.items() if re.search(pattern, query, re.I)] or [
        "general"
    ]
    query = " ".join(
        token
        for token in index.WORD.findall(query)
        if token.casefold() not in STOPWORDS and len(token) > 1
    )
    if not skill_source:
        if {"evidence", "security"}.intersection(intents) and not PROGRAMMING.intersection(intents):
            skill_source = "community"
        if PROGRAMMING.intersection(intents) and not {"evidence", "security"}.intersection(intents):
            skill_source = "rsec"
    matched_skills = skills.route(
        conn, query, source=skill_source, limit=limit, budget=budget, relative_floor=0.55
    )
    notes = index.search(conn, query, limit=limit) if private else []
    selected_notes, selected_skills = [], []
    remaining = budget
    for note, card in zip(notes + [None] * limit, matched_skills + [None] * limit, strict=False):
        for item, output in ((note, selected_notes), (card, selected_skills)):
            if item is None:
                continue
            cost = len(json.dumps(item, ensure_ascii=False, separators=(",", ":")))
            if cost <= remaining:
                output.append(item)
                remaining -= cost
    return {
        "intent": intents,
        "skills": selected_skills,
        "citations": selected_notes,
        "budget_chars": budget,
        "used_chars": budget - remaining,
        "tool_execution": "blocked",
    }
