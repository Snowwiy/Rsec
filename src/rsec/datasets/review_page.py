"""Static, escaped views for the loopback review application."""

import html
import json
import re
from collections import Counter
from difflib import unified_diff
from urllib.parse import urlencode, urlsplit

from rsec.datasets.pilot_audit import recommendation, training_hold
from rsec.datasets.schema import content_hash

STATES = {
    "pending": "Pendiente",
    "approve": "Aprobado",
    "second_review_pending": "Segunda revisión pendiente",
    "reject": "Rechazado",
    "request_changes": "Cambios solicitados",
    "quarantine": "En cuarentena",
}
FIELDS = {
    "batch": "Lote",
    "domain": "Dominio",
    "difficulty": "Dificultad",
    "language": "Idioma",
    "status": "Estado",
    "correction": "Corrección",
}
ACTIONS = {
    "approve": "Aprobar",
    "request_changes": "Solicitar corrección",
    "reject": "Rechazar",
    "comment": "Guardar comentario",
    "quarantine": "Poner en cuarentena",
}
CHECK_LABELS = {
    "technical_correctness": "Corrección técnica",
    "evidence": "Evidencia",
    "references": "Referencias",
    "privacy": "Privacidad",
    "rights": "Derechos de uso",
    "remediation": "Remediación",
}
LANGUAGES = {"es": "Español", "en": "English"}
DOMAINS = {
    "ai_security": "Seguridad de IA",
    "application_security": "Seguridad de aplicaciones",
    "cryptography_identity": "Criptografía e identidad",
    "dfir": "DFIR",
    "grc": "GRC",
    "infrastructure_security": "Seguridad de infraestructura",
    "soc_detection": "Detección SOC",
    "vulnerability_management": "Gestión de vulnerabilidades",
}
LEVELS = {
    "beginner": "Inicial",
    "fundamental": "Fundamental",
    "intermediate": "Intermedia",
    "advanced": "Avanzada",
    "expert": "Experta",
}


def esc(value):
    return html.escape(str(value), quote=True)


def text_label(value):
    return str(value).replace("_", " ").replace("-", " ").capitalize()


def link(query, **changes):
    values = {**query, **changes}
    fragment = "#record" if values.get("id") else ""
    return "/?" + urlencode({key: val for key, val in values.items() if val}) + fragment


def dropdown(key, options, current):
    controls = '<option value="">Todos</option>' + "".join(
        f'<option value="{esc(value)}"{" selected" if value == current else ""}>{esc(label)}</option>'
        for value, label in options.items()
    )
    return f'<label>{FIELDS[key]}<select name="{key}">{controls}</select></label>'


def state_badge(value):
    return f'<span class="pill state-{esc(value)}">{esc(STATES[value])}</span>'


def render_code(source):
    pattern = (
        r"\b(?:def|return|class|if|else|for|import|from|in|const|let|function|SELECT|FROM|WHERE)\b"
    )
    return "".join(
        f"<strong>{esc(part)}</strong>" if i % 2 else esc(part)
        for i, part in enumerate(re.split("(" + pattern + ")", source))
    )


def review_value(value, depth=0):
    if depth >= 8:
        return "…"
    if isinstance(value, dict):
        return (
            "<dl>"
            + "".join(
                f"<dt>{esc(text_label(key))}</dt><dd>{review_value(item, depth + 1)}</dd>"
                for key, item in value.items()
            )
            + "</dl>"
        )
    if isinstance(value, list):
        return (
            "<ul>"
            + "".join(f"<li>{review_value(item, depth + 1)}</li>" for item in value)
            + "</ul>"
        )
    if isinstance(value, bool):
        return "Sí" if value else "No"
    return esc(value) if value is not None else "—"


