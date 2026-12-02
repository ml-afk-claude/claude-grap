# KickoffPlate v3 design spec (visual only, zero text changes)

Skills applied: impeccable (Read mode, restraint, craft floor), taste-skill (kill template tells: identical rounded cards, uniform green slabs, icon-in-every-row, centred everything), ui-ux-pro-max (type pairing Poppins/Montserrat kept, 4.5:1 contrast, semantic tokens, 8-step spacing). Web-only motion/hover ignored.

## 1. Critique of v2 (why it looks templated)
- Every page opens with the same full-width green slab + icon + title: loud, identical, no hierarchy between "chapter" and "page". It costs 30mm of ink per page and says nothing.
- One component (white rounded card, 3mm radius, green top/left bar) is used for everything: stat cards, shop cards, panels, TOC, quick checklist. No scale contrast.
- Tables are the default look (solid green header, zebra, rounded box) on 5 of 14 pages (4, 5, 6, 7, 8, 13, 14); they read like a spreadsheet export.
- Body copy is one size/weight everywhere; no lead paragraphs, no pull-quotes, so key lines ("You can help most with planning, not with rules.") look like captions.
- Icons appear in every table row, every list item and every card: decoration, not wayfinding.
- Per page: p2 Contents card + steps + Important + green glance block = four unrelated boxes. p3 wall of text (bold lead-ins only). p4 stat cards with lime top-bars look like a SaaS dashboard. p5 timeline floats in a white box above 40% blank page. p6/p8 stacked identical tables. p7 table with 25% blank at bottom. p9 short cards (Carbs, Extras) leave dead white space. p11 list floats top-left, bottom 30% empty. p12 one giant card, loosely spaced. p13 strip of 7 pastel pills is the only graphic. p14 cramped but correct.
- Footer is 8pt left/right text only; no folio design; no brand presence inside the book. Cover is centred and flat (faint hex pattern only).

