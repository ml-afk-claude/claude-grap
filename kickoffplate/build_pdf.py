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
OUT = PROD / "KickoffPlate_Matchday_System_v3.2_DRAFT.pdf"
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

LEADS = ["Know what to eat and when, from the night before your match until you recover.",
         "Carbohydrates are your main fuel. Eat your big meal early enough to feel light at kick-off.",
         "You do not need one specific food. Swap within the same job.",
         "You can help most with planning, not with rules."]
for _l in LEADS:
    md = md.replace(f"<p>{_l}</p>", f'<p class="lead">{_l}</p>', 1)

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


HEX_PTS = "50,0 100,28.87 100,86.6 50,115.47 0,86.6 0,28.87"


def band(name, icon_color=WHITE):
    n = f"{SECTIONS.index(name) + 1:02d}"
    # v3.2 final fix 3: the two 1s in "11" fused at the poster tracking; loosen only that numeral
    num_style = ' style="letter-spacing:-.01em"' if n == "11" else ""
    outline = f'<svg class="hex" viewBox="0 0 100 115.47"><polygon points="{HEX_PTS}" fill="none" stroke="#0B6623" stroke-opacity=".12" stroke-width="2"/></svg>'
    solid = (f'<span class="ic-hex"><svg viewBox="0 0 100 115.47"><polygon points="{HEX_PTS}" fill="#0B6623"/></svg>'
             f'{ic(SECTION_ICON[name], 8, icon_color)}</span>')
    cls = " long" if len(name) > 28 else ""
    return f'<header class="opener{cls}">{outline}<span class="num"{num_style}>{n}</span>{solid}<h2>{name}</h2></header>'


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
    intro, rest_tl = re.match(r"(\s*<p[^>]*>.*?</p>)(.*)", main, re.S).groups()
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
        + "".join(f'<div class="fill">{BOX}<span class="line"></span></div>' for _ in range(8))
        + "</div>" for g, _ in groups)
    meta = ('<div class="meta"><div>Week of<span class="line"></span></div>'
            '<div>Match day<span class="line"></span></div></div>')
    shop_b = meta + f'<div class="cards">{cards_b}</div>'

    # Matchday checklist: group headers with icons
    c = secs["Matchday checklist"]
    for g, i in CHECK_ICON.items():
        c = sub_one(rf"<p><strong>{re.escape(g)}</strong></p>",
                    f'<h3 class="grp"><span class="ic-hex"><svg viewBox="0 0 100 115.47"><polygon points="{HEX_PTS}" fill="#0B6623"/></svg>{ic(i, 5, WHITE)}</span><span>{g}</span></h3>', c)
    checklist = c

    # For parents: bullets become tick boxes in a framed checklist
    intro_p, ul = re.match(r"(.*?)<ul>(.*?)</ul>", secs["For parents"], re.S).groups()
    lis = re.findall(r"<li>(.*?)</li>", ul, re.S)
    assert len(lis) == 6
    hex_sm = (f'<svg viewBox="0 0 100 115.47"><polygon points="{HEX_PTS}" fill="#F1F7EE"/></svg>')
    rows = "".join(f'<li>{BOX}<span class="ic-hex">{hex_sm}{ic(PARENT_ICON[k], 6, GREEN)}</span><span>{t}</span></li>'
                   for k, t in enumerate(lis))
    parents = (intro_p + f'<div class="quick"><h3 class="ph">{ic("users", 11, GREEN)}'
               f'<span>Quick checklist for parents</span></h3><ul class="ticks">{rows}</ul></div>')

    # Bonus: session icons + Mon to Sun week strip
    c = secs["Bonus: weekly training schedule"]
    for d, i in DAY_ICON.items():
        c = sub_one(rf"<td>{d}</td>\s*<td>(.*?)</td>", lambda m, d=d, i=i: f'<td>{d}</td><td><span class="cell">{ic(i, 7, GREEN)}<span>{m.group(1)}</span></span></td>', c)
    week = '<div class="week">' + "".join(
        f'<div class="wd {k}"><b>{d}</b><span>{l}</span></div>' for d, l, k in WEEK) + "</div>"
    c = c.replace("</p>", "</p>" + week, 1)
    bonus = c

    planner = secs["Weekly planner"]

    parts = [
        '<div class="spacer"></div>',  # page 1 of body = dropped (cover slot); keeps footer numbers equal to final page numbers
        sec("Start here", start),
        sec("The theory in one place", theory),
        sec("Matchday timeline", matchday, "matchday"),
        sec("Early and evening kick-off", early_html),
        sec("Swap list", swap, "swapsec"),
        sec("Example menus", menus, "menus"),
        sec("Shopping list", shop_a, "shop"),
        sec("Your weekly shopping list", shop_b, "shop print"),
        sec("Matchday checklist", checklist, "checklist print"),
        sec("For parents", parents, "parents"),
        sec("Bonus: weekly training schedule", bonus, "bonus"),
        sec("Weekly planner", planner, "planner print"),
    ]
    return "".join(parts)