def message_content(message):
    original = f'<div class="message">{esc(message.content)}</div>'
    if message.role != "assistant":
        return original
    try:
        structured = json.loads(message.content)
    except (ValueError, RecursionError):
        return original
    if not isinstance(structured, dict) or not isinstance(structured.get("answer"), str):
        return original
    titles = {
        "label": "Clasificación",
        "limitations": "Limitaciones",
        "remediation": "Remediación",
        "validation": "Validación",
        "cwe": "CWE",
        "references": "Referencias",
    }
    facts = {titles.get(key, key): val for key, val in structured.items() if key != "answer"}
    return (
        f'<p class="message">{esc(structured["answer"])}</p>{review_value(facts)}'
        f'<details class="raw"><summary>Ver respuesta original</summary>{original}</details>'
    )


def version_diff(original, proposal):
    lines = unified_diff(
        original.splitlines(),
        proposal.splitlines(),
        fromfile="Original",
        tofile="Propuesta",
        lineterm="",
    )
    diff = []
    for line in lines:
        kind = {"+": "insert", "-": "remove", "@": "context"}.get(line[:1], "")
        diff.append(f'<span class="{kind}">{esc(line)}</span>')
    return '<h4>Diferencias entre versiones</h4><pre class="diff">' + "\n".join(diff) + "</pre>"


def navigation(row, filtered, query):
    ids = [item.id for item in filtered]
    if row.id not in ids:
        return f'<a class="button subtle" href="{esc(link(query, id=None))}">Volver a los resultados</a>'
    position = ids.index(row.id)
    previous = link(query, id=ids[position - 1]) if position else None
    following = link(query, id=ids[position + 1]) if position + 1 < len(ids) else None
    links = [
        f'<a class="button subtle" href="{esc(destination)}">{label}</a>'
        if destination
        else f'<span class="button disabled" aria-disabled="true">{label}</span>'
        for destination, label in ((previous, "← Anterior"), (following, "Siguiente →"))
    ]
    return f'<nav class="record-nav" aria-label="Navegación">{links[0]}<span>{position + 1} de {len(ids)}</span>{links[1]}</nav>'


def references(row):
    items = []
    for ref in row.references:
        target = urlsplit(str(ref.url))
        label = esc(ref.id)
        if target.scheme in {"http", "https"} and target.netloc:
            label = f'<a rel="noreferrer" href="{esc(ref.url)}">{label} ↗</a>'
        items.append(f"<li>{label}</li>")
    return (
        ("<ul>" + "".join(items) + "</ul>") if items else "<p>Sin referencias en este registro.</p>"
    )


def decision_form(row, query, token, checks, rights):
    buttons = "".join(
        f'<button class="button action-{name}" name="action" value="{name}">{label}</button>'
        for name, label in ACTIONS.items()
        if name != "approve" or rights
    )
    requirements = "".join(
        f'<label><input type="checkbox" name="checks" value="{key}">{CHECK_LABELS[key]}</label>'
        for key in checks
    )
    view = esc(urlencode({key: query[key] for key in FIELDS if key in query}))
    return f"""
    <section class="section"><h3>Decisión individual</h3>
      <form method="post" action="/decision" class="decision">
        <input type="hidden" name="csrf" value="{esc(token)}">
        <input type="hidden" name="id" value="{esc(row.id)}">
        <input type="hidden" name="view" value="{view}">
        <fieldset><legend>Controles verificados</legend><div class="check-grid">{requirements}</div></fieldset>
        <label>Comentarios (motivo obligatorio para corrección)<textarea name="comments" rows="3" maxlength="2400"></textarea></label>
        <label>Propuesta de respuesta<textarea name="proposal" rows="5" maxlength="12000"></textarea></label>
        <label class="confirmation"><input type="checkbox" required name="human" value="yes">
          Confirmo que revisé este registro individualmente.</label>
        <div class="actions">{buttons}</div>
      </form>
    </section>
    """


