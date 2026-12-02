"""Build KickoffPlate PDF from 08-product-tekst.md:  python product/build_pdf.py"""
import re, base64
from pathlib import Path
import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FONTS = (ROOT / "product/fonts").as_uri()
OUT = ROOT / "product/KickoffPlate_Matchday_System_v1_DRAFT.pdf"

src = (ROOT / "08-product-tekst.md").read_text(encoding="utf-8")
src = re.sub(r"_{3,}", "@@LINE@@", src)  # fill-in lines survive markdown
body = markdown.markdown(src, extensions=["tables"])
body = body.replace("@@LINE@@", '<span class="line"></span>')

BOX = '<i class="box"></i>'
body = re.sub(r"<li>\[ \] ", "<li>" + BOX, body)
body = re.sub(r"☐ ?([^<]*)", lambda m: f'<span class="opt">{BOX}<span>{m.group(1)}</span></span>' if m.group(1) else BOX, body)

# cover = h1 + subtitle paragraph; each h2 becomes its own section
title, sub, rest = re.match(r"<h1>(.*?)</h1>\s*<p><em>(.*?)</em></p>(.*)", body, re.S).groups()
logo = base64.b64encode((ROOT / "KickoffPlate_logo.png").read_bytes()).decode()
html = f'<section class="cover"><img src="data:image/png;base64,{logo}"><h1>{title}</h1><p class="sub">{sub}</p></section>'
for part in rest.split("<h2>")[1:]:
    h = re.match(r"(.*?)</h2>", part).group(1)
    cls = {"Matchday checklist": "checklist", "Weekly planner": "planner"}.get(h, "")
    html += f'<section class="{cls}"><h2>{part}</section>'

CSS = f"""
@font-face {{ font-family: Poppins; font-weight: 600; src: url('{FONTS}/Poppins-SemiBold.ttf'); }}
@font-face {{ font-family: Poppins; font-weight: 700; src: url('{FONTS}/Poppins-Bold.ttf'); }}
@font-face {{ font-family: Montserrat; font-weight: 100 900; src: url('{FONTS}/Montserrat-Variable.ttf'); }}
@font-face {{ font-family: Montserrat; font-style: italic; font-weight: 100 900; src: url('{FONTS}/Montserrat-Italic-Variable.ttf'); }}
@page {{ size: A4; margin: 20mm 18mm 22mm; background: #F8FAF5; }}
html {{ -webkit-print-color-adjust: exact; }}
body {{ font: 10pt/1.55 Montserrat, sans-serif; color: #111827; margin: 0; }}
h1, h2 {{ font-family: Poppins, sans-serif; color: #0B6623; }}
h2 {{ font-size: 20pt; margin: 0 0 6mm; padding-bottom: 2mm; border-bottom: 1.2mm solid #22C55E; }}
section {{ break-before: page; }}
p, li {{ orphans: 3; widows: 3; }}
strong {{ color: #0B6623; }}
ul, ol {{ padding-left: 6mm; }} li {{ margin-bottom: 1.5mm; }}
table {{ width: 100%; border-collapse: collapse; margin: 4mm 0; font-size: 9pt; }}
thead {{ display: table-header-group; }}
tr {{ break-inside: avoid; }}
th {{ background: #0B6623; color: #fff; font-family: Poppins; font-weight: 600; text-align: left; padding: 2.5mm; }}
td {{ padding: 2.5mm; border-bottom: .3mm solid #cfd8c8; vertical-align: top; }}
tbody tr:nth-child(even) td {{ background: #fff; }}
td:first-child {{ font-weight: 600; }}
.cover {{ break-before: auto; height: 240mm; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }}
.cover img {{ width: 60mm; margin-bottom: 14mm; mix-blend-mode: multiply; }}
.cover h1 {{ font-size: 30pt; line-height: 1.15; margin: 0 0 6mm; }}
.cover .sub {{ font-size: 13pt; max-width: 120mm; font-style: italic; margin: 0; padding-top: 6mm; border-top: 1.2mm solid #FBBF24; }}
.box {{ display: inline-block; width: 8mm; height: 8mm; border: .6mm solid #0B6623; border-radius: 1.5mm; background: #fff; vertical-align: middle; flex: none; }}
.opt {{ display: inline-flex; flex-direction: column; align-items: center; font-size: 7pt; font-weight: 500; gap: .5mm; margin-right: 1.5mm; }}
/* checklist: one page, big boxes */
.checklist li {{ list-style: none; display: flex; align-items: center; gap: 4mm; font-size: 11.5pt; margin-bottom: 3mm; }}
.checklist ul {{ padding: 0; }}
.checklist p strong {{ font-family: Poppins; font-size: 13pt; }}
/* planner */
.planner {{ font-size: 9pt; }}
.planner h2 {{ font-size: 17pt; margin-bottom: 3mm; }}
.planner p {{ margin: 2mm 0; }}
.planner table {{ margin: 2mm 0; }}
.planner th {{ padding: 1.5mm; font-size: 7.5pt; text-align: center; }}
.planner td {{ text-align: center; padding: 2.5mm 1.5mm; vertical-align: middle; }}
.planner td:first-child {{ text-align: left; }}
.planner td:nth-child(2) {{ white-space: nowrap; }}
.planner .opt {{ margin: 0 1mm; }}
.planner br {{ display: none; }}
.planner ul {{ padding: 0; column-count: 2; }}
.planner li .opt {{ flex-direction: row; font-size: 9pt; gap: 3mm; margin: 0; }}
.planner li {{ break-inside: avoid; list-style: none; display: flex; align-items: center; gap: 3mm; margin-bottom: 1.5mm; }}
.line {{ display: inline-block; min-width: 26mm; border-bottom: .3mm solid #111827; }}
p:has(> .line:only-child) {{ margin: 7mm 0 !important; }}
p > .line:only-child {{ display: block; }}
"""

footer = '''<div style="width:100%;font:7pt Montserrat,sans-serif;color:#0B6623;padding:0 18mm;display:flex;justify-content:space-between">
<span>KickoffPlate</span><span class="pageNumber"></span></div>'''

with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page()
    tmp = ROOT / "product/_build.html"  # file:// page so local fonts load
    tmp.write_text(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>", encoding="utf-8")
    page.goto(tmp.as_uri()); page.evaluate("document.fonts.ready")
    page.pdf(path=str(OUT), prefer_css_page_size=True, print_background=True,
             display_header_footer=True, header_template="<span></span>", footer_template=footer)
    b.close()
tmp.unlink()
print("wrote", OUT)
