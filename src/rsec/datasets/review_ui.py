"""Local, offline review of one candidate at a time."""

import hmac
import ipaddress
import secrets
import subprocess
from datetime import date
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from rsec.data import load_rows
from rsec.datasets.linkage import related
from rsec.datasets.pilot_audit import training_hold
from rsec.datasets.registry import Registry
from rsec.datasets.release import read_candidates, validate_bundle
from rsec.datasets.review import Decision
from rsec.datasets.review_page import FIELDS, STYLES, link, page
from rsec.datasets.review_security import (
    Event,
    Reviewers,
    SignedEvent,
    bind,
    event_id,
    sign,
    verify,
)
from rsec.datasets.schema import content_hash
from rsec.errors import RsecError
from rsec.utils import digest, jsonl, read_json, write_json

CHECKS = ["technical_correctness", "evidence", "references", "privacy", "rights", "remediation"]


def load_context(bundle):
    root = Path(bundle)
    validate_bundle(root)
    return {r.id: r for r in read_candidates([root / "records.jsonl"])}, Registry(
        root / "source_registry.json"
    )


def review_batches(rows, registry):
    """Keep related translations together and bring rights-cleared candidates forward."""
    ordered = sorted(
        rows.values(),
        key=lambda row: (
            not registry.permission(row.source_id, row.purpose),
            row.domain,
            row.origin_id,
            row.language,
            row.id,
        ),
    )
    groups, _ = related(ordered)
    batches = []
    current = []
    for group in sorted(groups, key=min):
        if current and len(current) + len(group) > 16:
            batches.append(current)
            current = []
        current.extend(ordered[index] for index in sorted(group))
    if current:
        batches.append(current)
    return batches


def export_reviews(bundle, reviewer_registry, ledger, output, import_events=None):
    rows, registry = load_context(bundle)
    reviewers = Reviewers(reviewer_registry)
    root = Path(ledger)
    events = [read_json(p) for p in sorted(root.glob("*.json")) if not p.is_symlink()]
    if import_events:
        events.extend(load_rows(import_events))
    if len(events) > 10000:
        raise RsecError("Review ledger limit exceeded")
    verified = {}
    for raw in events:
        signed = verify(SignedEvent.model_validate(raw), reviewers)
        bind(signed.event, rows, registry.hash)
        verified[event_id(signed)] = signed
    decisions = {}
    blocked = set()
    for signed in verified.values():
        event = signed.event
        decision = event.decision
        if event.action in {"reject", "request_changes", "quarantine"}:
            blocked.add(decision.record_id)
        if event.action in {"approve", "reject"}:
            key = (decision.record_id, decision.reviewer_id)
            if key in decisions:
                raise RsecError(
                    "Conflicting decisions require a new record revision or adjudication"
                )
            decisions[key] = decision
    exported = [
        d.model_dump()
        for d in decisions.values()
        if d.decision == "reject" or d.record_id not in blocked
    ]
    jsonl(output, exported)
    return {
        "verified_events": len(verified),
        "decisions_exported": len(exported),
        "blocked_records": len(blocked),
    }


