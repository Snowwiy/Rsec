"""Knowledge view using the installed review UI's layout and color styles."""

from urllib.parse import urlencode

from rsec.datasets.review_page import esc
from rsec.errors import RsecError
from rsec.local_knowledge import index, skills


def ref_link(item):
    suffix = f" · líneas {esc(item['lines'][0])}–{esc(item['lines'][1])}" if "lines" in item else ""
    target = "/knowledge?" + urlencode({"ref": item["id"]})
    return f'<a href="{esc(target)}">{esc(item["path"])}</a>{suffix}'


def fields(items):
    return "".join(f"<dt>{esc(label)}</dt><dd>{esc(value)}</dd>" for label, value in items)


def render(query, signed=False):
    try:
        with index.connect(index.DEFAULT_DB) as conn:
            info = index.dashboard(conn)
            catalog = skills.inventory(conn)
            libraries = skills.library_counts(conn)
            term, ref = query.get("q", ""), query.get("ref", "")
            hits = (
                index.search(
                    conn,
                    term,
                    domain=query.get("domain", ""),
                    tag=query.get("tag", ""),
                    source=query.get("source", ""),
                    license=query.get("license", ""),
                )
                if term
                else []
            )
            skill_source = {"software": "rsec", "defense": "community"}.get(query.get("tab"), "")
            routed = skills.route(conn, term, source=skill_source) if term else []
            fragment = index.lookup(conn, ref) if ref else None
    except RsecError:
        return layout(
            '<section class="record"><h2>Índice local no disponible</h2><p>Prepara o sincroniza el índice desde la terminal.</p></section>',
            signed=signed,
        )
    cards = (
        (
            "Notas detectadas en el último escaneo",
            info["sync"].get("markdown_seen", info["documents"]),
        ),
        ("Notas y copias en cola", info["documents"]),
        ("Notas indexadas", info["indexed_documents"]),
        ("Autorizadas para consulta", info["note_states"].get("RAG_ELIGIBLE", 0)),
        ("Pendientes de revisión", info["note_states"].get("REVIEW_REQUIRED", 0)),
        ("Notas duplicadas por SHA-256", info["note_duplicates"]),
        ("Python duplicados por SHA-256", info["python_duplicates"]),
        ("Skills externas", catalog["community"]),
        (
            "Skills externas revisadas en alcance",
            libraries.get("community", {}).get("scope_reviewed", 0),
        ),
        (
            "Resúmenes defensivos consultables",
            libraries.get("community", {}).get("consultation", 0),
        ),
        ("Guías de programación consultables", libraries.get("rsec", {}).get("consultation", 0)),
        ("Python revisado estáticamente", info["toolkit"].get("syntax_checked", 0)),
        (
            "Notas en cuarentena",
            info["note_states"].get("QUARANTINED", 0),
        ),
        ("Python en cuarentena", info["toolkit"].get("screened", 0)),
        ("Skills externas bloqueadas", libraries.get("community", {}).get("blocked", 0)),
    )
    metrics = "".join(
        f'<div class="card"><span>{esc(label)}</span><strong>{value}</strong></div>'
        for label, value in cards
    )
    inputs = "".join(
        f'<label>{label}<input name="{name}" value="{esc(query.get(name, ""))}" maxlength="{cap}"></label>'
        for name, label, cap in (
            ("q", "Buscar", 240),
            ("domain", "Dominio", 100),
            ("tag", "Etiqueta", 60),
            ("source", "Fuente", 60),
            ("license", "Licencia", 100),
        )
    )
    results = "".join(
        f'<li class="event">{ref_link(item)}<p>{esc(item["heading"])}</p></li>' for item in hits
    )
    cards_skills = "".join(
        f'<li class="event"><strong>{esc(item["title"])}</strong><p>{esc(item["description"])}</p>'
        f"<small>{esc(item['domain'])} · {esc(item['source'])} · {esc(item['revision'])}</small>"
        f"{guide_details(item)}</li>"
        for item in routed
    )
    details = ""
    if fragment:
        related = "".join(f"<li>{ref_link(item)}</li>" for item in fragment["related"])
        attrs = fields(
            [
                ("Fuente", fragment["source"]),
                ("Licencia", fragment["license"]),
                ("Procedencia", fragment["provenance"]),
                ("SHA-256", fragment["document_sha256"]),
            ]
        )
        details = (
            f'<section class="section" id="citation"><h3>Referencia local</h3>{ref_link(fragment)}'
            f'<dl>{attrs}</dl><pre class="code">{esc(fragment["text"])}</pre>'
            f"<h4>Notas relacionadas autorizadas</h4><ul>{related}</ul></section>"
        )
    summary = fields(
        [
            ("Última sincronización", info["sync"].get("at", "Pendiente")),
            ("Origen", "Raven’s Memory · índice privado"),
            ("Mapas de conocimiento", info["mocs"]),
            ("Vínculos resueltos", info["links"]),
            ("Vínculos sin resolver", info["unresolved_links"]),
            ("Notas sin vínculos admitidos", info["orphan_notes"]),
            ("Registro de skills", skills.REVISION),
            ("Pendientes del catálogo", catalog["pending"]),
            ("Herramientas habilitadas", 0),
            ("Derechos", "Solo material revisado para consulta. Uso de entrenamiento separado."),
            ("RTX 3060", "153 W efectivos verificados el 29 de noviembre de 2026"),
            ("Estabilidad", "WHEA en investigación. Cargas intensivas suspendidas."),
        ]
    )
    return layout(
        f'<section class="metrics">{metrics}</section>'
        f'<form method="get" action="/knowledge" class="filters"><input type="hidden" name="tab" value="{esc(query.get("tab", ""))}">{inputs}<button class="button primary">Buscar</button></form>'
        '<section class="record"><h2>Búsqueda de conocimiento</h2>'
        f"<ul>{results or '<li>Sin referencias para mostrar.</li>'}</ul>{details}"
        "<h2>Skills de consulta</h2>"
        f"<ul>{cards_skills or '<li>Busca por tarea o dominio.</li>'}</ul></section>"
        f'<section class="record" id="hardware"><h2>Fuentes, auditoría y hardware</h2><dl>{summary}</dl></section>'
        '<section class="record" id="benchmarks"><h2>Toolkit y evaluaciones</h2>'
        f"<p>{info['toolkit'].get('tests', 0)} archivos clasificados como pruebas por nombre. "
        f"{info['toolkit'].get('flagged_static', 0)} archivos con señales de revisión estática. Ejecución deshabilitada.</p>"
        "<p>Líneas base históricas. CyberBench 29 de 32 etiquetas. CodeBench 4 de 8 casos aprobados. "
        "La evaluación de Inkling con recuperación está pendiente.</p></section>",
        signed=signed,
        tab=query.get("tab", ""),
    )


