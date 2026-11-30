"""Private HTML views for Raven and toolkit review."""

from urllib.parse import urlencode

from rsec.datasets.review_page import esc
from rsec.errors import RsecError
from rsec.local_knowledge import index, local_audit, markdown_view, review, taxonomy, toolkit
from rsec.local_knowledge.web import fields, layout
from rsec.utils import digest


def query_url(**params):
    return "/knowledge?" + urlencode(params)


def options(values, current):
    return '<option value="">Todos</option>' + "".join(
        f'<option value="{esc(v)}"{" selected" if v == current else ""}>{esc(v)}</option>'
        for v in values
    )


def review_page(query, vault, signing, csrf):
    mode = bool(signing.active())
    try:
        with index.connect(index.DEFAULT_DB) as conn:
            return layout(
                render_queue(conn, query, vault, signing, csrf),
                signed=mode,
                tab=query.get("tab", "review"),
            )
    except (OSError, RsecError):
        return layout(
            '<section class="record"><h2>Revisión no disponible</h2><p>Sincroniza el índice y confirma la ruta autorizada.</p></section>',
            signed=mode,
        )


def render_queue(conn, query, vault, signing, csrf):
    items = review.queue(conn)
    keys = ("domain", "origin", "status")
    current = {k: query[k] for k in keys if query.get(k)}
    if query.get("tab") == "quarantine":
        current["status"] = "QUARANTINED"
    title = query.get("title", "")[:160].strip()
    maps_only = query.get("maps") == "yes"
    filtered = [
        item
        for item in items
        if all(item[k] == v for k, v in current.items())
        and title.casefold() in item["title"].casefold()
        and (not maps_only or item["meta"].get("moc"))
    ]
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
    common = {"tab": query.get("tab", "review"), **current}
    if title:
        common["title"] = title
    if maps_only:
        common["maps"] = "yes"
    maps = f'<label><span>Mapas de conocimiento</span><input type="checkbox" name="maps" value="yes"{" checked" if maps_only else ""}></label>'
    list_items = "".join(
        f'<li><a href="{esc(query_url(**common, page=page, note=x["id"]))}"{" aria-current=page" if selected and x["id"] == selected["id"] else ""}><strong>{esc(x["title"])}</strong><small>{esc(x["domain"])} · {esc(x["status"])}</small></a></li>'
        for x in batch
    )
    pages = f'<div class="actions"><a href="{esc(query_url(**common, page=max(1, page - 1)))}">Lote anterior</a><span>{page} de {batches}</span><a href="{esc(query_url(**common, page=min(batches, page + 1)))}">Siguiente lote</a></div>'
    detail = ""
    if selected:
        pos = filtered.index(selected)
        for label, offset in (("Anterior", -1), ("Siguiente", 1)):
            other = pos + offset
            if 0 <= other < len(filtered):
                detail += f'<a class="button subtle" href="{esc(query_url(**common, note=filtered[other]["id"], page=other // review.BATCH + 1))}">{label}</a> '
        following = next(
            (x for x in filtered[pos + 1 :] if x["status"] in {"REVIEW_REQUIRED", "QUARANTINED"}),
            None,
        )
        if following:
            link = query_url(
                **common, note=following["id"], page=filtered.index(following) // review.BATCH + 1
            )
            detail += f'<a class="button subtle" href="{esc(link)}">Siguiente pendiente</a>'
        detail += note_card(
            conn, selected, vault, signing, csrf, query.get("view") == "full", common, page
        )
    return (
        '<section class="record"><h2>Fuentes y derechos</h2>'
        "<p>El primer lote empieza con las siete notas prioritarias. Cada decisión se vincula a una revisión.</p>"
        f'<form class="filters" action="/knowledge" method="get"><input type="hidden" name="tab" value="{esc(common["tab"])}"><label>Título<input name="title" value="{esc(title)}" maxlength="160"></label>{filters}{maps}<button class="button primary">Filtrar</button></form>'
        f'{pages}</section><div class="workspace review-workspace"><aside class="queue"><h2>Notas <span>{len(filtered)}</span></h2><ul>{list_items}</ul></aside>'
        f'<section class="record">{detail or "<p>Sin notas para este filtro.</p>"}</section></div>'
    )


