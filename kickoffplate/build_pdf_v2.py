"""Build KickoffPlate v2 PDF from 08-product-tekst.md:  python product/build_pdf.py

Cover (product/cover.html) is rendered separately and merged in front of the body.
TOC page numbers come from a two-pass build: render, find the page of each heading,
render again with those numbers until they are stable.
"""
import re
import shutil
import tempfile
from pathlib import Path

import markdown
import pypdfium2 as pdfium
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PROD = ROOT / "product"
ICONS = PROD / "assets" / "icons"
FONTS = (PROD / "fonts").as_uri()
COVER = PROD / "cover.html"
OUT = PROD / "KickoffPlate_Matchday_System_v2_DRAFT.pdf"
TMP = Path(tempfile.mkdtemp(prefix="kp_build_"))

SECTIONS = [
    "Start here", "The theory in one place", "Matchday timeline",
    "Early and evening kick-off", "Swap list", "Example menus",
    "Shopping list", "Your weekly shopping list", "Matchday checklist",
    "For parents", "Bonus: weekly training schedule", "Weekly planner",
]
SECTION_ICON = {
    "Start here": "book-open", "The theory in one place": "lightbulb",
    "Matchday timeline": "clock", "Early and evening kick-off": "sunrise",
    "Swap list": "repeat", "Example menus": "utensils",
    "Shopping list": "shopping-basket", "Your weekly shopping list": "list-checks",
    "Matchday checklist": "check-square", "For parents": "users",
    "Bonus: weekly training schedule": "dumbbell", "Weekly planner": "calendar-days",
}
GREEN = "#0B6623"
WHITE = "#FFFFFF"


def ic(name, size=8, color=None):
    """Inline a Lucide icon so it takes its colour from CSS (stroke=currentColor)."""
    svg = (ICONS / f"{name}.svg").read_text(encoding="utf-8")
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    svg = re.sub(r'\s(?:width|height)="24"', "", svg, count=2)
    style = f"width:{size}mm;height:{size}mm" + (f";color:{color}" if color else "")
    return f'<span class="ic" style="{style}">{svg.strip()}</span>'


def sub_one(pattern, repl, text, flags=re.S):
    new, n = re.subn(pattern, repl, text, flags=flags)
    assert n >= 1, f"pattern not found: {pattern[:60]}"
    return new


# ---------- markdown source ----------
src = (ROOT / "08-product-tekst.md").read_text(encoding="utf-8")
src = re.sub(r"_{3,}", "@@LINE@@", src)  # fill-in lines survive markdown
md = markdown.markdown(src, extensions=["tables"])
md = md.replace("@@LINE@@", '<span class="line"></span>')
BOX = '<i class="tick"></i>'
md = re.sub(r"<li>\[ \] ", "<li>" + BOX, md)
md = re.sub(r"☐ ?([^<]*)", lambda m: f'<span class="opt">{BOX}<span>{m.group(1)}</span></span>' if m.group(1) else BOX, md)

rest = re.match(r"<h1>.*?</h1>\s*<p><em>.*?</em></p>(.*)", md, re.S).group(1)
secs = {}
for part in rest.split("<h2>")[1:]:
    name, content = part.split("</h2>", 1)
    secs[name] = content
assert all(s in secs for s in SECTIONS if s not in ("Shopping list", "Your weekly shopping list")), secs.keys()

# ---------- fixed data (icons only; all words come from the product text or brief labels) ----------
GLANCE = [("moon", "Dinner", "Evening before"), ("utensils", "Main meal", "3 to 4 h before"),
          ("banana", "Snack", "60 to 90 min before"), ("glass-water", "Water", "Warm-up"),
          ("sandwich", "Recovery", "Within about 2 h after")]
TIMELINE = [("moon", "Evening before"), ("utensils", "3 to 4 hours before"),
            ("banana", "60 to 90 minutes before"), ("glass-water", "Warm-up"),
            ("sandwich", "Within about 2 hours after")]
STATS = [("utensils", "3 to 4 h", "Main pre-match meal before kick-off"),
         ("banana", "60 to 90 min", "Small snack before kick-off"),
         ("sandwich", "about 2 h", "Recovery meal after the match")]
SWAP_ICONS = {"No bananas": "banana", "Halal": "drumstick", "Vegetarian": "salad",
              "No dairy": "milk", "No gluten": "wheat", "Picky eater": "utensils",
              "Small budget": "shopping-basket", "Sensitive stomach": "heart-pulse"}