BASE_CSS = """
:root {
  --p-green:#0B6623; --p-green-dk:#08481A; --p-lime:#22C55E; --p-paper:#F8FAF5; --p-ink:#111827; --p-amber:#FBBF24;
  --p-g50:#F1F7EE; --p-g100:#E4EFDF; --p-g200:#CFE3CB; --p-g300:#B6D3B1; --p-hair:#D5E2D0; --p-ink2:#4B5563; --p-amb50:#FFF6D6; --p-ambink:#7A5400;
  --c-text:var(--p-ink); --c-text-2:var(--p-ink2); --c-heading:var(--p-green);
  --c-surface:var(--p-paper); --c-surface-raised:#fff; --c-surface-tint:var(--p-g50); --c-surface-band:var(--p-g100);
  --c-rule:var(--p-hair); --c-rule-strong:var(--p-green); --c-ornament:var(--p-g200);
  --c-accent-fill:var(--p-lime); --c-signal:var(--p-amber); --c-signal-bg:var(--p-amb50); --c-signal-text:var(--p-ambink);
  --s1:1mm; --s2:2mm; --s3:3mm; --s4:4mm; --s6:6mm; --s8:8mm; --s12:12mm; --s16:16mm; --s24:24mm;
  --w-hair:.25mm; --w-rule:.5mm; --w-heavy:1.2mm;
  --f-head:Poppins; --f-body:Montserrat;
  --radius-card:0; --radius-chip:1.2mm;
}
@page { size: A4; margin: 20mm 18mm 20mm; background: #F8FAF5; }
:root { --ink:var(--c-text); --ink-2:var(--c-text-2); --g:var(--p-green); --g-dark:var(--p-green-dk); --g-accent:var(--c-accent-fill);
  --g-50:var(--c-surface-tint); --g-100:var(--c-surface-band); --g-200:var(--c-ornament); --g-300:var(--p-g300); --hair:var(--c-rule);
  --amb:var(--c-signal); --amb-50:var(--c-signal-bg); --amb-ink:var(--c-signal-text); }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font: 10.5pt/1.5 Montserrat, sans-serif; color: var(--c-text); margin: 0; }
p, li { orphans: 3; widows: 3; margin: 0 0 2mm; }
ul, ol { padding-left: 6mm; margin: 0 0 3mm; }
li { margin-bottom: 1mm; }
strong { color: var(--p-green); }
h3 { font-family: Poppins, sans-serif; font-weight: 600; font-size: 12.5pt; color: var(--p-green); margin: 5mm 0 2.5mm; }
.sec { display: flow-root; }
.spacer { height: 1px; }
.pb { break-before: page; height: 0; }
.ic { display: inline-block; flex: none; line-height: 0; }
.ic svg { width: 100%; height: 100%; display: block; }
.opener { margin: 0 0 4mm; height: 20mm; padding: 0 6mm 3mm 6mm; background: var(--c-surface-band); box-shadow: inset 0 -2.4mm 0 var(--p-green);
  position: relative; overflow: hidden; display: flex; align-items: flex-end; gap: 6mm; break-after: avoid; }
.opener > * { position: relative; }
.opener.long h2 { font-size: 18pt; }
.opener { break-inside: avoid; break-before: page; }
.opener .hex { position: absolute; right: -6mm; top: -6mm; width: 52mm; height: 60mm; z-index: 0; }
.opener .num { font-family: Poppins, sans-serif; font-weight: 700; font-size: 44pt; line-height: .8; letter-spacing: -.04em; color: var(--c-ornament); width: 34mm; }
.opener h2 { font-family: Poppins, sans-serif; font-weight: 700; font-size: 22pt; line-height: 1.08; letter-spacing: -.01em; color: var(--p-green); margin: 0 0 1mm; padding: 0; border: 0; flex: 1; }
.ic-hex { position: relative; width: 12mm; height: 13.9mm; flex: none; margin-bottom: 1mm; }
.ic-hex svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.ic-hex .ic { position: absolute; left: 2.5mm; top: 3mm; }
.callout { display: flex; gap: 4mm; align-items: flex-start; border-radius: 0; padding: 4mm 5mm; margin: 4mm 0; break-inside: avoid; }
.callout > .ic { margin-top: .5mm; }
.callout p { margin: 0; }
.callout.tip { background: #E3F3E8; box-shadow: inset 1.6mm 0 0 var(--c-accent-fill); padding-left: 6.6mm; }
.callout.important { background: #FFFBEB; box-shadow: inset 0 0 0 .6mm var(--c-signal); padding: 4.6mm 5.6mm; }
.lbl { display: block; font-family: Poppins, sans-serif; font-weight: 600; color: var(--p-green); margin-bottom: 1mm; }
.panel { background: #fff; border-radius: 0; padding: 4mm 5mm 4mm 6.6mm; margin: 5mm 0; box-shadow: inset 1.6mm 0 0 var(--p-green); }
h3.ph { display: flex; align-items: center; gap: 3mm; margin: 0 0 2mm; }
.toc { background: #fff; border-radius: 3mm; padding: 4mm 5mm 3mm; margin: 0 0 5mm; }
.toc h3 { margin: 0 0 2mm; }
.toc-grid { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: repeat(6, auto); grid-auto-flow: column; column-gap: 8mm; }
.toc-row { display: flex; align-items: center; padding: 1.4mm 0; font-size: 10.5pt; }
.toc-row .dots { flex: 1; height: 2.4mm; margin: 0 2mm; background: radial-gradient(circle, #9ca3af .3mm, transparent .4mm) 0 0 / 2mm 2.4mm repeat-x; }
.toc-row .pg { font-family: Poppins, sans-serif; font-weight: 600; color: var(--p-green); }
.glance { background: var(--p-green); color: #fff; border-radius: 0; padding: 5mm; margin: 6mm 0 0; break-inside: avoid; }
.glance h3 { color: #fff; text-align: center; margin: 0 0 4mm; font-size: 13pt; }
.glance-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 2mm; text-align: center; }
.glance-row > div { display: flex; flex-direction: column; align-items: center; }
.glance .ic { margin-bottom: 2.5mm; }
.glance .t { font-family: Poppins, sans-serif; font-weight: 600; font-size: 10.5pt; line-height: 1.25; }
.glance .w { font-size: 10pt; line-height: 1.3; margin-top: 1mm; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; margin: 4mm 0 2mm; }
.stat { background: #fff; border-radius: 0; box-shadow: inset 0 1.4mm 0 var(--c-accent-fill); padding: 5.4mm 4mm 4mm; break-inside: avoid; }
.stat .ic { margin-bottom: 2mm; }
.stat .n { font-family: Poppins, sans-serif; font-weight: 700; font-size: 22pt; color: var(--p-green); line-height: 1.1; white-space: nowrap; }
.stat .l { font-size: 10pt; margin-top: 1.5mm; line-height: 1.3; }
.tl { position: relative; display: flex; justify-content: space-between; background: #fff; border-radius: 3mm; padding: 9mm 6mm 6mm; margin: 4mm 0 6mm; break-inside: avoid; }
.tl::before { content: ""; position: absolute; left: 19mm; right: 19mm; top: 17.5mm; height: 1.2mm; background: var(--c-accent-fill); border-radius: 1mm; }
.tl-item { width: 32mm; text-align: center; position: relative; }
.tl-dot { width: 17mm; height: 17mm; border-radius: 50%; background: var(--p-green); display: flex; align-items: center; justify-content: center; margin: 0 auto 3mm; }
.tl-lab { font-family: Poppins, sans-serif; font-weight: 600; font-size: 10pt; line-height: 1.3; }
.example { break-inside: auto; }
table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 10pt; line-height: 1.4; margin: 3mm 0 5mm; border-radius: 3mm; box-shadow: 0 0 0 .3mm #d3e0cc; }
thead { display: table-header-group; }
th { background: var(--p-green); color: #fff; font-family: Poppins, sans-serif; font-weight: 600; text-align: left; padding: 2.6mm 3mm; }
/* Adjacent cells: each cell's shadow reaches .4mm under the next cell, so no hairline shows between them. */
th:not(:last-child) { box-shadow: .4mm 0 0 var(--p-green); }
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
.tick { display: inline-block; width: 7mm; height: 7mm; flex: none; border: .6mm solid var(--p-green); border-radius: 1.5mm; background: #fff; vertical-align: middle; }
.line { display: inline-block; min-width: 26mm; border-bottom: .3mm solid var(--c-text); }
p:has(> .line:only-child) { margin: 7mm 0 !important; }
p > .line:only-child { display: block; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.card { background: #fff; border-radius: 0; box-shadow: inset 0 1.6mm 0 var(--c-accent-fill); padding: 6.1mm 5mm 4.5mm; break-inside: avoid; }
.card-h { display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm; }
.card-h h3 { margin: 0; font-size: 13pt; }
.item { display: flex; align-items: center; gap: 3mm; font-size: 10.5pt; padding: 1.6mm 0; border-bottom: .2mm solid #dfe8d9; }
.item:last-child { border-bottom: 0; }
.item .ic { color: var(--p-green); }
.fill { display: flex; align-items: flex-end; gap: 3mm; padding: 1.2mm 0; }
.fill .line { flex: 1; min-width: 0; display: block; height: 7mm; }
.meta { display: grid; grid-template-columns: 1fr 1fr; gap: 8mm; margin: 0 0 5mm; }
.meta > div { display: flex; align-items: flex-end; gap: 3mm; font-family: Poppins, sans-serif; font-weight: 600; color: var(--p-green); }
.meta .line { flex: 1; min-width: 0; display: block; height: 8mm; }
.checklist h3.grp { display: flex; align-items: center; gap: 3mm; font-size: 14pt; margin: 7mm 0 3mm; }
.checklist ul, .ticks { list-style: none; padding: 0; margin: 0; }
.checklist li, .ticks li { display: flex; align-items: center; gap: 4mm; font-size: 12pt; margin-bottom: 3.5mm; }
.quick { background: #fff; border-radius: 0; box-shadow: inset 0 1.6mm 0 var(--p-green); padding: 7.6mm 7mm 6mm; margin-top: 4mm; }
.quick h3.ph { font-size: 15pt; margin-bottom: 5mm; }
.ticks li .ic { flex: none; }
.week { display: grid; grid-template-columns: repeat(7, 1fr); gap: 1.5mm; margin: 4mm 0 6mm; }
.wd { border-radius: 0; padding: 3mm 1mm; text-align: center; font-size: 10pt; line-height: 1.25; }
.wd b { display: block; font-family: Poppins, sans-serif; font-weight: 600; font-size: 10.5pt; }
.wd.rest { background: #DCEBDF; color: var(--c-text); }
.wd.train { background: var(--p-green); color: #fff; }
.wd.str { background: var(--c-accent-fill); color: var(--c-text); }
.wd.ball { background: #9BE7B5; color: var(--c-text); }
.wd.match { background: var(--c-signal); color: var(--c-text); }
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
/* v3 overrides: type scale, open tables, callouts, stat strip, timeline, cards */
h3 { font-size: 13pt; line-height: 1.25; margin: 5mm 0 2mm; padding-top: 2mm; position: relative; }
h3::before { content: ""; position: absolute; left: 0; top: 0; width: 10mm; height: .8mm; background: var(--c-accent-fill); }
p.lead { font-family: Poppins, sans-serif; font-weight: 600; font-size: 14pt; line-height: 1.4; color: var(--c-text); margin: 1mm 0 4mm; padding-left: 5mm; box-shadow: inset 1.2mm 0 0 var(--c-accent-fill); }
.lbl { text-transform: uppercase; letter-spacing: .12em; font-size: 9pt; }
.callout { border-radius: 0; }
.callout.tip { background: #fff; box-shadow: inset 1mm 0 0 var(--c-accent-fill); padding: 4mm 5mm 4mm 7mm; }
.callout.important { background: var(--c-signal-bg); box-shadow: none; border: .4mm solid var(--c-signal); border-radius: 0; padding: 4.5mm 5.5mm; }
.callout.important .lbl { color: var(--c-signal-text); }
.callout .ic { width: 6mm !important; height: 6mm !important; }
.panel { background: var(--c-surface-tint); box-shadow: none; border-radius: 0; padding: 4mm 5mm; margin: 3mm 0; }
.toc { background: none; border-radius: 0; padding: 0; margin: 0 0 8mm; }
.toc h3 { font-size: 9pt; text-transform: uppercase; letter-spacing: .12em; margin: 0 0 2mm; }
.toc-grid { column-gap: 10mm; }
.toc-row { height: 11mm; padding: 0; border-bottom: .25mm solid var(--c-rule); gap: 3mm; }
.toc-row .dots { display: none; }
.toc-row .pg { order: -1; font-weight: 700; font-size: 16pt; color: var(--p-green); width: 10mm; }
.toc-row .nm { font-size: 10.5pt; font-weight: 500; flex: 1; }
.glance h3 { font-size: 9pt; text-transform: uppercase; letter-spacing: .12em; padding-top: 0; }
.glance h3::before { display: none; }
.stats { gap: 0; margin: 4mm 0 6mm; box-shadow: inset 0 .5mm 0 var(--p-green), inset 0 -.5mm 0 var(--p-green); }
.stat { background: none; box-shadow: none; border-radius: 0; padding: 3.5mm 0 3.5mm 4mm; }
.stat + .stat { box-shadow: inset .25mm 0 0 var(--p-g300); }
.stat .n { font-size: 22pt; }
.stat .l { color: var(--c-text-2); }
.stat .ic { width: 6mm !important; height: 6mm !important; }
table { box-shadow: none; border-radius: 0; background: none; border-collapse: separate; }
th { background: none; color: var(--p-green); font-size: 9pt; text-transform: uppercase; letter-spacing: .12em; padding: 2mm 3mm 2.5mm; box-shadow: inset 0 -.5mm 0 var(--p-green); }
th:not(:last-child) { box-shadow: inset 0 -.5mm 0 var(--p-green); }
thead th:first-child, thead th:last-child { border-radius: 0; }
td { border: 0; background: none; padding: 2.2mm 3mm; box-shadow: inset 0 -.25mm 0 var(--c-rule); }
td:not(:last-child) { box-shadow: inset 0 -.25mm 0 var(--c-rule); }
tbody tr:nth-child(n) td { background: none; }
tbody tr:nth-child(odd) td:not(:last-child), tbody tr:nth-child(even) td:not(:last-child) { box-shadow: inset 0 -.25mm 0 var(--c-rule); }
tbody tr:last-child td { box-shadow: inset 0 -.5mm 0 var(--p-g300); }
tbody tr:last-child td:first-child, tbody tr:last-child td:last-child { border-radius: 0; }
td:first-child { font-family: Poppins, sans-serif; font-weight: 600; color: var(--p-green); font-size: 10pt; }
td .cell > .ic { width: 5mm !important; height: 5mm !important; }
.menus td:first-child { background: var(--c-surface-tint); }
.planner th { background: var(--c-surface-tint); font-size: 9pt; letter-spacing: 0; }
.tick { border: 0; box-shadow: inset 0 0 0 .5mm var(--p-green); border-radius: 1.2mm; }
.card { border-radius: 0; box-shadow: inset 0 0 0 .3mm var(--c-rule); padding: 5mm 5mm 4.5mm; }
.shop .card { padding: 5mm 4.5mm 4mm; }
.quick { border-radius: 0; box-shadow: inset 0 0 0 .3mm var(--c-rule); }
.tl { background: none; box-shadow: none; border-radius: 0; padding: 8mm 0; }
.tl::before { left: 16mm; right: 16mm; top: 16.4mm; height: 1.2mm; background: var(--c-accent-fill); border-radius: 0; }
.tl-dot { width: 18mm; height: 18mm; border-radius: 0; clip-path: polygon(50% 0, 100% 25%, 100% 75%, 50% 100%, 0 75%, 0 25%); }
.tl-dot .ic { width: 9mm !important; height: 9mm !important; }
.tl-item { width: 32mm; }
.wd { border-radius: 0; }
/* Review fix 1: hairlines. Borders instead of one-sided inset shadows; no border+radius combos. */
table th, table td { box-shadow: none !important; border-radius: 0 !important; }
table th { border-bottom: .5mm solid var(--p-green); }
table td { border-bottom: .25mm solid var(--c-rule); }
table tbody tr:last-child td { border-bottom: .5mm solid var(--p-g300); }
p.lead { box-shadow: none; border-radius: 0; border-left: 1.2mm solid var(--c-accent-fill); }
.callout.tip { box-shadow: none; border-radius: 0; border-left: 1mm solid var(--c-accent-fill); padding-left: 6mm; }
.stats { box-shadow: none; border-radius: 0; border-top: .5mm solid var(--p-green); border-bottom: .5mm solid var(--p-green); }
.stat + .stat { box-shadow: none; border-left: .25mm solid var(--p-g300); }
.opener { box-sizing: border-box; box-shadow: none; border-radius: 0; border-bottom: 2.4mm solid var(--p-green); padding-bottom: 1mm; }
/* Review fix 2: planner header spacing */
.planner th { text-transform: none; letter-spacing: 0; font-size: 9pt; line-height: 1.25; padding: 2.5mm .5mm; }
.planner td { padding: 3.4mm 1.5mm; }
.planner p:has(> .line:only-child) { margin: 9mm 0 !important; }
/* Review fix 3: checklist rows and group headers */
.checklist li { min-height: 14mm; margin: 0; font-size: 12.5pt; border-bottom: .25mm solid var(--c-rule); }
.checklist li:last-child { border-bottom: 0; }
.checklist h3.grp { margin: 12mm 0 2mm; }
.checklist h3.grp .ic-hex { width: 10mm; height: 11.55mm; margin-bottom: 0; }
.checklist h3.grp .ic-hex .ic { left: 2.5mm; top: 3.3mm; }
/* Review fix 4: p5 empty bottom */
.tl { padding: 14mm 0 12mm; }
.tl::before { top: 22.4mm; }
.afternoon table td { padding: 5mm 3.5mm; }
.pitch { display: block; width: 174mm; height: 40mm; margin: 4mm 0 0; }
/* Review fix 11: white print pages (named page; paper colour stays on the default @page) */
@page print { size: A4; margin: 20mm 18mm; background: #fff; }
.sec.print { page: print; }
/* Review fix 10: shop pages */
.shop .item { padding: 1.6mm 0; }
.shop .card { position: relative; overflow: hidden; }
.shop .card > * { position: relative; z-index: 1; }
.shop .card:nth-child(1)::after, .shop .card:nth-child(4)::after { content: ""; position: absolute; right: -6mm; bottom: -6mm; width: 30mm; height: 34.6mm; background: var(--c-surface-tint); clip-path: polygon(50% 0, 100% 25%, 100% 75%, 50% 100%, 0 75%, 0 25%); }
.fill .line, .meta .line { border-bottom: .25mm solid #6B7280; }
/* Review fix 9: hex-numbered lists */
.sec ol { list-style: none; padding: 0; counter-reset: n; }
.sec ol > li { counter-increment: n; position: relative; padding-left: 9mm; }
.sec ol > li::before { content: counter(n); position: absolute; left: 0; top: .4mm; width: 6mm; height: 6.9mm; background: var(--p-green); color: #fff; font: 700 9pt/6.9mm Poppins, sans-serif; text-align: center; clip-path: polygon(50% 0, 100% 25%, 100% 75%, 50% 100%, 0 75%, 0 25%); }
/* Review fix 8: openers (numeral, hex and title sit together, left aligned) */
.opener { gap: 4mm; }
.opener .num { font-size: 52pt; color: var(--p-g300); width: auto; }
.opener h2 { flex: 0 1 auto; }
.opener .hex { right: -8mm; top: -13mm; width: 40mm; height: 46mm; }
.opener .hex polygon { fill: #D5E6CF; stroke: none; }
.sec.print .opener { background: #fff; }
.sec.print .opener .hex { display: none; }
/* Review fix 7: bonus week strip after intro paragraph */
.wd { padding: 6mm 1mm; }
.week { margin: 5mm 0 6mm; }
.bonus td { padding: 3.2mm 3mm; }
/* Review fix 6: parents card */
.ticks li { margin: 0; padding: 6mm 0; border-bottom: .25mm solid var(--c-rule); }
.ticks li:last-child { border-bottom: 0; }
.quick { padding: 9mm 8mm 5mm; }
.ticks .ic-hex { width: 11mm; height: 12.7mm; margin: 0; }
.ticks .ic-hex svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.ticks .ic-hex .ic { left: 2.5mm; top: 3.35mm; }
/* Review fix 5: swap list */
.swapsec table td { padding: 5.5mm 3mm; font-size: 10.5pt; }
.swapsec td:first-child { width: 34%; }
.swapsec td .cell > .ic { width: 6mm !important; height: 6mm !important; }
/* Final polish: openers without decorative hex, numeral spacing */
.opener .hex { display: none; }
.opener .num { margin-right: 5mm; }
/* v3.2 step 3: poster numeral is the hero; hex holder moves to the right edge. Eyebrow kickers skipped (would repeat heading text). */
.opener { height: 20mm; padding: 0 6mm 1mm 6mm; align-items: flex-end; }
.opener .num { font: 700 56pt/.8 Poppins, sans-serif; color: #B6D3B1; width: auto; letter-spacing: -.05em; margin: 0 6mm -1mm 0; flex: none; }
.opener .ic-hex { order: 3; margin: 0 0 0 auto; width: 11mm; height: 12.7mm; flex: none; }
.opener .ic-hex .ic { left: 1.5mm; top: 2.35mm; width: 8mm !important; height: 8mm !important; }
h3::before { width: 14mm; height: 1mm; }
/* v3.2 step 5: time column, p5 timeline scale, no pasted ornaments (p5 pitch arc and p9/p10 hex watermark removed in build code/CSS). */
.matchday td:first-child { width: 34mm; }
.tl { padding: 14mm 0 12mm; }
.tl::before { left: 17mm; right: 17mm; top: 24.2mm; height: 1.6mm; }
.tl-dot { width: 22mm; height: 22mm; }
.tl-dot .ic { width: 10mm !important; height: 10mm !important; }
.afternoon table td { padding: 6.2mm 3mm; }
.shop .card:nth-child(1)::after, .shop .card:nth-child(4)::after { content: none; }
/* v3.2 step 4: numbered steps (7mm hex, hairline rows); stat strip with scale. Borders only, no one-sided shadows. */
.sec ol > li { margin: 0; padding: 1.5mm 0 1.5mm 10mm; border-bottom: .25mm solid var(--c-rule); }
.sec ol > li:last-child { border-bottom: 0; }
.sec ol > li::before { left: 0; top: .2mm; width: 7mm; height: 8.08mm; font-size: 9pt; line-height: 8.08mm; }
.stats { border-bottom: .25mm solid var(--p-g300); }
.stat { position: relative; }
.stat .n { font-size: 24pt; white-space: nowrap; }
.stat { padding-top: 8mm !important; }
.stat .ic { position: absolute; right: 3mm; top: 3mm; width: 5mm !important; height: 5mm !important; margin: 0 !important; }
.stat .l { font-size: 10pt; color: var(--c-text-2); }
/* v3.2 step 7: week strip, bonus bullets, parents card and row pitch */
.wd { height: 24mm; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; font-size: 9.5pt; }
.wd b { font-size: 11pt; font-weight: 700; }
.bonus td { padding: 4mm 3mm; }
.bonus ul { list-style: none; padding-left: 0; margin-top: 8mm; }
.bonus li { position: relative; padding-left: 5mm; }
.bonus li::before { content: ""; position: absolute; left: 0; top: 2mm; width: 1.6mm; height: 1.6mm; background: var(--c-accent-fill); }
p.lead { font-size: 14pt; }
.parents p.lead { font-size: 16pt; }
.quick { padding: 8mm; }
.ticks li{height:26mm;margin:0;padding:0;box-sizing:border-box;display:flex;align-items:center}
.ticks .ic-hex { width: 12mm; height: 13.9mm; }
.ticks .ic-hex .ic { left: 3mm; top: 3.95mm; }
/* v3.2 step 8: print pages, 6mm ticks, 8mm fill pitch, 15mm checklist rows, white */
.sec.print .tick { width: 6mm; height: 6mm; }
.fill { height: 8mm; padding: 0; align-items: flex-end; }
.fill .line, .meta .line { border-bottom: .3mm solid var(--c-text-2); }

.example + .example h3 { margin-top: 10mm; }
/* v3.2 final fix 5: solid dividers between the five glance columns */
.glance-row>div+div{border-left:.25mm solid #3D8A4F} .glance-row>div{padding:0 1mm} .glance .w{text-wrap:balance}
/* v3.2 final fix 1: stat numbers stay on one line and clear the right divider */
.stat .n{font-size:22pt;white-space:nowrap} .stat{padding-right:3mm!important}
"""

