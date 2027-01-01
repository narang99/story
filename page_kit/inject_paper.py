"""Put page/paper.html (from tex2html.py) into page/index.html, below the step-through.

usage: python3 page_kit/inject_paper.py <paper dir> [<fragment>=paper.html] [<page>=index.html]
Idempotent: replaces whatever sits between the <!--paper:start--> and <!--paper:end--> markers.
Adds the paper stylesheet and KaTeX (cdnjs) once.
"""
import sys
from pathlib import Path

KATEX = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9"
CSS = """<style id="paper-css">
.paperband{border-top:1.5px solid var(--line);margin-top:8px;padding:28px max(4vw,16px) 64px}
#paper{max-width:760px;margin:auto;font:17px/1.62 'Source Serif 4',Georgia,serif}
#paper .ph h1{font:700 clamp(28px,3.6vw,38px)/1.1 'Source Serif 4',Georgia,serif;margin:0 0 6px}
#paper .au{color:var(--mute);margin:0 0 14px;font-size:15px}
#paper .toc{display:flex;gap:6px 14px;flex-wrap:wrap;font:14px Inter,sans-serif;padding:10px 0 18px;border-bottom:1px solid var(--line);margin-bottom:12px}
#paper .toc a{color:var(--ink);text-decoration:none;border-bottom:1px dotted var(--mute)}
#paper h1,#paper h2,#paper h3{font-family:'Source Serif 4',Georgia,serif;line-height:1.2}
#paper h1{font-size:26px;margin:40px 0 10px}#paper h2{font-size:21px;margin:28px 0 8px}#paper h3{font-size:18px}
#paper .header-section-number{color:var(--mute);margin-right:.4em}
#paper blockquote{background:var(--soft);padding:14px 18px;border-radius:10px;font-size:16px;margin:8px 0 18px}
#paper .abstract-title{font-weight:700;margin:0 0 4px}
#paper a{color:var(--blue)}
#paper figure{margin:22px 0;text-align:center}
#paper figure img{max-width:100%;height:auto;background:#fff;border-radius:8px;padding:8px}
#paper figcaption,#paper caption{font-size:15px;color:var(--mute);text-align:left;margin-top:6px;caption-side:bottom;line-height:1.45}
#paper .scroll{overflow-x:auto;margin:18px 0}
#paper table{border-collapse:collapse;font:14px/1.4 Inter,sans-serif;margin:auto}
#paper th,#paper td{padding:5px 10px;border-bottom:1px solid var(--line)}
#paper thead th{border-bottom:1.5px solid var(--ink)}
#paper .math.display{display:block;overflow-x:auto;padding:4px 0}
#paper details{margin:22px 0;border:1px dashed var(--line);border-radius:10px;padding:8px 14px}
#paper summary{cursor:pointer;color:var(--mute);font:15px Inter,sans-serif;min-height:32px;line-height:32px}
#paper .csl-entry{font-size:14px;margin:6px 0;padding-left:1.5em;text-indent:-1.5em}
#paper .footnotes{font-size:14px;color:var(--mute)}
#paper code{font-size:14px}
#paper .guide-note{background:var(--soft);padding:10px 14px;border-radius:10px;font:15px Inter,sans-serif}
#paper .guide-link,#paper .guide-boiler{font:14px Inter,sans-serif;color:var(--mute);margin:2px 0 14px}
</style>"""
HEAD = (f'<link rel="stylesheet" href="{KATEX}/katex.min.css">\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,700;1,8..60,400&display=swap">\n' + CSS)
RENDER = f"""<script src="{KATEX}/katex.min.js"></script>
<script id="paper-js">{{
const go=()=>{{if(!window.katex)return;for(const e of document.querySelectorAll('#paper .math')){{
  try{{katex.render(e.textContent,e,{{displayMode:e.classList.contains('display'),throwOnError:false}})}}catch(x){{}}}}}};
go();
}}</script>"""


def main(pdir, frag_name="paper.html", out_name="index.html"):
    page = Path(pdir) / "page"
    idx = page / out_name
    h = idx.read_text()
    frag = (page / frag_name).read_text()
    block = f'<!--paper:start-->\n<section class="paperband" aria-label="The paper">\n{frag}\n</section>\n{RENDER}\n<!--paper:end-->'
    if "<!--paper:start-->" in h:
        a, rest = h.split("<!--paper:start-->", 1)
        _, b = rest.split("<!--paper:end-->", 1)
        h = a + block + b
    else:
        h = h.replace("</main>", "</main>\n" + block, 1)
    if 'id="paper-css"' not in h:
        h = h.replace("</head>", HEAD + "\n</head>", 1)
    idx.write_text(h)
    print(f"injected {len(frag)//1024} KB of paper into {idx}")


if __name__ == "__main__":
    main(*sys.argv[1:])