MEAL_ICONS = {"Breakfast": "croissant", "Lunch": "sandwich", "Snack": "banana",
              "Dinner": "soup", "Pre-match meal (3 to 4 hours before)": "utensils",
              "Snack (60 to 90 minutes before)": "banana", "Half-time": "glass-water",
              "Recovery (within about 2 hours after)": "sandwich",
              "Easy snacks on other days": "cookie"}
GROUP_ICON = {"Carbs": "wheat", "Protein": "egg", "Fruit and vegetables": "apple", "Extras": "cookie"}
ITEM_ICON = {"oats": "wheat", "rice": "soup", "pasta": "utensils", "bread": "sandwich",
             "potatoes": "soup", "cereal": "wheat", "rice cakes": "cookie", "eggs": "egg",
             "chicken or turkey": "drumstick", "fish": "fish", "tuna": "fish", "yoghurt": "cup-soda",
             "milk": "milk", "cheese": "pizza", "beans": "salad", "lentils": "soup", "tofu": "box",
             "bananas": "banana", "oranges": "citrus", "apples": "apple", "berries": "cherry",
             "carrots": "carrot", "green beans": "salad", "tomatoes": "apple", "salad": "salad",
             "honey": "droplet", "jam": "candy", "dried fruit": "grape", "nuts (if no allergy)": "nut"}
PARENT_ICON = ["calendar-days", "shopping-basket", "glass-water", "hand-heart", "utensils", "heart-pulse"]
DAY_ICON = {"Monday": "moon", "Tuesday": "users", "Wednesday": "dumbbell", "Thursday": "users",
            "Friday": "footprints", "Saturday": "trophy", "Sunday": "moon"}
WEEK = [("Mon", "Rest", "rest"), ("Tue", "Training", "train"), ("Wed", "Strength", "str"),
        ("Thu", "Training", "train"), ("Fri", "Ball work", "ball"), ("Sat", "Match", "match"),
        ("Sun", "Rest", "rest")]
CHECK_ICON = {"Evening before": "moon", "Matchday": "trophy", "After": "sandwich"}


def band(name, icon_color=WHITE):
    return f'<header class="band">{ic(SECTION_ICON[name], 13, icon_color)}<h2>{name}</h2></header>'


def sec(name, inner, cls=""):
    return f'<section class="sec {cls}">{band(name)}{inner}</section>'


def callout(kind, icon, label, inner):
    return f'<div class="callout {kind}">{ic(icon, 7, GREEN)}<div><span class="lbl">{label}</span>{inner}</div></div>'


