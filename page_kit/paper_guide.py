"""Make the shareable version of a paper column: section skeleton + links, no paper body text.

usage: uv run --with beautifulsoup4 python page_kit/paper_guide.py <paper dir> <paper url>
  reads  <paper dir>/page/paper.html        (full text, from tex2html.py / web2html.py; stays local)
  writes <paper dir>/page/paper_guide.html  (same ids and sections, so the slide decks still follow)
Keeps: title, authors, section list, every section/subsection heading, and the abstract
(arXiv abstracts are CC0). Drops body text, figures and tables. Use when the paper's licence
doesn't allow republishing; the full text lives in full.html, served locally.
"""
import sys
from pathlib import Path
from bs4 import BeautifulSoup


def main(pdir, url):
    page = Path(pdir) / "page"
    soup = BeautifulSoup((page / "paper.html").read_text(), "html.parser")
    art = soup.find("article", id="paper")
    note = soup.new_tag("p", attrs={"class": "guide-note"})
    note.append("This copy shows the paper's structure and links to it. ")
    a = soup.new_tag("a", href=url, target="_blank", rel="noopener")
    a.string = "Read the paper ↗"
    note.append(a)
    art.find("nav").insert_after(note)
    for sec in art.find_all("section"):
        for child in list(sec.children):
            if getattr(child, "name", None) in ("h1", "h2", "h3", "h4", "section"):
                continue
            if getattr(child, "name", None) == "blockquote" and "Abstract" in child.get_text()[:20]:
                continue
            if getattr(child, "name", None) == "details":  # boilerplate: keep only its title
                sm = child.find("summary")
                child.replace_with(soup.new_tag("p", attrs={"class": "guide-boiler"}))
                sec.find("p", class_="guide-boiler").string = sm.get_text() if sm else "boilerplate"
                continue
            child.extract()
        h = sec.find(["h1", "h2", "h3", "h4"], recursive=False)
        if h:
            p = soup.new_tag("p", attrs={"class": "guide-link"})
            a = soup.new_tag("a", href=url, target="_blank", rel="noopener")
            a.string = "read this section in the paper ↗"
            p.append(a)
            h.insert_after(p)
    for d in art.find_all("details"):
        d.decompose()
    for fn in art.find_all(["figure", "table"]):
        fn.decompose()
    # abstract sits before the first section
    for el in list(art.children):
        if getattr(el, "name", None) not in ("header", "nav", "section", "p", "blockquote", None):
            el.extract()
    (page / "paper_guide.html").write_text(str(art))
    print("sections kept:", len(art.find_all("section")))


if __name__ == "__main__":
    main(*sys.argv[1:])