FONT_CSS = f"""
@font-face {{ font-family: Poppins; font-weight: 600; src: url('{FONTS}/Poppins-SemiBold.ttf'); }}
@font-face {{ font-family: Poppins; font-weight: 700; src: url('{FONTS}/Poppins-Bold.ttf'); }}
@font-face {{ font-family: Montserrat; font-weight: 100 900; src: url('{FONTS}/Montserrat-Variable.ttf'); }}
@font-face {{ font-family: Montserrat; font-style: italic; font-weight: 100 900; src: url('{FONTS}/Montserrat-Italic-Variable.ttf'); }}
"""

HEX_SVG = ('<svg width="4mm" height="4.6mm" viewBox="0 0 100 115.47" style="vertical-align:middle;margin-right:1.5mm">'
           '<polygon points="50,0 100,28.87 100,86.6 50,115.47 0,86.6 0,28.87" fill="#0B6623"/></svg>')
# Footer hairline sits 35.75 pt above the bottom edge (same place as the old footerTemplate).
FOOT_TOP_PT = 841.89 - 35.75


def footer_html(count):
    """One A4 page per output page, footer drawn in Poppins; page 1 (cover) stays empty."""
    pages = "".join(
        '<section class="pg">' + ("" if n == 1 else
        f'<footer class="kp-foot"><span>{HEX_SVG}KickoffPlate</span><span class="pn">{n}</span></footer>')
        + "</section>" for n in range(1, count + 1))
    css = ("@page { size: A4; margin: 0 } html, body { margin: 0; background: transparent }"
           ".pg { position: relative; width: 210mm; height: 297mm; overflow: hidden; page-break-after: always }"
           ".pg:last-child { page-break-after: auto }"
           f".kp-foot {{ position: absolute; left: 18mm; right: 18mm; top: {FOOT_TOP_PT:.2f}pt; box-sizing: border-box;"
           " border-top: .25mm solid #CFE3CB; padding: 2.5mm 0 0; font: 600 8pt/normal Poppins, sans-serif;"
           " color: #0B6623; display: flex; justify-content: space-between; align-items: center }"
           ".kp-foot .pn { font-size: 9pt }")
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{FONT_CSS}{css}</style></head>"
            f"<body>{pages}</body></html>")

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
                 display_header_footer=False)  # footer is overlaid after merging, see overlay_footer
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


