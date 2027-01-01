"""Build a paper page's reading guide from a Distill-style web article (transformer-circuits.pub, distill.pub).

usage: uv run --with beautifulsoup4 python page_kit/web2html.py <paper dir> [<article url>] [--full]
  --full  full-text mode for a local reading copy: keeps the article's own prose, figures (saved to page/paper/),
          footnotes, citations (from source/web/bib/bibliography.bib if present) and math, with our notes in a
          collapsed <details class="ournote"> at the top of each section. Same section ids as the guide mode.
          Only for the reader's own use: the output is marked "local reading copy, not for redistribution".
  reads  <paper dir>/source/web/index.html   the saved article (treated as untrusted data; nothing is executed)
         <paper dir>/page/paper_notes.md      our own notes per section (format below; optional)
  writes <paper dir>/page/paper.html          fragment: <article id="paper">…</article>, same contract as tex2html.py
         <paper dir>/page/paper/              (created, kept empty: the guide does not copy the article's figures)

What it copies from the article: only its structure. The title, the author names, and the section and
subsection headings, with each heading's anchor so every part links back to the original. It does not copy
the article's body text or figures, because most web articles are not openly licensed. The body of each
part is our own note from paper_notes.md; parts without a note get a short placeholder. Each part also
says how many figures, and whether interactive figures, the article has there.

Output contract (shared with tex2html.py, consumed by inject_paper.py):
  <article id="paper"> <header class="ph"><h1>…</h1><p class="au">…</p></header> <nav class="toc scroll">…</nav>
  <section class="level1" id="p-…"> per top-level (h2) part, nested <section class="level2|level3"> for h3/h4;
  ids are ASCII letters/digits/hyphens prefixed "p-", and internal hrefs match; boilerplate parts are wrapped
  in <details> with a "(boilerplate)" summary; math is <span class="math inline|display">TeX</span>.

paper_notes.md format: blocks that start with a line
  # <anchor id> | <mark> | <arc links>
where <anchor id> is the article's anchor (e.g. phase-change; "intro" for the text before the first h2,
"appendix" for the appendix as a whole), <mark> is core / skim / boilerplate, and <arc links> is free text
(may be empty). The lines after it, up to the next "# " line, are the note: paragraphs separated by blank
lines, "- " bullets, **bold**, *italic*, `code`, [text](url), $inline math$ and $$display math$$.
A heading with mark "boilerplate" is collapsed; without a note, headings matching BOILER are collapsed too.
"""
import base64, hashlib, html, re, sys
from pathlib import Path
from bs4 import BeautifulSoup

BOILER = (r"acknowledg", r"author contributions", r"citation", r"\breferences\b", r"bibliograph", r"related work",
          r"^code$", r"funding", r"updates and corrections", r"^reuse", r"footnotes")
INTERACTIVE = ("iframe", "canvas", "d-figure", "d-interstitial", "d-slider", "video", "object", "embed")


def clean_id(x):
    return "p-" + re.sub(r"[^A-Za-z0-9-]+", "-", x).strip("-")


# ---------- our notes ----------
def inline_md(s):
    keep = []

    def stash(v):
        keep.append(v)
        return f"\x00{len(keep) - 1}\x00"
    s = re.sub(r"\$\$(.+?)\$\$", lambda m: stash(f'<span class="math display">{html.escape(m[1])}</span>'), s)
    s = re.sub(r"\$(.+?)\$", lambda m: stash(f'<span class="math inline">{html.escape(m[1])}</span>'), s)
    s = re.sub(r"`(.+?)`", lambda m: stash(f"<code>{html.escape(m[1])}</code>"), s)
    s = html.escape(s, quote=False)
    s = re.sub(r"\[(.+?)\]\((\S+?)\)", lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m[1])], s)


def md(text):
    out, items = [], []
    for para in re.split(r"\n\s*\n", text.strip()):
        lines = [l.rstrip() for l in para.splitlines() if l.strip()]
        if not lines:
            continue
        if all(l.lstrip().startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline_md(l.lstrip()[2:])}</li>" for l in lines) + "</ul>")
        else:
            out.append(f"<p>{inline_md(' '.join(l.strip() for l in lines))}</p>")
    return "\n".join(out)


