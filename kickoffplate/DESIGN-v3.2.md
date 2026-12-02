# KickoffPlate v3.2 design spec delta (visual only, zero text changes)

Delta on `DESIGN-v3.md`. Anything not mentioned stays as in v3.1. Page count 14, words identical.

## 0. Sources used and what each contributed
- **awesome-design-md** (84 files listed; read nike, wired, theverge, oura). Principles only, no brand identity copied:
  - nike: type scale contrast (huge condensed-feel display vs small body, nothing in between), near-monochrome with ONE accent used as signal, 0-radius product cards, tight 8px-grid -> big numerals + square-cornered content, colour discipline.
  - wired: print-magazine logic: serif/sans role split, hairline 1px rules are the ONLY line system, square corners, lead paragraph (19 vs 16 = +19%) before body -> hairline-only tables/rows, lead at 14pt, no soft cards.
  - theverge: mono/caps kickers with wide tracking as wayfinding, display at line-height 0.8-0.9 -> eyebrow kickers on every block, numerals set tight (lh .8).
  - oura: warm paper canvas (not white), earth accent bands used for data/illustration but never for buttons -> keep #F8FAF5 paper, amber only for signal, tint bands as data ground.
- **ui-ux-pro-max search.py** (`--design-system`, `--domain typography`): returned "Vibrant & Block" red/gold + Bebas Neue, Newsreader/Roboto, Bodoni, Playfair. Rejected critically: red palette and swapped fonts violate brand rules; web CTA/hero/hover advice irrelevant to print. Kept: "mono-uppercase tracking-widest for tags/labels" (-> eyebrow 9pt caps .14em), "hero type tracking-tighter leading-0.9" (-> numerals), contrast >= 4.5:1.
- **brand**: palette/fonts locked; green carries identity, amber = warning only; hexagon from logo is the single ornament; white logo only on dark green.
- **design-system**: 3-layer tokens in section 1 (primitive -> semantic -> component); builder must use semantic/component vars, never raw hex in rules.
- **impeccable / taste-skill re-check of v3.1**: still templated: (1) the green opener band repeats identically 12x; (2) numerals "01..12" pale and flat, no scale drama; (3) every block is a hairline-box variant at the same weight; (4) ornaments (p5 pitch arc, p9/p10 hex watermark) look pasted, p10 watermark collides with fill lines; (5) dead whitespace p5 (35%), p7, p12, p13 (30%); (6) step hexes p2/p3 sit low and touch each other; (7) cover is still centred/flat, v3 section 8 never implemented; (8) p13 numeral "11" kerned too tight.
- **design (ui-ux-pro-max:design)**: only brand-consistency/CIP checklists relevant: confirms one logo version per background, clear-space = logo height/2. AI generation skipped.

## 1. Token table (primitive -> semantic -> component). Replace ad-hoc values.
```
:root{
 /* primitive (brand-fixed) */
 --p-green:#0B6623; --p-green-dk:#08481A; --p-lime:#22C55E; --p-paper:#F8FAF5; --p-ink:#111827; --p-amber:#FBBF24;
 --p-g50:#F1F7EE; --p-g100:#E4EFDF; --p-g200:#CFE3CB; --p-g300:#B6D3B1; --p-hair:#D5E2D0; --p-ink2:#4B5563; --p-amb50:#FFF6D6; --p-ambink:#7A5400;
 /* semantic */
 --c-text:var(--p-ink); --c-text-2:var(--p-ink2); --c-heading:var(--p-green);
 --c-surface:var(--p-paper); --c-surface-raised:#fff; --c-surface-tint:var(--p-g50); --c-surface-band:var(--p-g100);
 --c-rule:var(--p-hair); --c-rule-strong:var(--p-green); --c-ornament:var(--p-g200);
 --c-accent-fill:var(--p-lime);   /* fills/rules/icons only, NEVER text */
 --c-signal:var(--p-amber); --c-signal-bg:var(--p-amb50); --c-signal-text:var(--p-ambink);
 /* spacing mm (4mm base) */
 --s1:1mm; --s2:2mm; --s3:3mm; --s4:4mm; --s6:6mm; --s8:8mm; --s12:12mm; --s16:16mm; --s24:24mm;
 /* rule weights */
 --w-hair:.25mm; --w-rule:.5mm; --w-heavy:1.2mm;
 /* type */
 --f-head:Poppins; --f-body:Montserrat;
 --t-display:700 96pt/.8 var(--f-head); --t-h2:700 27pt/1.08 var(--f-head); --t-lead:600 14pt/1.4 var(--f-head);
 --t-h3:600 13pt/1.25 var(--f-head); --t-eyebrow:600 9pt/1.2 var(--f-head); --t-body:400 10.5pt/1.55 var(--f-body);
 --t-stat:700 34pt/1 var(--f-head);
 /* component */
 --tbl-head-rule:inset 0 -.5mm 0 var(--c-rule-strong); --tbl-row-rule:inset 0 -.25mm 0 var(--c-rule);
 --card-ring:inset 0 0 0 .3mm var(--c-rule); --radius-card:0; --radius-chip:1.2mm;
}
```
Radius decision (Wired/Nike principle: square = editorial): cards/callouts/panels go to **radius 0**; only ticks keep 1.2mm. This also removes every radius+shadow seam risk.