def note_card(conn, item, vault, signing, csrf, full=False, view=None, page=1):
    meta, stamp = item["meta"], item["sha"]
    rights = meta.get("rights", {})
    summary = "Resumen disponible al abrir la bóveda autorizada."
    document = ""
    read_full = False
    proposed = ""
    source_link = ""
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
                proposed = review.propose_documentation_redaction(raw)
            else:
                if full:
                    index.MemoryMonitor().check(force=True)
                document = markdown_view.render(
                    raw,
                    lambda kind, target: review.resolve_for_view(conn, item["path"], kind, target),
                    full=full,
                )
                summary = (
                    "Documento completo verificado por SHA-256."
                    if full
                    else "Vista previa por bloques."
                )
                if full:
                    signing.permit(item["id"], stamp)
                    read_full = True
                    if not item["path"].startswith(review.DERIVED):
                        original = review.verify_scope(conn, vault) / item["path"]
                        source_link = "obsidian://open?" + urlencode({"path": str(original)})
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
            ("Tema", item["domain"]),
            ("Competencia requerida", item["authority"]),
            ("Familia temática", taxonomy.PARENTS.get(item["domain"], item["domain"])),
            ("Etiquetas sugeridas", ", ".join(item["tags"]) or "Sin etiquetas adicionales"),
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
    report = local_audit.local_report(local_audit.TECHNICAL_REPORT).get(item["id"], {})
    checklist = ""
    if report.get("sha") == stamp:
        checks = "".join(
            f"<li>{esc(check['check'])} · {'Señal textual para revisar' if check['signal'] else 'Sin señal textual detectada'}</li>"
            for check in report["checks"]
        )
        checklist = f'<details class="section"><summary>Comprobaciones técnicas de la revisión</summary><ul>{checks}</ul></details>'
    form = (
        review_form(item, past[0]["event_id"] if past else "", csrf, read_full, proposed)
        if signing.active() and vault
        else (
            '<p><a href="/knowledge?tab=identity">Configura o desbloquea la sesión Ed25519</a> para guardar decisiones.</p>'
        )
    )
    view = view or {"tab": "review"}
    view_link = ""
    if document and not read_full:
        view_link = f'<a class="button primary" href="{esc(query_url(**view, page=page, note=item["id"], view="full"))}">Abrir documento completo</a>'
    if read_full:
        view_link = f'<a class="button subtle" href="{esc(query_url(**view, page=page, note=item["id"]))}">Volver a la vista previa</a>'
        if source_link:
            view_link += f' <a class="button subtle" href="{esc(source_link)}">Abrir original en Obsidian</a>'
    linked = "".join(
        f'<li><a href="{esc(query_url(tab="review", note=related["id"], view="full"))}">{esc(related["title"])}</a> · {esc(related["status"])}</li>'
        for related in review.related_notes(conn, item["path"])
    )
    return (
        f'<h2>{esc(item["title"])}</h2><p class="message">{esc(summary)}</p>{view_link}{document}'
        f"<dl>{rights_state}</dl><h3>Referencias originales</h3><ul>{refs or '<li>Sin referencias detectadas.</li>'}</ul>"
        f"{checklist}<h3>Vínculos y backlinks</h3><ul>{linked or '<li>Sin vínculos admitidos.</li>'}</ul>"
        f"<h3>Revisiones y decisiones</h3><ul>{history or '<li>Sin decisiones registradas.</li>'}</ul>{form}"
    )


def review_form(item, previous, csrf, full=False, proposed=""):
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
        else f'<label>Borrador de copia sanitizada<textarea name="derivative" rows="6" maxlength="24000">{esc(proposed)}</textarea></label>'
        '<label>Transformaciones aplicadas<input name="transforms" maxlength="400"></label>'
    )
    buttons = (
        '<button name="action" value="derivative" class="button">Guardar copia para revisión</button>'
        if quarantined
        else '<button name="action" value="permissions" class="button primary">Guardar permisos</button>'
        if full
        else "<p>Abre el documento completo para conceder permisos.</p>"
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
        + (
            '<label class="confirmation"><input type="checkbox" name="full_reviewed" value="yes"> Confirmo que revisé esta versión completa</label>'
            if full
            else ""
        )
        + f'<label>Tema corregido<select name="topic">{options(sorted(taxonomy.TOPICS), item["domain"])}</select></label>'
        '<label>Motivo o evidencia<textarea name="comments" maxlength="1000" required></textarea></label>'
        '<label class="confirmation"><input type="checkbox" name="human" value="yes" required> Confirmo esta decisión individual</label>'
        f'<div class="actions">{buttons}<button name="action" value="sanitize" class="button">Solicitar sanitización</button>'
        '<button name="action" value="reject" class="button">Rechazar</button>'
        '<button name="action" value="revoke" class="button">Revocar permisos</button>'
        '<button name="action" value="classify" class="button">Guardar tema</button>'
        '<button name="action" value="comment" class="button">Registrar comentario</button></div></form>'
    )


def toolkit_page(query, signed=False):
    try:
        with index.connect(index.DEFAULT_DB) as conn:
            tools = toolkit.candidates(conn)
            dossiers = local_audit.local_report(local_audit.TOOLKIT_REPORT)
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
        toolkit_card(meta, dossiers.get(digest(meta["path"]), {}))
        for meta in tools[start : start + review.BATCH]
    )
    next_page = query_url(tab="toolkit", page=start // review.BATCH + 2)
    return layout(
        f'<section class="record"><h2>Raven Toolkit</h2><p>{stats.get("inventory", 0)} archivos inventariados. {len(tools)} candidatos de biblioteca, script o ejemplo. Cero ejecutores.</p>'
        f'{view}<p><a href="{esc(query_url(tab="toolkit"))}">Primer lote</a> · <a href="{esc(next_page)}">Siguiente lote</a></p></section>',
        signed=signed,
        tab="toolkit",
    )


def toolkit_card(meta, dossier):
    attributes = [
        ("Tipo", meta["kind"]),
        ("Finalidad sugerida", meta["focus"] or "Pendiente"),
        ("Dependencias observadas", ", ".join(meta["imports"]) or "Ninguna importación"),
        (
            "Acceso y efectos por AST",
            ", ".join(meta["flags"]) or "Sin indicadores en análisis inicial",
        ),
        ("Autorización", "Ejecución bloqueada"),
    ]
    if dossier.get("sha") == meta["sha"]:
        attributes.extend(
            [
                (
                    "Firmas de entrada",
                    ", ".join(dossier["inputs"]) or "Sin funciones de nivel superior",
                ),
                ("Retornos explícitos", dossier["return_sites"]),
                (
                    "Excepciones observadas",
                    ", ".join(dossier["exceptions"]) or "Sin captura específica detectada",
                ),
                ("Pruebas incluidas", dossier["test_definitions"]),
                (
                    "Marca de licencia",
                    "Encontrada; alcance pendiente" if dossier["license_signal"] else "Pendiente",
                ),
                ("Procedencia", "Revisión local vinculada a SHA-256"),
            ]
        )
    return f'<details class="section"><summary>{esc(meta["name"])}</summary><dl>{fields(attributes)}</dl></details>'