def record_view(
    row,
    filtered,
    query,
    state,
    rows,
    registry,
    events,
    evidence,
    signer,
    token,
    checks,
    following=None,
):
    hold = training_hold(row)
    rights = registry.permission(row.source_id, row.purpose) and not hold
    source = registry.get(row.source_id)
    peers = "".join(
        f'<a class="button subtle" lang="{esc(other.language)}" href="{esc(link(query, id=other.id, language=other.language))}">{esc(LANGUAGES.get(other.language, other.language))} ↗</a>'
        for other in rows.values()
        if other.language != row.language
        and (
            other.origin_id == row.origin_id
            or other.translation_of == row.id
            or row.translation_of == other.id
        )
    )
    if peers:
        peers = f'<nav class="family" aria-label="Traducciones">Misma familia {peers}</nav>'
    roles = {"user": "Pregunta", "assistant": "Respuesta", "system": "Contexto"}
    turns = "".join(
        f'<section class="section"><h3>{roles[m.role]}</h3>{message_content(m)}</section>'
        for m in row.messages
    )
    code = (
        f'<section class="section"><h3>Código</h3><pre class="code"><code>{render_code(row.code)}</code></pre></section>'
        if row.code
        else ""
    )
    answer = next((m.content for m in reversed(row.messages) if m.role == "assistant"), "")
    history = "".join(
        f'<div class="event"><h4>{esc(ACTIONS[item.event.action])} · {esc(item.event.decision.reviewer_id)}</h4>'
        f'<p class="message">{esc(item.event.comments)}</p>'
        + (version_diff(answer, item.event.proposed_answer) if item.event.proposed_answer else "")
        + "</div>"
        for item in events
    )
    action = decision_form(row, query, token, checks, rights) if signer else ""
    audit = review_value(evidence) if evidence else "<p>Sin preauditoría vinculada.</p>"
    proposal = recommendation(row)
    findings = (
        f'<details class="section" open><summary>Revisión propuesta · {esc(proposal["id"])}</summary>{review_value(proposal)}</details>'
        if proposal
        else ""
    )
    pending_link = (
        f'<a class="button subtle" href="{esc(link(query, id=following.id))}">Siguiente pendiente →</a>'
        if following
        else ""
    )
    return f"""
    <article class="record" id="record">
      {navigation(row, filtered, query)}
      <header class="record-head">
        <div><p class="meta">{esc(DOMAINS.get(row.domain, text_label(row.domain)))} · {esc(LEVELS.get(row.difficulty, row.difficulty))} · {esc(LANGUAGES.get(row.language, row.language))}</p>
        <h2>{esc(row.id)}</h2></div>{state_badge(state)}
      </header>
      {pending_link}{peers}{findings}{turns}{code}
      <details class="section" open><summary>Fuentes, referencias y derechos</summary>
        <dl><dt>Fuente</dt><dd>{esc(source.name)}</dd><dt>Licencia</dt><dd>{esc(source.license)}</dd>
        <dt>Procedencia</dt><dd>{esc(row.origin_id)} · {esc(row.source_revision)}</dd>
        <dt>Derechos para {esc(row.purpose)}</dt><dd class="{"allowed" if rights else "blocked"}">{"Documentados" if rights else "Bloqueados"}</dd>
        {"<dt>Requisito pendiente</dt><dd>Autorización de entrenamiento y procedencia verificable por revisión.</dd>" if hold else ""}
        <dt>Condiciones</dt><dd>{esc(source.training_conditions)}</dd>
        <dt>SHA-256</dt><dd><code class="digest">{content_hash(row)}</code></dd></dl>
        {references(row)}
      </details>
      <details class="section"><summary>Evidencia y preauditoría</summary><p class="message">{esc(row.evidence)}</p>{audit}</details>
      <details class="section"{" open" if history else ""}><summary>Historial y propuestas</summary>
        {history or "<p>Sin eventos firmados.</p>"}
      </details>
      {action}
    </article>
    """