## 2. Prioritised changes (max 12, by visual impact)
1. **Opener = poster numeral.** Keep tint band + 2.4mm green bar but make numeral the hero: `.opener .num{font:var(--t-display); font-size:96pt; color:var(--p-g200); width:46mm; letter-spacing:-.05em; margin-bottom:-3mm}`; drop the solid hex icon holder to 11mm and place it right-aligned at the band's right edge (`order:3; margin-left:auto`) so title sits next to numeral. Fixes p13 "11" kerning (use `font-variant-numeric:tabular-nums; letter-spacing:-.02em` for numerals starting with 1 only if clipped). Band height stays 40mm.
2. **Eyebrow kicker above every h3 and block** (Verge/Nike): `.eyebrow{font:var(--t-eyebrow); letter-spacing:.14em; text-transform:uppercase; color:var(--c-heading)}`. Replace the 10x.8mm lime rule above h3 with the same rule but 14mm x 1mm. Existing words only (use the h3 text itself; do not add labels).
3. **Radius 0 everywhere + hairline ring cards** (Wired/Nike). Cards: `background:#fff; box-shadow:var(--card-ring); border-radius:0`. Panels (p3 rest days): `background:var(--c-surface-tint)`, no radius. Callouts: Tip = white + 1.2mm lime left inset shadow `inset 1.2mm 0 0 var(--c-accent-fill)` is one-sided -> forbidden; use a real `border-left:1.2mm solid var(--c-accent-fill)` with radius 0 (allowed: no radius). Important = `--c-signal-bg` + `border:.4mm solid var(--c-signal)` radius 0.
4. **Stat strip p4 gets scale drama**: numeral `--t-stat` 34pt, cells separated by real `border-left:.25mm solid var(--p-g300)` (radius 0), top rule `.5mm var(--c-rule-strong)`, bottom hairline; icon moved to 5mm right-aligned top. Label 10pt `--c-text-2`.
5. **Fix step/numbered lists (p2, p3)**: hexagon 7mm, `align-self:flex-start; margin-top:.4mm`, row `padding:2.5mm 0` and `box-shadow:var(--tbl-row-rule)`; li gap 0 (rules separate). Stops the touching/low-hex look.
6. **Kill pasted ornaments**: remove p5 pitch arc and p9/p10 hex watermarks. Replace by ONE intentional device per page max: see page list. (p10 watermark collided with fill lines.)
7. **p5 hero timeline fills page**: scale nodes to 22mm hexes, rail 1.6mm lime, section padding `14mm 0 16mm`; table row padding `4.5mm 3mm`. Target: table ends at >= 235mm.
8. **Table first column as time-column**: `td:first-child{width:34mm; font:600 10pt var(--f-head); color:var(--c-heading)}`; header eyebrow style; keep v3.1 p8 first-column tint but at `--c-surface-tint` full row-height, radius 0.
9. **Swap list p7 as 2x4 grid of ring cards** (6.9 in v3 was never built). Grid gap 5mm; card padding 4.5mm; label Poppins 600 11pt green, icon 6mm; "Try instead" text 10pt. Row-major order = existing order. Kills dead space.
10. **Week strip p13**: radius 0, equal 24mm tall, day label 11pt/700, activity 9.5pt; move above table as hero (already so). Fill remaining 30% by raising table `td` padding to `4mm 3mm` and bullets to 10.5pt with `margin-top:8mm`; bullet = 1.6mm square lime via `::before`.
11. **Parents p12**: lead 16pt (the only p-level lead page); card padding 8mm; row pitch 22mm; hex holders 12mm `--c-surface-tint`. Card radius 0. Ends ~y 255mm.
12. **Print pages (p10, p11, p14)**: white paper, radius 0 cards, ticks 6mm (`box-shadow:inset 0 0 0 .5mm var(--p-green); border-radius:var(--radius-chip)`), fill lines `.3mm var(--c-text-2)` at 8mm pitch; p10 gets 8 rows instead of 7 per card ONLY if it still fits (it adds blank rows, no text); p11 row pitch 15mm.

