"""Bounded, non-destructive reading of Obsidian Markdown and ZIP copies."""

import hashlib
import io
import os
import re
import stat
import unicodedata
import zipfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

import yaml

from rsec.data import EMAIL, IP, PHONE, POISON, SECRET
from rsec.errors import RsecError
from rsec.knowledge import classify

MAX_FILE = 512 * 1024
MAX_FILES = 4000
MAX_TOTAL = 120 * 1024 * 1024
MAX_ARCHIVE = 24 * 1024 * 1024
DANGEROUS_META = re.compile(
    r"\b(?:confidential|client[- _]private|personal|confidencial|datos personales|privado)\b", re.I
)
EXCLUDED = {
    ".obsidian",
    ".claude",
    ".wrangler",
    ".git",
    ".rsec-local",
    "__pycache__",
    ".venv",
    "node_modules",
    "raven.md",
    "home.md",
    ".env",
    "credentials",
    "secrets",
}
ALLOWED = {".md", ".py"}
FENCE_MARK = chr(96) * 3
FENCE = re.compile(r"^\s{0,3}(?P<fence>~{3,}|" + chr(96) + r"{3,})")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
WIKI = re.compile(r"!?\[\[([^\]\n]{1,300})\]\]")
MARKDOWN_LINK = re.compile(r"!?\[[^\]\n]*\]\(<?([^)\s>]{1,400})>?\)")
WEB_LINK = re.compile(r"https://[^\s<>\])]{1,400}", re.I)
EXTRA_SENSITIVE = re.compile(
    r"(?i)\bhttps?://[^/\s]+:[^/\s]+@|"
    r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----|"
    r"\b(?:xox[baprs]-|sk-(?:proj-|live-|test-))[A-Za-z0-9_-]{15,}|"
    r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}"
)
ENTITY = re.compile(
    r"\b(?:CVE-\d{4}-\d{4,10}|CWE-\d{1,5}|NIST|MITRE|OWASP|JSON|SQL|SQLite|OAuth|TLS)\b", re.I
)
TAG = re.compile(r"(?<![\w/])#([\w/-]{1,60})")


def relative(value):
    path = PurePosixPath(value)
    if (
        not value
        or any(c in value for c in ("\\", ":", "\x00"))
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in value.split("/"))
        or len(value) > 512
        or any(
            part.endswith((" ", "."))
            or re.match(r"(?i)^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", part)
            for part in path.parts
        )
    ):
        raise RsecError("Unsafe relative source path")
    return path.as_posix()