def read_notes(path):
    notes = {}
    if not path.exists():
        return notes
    cur = None
    for line in path.read_text().splitlines():
        m = re.match(r"^# (\S+)\s*\|\s*(\w*)\s*\|?\s*(.*)$", line)
        if m:
            cur = m[1]
            notes[cur] = {"mark": m[2].lower(), "arcs": m[3].strip(), "text": []}
        elif cur:
            notes[cur]["text"].append(line)
    for v in notes.values():
        v["text"] = "\n".join(v["text"]).strip()
    return notes


# ---------- the article's structure ----------
def heading_id(h):
    if h.get("id"):
        return h["id"]
    a = h.find(attrs={"id": True})
    if a:
        return a["id"]
    p = h.parent
    if p is not None and p.get("id") and p.find(["h2", "h3", "h4"]) is h:
        return p["id"]
    return None


def heading_html(h):
    h = BeautifulSoup(str(h), "html.parser").find(["h2", "h3", "h4"])
    for m in h.find_all("d-math"):
        m.replace_with(f"\x01{m.get_text()}\x02")
    for m in h.find_all("span", class_="math"):
        m.replace_with(f"\x01{m.get_text()}\x02")
    t = " ".join(h.get_text(" ").split())
    t = html.escape(t).replace("\x01", '<span class="math inline">').replace("\x02", "</span>")
    return re.sub(r"\(\s+", "(", re.sub(r"\s+\)", ")", t))


def meta(soup):
    title = ""
    for s in soup.find_all("script", attrs={"type": "text/json"}):
        m = re.search(r'"title"\s*:\s*"([^"]*)"', s.get_text())
        if m and m[1]:
            title = m[1]
    if not title:
        h1 = soup.find("h1")
        title = h1.get_text(" ", strip=True) if h1 else (soup.title.get_text(strip=True) if soup.title else "")
    authors = [re.sub(r"[∗*,\s]+$", "", a.get_text(" ", strip=True)) for a in soup.select(".d-byline .author, d-byline .author")]
    if not authors:
        h3 = next((h for h in soup.find_all("h3") if h.get_text(strip=True).lower() == "authors"), None)
        if h3 and h3.find_next_sibling():
            authors = [a.strip(" ∗*") for a in h3.find_next_sibling().get_text(" ", strip=True).split(",") if a.strip()]
    return title, [a for a in authors if a]


def walk(container, top_tag):
    """Split a container into parts at h2/h3/h4; count figures and interactive bits per part."""
    parts, cur = [], {"level": 0, "id": None, "title": None, "figs": 0, "live": 0}
    for el in container.descendants:
        name = getattr(el, "name", None)
        if name in ("h2", "h3", "h4") and not el.find_parent(["figure", "d-footnote"]) and el.get_text(strip=True):
            if el.get_text(strip=True).lower() in ("authors", "affiliations", "published"):
                continue
            parts.append(cur)
            lvl = {"h2": 1, "h3": 2, "h4": 3}[name] - (1 if top_tag == "h3" else 0)
            cur = {"level": max(lvl, 1), "id": heading_id(el), "title": heading_html(el), "figs": 0, "live": 0}
        elif name == "figure":
            cur["figs"] += 1
        elif name in INTERACTIVE:
            cur["live"] += 1
    parts.append(cur)
    return parts