## 3. Page-by-page delta
- p2: items 1,2,5; contents numerals 18pt; glance strip radius 0, vertical dividers `border-left:.25mm solid rgba(255,255,255,.3)`; no extra ornament.
- p3: items 3,5; rest-days panel radius 0, bullets square lime.
- p4: items 3,4,8. p5: items 6,7. p6: item 3,8; Evening h3 margin-top 10mm.
- p7: item 9. p8: item 8; keep one page (padding trim only). p9: item 3,6; cards equal height, short cards left blank (no watermark).
- p10/p11/p14: item 12. p12: item 11. p13: items 1 (numeral check),10.

## 4. Cover direction (`product/cover.html`; v3 section 8 still pending, now confirmed by references)
Nike/Verge principle: one oversized display element + tiny quiet metadata, left-aligned, bottom-weighted.
- Background: keep gradient 160deg #0B6623 -> #08481A; remove the full-page hex texture (noise); keep halfway line white 10% at 66% height only.
- Logo (assets/logo_white.png) 36mm at left 22mm, top 26mm (clear-space = 18mm).
- Oversized outline hexagon (own SVG, stroke white 12%, 1.2mm), 200mm, centred on the right edge x=210mm, y=95mm, cropped by page.
- Title "KickoffPlate": Poppins 700 64pt/.9, tracking -.03em, left 22mm, baseline y=190mm. "Matchday System" Poppins 600 22pt, .02em, #BFE9CB, 6mm below.
- Amber bar 24mm x 1.6mm (radius 0 or 0.8mm via background, no border), 8mm below. Subtitle verbatim Montserrat 500 13pt white 88%, max-width 105mm, left aligned, line-height 1.55.
- Bottom: hairline .25mm white 25% at y=268mm, "Digital guide · Version 1" Montserrat 500 9pt tracking .16em white 75%, left 22mm, y=274mm.
- Centre-circle: delete (it collided with the title in v3.1). Re-export `KickoffPlate_cover.png` and `_square.png` (square: logo + title only, same left-aligned logic).

## 5. Constraints (must pass)
14 pages; p10, p11, p14 exactly one page each and white (`page: print`); no text < 9pt except footer; `--c-accent-fill` (#22C55E) never on text; no `border` + `border-radius` together (use radius 0 or inset ring), no one-sided inset box-shadow (use plain border without radius); adjacent fills overlap .5px; `break-inside:avoid` on cards/rows/callouts; headings `break-after:avoid`; footer overlay untouched; `print-color-adjust:exact`; zero word changes (text-diff against v3.1 must show identical word multisets).

## 6. Builder checklist (rebuild after each step; assert 14 pages)
1. Add section 1 tokens to BASE_CSS; map existing ad-hoc colours/spacings to the vars (no visual change yet). 
2. Radius 0 sweep (item 3) incl. callouts as border-left/border variants. Check seam_check.py passes.
3. Opener numeral (item 1) and eyebrow/h3 rule (item 2).
4. Lists/steps (item 5), stat strip (item 4).
5. Tables (item 8), p5 timeline scale (item 7); remove ornaments (item 6).
6. Swap grid (item 9) - HTML transform in build_pdf.py, same word order.
7. p12 (11), p13 (10).
8. Print pages (12); verify each exactly one page.
9. Cover (section 4); re-export PNGs.
10. Render `preview/v3.2/p01..p14.png`, eyeball against section 5, run seam_check.py, run text-diff vs v3.1, save `KickoffPlate_Matchday_System_v3.2_DRAFT.pdf`.
