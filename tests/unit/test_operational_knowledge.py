"""Synthetic operational checks for the local review workbench."""

import http.client
import http.cookiejar
import re
import shutil
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer
from queue import Queue
from urllib.parse import urlencode

import pytest

from rsec.datasets import review_ui, reviewer_setup
from rsec.errors import RsecError
from rsec.local_knowledge import index, markdown_view, mcp, review, session, taxonomy


def test_markdown_full_view_and_no_remote_or_active_content():
    body = (
        "---\nauthor: Synthetic\n---\n# Main heading\n\n| a | b |\n|---|---|\n| left | right |\n\n"
        "> [!NOTE] **Callout**\n\n- [in-root](./safe.md)\n- [[safe|Local alias]]\n"
        "- [escape](../outside.md)\n- [remote](https://example.org)\n- ![pixel](https://example.org/a.png)\n"
        "\n<script>alert(1)</script>\n\n"
        + chr(96) * 3
        + 'json\n{"b":2}\n'
        + chr(96) * 3
        + "\n\n"
        + "\n\n^ paragraph\n" * 22
        + "\nEnd-of-complete-fixture."
    )

    def resolve(kind, target):
        if (kind, target) in {("wiki", "safe"), ("relative", "./safe.md")}:
            return "/knowledge?note=known"
        return None

    full = markdown_view.render(body, resolve, full=True)
    assert "<h1>Main heading</h1>" in full and "<table>" in full
    assert "<strong>Callout</strong>" in full and "obsidian-callout" in full
    assert full.count('href="/knowledge?note=known"') == 2
    assert "<script>" not in full and "&lt;script&gt;" in full
    assert "https://example.org" not in full and "<img" not in full and "../outside.md" not in full
    assert "doc-highlight" in full and 'class="nt"' in full and "Frontmatter" in full
    assert "End-of-complete-fixture." in full
    assert "End-of-complete-fixture." not in markdown_view.render(body, resolve)


def test_subject_does_not_define_review_override():
    assert taxonomy.suggest("Observation and digital evidence", "appsec")[:2] == (
        "digital_evidence",
        "dfir",
    )
    assert taxonomy.suggest("OWASP API Security overview", "soc")[:2] == (
        "api_security",
        "application_security",
    )
    assert taxonomy.suggest("CloudFormation tutorial")[:2] == (
        "cloud_security",
        "infrastructure_security",
    )
    assert taxonomy.suggest("Untitled record")[:2] == ("technical_reference", "grc")


def test_quarantine_keeps_address_scope_and_never_returns_values():
    findings = review.reasons("Example 192.0.2.4 with isolated-lab field 10.4.5.6", None)
    assert "address_documentation" in findings and "address_private_scope_unverified" in findings
    assert not any(char.isdecimal() for item in findings for char in item)


def test_settings_validate_bound_source(tmp_path, monkeypatch):
    vault = tmp_path / "source"
    vault.mkdir()
    fake = tmp_path / "other"
    fake.mkdir()
    database = tmp_path / "review.sqlite3"
    monkeypatch.setattr(index, "DEFAULT_DB", database)
    monkeypatch.setattr(index.MemoryMonitor, "check", lambda self, **_: None)
    index.synchronize(vault, db=database)
    session.remember_vault(vault)
    assert session.remembered_vault() == vault
    with pytest.raises(RsecError):
        session.remember_vault(fake)
    assert session.remembered_vault() == vault
    env = {
        "RSEC_LOCAL_MCP": "1",
        "GOOSE_PROVIDER": "openai",
        "GOOSE_PROVIDER__TYPE": "openai",
        "GOOSE_PROVIDER__HOST": "http://127.0.0.1:8765",
        "OPENAI_HOST": "http://127.0.0.1:8765",
    }
    assert mcp.local_provider(env)
    assert not mcp.local_provider({**env, "GOOSE_PROVIDER": "anthropic"})
    assert not mcp.local_provider({**env, "OPENAI_HOST": "http://127.0.0.1:8765@external.invalid"})