def main(pdir, url=None):
    pdir = Path(pdir).resolve()
    src = pdir / "source/web/index.html"
    out = pdir / "page"
    (out / "paper").mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(src.read_text(errors="ignore"), "html.parser")
    for t in soup(["script", "style"]):
        if t.get("type") != "text/json":
            t.decompose()
    url = url or (soup.find("link", rel="canonical") or {}).get("href") or ""
    title, authors = meta(soup)
    notes = read_notes(out / "paper_notes.md")
    art = soup.find("d-article") or soup.find("article") or soup.body
    body = walk(art, "h2")
    app = soup.find("d-appendix")
    appendix = walk(app, "h3") if app else []

    intro = body[0]
    intro.update(level=1, id=intro["id"] or "intro", title="Introduction")
    parts = [intro] + body[1:]
    if appendix:
        a0 = appendix[0]
        parts.append({"level": 1, "id": "appendix", "title": "Appendix", "figs": a0["figs"], "live": a0["live"]})
        parts += [dict(p, level=p["level"] + 1) for p in appendix[1:]]

    def link(pid, text="read this part in the article ↗"):
        if not url:
            return ""
        anchor = "" if pid in (None, "intro", "appendix") else f"#{pid}"
        return f'<a class="orig" href="{html.escape(url + anchor)}">{text}</a>'

    def key(p):  # the article's anchor, or a slug of the heading when it has none
        return p["id"] or re.sub(r"[^A-Za-z0-9-]+", "-", re.sub(r"<[^>]+>", "", p["title"])[:40]).strip("-")

    def body_of(p):
        n = notes.get(key(p), {})
        mark, arcs = n.get("mark", ""), n.get("arcs", "")
        bits = []
        tags = []
        if mark:
            tags.append(f'<span class="mark mark-{mark}">{mark}</span>')
        if arcs:
            tags.append(f'<span class="arcs">arcs: {inline_md(arcs)}</span>')
        tags.append(link(p["id"]))
        bits.append('<p class="meta">' + " · ".join(t for t in tags if t) + "</p>")
        if n.get("text"):
            bits.append(f'<div class="ours">{md(n["text"])}</div>')
        else:
            bits.append('<p class="placeholder">[no notes yet: read this part in the article]</p>')
        if p["figs"]:
            bits.append(f'<p class="figs">[{p["figs"]} figure{"s" * (p["figs"] > 1)} here: see the article]</p>')
        if p["live"]:
            bits.append('<p class="figs">[interactive figure: see the article]</p>')
        return "\n".join(bits), mark

    # build nested sections
    html_out, stack, seen = [], [], set()
    toc = []
    for p in parts:
        lvl = p["level"]
        while stack and stack[-1][0] >= lvl:
            html_out.append(stack.pop()[1])
        content, mark = body_of(p)
        pid = clean_id(key(p))
        while pid in seen:                       # the article may reuse an anchor
            pid += "-2"
        seen.add(pid)
        plain = re.sub(r"<[^>]+>", "", p["title"])
        boiler = mark == "boilerplate" or (not mark and any(re.search(b, plain.lower().strip()) for b in BOILER))
        hn = f"h{lvl}"
        if boiler:
            html_out.append(f'<section class="level{lvl} boiler" id="{pid}"><details><summary>{plain} (boilerplate)</summary>\n{content}')
            close = "</details></section>"
        else:
            html_out.append(f'<section class="level{lvl}" id="{pid}"><{hn}>{p["title"]}</{hn}>\n{content}')
            close = "</section>"
        stack.append((lvl, close))
        if lvl == 1:
            toc.append((pid, plain))
    while stack:
        html_out.append(stack.pop()[1])

    style = """<style id="guide-css">
#paper .meta{font:13px Inter,sans-serif;color:var(--mute);margin:-2px 0 8px}
#paper .mark{display:inline-block;border-radius:6px;padding:0 6px;border:1px solid var(--line)}
#paper .mark-core{border-color:var(--ink);color:var(--ink);font-weight:600}
#paper .mark-boilerplate{opacity:.7}
#paper .orig{white-space:nowrap}
#paper .ours{border-left:3px solid var(--ours);padding-left:14px}
#paper .placeholder,#paper .figs{font:14px Inter,sans-serif;color:var(--mute)}
#paper .lic{font:14px/1.5 Inter,sans-serif;color:var(--mute);background:var(--soft);border-radius:10px;padding:10px 14px}
</style>"""
    head = (f'<header class="ph"><h1>{html.escape(title)}</h1><p class="au">{html.escape(", ".join(authors))}</p>'
            f'<p class="lic">A reading guide, not a copy: the headings and anchors are the article\'s, every note under them is ours '
            f'(<span style="color:var(--ours)">purple bar</span>). Each part links to the original{": " + link(None, html.escape(url)) if url else ""}.'
            f' Marks: <b>core</b> read it · <b>skim</b> headers and figures · <b>boilerplate</b> collapsed.</p></header>')
    nav = '<nav class="toc scroll" aria-label="Paper sections">' + "".join(f'<a href="#{i}">{html.escape(html.unescape(t))}</a>' for i, t in toc) + "</nav>"
    frag = f'<article id="paper">{style}{head}{nav}\n' + "\n".join(html_out) + "\n</article>"
    # internal links in our notes: "#anchor" → "#p-anchor"
    frag = re.sub(r'href="#(?!p-)([^"]+)"', lambda m: f'href="#{clean_id(m[1])}"', frag)
    (out / "paper.html").write_text(frag)
    noted = sum(1 for p in parts if key(p) in notes)
    missing = [k for k in notes if k not in {key(p) for p in parts}]
    print(f"title: {title}\nauthors: {len(authors)}\nparts: {len(parts)} ({len(toc)} top-level), with notes: {noted}")
    print(f"figures counted: {sum(p['figs'] for p in parts)}, interactive: {sum(p['live'] for p in parts)}")
    if missing:
        print("notes whose anchor is not in the article:", ", ".join(missing))
    for i, t in toc:
        print(f"  #{i}  {t}")