def page(
    rows, batches, registry, query, state, details, evidence, signer, token, checks, knowledge=False
):
    query = {key: val for key, val in query.items() if key in {*FIELDS, "id"} and val}
    if query.get("batch") == "all":
        query.pop("batch")
    states = {row.id: state(row) for row in rows.values()}
    tally = Counter(states.values())
    total = len(rows)
    reviewed = total - tally["pending"]
    blocked = sum(
        training_hold(row) or not registry.permission(row.source_id, row.purpose)
        for row in rows.values()
    )
    groups = {str(idx): group for idx, group in enumerate(batches, 1)}
    filtered = [
        row
        for row in (groups.get(query["batch"], ()) if "batch" in query else rows.values())
        if all(
            not query.get(key) or getattr(row, key) == query[key]
            for key in ("domain", "difficulty", "language")
        )
        and (not query.get("status") or states[row.id] == query["status"])
        and (
            query.get("correction") != "flagged"
            or recommendation(row)
            or states[row.id] == "request_changes"
        )
    ]
    selected = rows.get(query.get("id")) or (filtered[0] if filtered else None)
    options = {
        "batch": {number: f"Lote {number} · {len(group)}" for number, group in groups.items()},
        "domain": {
            v: DOMAINS.get(v, text_label(v)) for v in sorted({row.domain for row in rows.values()})
        },
        "difficulty": {
            v: LEVELS.get(v, v) for v in sorted({row.difficulty for row in rows.values()})
        },
        "language": {
            v: LANGUAGES.get(v, v) for v in sorted({row.language for row in rows.values()})
        },
        "status": STATES,
        "correction": {"flagged": "Corrección prioritaria"},
    }
    filters = "".join(dropdown(key, opt, query.get(key)) for key, opt in options.items())
    metrics = (
        ("Candidatos", total),
        ("Pendientes", tally["pending"]),
        ("Con revisión", reviewed),
        ("Bloqueados por derechos", blocked),
    )
    cards = "".join(
        f'<div class="card"><span>{label}</span><strong>{count}</strong></div>'
        for label, count in metrics
    )
    active = ' aria-current="page"'
    listing = "".join(
        f'<li><a href="{esc(link(query, id=row.id))}"{active if selected and selected.id == row.id else ""}>'
        f"<strong>{esc(row.id)}</strong><small>{esc(DOMAINS.get(row.domain, text_label(row.domain)))} · {esc(LANGUAGES.get(row.language, row.language))}</small>"
        f"{state_badge(states[row.id])}</a></li>"
        for row in filtered
    )
    following = None
    if selected:
        index = filtered.index(selected) + 1 if selected in filtered else 0
        following = next((row for row in filtered[index:] if states[row.id] == "pending"), None)
    detail = (
        record_view(
            selected,
            filtered,
            query,
            states[selected.id],
            rows,
            registry,
            details(selected),
            evidence.get(selected.id),
            signer,
            token,
            checks,
            following,
        )
        if selected
        else '<section class="record empty"><h2>Sin candidatos</h2><p>Ajusta los filtros para continuar.</p></section>'
    )
    export = (
        '<a class="button subtle" href="/events">Descargar eventos firmados</a>' if signer else ""
    )
    mode = "Firma habilitada" if signer else "Solo lectura"
    dashboard = '<a class="button subtle" href="/knowledge">Conocimiento</a>' if knowledge else ""
    return f"""<!doctype html>
    <html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Revisión del corpus · Rsec</title><link rel="stylesheet" href="/review.css"></head>
    <body><a class="skip" href="#record">Saltar al candidato</a>
    <header class="bar"><div class="bar-inner"><a href="/" class="brand"><span class="mark" aria-hidden="true">R</span><strong>Rsec</strong><span class="brand-label">Datos</span></a>
    <div class="session"><span class="pill mode">{mode}</span>{dashboard}{export}</div></div></header>
    <main class="shell">
      <h1>Revisión del corpus</h1>
      <section aria-label="Estadísticas" class="metrics">{cards}</section>
      <div class="progress"><label for="review-progress">Progreso de revisión</label>
        <span>{reviewed} de {total}</span><progress id="review-progress" value="{reviewed}" max="{max(total, 1)}"></progress></div>
      <form method="get" action="/" class="filters" aria-label="Filtros">{filters}
        <div><button class="button primary">Aplicar filtros</button><a class="reset" href="/">Limpiar</a></div></form>
      <div class="workspace">
        <aside class="queue"><h2>Candidatos <span>{len(filtered)}</span></h2>
          <ul aria-label="Resultados filtrados">{listing}</ul></aside>
        {detail}
      </div>
    </main></body></html>
    """