def build(pages):
    # Start here: TOC, steps, Important, at-a-glance strip
    c = secs["Start here"].split("<h3>Your matchday at a glance</h3>")[0]
    imp = re.search(r"<p><strong>Important:</strong>(.*?)</p>", c, re.S)
    c = c.replace(imp.group(0), "")
    toc = ('<div class="toc"><h3>Contents</h3><div class="toc-grid">' + "".join(
        f'<div class="toc-row"><span class="nm">{n}</span><span class="dots"></span>'
        f'<span class="pg">{pages.get(n, "00")}</span></div>' for n in SECTIONS) + "</div></div>")
    glance = ('<div class="glance"><h3>Your matchday at a glance</h3><div class="glance-row">' + "".join(
        f'<div>{ic(i, 11, WHITE)}<div class="t">{a}</div><div class="w">{b}</div></div>'
        for i, a, b in GLANCE) + "</div></div>")
    imp_text = imp.group(1).strip()
    start = toc + c + callout("important", "info", "Important", imp_text[0].upper() + imp_text[1:]) + glance

    # Theory: rest days become a panel
    c = secs["The theory in one place"]
    marker = "<p><strong>Rest days: what to do</strong></p>"
    a, b = c.split(marker)
    theory = (a + '<div class="panel"><h3 class="ph">' + ic("moon", 7, GREEN) +
              "<span>Rest days: what to do</span></h3>" + b + "</div>")

    # Matchday timeline: stat cards, table, tip, then timeline graphic + afternoon example on page 2
    main, aft = secs["Matchday timeline"].split("<h3>Afternoon kick-off</h3>")
    intro, rest_tl = re.match(r"(\s*<p>.*?</p>)(.*)", main, re.S).groups()
    tip = re.search(r"<p>(These times are a starting point.*?)</p>", rest_tl, re.S)
    rest_tl = rest_tl.replace(tip.group(0), callout("tip", "lightbulb", "Tip", tip.group(1)))
    stats = '<div class="stats">' + "".join(
        f'<div class="stat">{ic(i, 8, GREEN)}<div class="n">{n}</div><div class="l">{l}</div></div>'
        for i, n, l in STATS) + "</div>"
    timeline = '<div class="tl">' + "".join(
        f'<div class="tl-item"><div class="tl-dot">{ic(i, 9, WHITE)}</div><div class="tl-lab">{t}</div></div>'
        for i, t in TIMELINE) + "</div>"
    matchday = (intro + stats + rest_tl + '<div class="pb"></div><h3>Timeline</h3>' + timeline +
                f'<div class="example afternoon"><h3>Afternoon kick-off</h3>{aft}</div>')

    # Early and evening kick-off
    early, evening = secs["Early and evening kick-off"].split("<h3>Evening kick-off</h3>")
    early = sub_one(r"<p>(<strong>Can't eat breakfast\?</strong>.*?)</p>",
                    lambda m: callout("tip", "lightbulb", "Tip", m.group(1)), early)
    early_html = (f'<div class="example"><h3>Early kick-off</h3>{early}</div>'
                  f'<div class="example"><h3>Evening kick-off</h3>{evening}</div>')

    # Swap list: icon per row, fasting becomes Important
    c = secs["Swap list"]
    for k, v in SWAP_ICONS.items():
        c = sub_one(rf"<td>{re.escape(k)}</td>", f'<td><span class="cell">{ic(v, 7, GREEN)}<span>{k}</span></span></td>', c)
    c = sub_one(r"<p>(<strong>Fasting on matchday\?</strong>.*?)</p>",
                lambda m: callout("important", "alert-triangle", "Important", m.group(1)), c)
    swap = c

    # Example menus: basic shopping list is moved to its own pages
    c, shop_rest = secs["Example menus"].split("<p><strong>Basic shopping list</strong></p>")
    for k, v in MEAL_ICONS.items():
        c = sub_one(rf"<td>{re.escape(k)}</td>", f'<td><span class="cell">{ic(v, 7, GREEN)}<span>{k}</span></span></td>', c)
    c = c.replace("<p><strong>Example days</strong></p>", "<h3>Example days</h3>")
    menus = c

    groups = []
    for li in re.findall(r"<li>(.*?)</li>", shop_rest, re.S):
        name, items = li.split(": ", 1)
        groups.append((name, items.split(", ")))
    assert len(groups) == 4

    def label(i):
        return i[0].upper() + i[1:]

    cards_a = "".join(
        f'<div class="card"><div class="card-h">{ic(GROUP_ICON[g], 12, GREEN)}<h3>{g}</h3></div>'
        + "".join(f'<div class="item">{BOX}{ic(ITEM_ICON.get(i, "apple"), 5, GREEN)}<span>{label(i)}</span></div>' for i in items)
        + "</div>" for g, items in groups)
    shop_a = f'<div class="cards">{cards_a}</div>'

    cards_b = "".join(
        f'<div class="card"><div class="card-h">{ic(GROUP_ICON[g], 12, GREEN)}<h3>{g}</h3></div>'
        + "".join(f'<div class="fill">{BOX}<span class="line"></span></div>' for _ in range(6))
        + "</div>" for g, _ in groups)
    meta = ('<div class="meta"><div>Week of<span class="line"></span></div>'
            '<div>Match day<span class="line"></span></div></div>')
    shop_b = meta + f'<div class="cards">{cards_b}</div>'

    # Matchday checklist: group headers with icons
    c = secs["Matchday checklist"]
    for g, i in CHECK_ICON.items():
        c = sub_one(rf"<p><strong>{re.escape(g)}</strong></p>",
                    f'<h3 class="grp">{ic(i, 9, GREEN)}<span>{g}</span></h3>', c)
    checklist = c

    # For parents: bullets become tick boxes in a framed checklist
    intro_p, ul = re.match(r"(.*?)<ul>(.*?)</ul>", secs["For parents"], re.S).groups()
    lis = re.findall(r"<li>(.*?)</li>", ul, re.S)
    assert len(lis) == 6
    rows = "".join(f'<li>{BOX}{ic(PARENT_ICON[k], 10, GREEN)}<span>{t}</span></li>' for k, t in enumerate(lis))
    parents = (intro_p + f'<div class="quick"><h3 class="ph">{ic("users", 11, GREEN)}'
               f'<span>Quick checklist for parents</span></h3><ul class="ticks">{rows}</ul></div>')

    # Bonus: session icons + Mon to Sun week strip
    c = secs["Bonus: weekly training schedule"]
    for d, i in DAY_ICON.items():
        c = sub_one(rf"<td>{d}</td>\s*<td>(.*?)</td>", lambda m, d=d, i=i: f'<td>{d}</td><td><span class="cell">{ic(i, 7, GREEN)}<span>{m.group(1)}</span></span></td>', c)
    week = '<div class="week">' + "".join(
        f'<div class="wd {k}"><b>{d}</b><span>{l}</span></div>' for d, l, k in WEEK) + "</div>"
    c = c.replace("</table>", "</table>" + week, 1)
    bonus = c

    planner = secs["Weekly planner"]

    parts = [
        '<div class="spacer"></div>',  # page 1 of body = dropped (cover slot); keeps footer numbers equal to final page numbers
        sec("Start here", start),
        sec("The theory in one place", theory),
        sec("Matchday timeline", matchday),
        sec("Early and evening kick-off", early_html),
        sec("Swap list", swap),
        sec("Example menus", menus, "menus"),
        sec("Shopping list", shop_a, "shop"),
        sec("Your weekly shopping list", shop_b),
        sec("Matchday checklist", checklist, "checklist"),
        sec("For parents", parents),
        sec("Bonus: weekly training schedule", bonus),
        sec("Weekly planner", planner, "planner"),
    ]
    return "".join(parts)


