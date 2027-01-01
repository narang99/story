"""Convert a paper's LaTeX source into a clean HTML fragment for a paper page.

usage: uv run --with beautifulsoup4 python page_kit/tex2html.py <paper dir> [<main.tex>]
  reads  <paper dir>/source/tex/<main.tex>   (default: the file with \\documentclass and \\begin{document})
  writes <paper dir>/page/paper.html          (fragment: <article id="paper">…</article>)
         <paper dir>/page/paper/              (figures as PNG/SVG)

Needs pandoc (brew install pandoc) and pdftoppm (poppler).
Hand-made replacements go in <paper dir>/page/paper_fix/:
  tikz<N>.svg   replaces the N-th tikzpicture (1-based); without it a placeholder note is shown.
"""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
from bs4 import BeautifulSoup

BOILER = ("impact statement", "broader impact", "acknowledg", "references", "ethics statement",
          "reproducibility statement", "author contributions", "funding")


def find_main(tex):
    for f in sorted(tex.glob("*.tex")):
        s = f.read_text(errors="ignore")
        if "\\documentclass" in s and "\\begin{document}" in s and "example_paper" not in f.name:
            return f
    raise SystemExit("no main .tex found; pass it explicitly")


def meta(s):
    t = re.search(r"\\(?:icml)?title\{(.+?)\}\s*\n", s) or re.search(r"\\title\{(.+?)\}", s, re.S)
    authors = re.findall(r"\\icmlauthor\{(.+?)\}", s) or []
    return (t[1].strip() if t else ""), authors


