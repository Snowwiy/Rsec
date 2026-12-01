"""Local reviewer onboarding forms. Signing material remains on the server."""

from rsec.datasets.review_page import esc
from rsec.local_knowledge import session
from rsec.local_knowledge.web import fields, layout

SESSION_ERRORS = {
    "origin": (
        "Origen de la solicitud no autorizado",
        "El navegador debe enviar el origen exacto de esta instancia local.",
        "Abre Configuración del revisor desde el lanzador y vuelve a enviar el formulario.",
    ),
    "browser": (
        "Esta pestaña necesita una sesión local",
        "La sesión del navegador no está disponible. El enlace inicial funciona una sola vez.",
        "Cierra el servidor de Rsec con Ctrl+C en su consola y vuelve a abrir scripts\\Rsec.cmd.",
    ),
    "vault": (
        "Bóveda autorizada inaccesible",
        "Rsec no pudo comprobar que la carpeta coincide con la fuente del índice.",
        "Comprueba la carpeta autorizada y vuelve a abrir Rsec con workstation.ps1 review -KnowledgeVault.",
    ),
    "csrf": (
        "Confirmación caducada",
        "El formulario pertenece a otra sesión local o ya no es válido.",
        "Regresa a Configuración del revisor para abrir un formulario actualizado.",
    ),
    "confirm": (
        "Confirmación necesaria",
        "Marca la confirmación individual antes de enviar la acción.",
        "Regresa al formulario y confirma la acción.",
    ),
    "request": (
        "Formulario inválido",
        "Rsec solo admite una acción por formulario con sus campos correspondientes.",
        "Regresa y envía un formulario nuevo.",
    ),
    "locked": (
        "La firma está bloqueada",
        "La sesión de firma caducó o se bloqueó.",
        "En Configuración del revisor, selecciona tu identidad y abre la sesión firmada.",
    ),
    "full-review": (
        "Falta confirmar la revisión completa",
        "La concesión debe corresponder a una revisión completa abierta en esta sesión firmada.",
        "Abre Documento completo, verifica la revisión y vuelve a confirmar.",
    ),
    "consent": (
        "Falta autorizar la creación de la clave",
        "La clave Ed25519 se crea solo con tu autorización explícita.",
        "Regresa y marca la autorización de creación si deseas registrar una identidad nueva.",
    ),
    "register": (
        "No se pudo registrar la identidad",
        "Comprueba el identificador, el nombre local, las competencias y el acceso a OpenSSL.",
        "Si el perfil ya existe, selecciónalo para abrir la sesión firmada.",
    ),
    "unlock": (
        "No se pudo desbloquear la identidad",
        "Rsec no pudo verificar el perfil y su clave Ed25519 local.",
        "Selecciona un perfil disponible y comprueba la instalación de OpenSSL o sus permisos locales.",
    ),
    "identity-state": (
        "Configuración local inaccesible",
        "Rsec no pudo leer las preferencias o el directorio local de identidades.",
        "Revisa los permisos locales y vuelve a abrir el lanzador.",
    ),
    "decision": (
        "No se registró la decisión",
        "Comprueba que la revisión sigue vigente, que tu identidad tiene la competencia exigida y que la justificación está completa.",
        "Regresa a la nota, vuelve a abrir la revisión y verifica sus permisos.",
    ),
}


def form(csrf, action, body, label):
    return (
        '<form class="decision" method="post" action="/knowledge/session">'
        f'<input type="hidden" name="csrf" value="{esc(csrf)}"><input type="hidden" name="action" value="{esc(action)}">'
        f'{body}<label class="confirmation"><input type="checkbox" name="human" value="yes" required> Confirmo esta acción</label>'
        f'<div class="actions"><button class="button primary">{esc(label)}</button></div></form>'
    )


def session_error(reason, status, *, signed=False, csrf=None, tab="identity"):
    title, message, recovery = SESSION_ERRORS[reason]
    destination = "/knowledge?tab=" + ("review" if tab == "review" else "identity")
    restart = form(csrf, "restart", "", "Reiniciar sesión local") if csrf else ""
    return layout(
        '<section class="record"><h2 role="alert">'
        f"{title}</h2><p>{message}</p><p>{recovery}</p>"
        f'<div class="actions"><a class="button primary" href="{destination}">Regresar</a></div>'
        f'{restart}<details class="section"><summary>Diagnóstico</summary>'
        f"<p>Código <code>review-{reason}</code> · HTTP {status}</p></details></section>",
        signed=signed,
        tab=tab,
    )


def session_closed():
    return layout(
        '<section class="record"><h2>Sesión cerrada</h2>'
        "<p>Puedes cerrar esta pestaña. Para volver, ejecuta scripts\\Rsec.cmd.</p></section>",
        tab="identity",
    )


def identity_page(csrf, signing):
    identity = signing.active()
    ids = session.discover()
    preferred = session.preferences().get("reviewer")
    domain_values = session.domains()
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
        f'<details class="section"><summary>Reiniciar sesión</summary>{form(csrf, "restart", "", "Reiniciar sesión local")}</details>'
        f'<details class="section"><summary>Cerrar sesión y servidor</summary>{form(csrf, "close", "", "Cerrar Rsec")}</details></section>',
        signed=bool(identity),
        tab="identity",
    )
