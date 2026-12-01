"""Private workstation settings and an in-memory Raven signing session."""

import json
import os
import time
from pathlib import Path

from rsec.datasets import reviewer_setup
from rsec.datasets.review_security import Reviewers, openssl
from rsec.errors import RsecError
from rsec.local_knowledge import index, obsidian, review
from rsec.utils import bounded_read, identifier, read_json, write_json

REVIEWER_ROOT = Path(".rsec-local/reviewers")
SESSION_IDLE = 20 * 60


def settings_path():
    return index.private_root(index.DEFAULT_DB.absolute()).parent / "workstation.json"


def preferences():
    path = settings_path()
    if not path.exists():
        return {}
    try:
        value = json.loads(bounded_read(obsidian.local_path(path), 8192))
        if (
            not isinstance(value, dict)
            or set(value) - {"vault", "reviewer"}
            or any(not isinstance(item, str) for item in value.values())
        ):
            raise ValueError
    except (OSError, ValueError):
        raise RsecError("Invalid private workstation settings") from None
    return value


def remember_vault(source):
    with index.connect(index.DEFAULT_DB) as conn:
        root = review.verify_scope(conn, source)
    write_json(settings_path(), {**preferences(), "vault": str(root)}, overwrite=True)


def remembered_vault():
    source = preferences().get("vault")
    if not source:
        raise RsecError("Save the authorized vault once with -KnowledgeVault")
    with index.connect(index.DEFAULT_DB) as conn:
        return review.verify_scope(conn, source)


def remembered_reviewer(reviewer_id):
    write_json(settings_path(), {**preferences(), "reviewer": reviewer_id}, overwrite=True)


def domains():
    return list(read_json("configs/taxonomy.json")["domains"])


def discover(root=None):
    root = root if root is not None else REVIEWER_ROOT
    if not root.is_dir():
        return []
    root = obsidian.local_path(root)
    return sorted(
        directory.name
        for directory in root.iterdir()
        if re_fullmatch_id(directory.name)
        and not obsidian.reparse(directory.lstat())
        and directory.is_dir()
        and (directory / "reviewers.json").is_file()
        and (directory / "private.pem").is_file()
    )[:50]


def re_fullmatch_id(value):
    try:
        identifier(value)
    except RsecError:
        return False
    return True


def load_identity(reviewer_id, root=None):
    root = root if root is not None else REVIEWER_ROOT
    identifier(reviewer_id)
    if reviewer_id not in discover(root):
        raise RsecError("Reviewer profile is unavailable")
    directory = obsidian.local_path(root / reviewer_id)
    registry = obsidian.local_path(directory / "reviewers.json")
    private = obsidian.local_path(directory / "private.pem")
    if not private.is_file() or private.stat().st_size > 4096:
        raise RsecError("Private key is unavailable")
    if os.name != "nt" and (private.stat().st_mode & 0o077 or directory.stat().st_mode & 0o077):
        raise RsecError("Reviewer key or directory permissions are too broad")
    authority = Reviewers(registry)
    item = authority.items.get(reviewer_id)
    if not item or not item.active or item.fixture or "review" not in item.permissions:
        raise RsecError("Reviewer identity cannot review")
    _, public = authority._key(item)
    if (
        openssl(["pkey", "-in", str(private), "-passin", "pass:", "-pubout", "-outform", "DER"])
        != public
    ):
        raise RsecError("Private key does not match the registered public key")
    return authority, reviewer_id, private


class SigningSession:
    def __init__(self):
        self.identity = None
        self.accessed = 0
        self.views = set()

    def lock(self):
        self.identity = None
        self.views.clear()

    def activate(self, identity):
        self.lock()
        self.identity = identity
        self.accessed = time.monotonic()

    def active(self):
        if self.identity and time.monotonic() - self.accessed >= SESSION_IDLE:
            self.lock()
        if self.identity:
            self.accessed = time.monotonic()
        return self.identity

    def permit(self, note_id, sha):
        if self.active():
            self.views.add((note_id, sha))

    def reviewed(self, note_id, sha):
        return bool(self.active() and (note_id, sha) in self.views)

    def consume(self, note_id, sha):
        self.views.discard((note_id, sha))


def register(reviewer_id, name, selected, consent):
    if consent != "yes":
        raise RsecError("Explicit consent is required to create an Ed25519 key")
    if REVIEWER_ROOT.exists():
        obsidian.local_path(REVIEWER_ROOT)
    reviewer_setup.setup(REVIEWER_ROOT, reviewer_id, name, selected)
    return load_identity(reviewer_id)