def layout(content, *, signed=False, tab=""):
    links = (
        ("", "Dashboard"),
        ("search", "Knowledge Search"),
        ("identity", "Configuración del revisor"),
        ("review", "Raven y derechos"),
        ("quarantine", "Cuarentena"),
        ("defense", "Skills defensivas"),
        ("software", "Software Skills"),
        ("toolkit", "Toolkit"),
    )
    nav = "".join(
        f'<a href="/knowledge{("?tab=" + key) if key else ""}" class="button"{" aria-current=page" if tab == key else ""}>{label}</a>'
        for key, label in links
    )
    mode = "Revisión firmada" if signed else "Consulta"
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Conocimiento · Rsec</title><link rel="stylesheet" href="/review.css"></head><body>
    <header class="bar"><div class="bar-inner"><a href="/knowledge" class="brand">
    <span class="mark" aria-hidden="true">R</span><strong>Rsec</strong><span class="brand-label">Conocimiento</span></a>
    <p class="knowledge-mode pill">{mode}</p></div></header>
    <nav class="shell session" aria-label="Secciones de Rsec">{nav}
    <a href="/" class="button">Corpus SFT</a><a href="/knowledge#benchmarks" class="button">Benchmarks</a>
    <a href="/knowledge#hardware" class="button">Hardware</a></nav>
    <main class="shell"><h1>Raven’s Memory y skills</h1>{content}</main></body></html>"""


def guide_details(item):
    labels = {
        "use_when": "Cuándo usar",
        "avoid_when": "Cuándo evitar",
        "prerequisites": "Prerrequisitos",
        "procedure": "Procedimiento",
        "verification": "Verificación",
        "limitations": "Limitaciones",
    }
    details = (
        fields((label, item["guide"][key]) for key, label in labels.items())
        if item.get("guide")
        else ""
    )
    refs = "".join(f"<li>{esc(ref)}</li>" for ref in item["references"])
    return f'<details class="section"><summary>Alcance y fuentes</summary><dl>{details}</dl><ul>{refs}</ul></details>'
