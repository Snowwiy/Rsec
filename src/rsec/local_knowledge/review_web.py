"""Private HTML views for Raven and toolkit review."""

from urllib.parse import urlencode

from rsec.datasets.review_page import esc
from rsec.errors import RsecError
from rsec.local_knowledge import index, review, toolkit
from rsec.local_knowledge.web import fields, layout


def query_url(**params):
    return "/knowledge?" + urlencode(params)


def options(values, current):
    return '<option value="">Todos</option>' + "".join(
        f'<option value="{esc(v)}"{" selected" if v == current else ""}>{esc(v)}</option>'
        for v in values
    )


def review_page(query, vault, signer, csrf):
    try:
        with index.connect(index.DEFAULT_DB) as conn:
            return layout(render_queue(conn, query, vault, signer, csrf))
    except (OSError, RsecError):
        return layout(
            '<section class="record"><h2>Revisión no disponible</h2><p>Sincroniza el índice y confirma la ruta autorizada.</p></section>'
        )


def render_queue(conn, query, vault, signer, csrf):
    items = review.queue(conn)
    keys = ("domain", "origin", "status")
    current = {k: query[k] for k in keys if query.get(k)}
    if query.get("tab") == "quarantine":
        current["status"] = "QUARANTINED"
    filtered = [item for item in items if all(item[k] == v for k, v in current.items())]
    batches = max(1, (len(filtered) + review.BATCH - 1) // review.BATCH)
    page = query.get("page", "1")
    page = (
        min(batches, max(1, int(page)))
        if page.isascii() and page.isdecimal() and len(page) <= 4
        else 1
    )
    batch = filtered[(page - 1) * review.BATCH : page * review.BATCH]
    selection = query.get("note")
    selected = next((item for item in filtered if item["id"] == selection), None)
    if selected is None and batch:
        selected = batch[0]
    filters = "".join(
        f'<label>{label}<select name="{key}">{options(sorted({x[key] for x in items}), current.get(key))}</select></label>'
        for key, label in zip(keys, ("Dominio", "Procedencia", "Estado"), strict=True)
    )
    common = {"tab": "review", **current}
    list_items = "".join(
        f'<li><a href="{esc(query_url(**common, page=page, note=x["id"]))}"><strong>{esc(x["title"])}</strong><small>{esc(x["domain"])} · {esc(x["status"])}</small></a></li>'
        for x in batch
    )
    pages = f'<div class="actions"><a href="{esc(query_url(**common, page=max(1, page - 1)))}">Lote anterior</a><span>{page} de {batches}</span><a href="{esc(query_url(**common, page=min(batches, page + 1)))}">Siguiente lote</a></div>'
    detail = ""
    if selected:
        pos = filtered.index(selected)
        following = next(
            (x for x in filtered[pos + 1 :] if x["status"] in {"REVIEW_REQUIRED", "QUARANTINED"}),
            None,
        )
        if following:
            link = query_url(
                **common, note=following["id"], page=filtered.index(following) // review.BATCH + 1
            )
            detail += f'<a class="button subtle" href="{esc(link)}">Siguiente pendiente</a>'
        detail += note_card(conn, selected, vault, signer, csrf)
    return (
        '<section class="record"><h2>Fuentes y derechos</h2>'
        "<p>El primer lote empieza con las siete notas prioritarias. Cada decisión se vincula a una revisión.</p>"
        f'<form class="filters" action="/knowledge" method="get"><input type="hidden" name="tab" value="review">{filters}<button class="button primary">Filtrar</button></form>'
        f'{pages}</section><div class="workspace"><aside class="queue"><h2>Notas <span>{len(filtered)}</span></h2><ul>{list_items}</ul></aside>'
        f'<section class="record">{detail or "<p>Sin notas para este filtro.</p>"}</section></div>'
    )


def note_card(conn, item, vault, signer, csrf):
    meta, stamp = item["meta"], item["sha"]
    rights = meta.get("rights", {})
    summary = "Resumen disponible al abrir la bóveda autorizada."
    findings = meta.get("reason", "")
    if vault:
        row = conn.execute("SELECT * FROM docs WHERE path=?", (item["path"],)).fetchone()
        try:
            raw = review.decode(review.read_review(conn, vault, row))
            if item["status"] == "QUARANTINED":
                summary = (
                    "Contenido en cuarentena. Consulta los motivos antes de preparar una copia."
                )
                findings = ", ".join(review.reasons(raw, findings))
            else:
                paragraphs = [
                    section[3]
                    for section in review.obsidian.parsed_note(item["path"], raw)[2]
                    if section[3] and not review.obsidian.screened(section[3])
                ]
                summary = " ".join(paragraphs[:2])[:750] or "Sin resumen estructurado."
                findings = (
                    "Revisión técnica humana pendiente. Contrasta las referencias y la evidencia."
                )
        except (OSError, ValueError, RsecError):
            summary = "La revisión cambió o la fuente quedó inaccesible. Ejecuta la sincronización."
    past = review.history(conn, item["path"])
    history = "".join(
        f'<li class="event">{esc(e["at"])} · {esc(e["action"])} · {esc(e["reviewer"])}'
        f"<p>{'Revisión actual' if e['sha256'] == stamp else 'Revisión anterior'}</p>"
        f'<p>{esc(e["comments"])}</p><code class="digest">{esc(e["sha256"])}</code></li>'
        for e in past
    )
    rights_state = fields(
        [
            ("Revisión actual", stamp),
            ("Autoría declarada", meta.get("author") or "Pendiente"),
            ("Procedencia", item["origin"]),
            ("Estado", item["status"]),
            ("Marca de borrador", "Sí" if meta.get("draft") else "No"),
            ("Recuperación privada", "Autorizada" if rights.get("private_rag") else "Pendiente"),
            ("Entrenamiento", "Bloqueado"),
            (
                "Redistribución",
                "Autorizada en el registro"
                if rights.get("redistribution")
                else "Pendiente o denegada",
            ),
            ("Hallazgos", findings or "Pendientes"),
            (
                "Recomendación",
                "Sanitizar una copia"
                if item["status"] == "QUARANTINED"
                else "Acreditar procedencia y revisar individualmente",
            ),
        ]
    )
    refs = "".join(f"<li>{esc(r)}</li>" for r in meta.get("references", []))
    form = (
        review_form(item, past[0]["event_id"] if past else "", csrf)
        if signer and vault
        else "<p>Activa la sesión Ed25519 y la ruta autorizada para guardar decisiones.</p>"
    )
    return (
        f'<h2>{esc(item["title"])}</h2><p class="message">{esc(summary)}</p>'
        f"<dl>{rights_state}</dl><h3>Referencias originales</h3><ul>{refs or '<li>Sin referencias detectadas.</li>'}</ul>"
        f"<h3>Revisiones y decisiones</h3><ul>{history or '<li>Sin decisiones registradas.</li>'}</ul>{form}"
    )


def review_form(item, previous, csrf):
    quarantined = item["status"] == "QUARANTINED"
    grant = item["meta"].get("rights", {})
    draft = (
        f'<label class="confirmation"><input type="checkbox" name="draft_rag" value="yes"{" checked" if grant.get("draft_rag") else ""}> He revisado este borrador para consulta privada</label>'
        if item["meta"].get("draft")
        else ""
    )
    choices = (
        f'<label>Procedencia verificada<input name="provenance" maxlength="400" value="{esc(grant.get("provenance", ""))}"></label>'
        f'<label>Licencia o base de uso<input name="license" maxlength="120" value="{esc(grant.get("license", ""))}"></label>'
        f'<label class="confirmation"><input type="checkbox" name="rag" value="yes"{" checked" if grant.get("private_rag") else ""}> Autorizar recuperación privada</label>'
        f'<label class="confirmation"><input type="checkbox" name="redistribution" value="yes"{" checked" if grant.get("redistribution") else ""}> Autorizar redistribución en el registro</label>{draft}'
        if not quarantined
        else '<label>Texto de una copia ya saneada<textarea name="derivative" rows="6" maxlength="24000"></textarea></label>'
    )
    buttons = (
        '<button name="action" value="derivative" class="button">Guardar copia para revisión</button>'
        if quarantined
        else '<button name="action" value="permissions" class="button primary">Guardar permisos</button>'
    )
    hidden = "".join(
        f'<input type="hidden" name="{k}" value="{esc(v)}">'
        for k, v in (
            ("id", item["id"]),
            ("sha", item["sha"]),
            ("previous", previous),
            ("csrf", csrf),
        )
    )
    return (
        f'<form class="decision" method="post" action="/knowledge/decision">{hidden}{choices}'
        '<label>Motivo o evidencia<textarea name="comments" maxlength="1000" required></textarea></label>'
        '<label class="confirmation"><input type="checkbox" name="human" value="yes" required> Confirmo esta decisión individual</label>'
        f'<div class="actions">{buttons}<button name="action" value="sanitize" class="button">Solicitar sanitización</button>'
        '<button name="action" value="reject" class="button">Rechazar</button>'
        '<button name="action" value="comment" class="button">Registrar comentario</button></div></form>'
    )


def toolkit_page(query):
    try:
        with index.connect(index.DEFAULT_DB) as conn:
            tools = toolkit.candidates(conn)
            stats = index.toolkit_counts(conn)
    except (OSError, RsecError):
        return layout(
            '<section class="record"><h2>Toolkit sin inventario disponible</h2></section>'
        )
    page = query.get("page", "1")
    start = (
        (max(1, int(page)) - 1) * review.BATCH
        if page.isascii() and page.isdecimal() and len(page) <= 3
        else 0
    )
    view = "".join(
        f'<details class="section"><summary>{esc(meta["name"])}</summary><dl>{fields([("Tipo", meta["kind"]), ("Finalidad sugerida por nombre", meta["focus"] or "Pendiente"), ("Dependencias observadas", ", ".join(meta["imports"]) or "Ninguna importación"), ("Acceso y efectos por AST", ", ".join(meta["flags"]) or "Sin indicadores en análisis inicial"), ("Entradas, salidas y permisos", "Pendientes de revisión técnica"), ("Autorización", "Ejecución bloqueada")])}</dl></details>'
        for meta in tools[start : start + review.BATCH]
    )
    next_page = query_url(tab="toolkit", page=start // review.BATCH + 2)
    return layout(
        f'<section class="record"><h2>Raven Toolkit</h2><p>{stats.get("inventory", 0)} archivos inventariados. {len(tools)} candidatos de biblioteca, script o ejemplo. Cero ejecutores.</p>'
        f'{view}<p><a href="{esc(query_url(tab="toolkit"))}">Primer lote</a> · <a href="{esc(next_page)}">Siguiente lote</a></p></section>'
    )
