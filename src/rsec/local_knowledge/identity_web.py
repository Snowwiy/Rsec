"""Local reviewer onboarding forms. Signing material remains on the server."""

from rsec.datasets.review_page import esc
from rsec.errors import RsecError
from rsec.local_knowledge import session
from rsec.local_knowledge.web import fields, layout


def form(csrf, action, body, label):
    return (
        '<form class="decision" method="post" action="/knowledge/session">'
        f'<input type="hidden" name="csrf" value="{esc(csrf)}"><input type="hidden" name="action" value="{esc(action)}">'
        f'{body}<label class="confirmation"><input type="checkbox" name="human" value="yes" required> Confirmo esta acción</label>'
        f'<div class="actions"><button class="button primary">{esc(label)}</button></div></form>'
    )


def identity_page(csrf, signing):
    identity = signing.active()
    try:
        ids = session.discover()
        preferred = session.preferences().get("reviewer")
        domain_values = session.domains()
    except (OSError, RsecError):
        return layout(
            '<section class="record"><h2>Configuración local inaccesible</h2></section>',
            signed=bool(identity),
            tab="identity",
        )
    selected = ""
    if identity:
        profile = identity[0].items[identity[1]]
        selected = (
            f"<dl>{fields([('Identificador', profile.id), ('Nombre local', profile.display_name), ('Competencias declaradas', ', '.join(profile.domains)), ('Permisos del registro', ', '.join(profile.permissions))])}</dl>"
            + form(csrf, "lock", "", "Bloquear firma")
        )
    if ids and not identity:
        choices = "".join(
            f'<option value="{esc(name)}"{" selected" if name == preferred else ""}>{esc(name)}</option>'
            for name in ids
        )
        selected = form(
            csrf,
            "unlock",
            f'<label>Identidad local<select name="id">{choices}</select></label>',
            "Abrir sesión firmada",
        )
    domains = "".join(
        f'<label><input type="checkbox" name="domains" value="{esc(value)}"> {esc(value)}</label>'
        for value in domain_values
    )
    enroll = form(
        csrf,
        "register",
        '<label>Identificador<input name="id" required maxlength="100" autocomplete="off"></label>'
        '<label>Nombre local<input name="name" required maxlength="120" autocomplete="off"></label>'
        f'<fieldset><legend>Competencias declaradas</legend><div class="check-grid">{domains}</div></fieldset>'
        "<p>Permiso inicial de revisión individual. La adjudicación requiere una política independiente.</p>"
        '<label class="confirmation"><input type="checkbox" name="create_key" value="yes" required> Autorizo crear y guardar una clave Ed25519 en este equipo</label>',
        "Registrar y abrir sesión",
    )
    return layout(
        '<section class="record"><h2>Configuración del revisor</h2>'
        f'{selected}<details class="section"><summary>Registrar una identidad local</summary>{enroll}</details>'
        f'<details class="section"><summary>Cerrar sesión y servidor</summary>{form(csrf, "close", "", "Cerrar Rsec")}</details></section>',
        signed=bool(identity),
        tab="identity",
    )