STYLES = """
:root{color-scheme:dark;--bg:#101217;--panel:#171a21;--raised:#1d222c;--border:#303643;
  --text:#eceff5;--muted:#aab4c7;--accent:#a8ecc1;--warm:#f4cb8d;--danger:#ffb1b8;
  font:15px/1.55 "Segoe UI",system-ui,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text)}
a{color:var(--accent);text-underline-offset:3px}a:hover{color:#e4fbec}
:focus-visible{outline:2px solid #dfafff;outline-offset:3px}
button,select,textarea{font:inherit}h1,h2,h3,h4,p{margin:0}h1{font-size:2.45rem;letter-spacing:-.055em;line-height:1.1}
h2{font-size:1.55rem;letter-spacing:-.025em}h3{font-size:1rem}h4{margin-bottom:.45rem}
.skip{position:absolute;left:-100vw}.skip:focus{left:1rem;top:1rem;z-index:5;background:var(--panel);padding:.8rem}
.bar{background:#14171d;border-bottom:1px solid var(--border)}
.bar-inner,.shell{max-width:1420px;margin:0 auto;padding-inline:clamp(1rem,4vw,3.4rem)}
.bar-inner,.brand,.session,.record-nav,.record-head,.family{display:flex;align-items:center;gap:.75rem}
.bar-inner{justify-content:space-between;min-height:62px}.brand{text-decoration:none;color:var(--text)}
.brand-label{color:var(--muted);border-left:1px solid var(--border);padding-left:.75rem}
.mark{display:grid;place-items:center;width:32px;height:32px;border-radius:9px;background:var(--accent);color:#15251c;font-weight:850}
.shell{padding-block:2.35rem 3.5rem}.metrics{margin-top:1.35rem;display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem}
.card,.progress,.filters,.queue,.record,.section{border:1px solid var(--border);border-radius:13px;background:var(--panel)}
.card{padding:.95rem 1.05rem;display:grid;gap:.15rem;color:var(--muted)}.card strong{font-size:1.95rem;color:var(--text);line-height:1.15;font-variant-numeric:tabular-nums}
.progress{display:grid;grid-template-columns:1fr auto;gap:.42rem;padding:.7rem 1rem;margin-top:.75rem}
.progress span{color:var(--muted);font-variant-numeric:tabular-nums}.progress progress{grid-column:1/-1;width:100%;height:9px;accent-color:var(--accent)}
.filters{display:grid;grid-template-columns:.8fr 1.2fr 1fr .8fr 1.2fr auto;gap:.65rem;margin:1.1rem 0;padding:.85rem;align-items:end}
.filters label,.decision>label{display:grid;gap:.35rem;color:var(--muted);font-size:.86rem}
select,textarea,.filters input{color:var(--text);background:#10141b;border:1px solid var(--border);border-radius:8px;padding:.5rem .65rem;min-width:0;width:100%}
textarea{resize:vertical}.filters>div,.actions{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}
.button{display:inline-block;border:1px solid var(--border);border-radius:8px;padding:.43rem .7rem;min-height:35px;
  font-weight:650;text-decoration:none;white-space:nowrap;background:var(--raised);color:var(--text);cursor:pointer}
.button:hover{border-color:#8593aa;color:var(--text)}.primary,.action-approve{background:var(--accent);color:#10271c;border-color:var(--accent)}
.primary:hover,.action-approve:hover{background:#cdf6db;color:#10271c;border-color:#cdf6db}
.reset{color:var(--muted);padding:.35rem}.disabled{color:#8792a7;cursor:default}
.workspace{display:grid;grid-template-columns:minmax(215px,.62fr) minmax(0,1.8fr);gap:1rem;align-items:start}
.queue{position:sticky;top:1rem;min-width:0}.queue h2{font-size:1rem;padding:.8rem .85rem;border-bottom:1px solid var(--border);display:flex;justify-content:space-between}
.queue h2 span,.meta,.record-nav>span,dt{color:var(--muted)}.queue ul{padding:.42rem;margin:0;list-style:none;max-height:72vh;overflow:auto}
.queue li a{display:grid;justify-items:start;gap:.1rem;color:var(--text);text-decoration:none;padding:.58rem;border:1px solid transparent;border-radius:8px}
.queue li a:hover{background:var(--raised)}.queue li a[aria-current]{background:#1d302a;border-color:#426652}
.queue small{color:var(--muted);overflow-wrap:anywhere}.pill{display:inline-block;border:1px solid #424c60;border-radius:999px;padding:.12rem .46rem;
  font-size:.77rem;line-height:1.5;color:var(--muted);white-space:nowrap}
.state-approve,.allowed{color:var(--accent)}.state-reject,.blocked,.action-reject{color:var(--danger)}
.state-request_changes,.state-second_review_pending,.state-quarantine,.action-request_changes{color:var(--warm)}
.record{padding:clamp(.85rem,2.5vw,1.45rem);min-width:0}.record-nav{justify-content:space-between;padding-bottom:.8rem;border-bottom:1px solid var(--border)}
.record-head{justify-content:space-between;margin:1rem 0 .75rem;flex-wrap:wrap}.record-head h2{overflow-wrap:anywhere}
.family{flex-wrap:wrap;color:var(--muted);margin-bottom:.9rem}.section{background:#13171e;margin-top:.75rem;padding:.9rem}
summary{cursor:pointer;font-weight:700}summary+*{margin-top:.8rem}.message{white-space:pre-wrap;overflow-wrap:anywhere;margin-top:.45rem}
dl{display:grid;grid-template-columns:minmax(7rem,auto) 1fr;column-gap:.7rem;row-gap:.3rem;margin-bottom:.4rem}
dd{margin:0;overflow-wrap:anywhere}dd dl{margin:0}.digest{font-size:.85rem;word-break:break-all}
.raw{font-size:.88rem;margin-top:.75rem;color:var(--muted)}
.section ul{padding-left:1.25rem}.code,.diff{overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;background:#10141b;
  border:1px solid var(--border);border-radius:8px;padding:.75rem;font: .85rem/1.55 ui-monospace,Consolas,monospace;margin:.55rem 0 0}
.code strong{color:#c6afff}.diff span{display:inline-block;width:100%}
.diff .insert{background:#203e31;color:#a8ecc1}.diff .remove{background:#40272f;color:#ffb1b8}.diff .context{color:#bfb2ef}
.event{padding:.65rem 0;border-bottom:1px solid var(--border)}.event:last-child{border:0}.event h4:not(:first-child){margin-top:.8rem}
.decision{display:grid;gap:.75rem;margin-top:.55rem}.decision fieldset{border:1px solid var(--border);border-radius:8px;padding:.55rem .7rem}
.decision .confirmation,.check-grid label{display:flex;gap:.4rem;align-items:flex-start}
.check-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.28rem}.check-grid input,.confirmation input{accent-color:var(--accent)}
.empty{display:grid;gap:.5rem;align-content:center;min-height:190px}.empty p{color:var(--muted)}
@media(max-width:1000px){.filters{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:675px){.shell{padding-top:1.4rem}.workspace{grid-template-columns:1fr}.queue{position:static}.queue ul{max-height:235px}
  .metrics,.filters{grid-template-columns:repeat(2,minmax(0,1fr))}.card{padding:.65rem}.session{flex-wrap:wrap;justify-content:flex-end}
  h1{font-size:2rem}.brand-label{display:none}.record-nav{gap:.35rem}.check-grid{grid-template-columns:1fr}}
"""