def overlay_footer(merged, out):
    """Draw the Poppins footer onto each page of the merged PDF (Playwright footerTemplate cannot load webfonts)."""
    doc = pdfium.PdfDocument(str(merged))
    foot_html = TMP / "footer.html"
    foot_html.write_text(footer_html(len(doc)), encoding="utf-8")
    foot_pdf = TMP / "footer.pdf"
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(foot_html.as_uri())
        page.evaluate("document.fonts.ready.then(() => true)")
        page.pdf(path=str(foot_pdf), prefer_css_page_size=True, print_background=True,
                 display_header_footer=False)
        b.close()
    foot = pdfium.PdfDocument(str(foot_pdf))
    assert len(foot) == len(doc), (len(foot), len(doc))
    for i in range(len(doc)):
        xobj = foot.page_as_xobject(i, doc)
        pg = doc[i]
        pg.insert_obj(xobj.as_pageobject())
        pg.gen_content()
    doc.save(str(out))


def find_pages(pdf_path):
    """Page number (1-based, cover = 1) where each section heading starts."""
    pdf = pdfium.PdfDocument(str(pdf_path))
    texts = [' '.join(pdf[i].get_textpage().get_text_range().split()) for i in range(len(pdf))]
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
        final = TMP / "final.pdf"
        overlay_footer(merged, final)
        shutil.copy(final, OUT)
        print("wrote", OUT)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