def preprocess(s, fix):
    s = re.sub(r"(?m)(?<!\\)%.*$", "", s)                         # comments
    s = re.sub(r"\\twocolumn\[.*?\n\]", "", s, flags=re.S)         # ICML header block
    s = re.sub(r"\\printAffiliationsAndNotice\{.*?\}", "", s)
    s = re.sub(r"\\begin\{center\}\s*\\Large\s*\\textsc\{Appendix\}\s*\\end\{center\}", "", s)
    s = re.sub(r"\\(begin|end)\{(figure|table|algorithm)\*\}", r"\\\1{\2}", s)
    s = re.sub(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", r"\\begin{quote}\\textbf{Abstract.} \1\\end{quote}", s, flags=re.S)
    n = [0]

    def tikz(m):
        n[0] += 1
        f = fix / f"tikz{n[0]}.svg"
        return f"\\includegraphics{{{f.as_posix()}}}" if f.exists() else \
            "\\textit{[TikZ drawing not converted: see the PDF]}"
    s = re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", tikz, s, flags=re.S)
    return s


def main(pdir, main_name=None):
    pdir = Path(pdir).resolve()
    tex = pdir / "source/tex"
    mainf = tex / main_name if main_name else find_main(tex)
    out = pdir / "page"
    figdir = out / "paper"
    fix = out / "paper_fix"
    figdir.mkdir(parents=True, exist_ok=True)
    raw = mainf.read_text(errors="ignore")
    title, authors = meta(raw)
    s = preprocess(raw, fix)
    app_labels = re.findall(r"\\section\{.*?\}\s*\\label\{(.+?)\}", s.split("\\appendix", 1)[1]) if "\\appendix" in s else []
    n_app = len(re.findall(r"\\section\{", s.split("\\appendix", 1)[1])) if "\\appendix" in s else 0
    tab_labels = [re.search(r"\\label\{(.+?)\}", t)[1] for t in re.findall(r"\\begin\{table\}.*?\\end\{table\}", s, re.S) if "\\label" in t]
    fig_labels = [re.search(r"\\label\{(.+?)\}", t)[1] for t in re.findall(r"\\begin\{figure\}.*?\\end\{figure\}", s, re.S) if "\\label" in t]

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for f in tex.iterdir():
            if f.is_file():
                shutil.copy(f, td)
        (td / "_pre.tex").write_text(s)
        bib = [f"--bibliography={b.name}" for b in td.glob("*.bib")]
        r = subprocess.run(["pandoc", "_pre.tex", "-f", "latex", "-t", "html5", "--math-method=katex",
                            "--section-divs", "--number-sections", *(["--citeproc"] + bib if bib else []),
                            "-o", "_out.html"], cwd=td, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stderr)
        html = (td / "_out.html").read_text()

    soup = BeautifulSoup(html, "html.parser")

    # figures: copy, PDFs -> PNG
    for emb in soup.find_all("embed"):
        emb.name = "img"
    for img in soup.find_all("img"):
        src = Path(img["src"])
        p = src if src.is_absolute() else tex / src
        if not p.exists():
            for ext in (".pdf", ".png", ".jpg", ".jpeg"):
                if p.with_suffix(ext).exists():
                    p = p.with_suffix(ext)
                    break
        if not p.exists():
            img.replace_with(soup.new_string(f"[missing figure {src}]"))
            continue
        name = p.stem + (".png" if p.suffix == ".pdf" else p.suffix)
        dst = figdir / name
        if p.suffix == ".pdf":
            subprocess.run(["pdftoppm", "-r", "200", "-png", "-singlefile", str(p), str(dst.with_suffix(""))], check=True)
        else:
            shutil.copy(p, dst)
        img["src"] = f"paper/{name}"
        img["loading"] = "lazy"
        img.attrs.pop("style", None)

    # numbering: appendix letters
    top = [sec for sec in soup.find_all("section", class_="level1") if sec.get("data-number")]
    letters = {}
    for i, sec in enumerate(top[len(top) - n_app:] if n_app else []):
        L = chr(65 + i)
        old = sec["data-number"]
        letters[old] = L
        for h in [sec] + sec.find_all(attrs={"data-number": True}):
            num = h["data-number"]
            new = L + num[len(old):]
            h["data-number"] = new
            span = h.find("span", class_="header-section-number")
            if span:
                span.string = new

    # tables and figures: ids, "Table N:" / "Figure N:" captions
    def number(kind, nodes, labels):
        for i, node in enumerate(nodes):
            cap = node.find("caption") or node.find("figcaption")
            lab = labels[i] if i < len(labels) else None
            holder = node if node.name == "figure" else (node.find_parent("div") or node)
            if lab and not holder.get("id"):
                holder["id"] = lab
            if cap:
                b = soup.new_tag("b")
                b.string = f"{kind} {i + 1}: "
                cap.insert(0, b)
    number("Figure", soup.find_all("figure"), fig_labels)
    for inner in [t for t in soup.find_all("table") if t.find_parent("table")]:
        inner.replace_with(soup.new_string(" ".join(inner.get_text(" ", strip=True).split())))
    number("Table", soup.find_all("table"), tab_labels)
    tabnum = {lab: str(i + 1) for i, lab in enumerate(tab_labels)}
    fignum = {lab: str(i + 1) for i, lab in enumerate(fig_labels)}

    # cross-references
    secnum = {sec["id"]: sec["data-number"] for sec in soup.find_all("section") if sec.get("id") and sec.get("data-number")}
    for a in soup.find_all("a", attrs={"data-reference": True}):
        ref = a["data-reference"]
        if ref in tabnum:
            a.string = f"Table {tabnum[ref]}"
        elif ref in fignum:
            a.string = f"Figure {fignum[ref]}"
        elif ref in secnum:
            num = secnum[ref]
            a.string = ("Appendix " if num[0].isalpha() else "Section ") + num
        for k in ("data-reference", "data-reference-type"):
            a.attrs.pop(k, None)

    # tables: drop \cline debris and all-empty columns; wrap for sideways scroll
    for sp in soup.find_all("span"):
        if re.fullmatch(r"\d+-\d+", sp.get_text(strip=True) or "") and not sp.attrs:
            sp.decompose()
    for t in soup.find_all("table"):
        rows = t.find_all("tr")
        width = max((sum(int(c.get("colspan", 1)) for c in r.find_all(["td", "th"])) for r in rows), default=0)
        for col in range(width - 1, -1, -1):
            cells = []
            for r in rows:
                x = 0
                for c in r.find_all(["td", "th"]):
                    span = int(c.get("colspan", 1))
                    if x == col and span == 1:
                        cells.append(c)
                    x += span
            if len(cells) == len(rows) and all(not c.get_text(strip=True) for c in cells):
                for c in cells:
                    c.decompose()
        wrap = soup.new_tag("div", attrs={"class": "scroll"})
        t.wrap(wrap)

    # boilerplate: collapse
    for sec in soup.find_all("section", class_="level1"):
        h = sec.find(["h1", "h2"])
        if h and any(b in h.get_text().lower() for b in BOILER):
            sec["class"] = sec.get("class", []) + ["boiler"]
            d = soup.new_tag("details")
            sm = soup.new_tag("summary")
            sm.string = h.get_text(" ", strip=True) + " (boilerplate)"
            h.decompose()
            for c in list(sec.contents):
                d.append(c.extract())
            d.insert(0, sm)
            sec.append(d)
    refs = soup.find(id="refs")
    if refs:
        d = soup.new_tag("details", attrs={"class": "boiler", "id": "references"})
        sm = soup.new_tag("summary")
        sm.string = "References (boilerplate)"
        d.append(sm)
        refs.wrap(d)

    head = BeautifulSoup(
        f'<header class="ph"><h1>{title}</h1><p class="au">{", ".join(authors)}</p></header>', "html.parser")
    art = soup.new_tag("article", attrs={"id": "paper"})
    art.append(head)
    for node in list(soup.contents):
        art.append(node.extract())
    # ids: plain ASCII letters/digits/hyphens only (artifact hash rule); prefix p- to avoid clashes
    clean = lambda x: "p-" + re.sub(r"[^A-Za-z0-9-]+", "-", x).strip("-")
    for el in art.find_all(id=True):
        el["id"] = clean(el["id"])
    for a in art.find_all("a", href=True):
        if a["href"].startswith("#"):
            a["href"] = "#" + clean(a["href"][1:])
    toc = [(sec["id"], (sec.find(["h1", "h2"]) or sec.find("summary")).get_text(" ", strip=True)) for sec in art.find_all("section", class_="level1") if sec.get("id")]
    nav = soup.new_tag("nav", attrs={"class": "toc scroll", "aria-label": "Paper sections"})
    for i, t in toc:
        a = soup.new_tag("a", href=f"#{i}")
        a.string = t.replace(" (boilerplate)", "")
        nav.append(a)
    art.insert(1, nav)
    (out / "paper.html").write_text(str(art))
    print(f"title: {title}\nauthors: {len(authors)}\nsections: {len(toc)}\nfigures: {len(fig_labels)} tables: {len(tab_labels)} appendix: {n_app}")
    for i, t in toc:
        print(f"  #{i}  {t}")


if __name__ == "__main__":
    main(*sys.argv[1:])