# ---------- full-text mode (local reading copy) ----------
KEEP_TAGS = {"p", "a", "b", "i", "em", "strong", "ul", "ol", "li", "figure", "img", "span", "sup", "sub", "code", "pre",
             "br", "hr", "div", "blockquote", "table", "thead", "tbody", "tr", "td", "th", "h5", "h6"}


def read_bib(path):
    """Tiny BibTeX reader: key -> {field: value}. Enough for author/title/venue/year/url."""
    bib = {}
    if not path.exists():
        return bib
    text = path.read_text(errors="ignore")
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,", text):
        key, i, depth = m[1], m.end(), 1
        j = i
        while j < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            j += 1
        body, fields = text[i:j - 1], {}
        for f in re.finditer(r"(\w+)\s*=\s*", body):
            k, v, pos = f[1].lower(), "", f.end()
            if pos < len(body) and body[pos] == "{":
                d, q = 1, pos + 1
                while q < len(body) and d:
                    d += {"{": 1, "}": -1}.get(body[q], 0)
                    q += 1
                v = body[pos + 1:q - 1]
            elif pos < len(body) and body[pos] == '"':
                q = body.find('"', pos + 1)
                v = body[pos + 1:q]
            else:
                v = re.match(r"[^,]*", body[pos:])[0]
            fields.setdefault(k, " ".join(re.sub(r"\\[a-zA-Z]+\s*|[{}\\]", "", v).split()))
        bib[key] = fields
    return bib


def bib_entry(f):
    au = [a.strip() for a in f.get("author", "").split(" and ") if a.strip()]
    au = [(a.split(",", 1)[1].strip() + " " + a.split(",", 1)[0].strip()) if "," in a else a for a in au]
    aus = ", ".join(au[:6]) + (", et al." if len(au) > 6 else "")
    venue = f.get("journal") or f.get("booktitle") or f.get("publisher") or f.get("howpublished") or ""
    t = html.escape(f.get("title", ""))
    if f.get("url"):
        t = f'<a href="{html.escape(f["url"])}">{t}</a>'
    bits = [html.escape(aus), t, html.escape(venue), html.escape(f.get("year", ""))]
    return ". ".join(b for b in bits if b) + "."


def split_parts(container, top_tag):
    """Same split as walk(), but keeps each part's nodes. Comment boxes holding a heading are unwrapped first."""
    for d in container.find_all("div", class_="comment"):
        h = d.find(["h2", "h3", "h4"])
        if h:
            hid = heading_id(h)
            if hid and not h.get("id"):
                h["id"] = hid
            d.unwrap()
    parts, cur = [], {"level": 0, "id": None, "title": None, "els": []}
    for el in list(container.children):
        name = getattr(el, "name", None)
        if name in ("h2", "h3", "h4") and el.get_text(strip=True) and \
                el.get_text(strip=True).lower() not in ("authors", "affiliations", "published"):
            parts.append(cur)
            lvl = {"h2": 1, "h3": 2, "h4": 3}[name] - (1 if top_tag == "h3" else 0)
            cur = {"level": max(lvl, 1), "id": heading_id(el), "title": heading_html(el), "els": []}
        else:
            cur["els"].append(el)
    parts.append(cur)
    return parts