BASE_CSS = """
@page { size: A4; margin: 20mm 18mm 22mm; background: #F8FAF5; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font: 10.5pt/1.5 Montserrat, sans-serif; color: #111827; margin: 0; background: #F8FAF5; }
p, li { orphans: 3; widows: 3; margin: 0 0 2.5mm; }
ul, ol { padding-left: 6mm; margin: 0 0 3mm; }
li { margin-bottom: 1.5mm; }
strong { color: #0B6623; }
h3 { font-family: Poppins, sans-serif; font-weight: 600; font-size: 12.5pt; color: #0B6623; margin: 5mm 0 2.5mm; }
.sec { break-before: page; }
.spacer { height: 1px; }
.pb { break-before: page; height: 0; }
.ic { display: inline-block; flex: none; line-height: 0; }
.ic svg { width: 100%; height: 100%; display: block; }
.band { display: flex; align-items: center; gap: 5mm; background: #0B6623; color: #fff; border-radius: 4mm; padding: 4.5mm 6mm; margin: 0 0 7mm; break-after: avoid; }
.band h2 { font-family: Poppins, sans-serif; font-weight: 700; font-size: 21pt; line-height: 1.1; color: #fff; margin: 0; padding: 0; border: 0; }
.callout { display: flex; gap: 4mm; align-items: flex-start; border-radius: 3mm; padding: 4mm 5mm; margin: 4mm 0; break-inside: avoid; }
.callout > .ic { margin-top: .5mm; }
.callout p { margin: 0; }
.callout.tip { background: #E3F3E8; box-shadow: inset 1.6mm 0 0 #22C55E; padding-left: 6.6mm; }
.callout.important { background: #FFFBEB; box-shadow: inset 0 0 0 .6mm #FBBF24; padding: 4.6mm 5.6mm; }
.lbl { display: block; font-family: Poppins, sans-serif; font-weight: 600; color: #0B6623; margin-bottom: 1mm; }
.panel { background: #fff; border-radius: 3mm; padding: 4mm 5mm 4mm 6.6mm; margin: 5mm 0; box-shadow: inset 1.6mm 0 0 #0B6623; }
h3.ph { display: flex; align-items: center; gap: 3mm; margin: 0 0 2mm; }
.toc { background: #fff; border-radius: 3mm; padding: 4mm 5mm 3mm; margin: 0 0 5mm; }
.toc h3 { margin: 0 0 2mm; }
.toc-grid { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: repeat(6, auto); grid-auto-flow: column; column-gap: 8mm; }
.toc-row { display: flex; align-items: center; padding: 1.4mm 0; font-size: 10.5pt; }
.toc-row .dots { flex: 1; height: 2.4mm; margin: 0 2mm; background: radial-gradient(circle, #9ca3af .3mm, transparent .4mm) 0 0 / 2mm 2.4mm repeat-x; }
.toc-row .pg { font-family: Poppins, sans-serif; font-weight: 600; color: #0B6623; }
.glance { background: #0B6623; color: #fff; border-radius: 4mm; padding: 5mm; margin: 6mm 0 0; break-inside: avoid; }
.glance h3 { color: #fff; text-align: center; margin: 0 0 4mm; font-size: 13pt; }
.glance-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 2mm; text-align: center; }
.glance-row > div { display: flex; flex-direction: column; align-items: center; }
.glance .ic { margin-bottom: 2.5mm; }
.glance .t { font-family: Poppins, sans-serif; font-weight: 600; font-size: 10.5pt; line-height: 1.25; }
.glance .w { font-size: 10pt; line-height: 1.3; margin-top: 1mm; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; margin: 4mm 0 2mm; }
.stat { background: #fff; border-radius: 3mm; box-shadow: inset 0 1.4mm 0 #22C55E; padding: 5.4mm 4mm 4mm; break-inside: avoid; }
.stat .ic { margin-bottom: 2mm; }
.stat .n { font-family: Poppins, sans-serif; font-weight: 700; font-size: 22pt; color: #0B6623; line-height: 1.1; white-space: nowrap; }
.stat .l { font-size: 10pt; margin-top: 1.5mm; line-height: 1.3; }
.tl { position: relative; display: flex; justify-content: space-between; background: #fff; border-radius: 3mm; padding: 9mm 6mm 6mm; margin: 4mm 0 6mm; break-inside: avoid; }
.tl::before { content: ""; position: absolute; left: 19mm; right: 19mm; top: 17.5mm; height: 1.2mm; background: #22C55E; border-radius: 1mm; }
.tl-item { width: 32mm; text-align: center; position: relative; }
.tl-dot { width: 17mm; height: 17mm; border-radius: 50%; background: #0B6623; display: flex; align-items: center; justify-content: center; margin: 0 auto 3mm; }
.tl-lab { font-family: Poppins, sans-serif; font-weight: 600; font-size: 10pt; line-height: 1.3; }
.example { break-inside: auto; }
table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 10pt; line-height: 1.4; margin: 3mm 0 5mm; border-radius: 3mm; box-shadow: 0 0 0 .3mm #d3e0cc; }
thead { display: table-header-group; }
th { background: #0B6623; color: #fff; font-family: Poppins, sans-serif; font-weight: 600; text-align: left; padding: 2.6mm 3mm; }
/* Adjacent cells: each cell's shadow reaches .4mm under the next cell, so no hairline shows between them. */
th:not(:last-child) { box-shadow: .4mm 0 0 #0B6623; }
thead th:first-child { border-top-left-radius: 3mm; }
thead th:last-child { border-top-right-radius: 3mm; }
td { padding: 2.6mm 3mm; vertical-align: top; border-top: .2mm solid #d3e0cc; }
tbody tr:nth-child(odd) td { background: #fff; }
tbody tr:nth-child(even) td { background: #EAF4E7; }
tbody tr:nth-child(odd) td:not(:last-child) { box-shadow: .4mm 0 0 #fff; }
tbody tr:nth-child(even) td:not(:last-child) { box-shadow: .4mm 0 0 #EAF4E7; }
tbody tr:last-child td:first-child { border-bottom-left-radius: 3mm; }
tbody tr:last-child td:last-child { border-bottom-right-radius: 3mm; }
tr { break-inside: avoid; }
td:first-child { font-weight: 600; }
td .cell { display: flex; align-items: center; gap: 2.5mm; }
td .cell > .ic { flex: none; }
.tick { display: inline-block; width: 7mm; height: 7mm; flex: none; border: .6mm solid #0B6623; border-radius: 1.5mm; background: #fff; vertical-align: middle; }
.line { display: inline-block; min-width: 26mm; border-bottom: .3mm solid #111827; }
p:has(> .line:only-child) { margin: 7mm 0 !important; }
p > .line:only-child { display: block; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.card { background: #fff; border-radius: 4mm; box-shadow: inset 0 1.6mm 0 #22C55E; padding: 6.1mm 5mm 4.5mm; break-inside: avoid; }
.card-h { display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm; }
.card-h h3 { margin: 0; font-size: 13pt; }
.item { display: flex; align-items: center; gap: 3mm; font-size: 10.5pt; padding: 1.6mm 0; border-bottom: .2mm solid #dfe8d9; }
.item:last-child { border-bottom: 0; }
.item .ic { color: #0B6623; }
.fill { display: flex; align-items: flex-end; gap: 3mm; padding: 1.2mm 0; }
.fill .line { flex: 1; min-width: 0; display: block; height: 7mm; }
.meta { display: grid; grid-template-columns: 1fr 1fr; gap: 8mm; margin: 0 0 5mm; }
.meta > div { display: flex; align-items: flex-end; gap: 3mm; font-family: Poppins, sans-serif; font-weight: 600; color: #0B6623; }
.meta .line { flex: 1; min-width: 0; display: block; height: 8mm; }
.checklist h3.grp { display: flex; align-items: center; gap: 3mm; font-size: 14pt; margin: 7mm 0 3mm; }
.checklist ul, .ticks { list-style: none; padding: 0; margin: 0; }
.checklist li, .ticks li { display: flex; align-items: center; gap: 4mm; font-size: 12pt; margin-bottom: 3.5mm; }
.quick { background: #fff; border-radius: 4mm; box-shadow: inset 0 1.6mm 0 #0B6623; padding: 7.6mm 7mm 6mm; margin-top: 4mm; }
.quick h3.ph { font-size: 15pt; margin-bottom: 5mm; }
.ticks li .ic { flex: none; }
.week { display: grid; grid-template-columns: repeat(7, 1fr); gap: 1.5mm; margin: 4mm 0 6mm; }
.wd { border-radius: 2.5mm; padding: 3mm 1mm; text-align: center; font-size: 10pt; line-height: 1.25; }
.wd b { display: block; font-family: Poppins, sans-serif; font-weight: 600; font-size: 10.5pt; }
.wd.rest { background: #DCEBDF; color: #111827; }
.wd.train { background: #0B6623; color: #fff; }
.wd.str { background: #22C55E; color: #111827; }
.wd.ball { background: #9BE7B5; color: #111827; }
.wd.match { background: #FBBF24; color: #111827; }
.opt { display: inline-flex; flex-direction: column; align-items: center; font-size: 10pt; font-weight: 500; gap: .5mm; margin-right: 1.5mm; }
.planner table { font-size: 10pt; }
.planner th { padding: 2mm 1.5mm; font-size: 10pt; text-align: center; }
.planner td { text-align: center; padding: 2.2mm 1.5mm; vertical-align: middle; }
.planner td:first-child { text-align: left; }
.planner td:nth-child(2) { text-align: left; }
.planner td:nth-child(2) .opt { flex-direction: row; gap: 2mm; margin: 0 0 1.5mm; }
.planner p { margin: 2mm 0; }
.planner ul { padding: 0; column-count: 2; }
.planner li .opt { flex-direction: row; font-size: 10pt; gap: 3mm; margin: 0; }
.planner li { break-inside: avoid; list-style: none; display: flex; align-items: center; gap: 3mm; margin-bottom: 1.5mm; }
.tl { padding: 10mm 6mm 8mm; }
.tl::before { top: 20mm; }
.tl-dot { width: 20mm; height: 20mm; }
.tl-item { width: 34mm; }
.afternoon table td { padding: 4mm 3.5mm; font-size: 10.5pt; }
.menus table:first-of-type td:first-child { width: 40%; }
.menus table td { padding: 2.2mm 2.6mm; }
.menus table:nth-of-type(2) td:first-child { width: 24%; }
.menus h3 { margin-top: 3mm; }
.shop .card { padding: 5.1mm 4mm 3.5mm; }
.shop .card-h { margin-bottom: 1mm; }
.shop .card-h h3 { font-size: 12pt; }
.shop .item { padding: .9mm 0; font-size: 10.5pt; gap: 2.5mm; }
.shop .item .tick { width: 5.5mm; height: 5.5mm; }
.ticks li { margin-bottom: 7mm; font-size: 12.5pt; gap: 4.5mm; }
.quick { padding: 9.6mm 8mm 8mm; }
.quick .tick { width: 8mm; height: 8mm; }
.planner table { table-layout: fixed; }
.planner th:first-child, .planner td:first-child { width: 25mm; }
.planner th:nth-child(2), .planner td:nth-child(2) { width: 64mm; }
.planner th { padding: 2mm .8mm; }
.planner br { display: none; }
.planner td:nth-child(2) { white-space: normal; }
.planner td:nth-child(2) .opt { flex-direction: row; gap: 1.5mm; margin: 0 1.5mm 1.5mm 0; font-size: 10pt; }
.planner .tick { width: 5.5mm; height: 5.5mm; }
.planner td { padding: 2mm 1.5mm; }
"""