def serve(
    bundle,
    ledger,
    port,
    reviewer_registry=None,
    reviewer_id=None,
    private_key=None,
    preaudit=None,
    *,
    open_browser=False,
    knowledge=False,
    vault=None,
):
    rows, registry = load_context(bundle)
    batches = review_batches(rows, registry)
    evidence = (
        {
            r["id"]: r
            for r in load_rows(preaudit)
            if r["id"] in rows and r["record_sha256"] == content_hash(rows[r["id"]])
        }
        if preaudit
        else {}
    )
    reviewer_inputs = (reviewer_registry, reviewer_id, private_key)
    if any(reviewer_inputs) and not all(reviewer_inputs):
        raise RsecError("Signed review requires registry, reviewer ID and private key together")
    reviewers = Reviewers(reviewer_registry) if reviewer_registry else None
    token = secrets.token_urlsafe(32)
    if knowledge and not open_browser:
        raise RsecError(
            "Private knowledge requires a local browser session; also use --open-browser"
        )
    knowledge_token = secrets.token_urlsafe(32) if knowledge else ""
    knowledge_cookie = secrets.token_urlsafe(32) if knowledge else ""
    knowledge_csrf = secrets.token_urlsafe(32) if knowledge else ""
    from rsec.local_knowledge.session import SigningSession

    signing = SigningSession()
    if knowledge and vault and reviewers:
        signing.activate((reviewers, reviewer_id, private_key))
    session_name = f"rsec_knowledge_{port}"
    directory = Path(ledger)
    address = f"127.0.0.1:{port}"
    if not 1024 <= port <= 65535:
        raise RsecError("Use a local unprivileged port")

    def details(record):
        return [e for e in history.values() if e.event.decision.record_id == record.id]

    history = {}
    if reviewers:
        for path in sorted(directory.glob("*.json")):
            if path.is_symlink() or len(history) >= 10000:
                raise RsecError("Invalid or oversized review ledger")
            signed = verify(SignedEvent.model_validate(read_json(path)), reviewers)
            bind(signed.event, rows, registry.hash)
            history[event_id(signed)] = signed

    def state(row):
        actions = {item.event.action for item in details(row)}
        for action in ("quarantine", "reject", "request_changes", "approve"):
            if action in actions:
                if action == "approve":
                    count = len(
                        {
                            item.event.decision.reviewer_id
                            for item in details(row)
                            if item.event.action == "approve"
                        }
                    )
                    return (
                        "approve"
                        if count >= (2 if row.difficulty in {"advanced", "expert"} else 1)
                        else "second_review_pending"
                    )
                return action
        return "pending"

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(10)
            super().setup()

        def log_message(self, *_args):
            pass

        def send(
            self,
            status,
            body,
            location=None,
            *,
            mime="text/html",
            jsonl_download=False,
            cookie=None,
        ):
            self.send_response(status)
            mime = "application/x-ndjson" if jsonl_download else mime
            self.send_header("Content-Type", mime + "; charset=utf-8")
            if jsonl_download:
                self.send_header(
                    "Content-Disposition", 'attachment; filename="rsec-review-events.jsonl"'
                )
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            # Native HTML form submissions can send Origin: null under no-referrer.
            # Redirects, including the single-use bootstrap, still discard the referrer.
            policy = "same-origin" if mime == "text/html" and location is None else "no-referrer"
            self.send_header("Referrer-Policy", policy)
            if cookie:
                self.send_header("Set-Cookie", cookie)
            if location:
                self.send_header("Location", location)
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def local(self):
            return (
                self.headers.get_all("Host") == [address]
                and ipaddress.ip_address(self.client_address[0]).is_loopback
            )

        def local_origin(self):
            return self.headers.get_all("Origin") == ["http://" + address]

        def knowledge_error(self, reason, status, *, recover=True):
            from rsec.local_knowledge.identity_web import session_error

            trusted = recover and self.local() and self.has_knowledge_session()
            tab = "review" if self.path == "/knowledge/decision" else "identity"
            return self.send(
                status,
                session_error(
                    reason,
                    status,
                    signed=bool(trusted and signing.active()),
                    csrf=knowledge_csrf if trusted else None,
                    tab=tab,
                ),
            )

        def do_GET(self):
            target = urlsplit(self.path)
            if not self.local() or len(self.path) > 4096:
                return self.send(404, "No disponible")
            if target.path == "/review.css":
                if knowledge:
                    from rsec.local_knowledge.markdown_view import MARKDOWN_CSS

                    return self.send(200, STYLES + MARKDOWN_CSS, mime="text/css")
                return self.send(200, STYLES, mime="text/css")
            if target.path == "/rsec-health":
                return self.send(
                    200,
                    "rsec-knowledge-local" if knowledge else "rsec-review-local",
                    mime="text/plain",
                )
            if target.path == "/events" and reviewers:
                body = "".join(history[key].model_dump_json() + "\n" for key in sorted(history))
                return self.send(200, body, jsonl_download=True)
            if target.path == "/knowledge" and knowledge:
                return self.knowledge_view(target.query)
            if target.path != "/":
                return self.send(404, "No disponible")
            query = {k: v[0] for k, v in parse_qs(target.query).items()}
            return self.send(
                200,
                page(
                    rows,
                    batches,
                    registry,
                    query,
                    state,
                    details,
                    evidence,
                    reviewers,
                    token,
                    CHECKS,
                    knowledge,
                ),
            )

        def knowledge_view(self, query_string):
            nonlocal knowledge_token
            from rsec.local_knowledge.web import render

            query = {key: values[0] for key, values in parse_qs(query_string).items()}
            bootstrap = query.pop("local_session", "")
            if knowledge_token and hmac.compare_digest(
                bootstrap.encode("utf-8"), knowledge_token.encode("ascii")
            ):
                knowledge_token = ""
                return self.send(
                    303,
                    "",
                    "/knowledge?tab=review" if vault else "/knowledge",
                    cookie=f"{session_name}={knowledge_cookie}; HttpOnly; SameSite=Strict; Path=/knowledge",
                )
            if not self.has_knowledge_session():
                return self.knowledge_error("browser", 403, recover=False)
            mode = bool(signing.active())
            if query.get("tab") == "identity":
                from rsec.local_knowledge.identity_web import identity_page

                try:
                    html = identity_page(knowledge_csrf, signing)
                except (OSError, RsecError):
                    return self.knowledge_error("identity-state", 409)
                return self.send(200, html)
            if query.get("tab") in {"review", "quarantine", "toolkit"}:
                from rsec.local_knowledge.review_web import review_page, toolkit_page

                html = (
                    toolkit_page(query, mode)
                    if query["tab"] == "toolkit"
                    else review_page(query, vault, signing, knowledge_csrf)
                )
                return self.send(200, html)
            return self.send(200, render(query, signed=mode))

        def has_knowledge_session(self):
            try:
                jar = SimpleCookie(self.headers.get("Cookie", ""))
                session = jar.get(session_name)
            except CookieError:
                session = None
            return bool(
                session
                and hmac.compare_digest(
                    session.value.encode("utf-8"), knowledge_cookie.encode("ascii")
                )
            )

        def knowledge_post(self):
            from rsec.local_knowledge import index
            from rsec.local_knowledge.review import record_action

            if not knowledge or not self.local() or not self.local_origin():
                return self.knowledge_error("origin", 403, recover=False)
            if not self.has_knowledge_session():
                return self.knowledge_error("browser", 403, recover=False)
            try:
                size = int(self.headers.get("Content-Length", "-1"))
                if (
                    not 0 < size <= 96000
                    or self.headers.get_content_type() != "application/x-www-form-urlencoded"
                ):
                    return self.knowledge_error("request", 400)
                submitted = parse_qs(
                    self.rfile.read(size).decode(), max_num_fields=24, keep_blank_values=True
                )
                identity_action = self.path == "/knowledge/session"
                allowed_multi = {"domains"} if identity_action else set()
                if any(
                    len(values) != 1
                    for name, values in submitted.items()
                    if name not in allowed_multi
                ):
                    return self.knowledge_error("request", 400)
                form = {
                    key: value[0] for key, value in submitted.items() if key not in allowed_multi
                }
                if not hmac.compare_digest(
                    form.pop("csrf", "").encode("utf-8"), knowledge_csrf.encode("ascii")
                ):
                    return self.knowledge_error("csrf", 403)
                if form.pop("human", "") != "yes":
                    return self.knowledge_error("confirm", 403)
                if identity_action:
                    return self.identity_post(form, submitted.get("domains", []))
                if not vault:
                    return self.knowledge_error("vault", 409)
                identity = signing.active()
                if not identity:
                    return self.knowledge_error("locked", 403)
                proof = form.pop("full_reviewed", "")
                if (
                    form.get("action") == "permissions"
                    and (form.get("rag") == "yes" or form.get("redistribution") == "yes")
                    and (proof != "yes" or not signing.reviewed(form.get("id"), form.get("sha")))
                ):
                    return self.knowledge_error("full-review", 409)
                index.MemoryMonitor().check(force=True)
                with index.connect(index.DEFAULT_DB, write=True) as conn, conn:
                    conn.execute("BEGIN IMMEDIATE")
                    selected = record_action(conn, vault, *identity, form)
                signing.consume(form.get("id"), form.get("sha"))
                return self.send(303, "", "/knowledge?tab=review&note=" + selected)
            except RsecError:
                return self.knowledge_error("decision", 409)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                return self.knowledge_error("request", 400)

        def identity_post(self, form, selected_domains):
            nonlocal knowledge_cookie, knowledge_csrf
            from threading import Thread

            from rsec.local_knowledge import index
            from rsec.local_knowledge.identity_web import session_closed
            from rsec.local_knowledge.review import verify_scope
            from rsec.local_knowledge.session import load_identity, register, remembered_reviewer

            action = form.get("action")
            if action in {"lock", "close", "restart"}:
                signing.lock()
                if action == "close":
                    self.send(
                        200,
                        session_closed(),
                        cookie=f"{session_name}=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/knowledge",
                    )
                    Thread(target=self.server.shutdown, daemon=True).start()
                    return None
                if action == "restart":
                    knowledge_cookie = secrets.token_urlsafe(32)
                    knowledge_csrf = secrets.token_urlsafe(32)
                    return self.send(
                        303,
                        "",
                        "/knowledge?tab=identity",
                        cookie=f"{session_name}={knowledge_cookie}; HttpOnly; SameSite=Strict; Path=/knowledge",
                    )
                return self.send(303, "", "/knowledge?tab=identity")
            if action not in {"register", "unlock"}:
                return self.knowledge_error("request", 400)
            if action == "register" and form.get("create_key") != "yes":
                return self.knowledge_error("consent", 409)
            try:
                with index.connect(index.DEFAULT_DB) as conn:
                    verify_scope(conn, vault)
            except (OSError, RsecError):
                return self.knowledge_error("vault", 409)
            try:
                index.MemoryMonitor().check(force=True)
                identity = (
                    register(
                        form.get("id", ""),
                        form.get("name", ""),
                        selected_domains,
                        form.get("create_key"),
                    )
                    if action == "register"
                    else load_identity(form.get("id", ""))
                )
                remembered_reviewer(identity[1])
            except (OSError, ValueError, subprocess.SubprocessError):
                return self.knowledge_error(action, 409)
            signing.activate(identity)
            return self.send(303, "", "/knowledge?tab=review")

        def do_POST(self):
            if self.path in {"/knowledge/decision", "/knowledge/session"}:
                return self.knowledge_post()
            if (
                not self.local()
                or not reviewers
                or self.path != "/decision"
                or not self.local_origin()
            ):
                return self.send(403, "Operación local no autorizada")
            try:
                size = int(self.headers.get("Content-Length", "-1"))
                if (
                    not 0 < size <= 64000
                    or self.headers.get_content_type() != "application/x-www-form-urlencoded"
                ):
                    return self.send(400, "Solicitud inválida")
                form = parse_qs(self.rfile.read(size).decode(), max_num_fields=20)
                if not hmac.compare_digest(form.get("csrf", [""])[0], token) or form.get(
                    "human"
                ) != ["yes"]:
                    return self.send(403, "Confirmación requerida")
                if any(len(values) != 1 for key, values in form.items() if key != "checks"):
                    return self.send(400, "Selecciona un solo registro y una sola decisión")
                row = rows[form["id"][0]]
                view = {
                    key: values[0]
                    for key, values in parse_qs(
                        form.get("view", [""])[0], max_num_fields=len(FIELDS)
                    ).items()
                    if key in FIELDS
                }
                action = form["action"][0]
                if action == "approve" and (
                    training_hold(row) or not registry.permission(row.source_id, row.purpose)
                ):
                    return self.send(409, "Derechos de uso pendientes")
                comments = form.get("comments", [""])[0].strip()
                if action == "request_changes" and not comments:
                    return self.send(400, "Indica el motivo de la corrección")
                record_hash = content_hash(row)
                decision = Decision(
                    record_id=row.id,
                    record_hash=record_hash,
                    registry_hash=registry.hash,
                    reviewer_id=reviewer_id,
                    decision="approve" if action == "approve" else "reject",
                    human_attested=True,
                    checks=form.get("checks", []),
                    reviewed_at=date.today().isoformat(),
                )
                event = Event(
                    decision=decision,
                    revision_sha256=digest([row.id, record_hash]),
                    domain=row.domain,
                    action=action,
                    comments=comments,
                    proposed_answer=form.get("proposal", [None])[0],
                )
                if action in {"approve", "reject"} and any(
                    e.event.action in {"approve", "reject"}
                    and e.event.decision.reviewer_id == reviewer_id
                    for e in details(row)
                ):
                    return self.send(409, "Ya existe una decisión para esta revisión")
                signed = sign(event, reviewers, private_key)
                key = event_id(signed)
                write_json(directory / (key + ".json"), signed.model_dump(mode="json"))
                history[key] = signed
            except (KeyError, ValueError, OSError, RsecError):
                return self.send(
                    400,
                    "No se pudo registrar la decisión. Verifica el revisor, la clave y los controles.",
                )
            return self.send(303, "", link(view, id=row.id))

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Rsec review UI: http://{address}", flush=True)
        if open_browser:
            import webbrowser

            destination = (
                f"/knowledge?local_session={knowledge_token}"
                if knowledge
                else "/?batch=1&status=pending"
            )
            webbrowser.open(f"http://{address}{destination}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return {"closed": True}