def main_full(pdir, url=None):
    from bs4 import NavigableString, Comment
    pdir = Path(pdir).resolve()
    src = pdir / "source/web/index.html"
    out = pdir / "page"
    figdir = out / "paper"
    figdir.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(src.read_text(errors="ignore"), "html.parser")
    for t in soup(["script", "style", "link", "meta", "iframe", "canvas", "object", "embed", "video", "input", "button"]):
        if t.get("type") != "text/json":
            t.decompose()
    for c in soup.find_all(string=lambda x: isinstance(x, Comment)):
        c.extract()
    url = url or (soup.find("link", rel="canonical") or {}).get("href") or ""
    title, authors = meta(soup)
    notes = read_notes(out / "paper_notes.md")
    bib = read_bib(pdir / "source/web/bib/bibliography.bib")
    art = soup.find("d-article") or soup.find("article") or soup.body
    app = soup.find("d-appendix")
    guide_ids = [(p["id"], p["title"]) for p in walk(art, "h2")[1:]] + ([(p["id"], p["title"]) for p in walk(app, "h3")[1:]] if app else [])

    # figures -> files
    nfig, saved = 0, {}
    for img in (art.find_all("img") + (app.find_all("img") if app else [])):
        m = re.match(r"data:image/(\w+);base64,(.*)", img.get("src", ""), re.S)
        if m:
            data = base64.b64decode(re.sub(r"\s+", "", m[2]))
            h = hashlib.sha1(data).hexdigest()
            if h not in saved:
                nfig += 1
                ext = {"jpeg": "jpg"}.get(m[1].lower(), m[1].lower())
                saved[h] = f"fig{nfig:02d}.{ext}"
                (figdir / saved[h]).write_bytes(data)
            img.attrs = {"src": f"paper/{saved[h]}", "loading": "lazy", "alt": ""}
        elif img.get("src", "").startswith(("http://", "https://")):
            img.attrs = {"src": img["src"], "loading": "lazy", "alt": img.get("alt", "")}
        else:
            img.decompose()
    # math
    nmath = 0
    for m in soup.find_all("d-math"):
        sp = soup.new_tag("span", attrs={"class": "math " + ("display" if m.has_attr("block") else "inline")})
        sp.string = m.get_text()
        m.replace_with(sp)
        nmath += 1
    # inline styles -> b / i
    for sp in soup.find_all("span"):
        st = (sp.get("style") or "").replace(" ", "")
        if "math" in (sp.get("class") or []):
            continue
        bold, ital = "font-weight:700" in st or "font-weight:bold" in st, "font-style:italic" in st
        if bold or ital:
            inner = sp
            if bold and ital:
                sp.name = "b"; sp.attrs = {}
                i = soup.new_tag("i")
                for ch in list(sp.contents):
                    i.append(ch.extract())
                sp.append(i)
            else:
                sp.name = "b" if bold else "i"; sp.attrs = {}
    # citations
    order = {}
    for c in soup.find_all("d-cite"):
        keys = [k.strip() for k in (c.get("key") or "").split(",") if k.strip()]
        links = []
        for k in keys:
            order.setdefault(k, len(order) + 1)
            tip = html.escape(re.sub(r"<[^>]+>", "", bib_entry(bib[k])) if k in bib else k)
            links.append(f'<a href="#p-ref-{clean_id(k)[2:]}" title="{tip}">{order[k]}</a>')
        c.replace_with(BeautifulSoup(f'<span class="cite">[{", ".join(links)}]</span>', "html.parser"))
    # footnotes (numbered in reading order; listed at the end of their top-level section)
    fns = {}
    for f in soup.find_all("d-footnote"):
        n = len(fns) + 1
        fns[n] = f.decode_contents().strip()
        f.replace_with(BeautifulSoup(f'<sup class="fnref"><a href="#p-fn-{n}" id="p-fnref-{n}">{n}</a></sup>', "html.parser"))
    # drop JS-rendered placeholders and strip attributes
    for t in soup.find_all(["d-footnote-list", "d-citation-list", "d-bibliography", "nav"]):
        t.decompose()

    def clean(node):
        for t in node.find_all(True):
            if t.name not in KEEP_TAGS:
                t.unwrap()
                continue
            keep = {}
            if t.name == "a" and t.get("href"):
                keep["href"] = t["href"]
                if t.get("title"):
                    keep["title"] = t["title"]
                if (t.get("id") or "").startswith("p-fnref-"):
                    keep["id"] = t["id"]
            if t.name == "img":
                keep = dict(t.attrs)
            if t.name in ("span", "sup", "div"):
                cls = [c for c in (t.get("class") or []) if c in ("math", "inline", "display", "cite", "fnref", "comment",
                                                                   "commenter-description", "figcaption", "learning-step")]
                if cls:
                    keep["class"] = " ".join(cls)
                if t.name == "div" and not keep and not t.find(True) and not t.get_text(strip=True):
                    t.decompose()
                    continue
            t.attrs = keep

    parts_b = split_parts(art, "h2")
    parts_a = split_parts(app, "h3") if app else []
    intro = parts_b[0]
    intro.update(level=1, id=intro["id"] or "intro", title="Introduction")
    parts = [intro] + parts_b[1:]
    if parts_a:
        parts.append({"level": 1, "id": "appendix", "title": "Appendix", "els": parts_a[0]["els"]})
        parts += [dict(p, level=p["level"] + 1) for p in parts_a[1:]]
    mine = [(p["id"], p["title"]) for p in parts_b[1:] + parts_a[1:]]
    if mine != guide_ids:
        print("split mismatch:", [x for x in guide_ids if x not in mine][:5], [x for x in mine if x not in guide_ids][:5])
    assert mine == guide_ids, \
        "full-text split differs from the guide split; section ids would change"

    def key(p):
        return p["id"] or re.sub(r"[^A-Za-z0-9-]+", "-", re.sub(r"<[^>]+>", "", p["title"])[:40]).strip("-")

    def body_html(p):
        bits = []
        for el in p["els"]:
            if isinstance(el, NavigableString):
                if el.strip():
                    bits.append(html.escape(str(el)))
                continue
            if el.name == "br":
                continue
            wrap = BeautifulSoup(str(el), "html.parser")
            clean(wrap)
            bits.append(str(wrap))
        return "\n".join(bits)

    def note_html(p):
        n = notes.get(key(p), {})
        if not n:
            return "", ""
        mark, arcs = n.get("mark", ""), n.get("arcs", "")
        tags = []
        if mark:
            tags.append(f'<span class="mark mark-{mark}">{mark}</span>')
        if arcs:
            tags.append(f'<span class="arcs">arcs: {inline_md(arcs)}</span>')
        inner = ('<p class="meta">' + " · ".join(tags) + "</p>" if tags else "") + (md(n["text"]) if n.get("text") else "")
        if not inner:
            return "", mark
        return f'<details class="ournote"><summary>Our note</summary>{inner}</details>', mark

    html_out, stack, seen, toc, fn_used = [], [], set(), [], []

    def close_one():
        lvl, close = stack.pop()
        if lvl == 1:
            used = sorted(set(int(x) for x in re.findall(r'id="p-fnref-(\d+)"', "".join(html_out[open_at[0]:]))))
            if used:
                html_out.append('<ol class="fns">' + "".join(
                    f'<li id="p-fn-{n}" value="{n}">{clean_fn(fns[n])} <a href="#p-fnref-{n}" class="fnback">↩</a></li>' for n in used) + "</ol>")
        html_out.append(close)

    def clean_fn(h):
        w = BeautifulSoup(h, "html.parser")
        clean(w)
        return str(w)

    open_at = [0]
    for p in parts:
        lvl = p["level"]
        while stack and stack[-1][0] >= lvl:
            close_one()
        pid = clean_id(key(p))
        while pid in seen:
            pid += "-2"
        seen.add(pid)
        plain = re.sub(r"<[^>]+>", "", p["title"])
        note, mark = note_html(p)
        boiler = mark == "boilerplate" or (not mark and any(re.search(b, plain.lower().strip()) for b in BOILER))
        if lvl == 1:
            open_at[0] = len(html_out)
            toc.append((pid, plain))
        content = note + "\n" + body_html(p)
        if boiler:
            html_out.append(f'<section class="level{lvl} boiler" id="{pid}"><details><summary>{plain} (boilerplate)</summary>\n{content}')
            stack.append((lvl, "</details></section>"))
        else:
            html_out.append(f'<section class="level{lvl}" id="{pid}"><h{lvl}>{p["title"]}</h{lvl}>\n{content}')
            stack.append((lvl, "</section>"))
    while stack:
        close_one()
    # references (cited entries, in citation order)
    if order:
        refs = "".join(f'<li id="p-ref-{clean_id(k)[2:]}" value="{n}">{bib_entry(bib[k]) if k in bib else html.escape(k)}</li>'
                       for k, n in sorted(order.items(), key=lambda kv: kv[1]))
        html_out.append(f'<section class="level1 boiler" id="p-references"><details><summary>References (boilerplate)</summary><ol class="refs">{refs}</ol></details></section>')
        toc.append(("p-references", "References"))

    style = """<style id="guide-css">
#paper .ournote{border:1px solid var(--ours);border-left:3px solid var(--ours);border-radius:8px;padding:4px 12px;margin:6px 0 14px;font-size:.92em}
#paper .ournote>summary{cursor:pointer;color:var(--ours);font:600 13px Inter,sans-serif}
#paper .meta{font:13px Inter,sans-serif;color:var(--mute);margin:6px 0}
#paper .mark{display:inline-block;border-radius:6px;padding:0 6px;border:1px solid var(--line)}
#paper .mark-core{border-color:var(--ink);color:var(--ink);font-weight:600}
#paper .cite{font-size:.8em;color:var(--mute)}
#paper .cite a,#paper .fnref a{text-decoration:none}
#paper .fns,#paper .refs{font-size:.86em;color:var(--mute);border-top:1px solid var(--line);padding-top:8px}
#paper .fnback{text-decoration:none}
#paper .comment{border-left:2px solid var(--line);padding-left:14px;margin:14px 0}
#paper .commenter-description{font-size:.9em;color:var(--mute)}
#paper .figcaption{font-size:.9em;color:var(--mute)}
#paper .learning-step{background:var(--ink);color:var(--bg);border-radius:10px;padding:0 5px}
#paper pre{white-space:pre-wrap;font-size:.85em}
#paper .lic{font:14px/1.5 Inter,sans-serif;color:var(--mute);background:var(--soft);border-radius:10px;padding:10px 14px}
</style>"""
    src_link = f'<a href="{html.escape(url)}">{html.escape(url)}</a>' if url else "the original article"
    head = (f'<header class="ph"><h1>{html.escape(title)}</h1><p class="au">{html.escape(", ".join(authors))}</p>'
            f'<p class="lic">Source: {src_link}. Local reading copy, not for redistribution. '
            f'Text, figures and math are the article\'s; only the collapsed <span style="color:var(--ours)">Our note</span> boxes are ours.</p></header>')
    nav = '<nav class="toc scroll" aria-label="Paper sections">' + "".join(f'<a href="#{i}">{html.escape(html.unescape(t))}</a>' for i, t in toc) + "</nav>"
    frag = f'<article id="paper">{style}{head}{nav}\n' + "\n".join(html_out) + "\n</article>"
    known = seen | {"p-references"}
    frag = re.sub(r'href="#(?!p-)([^"]+)"', lambda m: f'href="#{clean_id(m[1])}"' if clean_id(m[1]) in known else f'href="{html.escape(url)}#{m[1]}"', frag)
    (out / "paper.html").write_text(frag)
    print(f"title: {title}\nauthors: {len(authors)}\nparts: {len(parts)} ({sum(1 for p in parts if p['level'] == 1)} top-level), "
          f"with notes: {sum(1 for p in parts if key(p) in notes)}")
    print(f"figures saved: {nfig} -> {figdir}\nmath: {nmath}\nfootnotes: {len(fns)}\ncitations: {len(order)} keys "
          f"({sum(1 for k in order if k in bib)} found in bibliography)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--full"]
    if "--full" in sys.argv[1:]:
        main_full(*args)
    else:
        main(*args)