## 2. Direction: "Matchday programme"
Think football programme / sports-magazine, not app. Left-aligned, big quiet numerals, hairline rules, white space chosen not leftover. Colour is mostly paper (#F8FAF5) and dark green ink; fills used once per page as the hero. Hexagon + pitch line are the only ornaments. Content order, wording and page count (14) unchanged.

## 3. Tokens
Colours (all within brand; added tints/shades of the brand greens/amber):
- `--ink #111827` text; `--ink-2 #4B5563` secondary (7:1 on paper, use for captions/table meta, never below 9pt).
- `--g #0B6623` main; `--g-dark #08481A` (cover/glance gradient end, large fills only); `--g-accent #22C55E` fills/icons/ornament only, never text.
- Tints: `--g-50 #F1F7EE` panel on paper; `--g-100 #E4EFDF` opener ground; `--g-200 #CFE3CB` large numerals/hairline-strong; `--g-300 #B6D3B1` rules; `--hair #D5E2D0` hairlines (0.25mm).
- Paper `#F8FAF5`; card `#FFFFFF`. Amber: `--amb #FBBF24` (rule/fill), `--amb-50 #FFF6D6` (Important ground), `--amb-ink #7A5400` (label text on amber-50, 6.6:1).
- Ratio: ~70% paper, 20% white, 8% green tints, 2% solid green/amber per page.
Fonts (unchanged files): Poppins 600/700 for headings, numerals, labels; Montserrat 400/500/600 body.
Spacing scale (mm): 1, 2, 3, 4, 6, 8, 12, 16. Vertical rhythm: body line = 5.6mm; block gaps are multiples of 2mm.
Radius: 0 for tables/rules, 2mm for cards/callouts (single value). No radius + border together: use `box-shadow: inset 0 0 0 .3mm var(--hair)`.

## 4. Grid and page
- `@page { size:A4; margin:20mm 18mm 20mm; background:#F8FAF5 }`. Content width 174mm, 12 cols, gutter 5mm (col = 11.5mm). Two-column layouts = 6+6 cols (84.5mm each). Asymmetric = 4+8 (numeral rail + text).
- Footer zone 20mm: keep Playwright footer template; redesign (section 5.2). No running header (can't be per-section in a static template); continuation pages carry an in-flow mini-header (5.1).
- Named page for printables: `.sec.print { page: print }` + `@page print { background:#fff }` so p10, p11, p14 print on white paper, no tint flood. If named pages are not honoured by the PDF output, fall back to `body.print`-free white cards (cards are already white).

## 5. Type scale (pt / line-height / tracking)
| Role | Font | Size | LH | Track | Colour |
|---|---|---|---|---|---|
| Opener h2 | Poppins 700 | 27 | 1.08 | -0.01em | --g |
| Opener numeral | Poppins 700 | 64 | 0.8 | -0.04em | --g-200 |
| Lead / pull-quote | Poppins 600 | 14 | 1.4 | -0.005em | --ink (quote mark + rule --g-accent) |
| h3 | Poppins 600 | 13 | 1.25 | 0 | --g; preceded by 10mm x .8mm --g-accent rule, 3mm above |
| Eyebrow / table head / callout label | Poppins 600 | 9 | 1.2 | .12em, uppercase | --g (--amb-ink on amber) |
| Body | Montserrat 400 | 10.5 | 1.55 | 0 | --ink |
| Body bold lead-in | Montserrat 600 | 10.5 | | | --g |
| Table text | Montserrat 400 | 10 | 1.4 | | --ink |
| Big stat numeral | Poppins 700 | 30 | 1 | -0.02em | --g |
| Footer | Poppins 600 | 8 | | | --g |
No text below 9pt other than footer (decorative numerals excepted). Italic notes ("Example for a 15:00 kick-off.") = Montserrat italic 10pt --ink-2.
Lead rule: the first existing sentence of a section, where it stands alone, becomes the lead (12.5-14pt). Pull-quotes are only these existing lines: p4 "Carbohydrates are your main fuel. Eat your big meal early enough to feel light at kick-off."; p7 "You do not need one specific food. Swap within the same job."; p12 "You can help most with planning, not with rules."; p2 "Know what to eat and when, from the night before your match until you recover."

## 6. Components (CSS-level)
### 6.1 Section opener (replaces `.band`)
Full-bleed tinted header, same total height as the old band+gap (49mm from page top) so pagination is unchanged.
```
.opener{margin:-20mm -18mm 9mm; height:40mm; padding:0 18mm 7mm; background:var(--g-100);
  box-shadow:inset 0 -2.4mm 0 var(--g); position:relative; overflow:hidden;
  display:flex; align-items:flex-end; gap:6mm; break-after:avoid}
.opener .num{font:700 64pt/.8 Poppins; letter-spacing:-.04em; color:var(--g-200); width:34mm}
.opener h2{font:700 27pt/1.08 Poppins; color:var(--g); margin:0 0 1mm; flex:1}
.opener .hex{position:absolute; right:-12mm; top:-8mm; width:62mm; opacity:1}  /* outline hexagon, stroke #0B6623 at 12% via stroke-opacity, 1.2mm stroke */
.opener .ic-hex{width:15mm; flex:none}  /* solid #0B6623 hexagon with the section Lucide icon in white, 8mm */
```
Number = 2-digit section index from `SECTIONS` order ("01"…"12"); numerals only, no new words. "Bonus: weekly training schedule" fits at 27pt on one line (h2 width ~ 123mm); if it wraps, drop that opener to 23pt.
Overlap rule: the 2.4mm green ground bar is an inset shadow (no separate element) so no seam. Hex ornament sits behind text (z-index 0), clipped by overflow.
Continuation pages (p5): in-flow `.mini` = 5mm hex + section name, Poppins 600 11pt --g, hairline below (existing words only: "Matchday timeline").
### 6.2 Footer (Playwright template)
Hairline top (`border-top:.25mm solid #CFE3CB`, template CSS is its own context so border is fine), padding 0 18mm: left = 4mm inline-SVG hexagon + "KickoffPlate" (Poppins 600 8pt --g); right = page number Poppins 600 9pt --g. Template cannot load @font-face: embed hex as inline svg; font falls back as v2 does.
### 6.3 Contents (p2)
No card. 2 columns, 6 rows, each row: page number Poppins 700 16pt --g (left, 12mm wide), title Montserrat 500 10.5pt, bottom hairline .25mm --hair, row height 11mm. No dotted leaders. Heading "Contents" is an eyebrow (9pt caps) with the green rule above.
### 6.4 Lead + steps
Lead (5.0 pull-quote style) then ordered steps as a 1-col list where the numerals are 7mm hexagons (inline svg bg, --g fill, white Poppins 700 9pt), text beside; hairline between items.
### 6.5 Callouts
- Tip: `background:#fff; box-shadow:inset 1mm 0 0 var(--g-accent); border-radius:0 2mm 2mm 0` is a border+radius combo risk: use no radius, padding 4mm 5mm 4mm 7mm. Label = eyebrow 9pt caps --g; icon 6mm --g. Body 10.5pt.
- Important: `background:var(--amb-50); box-shadow:inset 0 0 0 .4mm var(--amb); border-radius:2mm; padding:4.5mm 5.5mm`; 7mm amber disc (`--amb`) with dark icon (--ink); label eyebrow in `--amb-ink`. Only Important may use amber (plus Match day chip, p13).
### 6.6 Panels (p3 rest days)
`background:var(--g-50)` no shadow bar; header = hex icon + h3; bullets as 2 columns? No: keep single column (text length), bullet = 1.6mm --g-accent square (CSS `li::marker` replaced by `::before`, absolutely positioned), li gap 2mm. Panel radius 2mm, padding 6mm.
### 6.7 Stat cards (p4)
One horizontal strip, not 3 cards: 3 columns separated by .25mm --g-300 vertical hairlines (inset shadow), top and bottom hairline .5mm --g. Per cell: numeral 30pt --g, label 10pt --ink-2, small 6mm --g icon top-left. No card background, no coloured top bar. Padding 5mm 0 5mm 5mm.
### 6.8 Tables (all)
Open editorial table: no outer box, no radius, no zebra.
```
th{background:none; color:var(--g); font:600 9pt Poppins; text-transform:uppercase; letter-spacing:.12em;
   padding:2mm 3mm 2.5mm; box-shadow:inset 0 -.5mm 0 var(--g); text-align:left}
td{padding:3mm 3mm; box-shadow:inset 0 -.25mm 0 var(--hair); vertical-align:top}
td:first-child{font:600 10pt Poppins; color:var(--g)}   /* row label in green: time/meal/day */
tr:last-child td{box-shadow:inset 0 -.5mm 0 var(--g-300)}
```
Table-heavy pages get one tint field behind the first column only where it helps scanning (p8): `td:first-child{background:var(--g-50)}` (overlap 0.5px: `box-shadow:.5px 0 0 var(--g-50)`). Row icons: keep only on p7, p8, p13 (labels), shrink to 5mm, colour --g; drop from nowhere else.
### 6.9 Swap list (p7): table -> 2x4 card grid
`.swap{display:grid; grid-template-columns:1fr 1fr; gap:5mm}`; card: white, radius 2mm, `inset 0 0 0 .3mm var(--hair)`, padding 4.5mm; head = 8mm hex icon + label (Poppins 600 11pt --g); body = "Try instead" text 10pt. Same words, same order (row-major). Needs html transform from the `<table>` in build_pdf.py.
### 6.10 Timeline (p5 hero)
No white box. Horizontal rail 1.2mm `--g-accent` at y of node centres, 5 nodes = 18mm solid `--g` hexagons (clip-path polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%)) with white 9mm icons; label under each Poppins 600 10pt, centred, width 32mm; the 5 times also get a hairline tick. Section padding 8mm 0. Optional: node 3 ("60 to 90 minutes before") no special treatment (no new emphasis).
### 6.11 Glance strip (p2 bottom)
Full-width block kept (the one solid fill on p2): gradient `linear-gradient(135deg,#0B6623,#08481A)`, radius 2mm, padding 7mm 6mm; heading eyebrow 9pt caps white (not 13pt centred); 5 columns left-aligned? Keep centred icons but separate with .25mm rgba(255,255,255,.25) vertical lines; centre-circle line ornament (pitch, 1px white 12%) cropped at right. Text white, min 10pt.
### 6.12 Shopping cards (p9, p10)
White card, radius 2mm, `inset 0 0 0 .3mm var(--hair)`, no coloured top bar. Header: 9mm hex icon (solid --g, white glyph) + h3 12pt, hairline under. Items: 6mm tick box + 5mm icon (p9) + Montserrat 10.5, hairline between. Equal-height cards per row (grid default stretch); short cards (Carbs, Extras) get a faint hexagon ornament bottom-right (`--g-50`, 30mm) as intentional filler, no text. p10 fill lines `.25mm #6B7280`, 7mm pitch; "Week of / Match day" labels = eyebrow style, lines same.
### 6.13 Ticks and lines
`.tick{width:6mm;height:6mm;background:#fff;box-shadow:inset 0 0 0 .5mm var(--g);border-radius:1.2mm}` (no border). Checklist p11 boxes 8mm; planner 5.5mm. Fill lines `.25mm` --ink-2.
### 6.14 Checklist (p11, print)
Three stations on a vertical rail: rail `.5mm var(--g-300)` at x=5mm; each group header = 10mm solid --g hexagon with white icon sitting on the rail + h3 14pt; rows: 8mm tick + 12pt text, row pitch 14mm, hairline between, row text indented 16mm. No fills beyond the three hexagons. Spacing chosen so list ends ~245mm (page used to bottom 85%).
### 6.15 Parents checklist (p12)
Pull-quote lead, then white card with 6 rows pitch 20mm: 8mm tick, 11mm `--g-50` hexagon holding 6mm --g icon, text 12pt; hairline between rows. Card padding 6mm 7mm. Quote mark: large Poppins 700 48pt `--g-200` “ behind lead (glyph only, no new words; it is typographic punctuation, if owner objects, omit and keep the 1.2mm --g-accent left rule).
### 6.16 Week strip (p13)
7 equal blocks, radius 2mm, 22mm high; day label Poppins 700 11pt, activity 10pt; fills: rest `--g-100`, train `--g`, strength `--g-accent` (text --ink), ball `#BFE9CB`, match `--amb` (text --ink). Place above the table as the page hero (moves block order only, within the section's own page; text unchanged). If moving is not allowed by builder, leave after the table.
### 6.17 Planner (p14, print)
Table per 6.8 with header row on `--g-50` only (light), day names Poppins 600 10pt --g; zebra none; checkbox 5.5mm; fill lines per 6.13; group labels eyebrow. Layout unchanged, one page.

## 7. Decorative system
- Hexagon: the logo's regular pointy-top hex, `viewBox 0 0 100 115.47`, points `50,0 100,28.87 100,86.6 50,115.47 0,86.6 0,28.87`. Own vector (not the logo bitmap). Uses: opener outline (6.1), solid icon holders, step numerals, footer mark, card watermark. Max 3 distinct hex uses visible per page; never behind body text.
- Pitch lines: 0.3mm lines, centre circle (Ø 40mm) + halfway line, white 10% on green, `--g-300` 40% on paper. Used: cover, glance strip, p5 bottom-right (cropped at page edge, 60mm, behind nothing). Not on print pages.
- All ornaments are inline SVG/CSS, `pointer-events` irrelevant, `print-color-adjust:exact` kept. No photos, no third-party marks.

## 8. Cover (cover.html)
Left-aligned, bottom-weighted. Same gradient (#0B6623 -> #08481A, 160deg). Logo (white png) 38mm at x=22mm,y=28mm. Oversized hexagon outline (stroke white 14%, 1.2mm) 190mm, centred at right edge, cropped. Pitch halfway line at 62% height full-bleed white 10%, centre circle Ø 70mm centred on the title block, 8%. Title "KickoffPlate" Poppins 700 58pt at x=22mm y=150mm, "Matchday System" Poppins 600 22pt (tracking .02em, #BFE9CB), amber bar 24mm x 1.6mm, tagline Montserrat 500 13pt white 85% max 110mm wide. Footer line Montserrat 500 9pt tracking .16em white 70% at y=277mm. Keep all existing text.

## 9. Page-by-page
- p2 Start here: hero = opener + pull-quote lead. Order unchanged: Contents (6.3), lead, steps (6.4), Important (6.5), glance strip (6.11). Whitespace: 12mm above glance.
- p3 Theory: six ideas as hex-numbered list (6.4 style, numerals 1-6, hairlines); bold lead-ins stay --g. Rest-days panel (6.6). Tight page: set body 10pt/1.5 and li gap 1.5mm on this page only (`.sec.dense`) if >1 page.
- p4 Timeline: lead pull-quote, stat strip (6.7) as hero, open table (6.8), Tip (6.5).
- p5 Timeline cont.: mini-header, timeline (6.10) as hero with 12mm air, afternoon table. Bottom-right pitch ornament fills the white.
- p6 Early/evening: two tables with h3 + rule; Tip between; table first column green times; Evening h3 gets 10mm extra top margin.
- p7 Swap: pull-quote lead, 2x4 cards (6.9), Important at the bottom. Fills the page naturally.
- p8 Menus: densest page; open tables, first-column tint (6.8), icons 5mm; h3 "Example days" with rule. Padding trimmed so it still fits one page.
- p9 Shopping list: cards (6.12) as hero; watermarks in short cards.
- p10 Weekly shopping list (print): same cards, lines, white page, no ornaments but hex icons; one page.
- p11 Checklist (print): rail checklist (6.14); light opener only.
- p12 Parents: pull-quote + card (6.15).
- p13 Bonus: week strip hero (6.16), table, 3 bullets with square bullets (6.6 bullet).
- p14 Planner (print): 6.17; all existing lines/boxes retained; opener height unchanged so no overflow (v2 had ~15mm spare).

## 10. Print constraints (all must pass)
A4, 14 pages exactly; p10, p11, p14 single page, white paper via named page, solid fills only in opener (light tint --g-100 + 2.4mm bar; same on every page, acceptable) and 3 hex icons; nothing below 9pt except footer; accent green only for fills, icons, rules, never text; `-webkit-print-color-adjust:exact; print-color-adjust:exact` on html and `*`; no border+radius combos (inset shadows); adjacent fills overlap .5px; `break-inside:avoid` on cards/rows/callouts; headings `break-after:avoid`; orphans/widows 3.

## 11. Implementation checklist (builder, in order; rebuild after each, check page count = 14)
1. Copy v2 to `build_pdf_v3.py`; add token CSS vars (section 3) to `BASE_CSS`; keep v2 output name changed to `..._v3_DRAFT.pdf`. Verify: PDF still builds, 14 pages.
2. Margins: `@page margin:20mm 18mm 20mm` (was 22 bottom); footer template per 6.2. Verify: folio shows on p2-14, TOC numbers still stable.
3. Replace `band()` with opener (6.1): add `num` from `SECTIONS.index+1` zero-padded, hex svg helper. Verify p2-14 header equals 49mm tall, page 3 and 8 still fit.
4. Type scale (section 5): body, h3 with rule, eyebrow class, lead class applied to first `<p>` of sections listed in section 5 (add `class="lead"` via regex on those exact sentences).
5. Tables (6.8): replace table CSS; remove zebra/header fill; verify p4, p6, p8, p13, p14 still one page each (p8, p14 tight).
6. Callouts (6.5) and panel (6.6).
7. Stat strip (6.7) and TOC (6.3) and steps (6.4).
8. Timeline (6.10) + `.mini` header on p5; add pitch ornament SVG to p5.
9. Swap list: transform table rows to cards (6.9); icons from `SWAP_ICONS`.
10. Shopping cards (6.12) and tick/line styles (6.13). Verify p9, p10 one page each.
11. Checklist rail (6.14), parents card (6.15), week strip (6.16), planner (6.17). Verify p11, p14 each exactly one page.
12. Glance strip (6.11); `@page print` named page: `.sec.print{page:print}` on Weekly shopping list, Matchday checklist, Weekly planner.
13. Cover per section 8 (edit `cover.html` only: CSS/SVG, no text).
14. QA: render PNGs p01-p14 to `preview/v3/`; check against section 10 list; text diff test: extract text of v2 and v3 PDFs, compare word multisets (only numerals "01"-"12" and quote glyphs may differ); fix and finish.