def reparse(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def local_path(path):
    path = Path(os.path.abspath(path))
    if path.anchor.startswith("\\\\"):
        raise RsecError("Select a local source")
    if any(reparse(parent.lstat()) for parent in (path, *path.parents)):
        raise RsecError("Source and parents must not be links or reparse points")
    return path


def read_file(path, previous):
    local_path(path)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or not os.path.samestat(previous, before):
            raise RsecError("Source changed during read")
        data = stream.read(MAX_FILE + 1)
        after = os.fstat(stream.fileno())
    current = path.lstat()
    if (
        reparse(current)
        or not os.path.samestat(before, current)
        or before.st_mtime_ns != after.st_mtime_ns
        or after.st_mtime_ns != current.st_mtime_ns
        or before.st_size != after.st_size
        or len(data) != before.st_size
    ):
        raise RsecError("Source changed during read")
    return data


def exclusion(path):
    items = PurePosixPath(path).parts
    if any(part.lower() in EXCLUDED or part.startswith(".") for part in items):
        return "private_path"
    if any(
        DANGEROUS_META.search(part) or EMAIL.search(part) or SECRET.search(part) for part in items
    ):
        return "private_path"
    return None


def directory_entries(root, counts, check):
    def fail(_error):
        raise RsecError("Could not inventory an authorized source directory")

    seen = 0
    for folder, dirs, files in os.walk(root, onerror=fail, followlinks=False):
        check()
        current = Path(folder)
        for name in sorted(dirs):
            path = current / name
            if reparse(path.lstat()) or exclusion(path.relative_to(root).as_posix()):
                dirs.remove(name)
                counts["skipped_directories"] += 1
        dirs.sort()
        for name in sorted(files):
            seen += 1
            if seen > MAX_FILES:
                raise RsecError("Source exceeds the file-count limit")
            path = current / name
            rel = relative(path.relative_to(root).as_posix())
            info = path.lstat()
            if reparse(info) or not stat.S_ISREG(info.st_mode):
                counts["links_or_special"] += 1
            elif path.suffix.lower() not in ALLOWED:
                counts["other_files"] += 1
                if path.suffix.lower() == ".pyc":
                    counts["bytecode"] += 1
            else:
                yield rel, info.st_size, lambda p=path, i=info: read_file(p, i)


def zip_entries(archive, counts, check):
    if len(archive.infolist()) > MAX_FILES:
        raise RsecError("Archive exceeds the entry-count limit")
    seen = set()
    total = 0
    entries = []
    for member in archive.infolist():
        check()
        raw = member.orig_filename.removesuffix("/")
        path = relative(raw)
        key = unicodedata.normalize("NFC", path).casefold()
        mode = (member.external_attr >> 16) & 0o170000
        if key in seen or mode not in {0, stat.S_IFREG, stat.S_IFDIR} or member.flag_bits & 1:
            raise RsecError("Archive contains an ambiguous, linked, or encrypted entry")
        seen.add(key)
        if member.is_dir():
            continue
        total += member.file_size
        if total > MAX_TOTAL or member.file_size > max(1024, member.compress_size * 250):
            raise RsecError("Archive exceeds expansion limits")
        if PurePosixPath(path).suffix.lower() not in ALLOWED:
            counts["other_files"] += 1
        else:
            entries.append(member)
    for member in entries:

        def read(item=member):
            with archive.open(item) as stream:
                return stream.read(MAX_FILE + 1)

        yield member.filename, member.file_size, read


@contextmanager
def source_entries(path, counts, check):
    if path.is_dir():
        yield directory_entries(path, counts, check)
    elif path.is_file() and path.suffix.lower() == ".zip" and path.stat().st_size <= MAX_ARCHIVE:
        with zipfile.ZipFile(path) as archive:
            yield zip_entries(archive, counts, check)
    else:
        raise RsecError("Choose an authorized Obsidian folder or a bounded ZIP copy")


def screened(text):
    normalized = unicodedata.normalize("NFKC", text)
    if SECRET.search(normalized) or POISON.search(normalized) or EXTRA_SENSITIVE.search(normalized):
        return True
    digits = re.sub(r"\b(?:CVE-\d{4}-\d{4,10}|CWE-\d{1,5}|\d{4}-\d{2}-\d{2})\b", "", normalized)
    return any(pattern.search(digits) for pattern in (EMAIL, IP, PHONE))


def frontmatter(text):
    if not text.startswith("---\n"):
        return {}, text, 0
    match = re.search(r"(?m)^---[ \t]*\n", text[4:8192])
    if not match:
        raise RsecError("Invalid or oversized YAML frontmatter")
    end = match.end() + 4
    raw = text[4 : match.start() + 4]
    for index, token in enumerate(yaml.scan(raw, Loader=yaml.SafeLoader)):
        if index >= 256 or isinstance(token, (yaml.AliasToken, yaml.AnchorToken, yaml.TagToken)):
            raise RsecError("Unsupported YAML frontmatter")
    data = yaml.safe_load(raw) or {}
    if not isinstance(data, dict):
        raise RsecError("Frontmatter must be a mapping")
    return data, text[end:], text[:end].count("\n")


def scalar(data, key, size=120):
    value = data.get(key, "")
    if value is None or isinstance(value, (dict, list, set)):
        return ""
    return str(value).strip()[:size]


def uncode(text):
    marker = None
    for number, line in enumerate(io.StringIO(text), 1):
        match = FENCE.match(line)
        if match:
            delimiter = match["fence"]
            if not marker:
                marker = delimiter
            elif delimiter.startswith(marker) and not line[match.end() :].strip():
                marker = None
            yield number, line, True
        else:
            yield number, line, marker is not None


def links_and_chunks(body, offset):
    links, refs, chunks, headings, buffer = [], set(), [], [], []
    heading, start, code_blocks, size = "", 1, 0, 0
    previous_code = False
    for line_no, line, code in uncode(body):
        if code and not previous_code:
            code_blocks += 1
        boundary = not code and (match := HEADING.match(line))
        if buffer and (
            boundary or (not previous_code and not code and not line.strip() and size >= 1100)
        ):
            chunks.append((heading, start + offset, line_no - 1 + offset, "".join(buffer).strip()))
            start = line_no
            buffer, size = [], 0
        if boundary:
            heading = match[1][:180]
            headings.append(heading)
        buffer.append(line)
        size += len(line)
        previous_code = code
        if code:
            continue
        links.extend(("wiki", item.split("|", 1)[0]) for item in WIKI.findall(line))
        for item in sorted({*MARKDOWN_LINK.findall(line), *WEB_LINK.findall(line)}):
            try:
                parsed = urlsplit(item)
            except ValueError:
                continue
            if (
                parsed.scheme == "https"
                and parsed.hostname
                and not parsed.username
                and not parsed.password
            ):
                refs.add(parsed._replace(query="").geturl())
            elif not parsed.scheme and not parsed.netloc and parsed.path:
                links.append(("relative", unquote(parsed.path)))
    if buffer:
        chunks.append((heading, start + offset, line_no + offset, "".join(buffer).strip()))
    # A section without a safe boundary is skipped rather than splitting code or a table.
    usable = [part for part in chunks if 0 < len(part[3]) <= 3500]
    return (
        links[:250],
        sorted(refs)[:40],
        usable,
        headings[:50],
        code_blocks,
        len(chunks) - len(usable),
    )


def parsed_note(path, text):
    data, body, offset = frontmatter(text)
    raw_tags = data.get("tags", [])
    if isinstance(raw_tags, str):
        raw_tags = raw_tags.split()
    tags = TAG.findall("\n".join(line for _, line, code in uncode(body) if not code))
    if isinstance(raw_tags, list):
        tags.extend(str(item).lstrip("#") for item in raw_tags if isinstance(item, str))
    tags = sorted({tag for tag in tags if re.fullmatch(r"[\w/-]{1,60}", tag)})[:40]
    if any(DANGEROUS_META.search(tag) for tag in tags):
        raise RsecError("Private note metadata")
    links, refs, parts, headings, code_blocks, long_sections = links_and_chunks(body, offset)
    stem = PurePosixPath(path).stem
    domain, language = classify(body[:16000])
    subdomain = scalar(data, "subdomain")
    status = scalar(data, "status").casefold()
    metadata = {
        "title": scalar(data, "title") or stem,
        "domain": scalar(data, "domain") or domain,
        "subdomain": subdomain,
        "tags": tags,
        "language": scalar(data, "language") or language,
        "moc": "moc" in tags or bool(re.search(r"\bmoc\b", stem, re.I)),
        "draft": data.get("draft") is True or status in {"draft", "borrador", "todo"},
        "author": scalar(data, "author"),
        "license_declared": scalar(data, "license"),
        "date": scalar(data, "updated") or scalar(data, "date"),
        "difficulty": scalar(data, "difficulty"),
        "quality": "unreviewed",
        "freshness": "unreviewed",
        "references": refs,
        "headings": headings,
        "code_blocks": code_blocks,
        "long_sections": long_sections,
        "words": len(body.split()),
        "entities": sorted({word.upper() for word in ENTITY.findall(body)})[:40],
        "source_summary": bool(
            re.search(r"\b(?:source summary|resumen de fuente)s?\b", stem, re.I)
        ),
    }
    if any(data.get(key) is True for key in ("private", "personal", "restricted", "confidential")):
        raise RsecError("Private note metadata")
    return metadata, links, parts


def sha(data):
    return hashlib.sha256(data).hexdigest()
