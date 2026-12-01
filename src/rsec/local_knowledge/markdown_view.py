"""Render untrusted Markdown with locally resolved note navigation."""

import re

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

from rsec.datasets.review_page import esc
from rsec.local_knowledge import obsidian

WIKI = re.compile(r"\[\[([^\]\n]{1,300})\]\]")
CALLOUT = re.compile(r"^\[!([a-z-]{1,20})\][+-]?\s*", re.I)
LANGUAGES = {
    "bash",
    "css",
    "html",
    "javascript",
    "json",
    "powershell",
    "python",
    "sql",
    "typescript",
    "yaml",
}
FORMAT = HtmlFormatter(cssclass="doc-highlight", style="monokai", nowrap=True)
MARKDOWN_CSS = HtmlFormatter(style="monokai").get_style_defs(".doc-highlight")
MARKDOWN_CSS += """
.review-workspace{grid-template-columns:minmax(210px,1fr) minmax(0,3fr)}
.document{max-width:78ch;line-height:1.65;overflow-wrap:anywhere}
.document h1,.document h2,.document h3{margin-top:1.25rem;margin-bottom:.5rem}
.document blockquote{border-left:3px solid #a8ecc1;margin:1rem 0;padding:.4rem .85rem;background:#1e262d}
.document table{display:block;width:max-content;max-width:100%;overflow-x:auto;border-collapse:collapse}
.document td,.document th{border:1px solid #434b5a;text-align:left;padding:.4rem .7rem}
.document th{color:#a8ecc1}.document .blocked-link{color:#aab4c7}
.document-frontmatter{margin:1rem 0}.knowledge-mode{font-weight:700}
@media(max-width:820px){.review-workspace{grid-template-columns:minmax(0,1fr)}}
"""


def wiki_rule(state, silent):
    match = WIKI.match(state.src, state.pos)
    if not match or match.end() > state.posMax:
        return False
    if not silent:
        token = state.push("obsidian_link", "", 0)
        token.content = match[1]
    state.pos = match.end()
    return True


def parser():
    engine = MarkdownIt("commonmark", {"html": False, "maxNesting": 24})
    engine.enable("table")
    engine.inline.ruler.before("link", "obsidian_link", wiki_rule)

    def wiki(tokens, idx, _options, env):
        target, _, label = tokens[idx].content.partition("|")
        href = env["resolve"]("wiki", target.strip())
        label = esc(label or target)
        return (
            f'<a href="{esc(href)}">{label}</a>'
            if href
            else f'<span class="blocked-link">{label}</span>'
        )

    def fence(tokens, idx, *_args):
        token = tokens[idx]
        lang = token.info.split()[0].lower() if token.info.strip() else ""
        code = (
            highlight(token.content, get_lexer_by_name(lang), FORMAT)
            if lang in LANGUAGES
            else esc(token.content)
        )
        return f'<pre class="code doc-highlight"><code>{code}</code></pre>\n'

    def image(tokens, idx, *_args):
        return esc(tokens[idx].content)

    engine.renderer.rules.update({"obsidian_link": wiki, "fence": fence, "image": image})
    return engine


ENGINE = parser()


def render(raw, resolve, *, full=False):
    front, body, _ = obsidian.frontmatter(raw)
    tokens = ENGINE.parse(body)
    if not full:
        level = 0
        stop = 0
        for i, token in enumerate(tokens, 1):
            level += token.nesting
            if level == 0:
                stop = i
                if i >= 12 or (token.map and token.map[1] > 18):
                    break
        # Bounded preview of complete blocks. Very long single blocks are omitted.
        tokens = [t for t in tokens[:stop] if not t.map or t.map[1] - t.map[0] <= 40]
        if sum(len(t.content) for t in tokens) > 2800 or sum(t.nesting for t in tokens) != 0:
            tokens = []
    for i, token in enumerate(tokens):
        if (
            token.type == "blockquote_open"
            and i + 2 < len(tokens)
            and (m := CALLOUT.match(tokens[i + 2].content))
        ):
            token.attrSet("class", "obsidian-callout")
            token.attrSet("aria-label", m[1].upper())
        if not token.children:
            continue
        stack = []
        for child in token.children:
            if child.type == "link_open":
                href = resolve("relative", child.attrGet("href") or "")
                stack.append(href)
                if href:
                    child.attrSet("href", href)
                else:
                    child.tag, child.attrs = "span", {"class": "blocked-link"}
            if child.type == "link_close" and stack and not stack.pop():
                child.tag = "span"
    rendered = ENGINE.renderer.render(tokens, ENGINE.options, {"resolve": resolve})
    if not full:
        return f'<article class="document">{rendered or "<p>Abre el documento completo.</p>"}</article>'
    meta = "".join(f"<dt>{esc(key)}</dt><dd>{esc(value)}</dd>" for key, value in front.items())
    return f'<article class="document">{rendered}</article>' + (
        f'<details class="section document-frontmatter"><summary>Frontmatter</summary><dl>{meta}</dl></details>'
        if meta
        else ""
    )