FONT_CSS = f"""
@font-face {{ font-family: Poppins; font-weight: 600; src: url('{FONTS}/Poppins-SemiBold.ttf'); }}
@font-face {{ font-family: Poppins; font-weight: 700; src: url('{FONTS}/Poppins-Bold.ttf'); }}
@font-face {{ font-family: Montserrat; font-weight: 100 900; src: url('{FONTS}/Montserrat-Variable.ttf'); }}
@font-face {{ font-family: Montserrat; font-style: italic; font-weight: 100 900; src: url('{FONTS}/Montserrat-Italic-Variable.ttf'); }}
"""

FOOTER = ('<div style="width:100%;font:8pt Montserrat,sans-serif;color:#0B6623;padding:0 18mm;'
          'display:flex;justify-content:space-between"><span>KickoffPlate</span>'
          '<span class="pageNumber"></span></div>')

PLACEHOLDER_COVER = ("<!doctype html><html><head><meta charset='utf-8'></head>"
                     "<body style='margin:0;height:297mm;background:#0B6623'></body></html>")


def render(pages):
    """Render cover and body to temp PDFs with Playwright."""
    body_html = build(pages)
    doc = f"<!doctype html><html><head><meta charset='utf-8'><style>{FONT_CSS}{BASE_CSS}</style></head><body>{body_html}</body></html>"
    body_file = TMP / "body.html"
    body_file.write_text(doc, encoding="utf-8")
    cover_file = COVER
    if not cover_file.exists():
        cover_file = TMP / "cover_placeholder.html"
        cover_file.write_text(PLACEHOLDER_COVER, encoding="utf-8")
    cover_pdf = TMP / "cover.pdf"
    body_pdf = TMP / "body.pdf"
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(cover_file.as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        page.pdf(path=str(cover_pdf), prefer_css_page_size=True, print_background=True,
                 display_header_footer=False)  # same @page size as the body, so no strip at the edges
        page.goto(body_file.as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        page.pdf(path=str(body_pdf), prefer_css_page_size=True, print_background=True,
                 display_header_footer=True, header_template="<span></span>", footer_template=FOOTER)
        b.close()
    return cover_pdf, body_pdf


def assemble(cover_pdf, body_pdf, out):
    """Cover page, then body pages 2 onward (body page 1 is the dropped spacer)."""
    dst = pdfium.PdfDocument.new()
    cov = pdfium.PdfDocument(str(cover_pdf))
    dst.import_pages(cov, pages=list(range(len(cov))))
    body = pdfium.PdfDocument(str(body_pdf))
    dst.import_pages(body, pages=list(range(1, len(body))))
    dst.save(str(out))


def find_pages(pdf_path):
    """Page number (1-based, cover = 1) where each section heading starts."""
    pdf = pdfium.PdfDocument(str(pdf_path))
    texts = [pdf[i].get_textpage().get_text_range() for i in range(len(pdf))]
    found, start = {}, 1
    for name in SECTIONS:
        idx = next(i for i in range(start, len(texts)) if name in texts[i])
        found[name] = idx + 1
        start = idx + 1
    return found, len(texts)


def main():
    try:
        pages = {}
        for attempt in range(4):
            cover_pdf, body_pdf = render(pages)
            merged = TMP / "merged.pdf"
            assemble(cover_pdf, body_pdf, merged)
            found, count = find_pages(merged)
            print(f"pass {attempt + 1}: {count} pages", found)
            if found == pages:
                break
            pages = found
        else:
            raise SystemExit("TOC page numbers did not settle")
        shutil.copy(merged, OUT)
        print("wrote", OUT)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