def test_http_registration_complete_review_lock_and_revoke(tmp_path, monkeypatch):
    if not shutil.which("openssl"):
        pytest.skip("OpenSSL is absent")
    vault = tmp_path / "vault"
    vault.mkdir()
    database = tmp_path / "knowledge.sqlite3"
    keys = tmp_path / "test-reviewers"
    monkeypatch.setattr(index, "DEFAULT_DB", database)
    monkeypatch.setattr(session, "REVIEWER_ROOT", keys)
    monkeypatch.setattr(index.MemoryMonitor, "check", lambda self, **_: None)
    monkeypatch.setattr(reviewer_setup, "restrict", lambda _directory: None)
    (vault / "Evidence example.md").write_text(
        "# Evidence fixture\n\nEnough body text for a signed review.\n", encoding="utf-8"
    )
    index.synchronize(vault, db=database)
    monkeypatch.setattr(review_ui, "load_context", lambda _: ({}, None))
    monkeypatch.setattr(review_ui, "review_batches", lambda *_: [])
    ready, listeners = Queue(), Queue()
    monkeypatch.setattr("webbrowser.open", ready.put)

    with HTTPServer(("127.0.0.1", 0), review_ui.BaseHTTPRequestHandler) as listener:
        port = listener.server_port

    def instrument(address, handler):
        server = HTTPServer(address, handler)
        listeners.put(server)
        return server

    monkeypatch.setattr(review_ui, "HTTPServer", instrument)
    worker = threading.Thread(
        target=review_ui.serve,
        args=(None, tmp_path, port),
        kwargs={"open_browser": True, "knowledge": True, "vault": vault},
        daemon=True,
    )
    worker.start()
    server = listeners.get(timeout=5)
    base = f"http://127.0.0.1:{port}"
    redirects = []
    cookies = http.cookiejar.CookieJar()

    class TrackRedirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, url):
            redirects.append((code, headers["Referrer-Policy"]))
            return super().redirect_request(req, fp, code, msg, headers, url)

    client = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cookies), TrackRedirects()
    )

    def get(path):
        with client.open(base + path, timeout=5) as response:
            assert response.headers["Referrer-Policy"] == "same-origin"
            return response.read().decode()

    def post(path, values, *, origin=base):
        headers = {"Origin": origin} if origin is not None else {}
        request = urllib.request.Request(
            base + path, data=urlencode(values, doseq=True).encode(), headers=headers
        )
        with client.open(request, timeout=5) as response:
            return response.read().decode()

    def rejects(status, path, fields, **kwargs):
        with pytest.raises(urllib.error.HTTPError) as raised:
            post(path, fields, **kwargs)
        assert raised.value.code == status
        with raised.value as response:
            assert response.headers["Referrer-Policy"] == "same-origin"
            assert "/review.css" in (body := response.read().decode())
            return body

    try:
        bootstrap = ready.get(timeout=5)
        with client.open(bootstrap, timeout=5):
            pass
        assert redirects[0] == (303, "no-referrer")
        cookie = next(iter(cookies))
        assert cookie.path == "/knowledge"
        assert cookie.has_nonstandard_attr("HttpOnly")
        assert cookie.get_nonstandard_attr("SameSite") == "Strict"
        with pytest.raises(urllib.error.HTTPError) as replay:
            urllib.request.urlopen(bootstrap, timeout=5)
        with replay.value as response:
            assert response.code == 403
            assert "review-browser" in (body := response.read().decode())
            assert 'name="csrf"' not in body
        assert "Consulta" in get("/knowledge?tab=identity")
        csrf = re.search(r'name="csrf" value="([A-Za-z0-9_-]+)"', get("/knowledge?tab=identity"))[1]
        registration = {
            "action": "register",
            "id": "synthetic-reviewer",
            "name": "Temporary fixture",
            "domains": ["dfir"],
            "human": "yes",
            "csrf": csrf,
        }
        for origin in ("https://example.org", "null", None, f"http://127.0.0.1:{port - 1}"):
            body = rejects(
                403, "/knowledge/session", {**registration, "create_key": "yes"}, origin=origin
            )
            assert "review-origin" in body and 'name="csrf"' not in body
        duplicate = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            duplicate.putrequest("POST", "/knowledge/session")
            duplicate.putheader("Origin", base)
            duplicate.putheader("Origin", "https://example.org")
            duplicate.putheader("Content-Length", "0")
            duplicate.endheaders()
            with duplicate.getresponse() as response:
                assert response.status == 403 and b"review-origin" in response.read()
        finally:
            duplicate.close()
        assert "review-csrf" in rejects(
            403, "/knowledge/session", {**registration, "create_key": "yes", "csrf": "invalid"}
        )
        assert "review-confirm" in rejects(
            403, "/knowledge/session", {**registration, "create_key": "yes", "human": "no"}
        )
        assert "review-consent" in rejects(409, "/knowledge/session", registration)
        with index.connect(database, write=True) as conn, conn:
            (scope,) = conn.execute("SELECT value FROM state WHERE key='scope'").fetchone()
            conn.execute("UPDATE state SET value='mismatched-scope' WHERE key='scope'")
        assert "review-vault" in rejects(
            409, "/knowledge/session", {**registration, "create_key": "yes"}
        )
        assert not keys.exists()
        with index.connect(database, write=True) as conn, conn:
            conn.execute("UPDATE state SET value=? WHERE key='scope'", (scope,))
        assert "Revisión firmada" in post(
            "/knowledge/session", {**registration, "create_key": "yes"}
        )
        with index.connect(database) as conn:
            note = review.queue(conn)[0]
        location = "/knowledge?tab=review&note=" + note["id"]
        payload = {
            "action": "permissions",
            "id": note["id"],
            "sha": note["sha"],
            "previous": "",
            "human": "yes",
            "full_reviewed": "yes",
            "csrf": csrf,
            "rag": "yes",
            "license": "MIT",
            "comments": "Review for synthetic fixture",
            "provenance": "Original synthetic fixture",
        }
        rejects(409, "/knowledge/decision", payload)
        assert "Documento completo verificado" in get(location + "&view=full")
        assert "Autorizada" in post("/knowledge/decision", payload)
        with index.connect(database) as conn:
            assert index.search(conn, "evidence")
            previous = review.last_event(conn, note["path"])
        assert "Consulta" in post(
            "/knowledge/session", {"action": "lock", "human": "yes", "csrf": csrf}
        )
        rejects(403, "/knowledge/decision", {**payload, "action": "revoke", "previous": previous})
        post(
            "/knowledge/session",
            {"action": "unlock", "human": "yes", "csrf": csrf, "id": "synthetic-reviewer"},
        )
        post("/knowledge/decision", {**payload, "action": "revoke", "previous": previous})
        with index.connect(database) as conn:
            assert not index.search(conn, "evidence")
        with monkeypatch.context() as settings:
            settings.setattr(session, "SESSION_IDLE", 0)
            assert "review-locked" in rejects(403, "/knowledge/decision", payload)
        before_restart = next(iter(cookies)).value
        restarted = post("/knowledge/session", {"action": "restart", "human": "yes", "csrf": csrf})
        assert "Consulta" in restarted
        assert next(iter(cookies)).value != before_restart
        assert "review-csrf" in rejects(
            403,
            "/knowledge/session",
            {"action": "unlock", "id": "synthetic-reviewer", "human": "yes", "csrf": csrf},
        )
        csrf = re.search(r'name="csrf" value="([A-Za-z0-9_-]+)"', restarted)[1]
        assert "Sesión cerrada" in post(
            "/knowledge/session", {"action": "close", "human": "yes", "csrf": csrf}
        )
        worker.join(5)
        assert not worker.is_alive()
    finally:
        if worker.is_alive():
            server.shutdown()
            worker.join(5)
