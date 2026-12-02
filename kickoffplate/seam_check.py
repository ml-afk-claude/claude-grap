"""Render PDF pages with pypdfium2 and pdf.js (Chromium) and look for light seams inside green areas.

Usage: python product/seam_check.py [pdf] [--pages 1,2,3] [--scales 4.1667,1.0,1.3333]
Output: product/preview/seams/<renderer>_<scale>_pNN.png, plus crops of every hit in
product/preview/seams/crops/ and a short report on stdout.

A seam is a run of 1 to 3 non-green pixels with green on both sides, repeated along at
least MINLEN_MM in a straight line (vertical or horizontal). Text strokes and icons are
mostly shorter; at low zoom some glyph strokes still match, check the crops by eye.
"""
import argparse
import base64
import re
import sys
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
PDF_DEFAULT = HERE / "KickoffPlate_Matchday_System_v2_DRAFT.pdf"
OUT = HERE / "preview" / "seams"
CROPS = OUT / "crops"
PDFJS = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4/build/pdf.min.mjs"
PDFJS_WORKER = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4/build/pdf.worker.min.mjs"
GREEN = (0x0B, 0x66, 0x23)
TOL = 40
MINLEN_MM = 7  # a seam must run at least this long; shorter strokes are glyphs and icons


def green_mask(img):
    """255 where the pixel is green (#0B6623 within TOL per channel), else 0."""
    bands = []
    for ch, target in zip(img.split()[:3], GREEN):
        lo, hi = max(0, target - TOL), min(255, target + TOL)
        bands.append(ch.point(lambda v, lo=lo, hi=hi: 255 if lo <= v <= hi else 0))
    return ImageChops.multiply(ImageChops.multiply(bands[0], bands[1]), bands[2])


def runs(mask, minlen):
    """Vertical light lines: gaps of 1-3 non-green px between green px, stacked over minlen rows."""
    w, h = mask.size
    data = mask.tobytes()
    gap = re.compile(rb"\xff(\x00{1,3})(?=\xff)")
    active = {}  # x0 -> [y_start, y_last, x0, x1]
    found = []
    for y in range(h):
        row = data[y * w:(y + 1) * w]
        seen = []
        for m in gap.finditer(row):
            seen.append((m.start() + 1, m.end() - 1))
        new_active = {}
        for x0, x1 in seen:
            key = None
            for k in (x0 - 1, x0, x0 + 1):
                if k in active and active[k][1] == y - 1:
                    key = k
                    break
            if key is None:
                new_active[x0] = [y, y, x0, x1]
            else:
                rec = active.pop(key)
                rec[1] = y
                new_active[x0] = rec
        for rec in active.values():
            if rec[1] - rec[0] + 1 >= minlen:
                found.append(tuple(rec))
        active = new_active
    for rec in active.values():
        if rec[1] - rec[0] + 1 >= minlen:
            found.append(tuple(rec))
    return found  # (y_start, y_end, x0, x1) for vertical lines


def find_seams(img, scale):
    minlen = max(4, round(MINLEN_MM / 25.4 * 72 * scale))  # pixels at this render scale
    mask = green_mask(img)
    hits = []
    for y0, y1, x0, x1 in runs(mask, minlen):
        hits.append(("vertical", x0, y0, x1 + 1, y1 + 1))
    tmask = mask.transpose(Image.Transpose.TRANSPOSE)
    for x0, x1, y0, y1 in runs(tmask, minlen):
        hits.append(("horizontal", x0, y0, x1 + 1, y1 + 1))
    return hits


def pdfium_renders(pdf_path, pages, scales):
    pdf = pdfium.PdfDocument(str(pdf_path))
    for s in scales:
        for p in pages:
            img = pdf[p - 1].render(scale=s).to_pil().convert("RGB")
            yield "pdfium", s, p, img


def pdfjs_renders(pdf_path, pages, scales):
    from playwright.sync_api import sync_playwright
    b64 = base64.b64encode(Path(pdf_path).read_bytes()).decode("ascii")
    import io
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content("<!doctype html><html><body></body></html>")
        page.evaluate(
            """async ({b64, mod, worker}) => {
                const lib = await import(mod);
                const src = await (await fetch(worker)).text();
                lib.GlobalWorkerOptions.workerSrc = URL.createObjectURL(new Blob([src], {type: 'text/javascript'}));
                const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
                window.__pdfjs = lib;
                window.__doc = await lib.getDocument({data: bin}).promise;
                return window.__doc.numPages;
            }""",
            {"b64": b64, "mod": PDFJS, "worker": PDFJS_WORKER},
        )
        for s in scales:
            for p in pages:
                url = page.evaluate(
                    """async ({p, s}) => {
                        const pg = await window.__doc.getPage(p);
                        const vp = pg.getViewport({scale: s});
                        const cv = document.createElement('canvas');
                        cv.width = Math.floor(vp.width); cv.height = Math.floor(vp.height);
                        await pg.render({canvasContext: cv.getContext('2d'), viewport: vp}).promise;
                        return cv.toDataURL('image/png');
                    }""",
                    {"p": p, "s": s},
                )
                raw = base64.b64decode(url.split(",", 1)[1])
                yield "pdfjs", s, p, Image.open(io.BytesIO(raw)).convert("RGB")
        browser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?", default=str(PDF_DEFAULT))
    ap.add_argument("--pages", default="")
    ap.add_argument("--scales", default="4.1667,1.0,1.3333")
    ap.add_argument("--renderers", default="pdfium,pdfjs")
    ap.add_argument("--no-crops", action="store_true")
    args = ap.parse_args()

    n = len(pdfium.PdfDocument(args.pdf))
    pages = [int(x) for x in args.pages.split(",")] if args.pages else list(range(1, n + 1))
    scales = [float(x) for x in args.scales.split(",")]
    renderers = args.renderers.split(",")
    OUT.mkdir(parents=True, exist_ok=True)
    CROPS.mkdir(parents=True, exist_ok=True)

    gens = []
    if "pdfium" in renderers:
        gens.append(pdfium_renders(args.pdf, pages, scales))
    if "pdfjs" in renderers:
        gens.append(pdfjs_renders(args.pdf, pages, scales))

    summary = {}
    for gen in gens:
        for renderer, s, p, img in gen:
            tag = f"{renderer}_{s:.2f}_p{p:02d}"
            img.save(OUT / f"{tag}.png")
            hits = find_seams(img, s)
            summary.setdefault((renderer, f"{s:.2f}"), {})[p] = len(hits)
            if hits and not args.no_crops:
                for k, (kind, x0, y0, x1, y1) in enumerate(hits[:12]):
                    box = (max(0, x0 - 40), max(0, y0 - 40), min(img.width, x1 + 40), min(img.height, y1 + 40))
                    img.crop(box).save(CROPS / f"{tag}_hit{k + 1}_{kind}.png")
            if hits:
                print(f"{renderer} zoom {s:.2f} page {p:02d}: {len(hits)} hit(s), first: " +
                      "; ".join(f"{k} x={a} y={b}" for k, a, b, _, _ in hits[:4]), flush=True)
    print("\nSUMMARY hits per renderer/zoom (pages with hits):")
    for key, per_page in summary.items():
        bad = {p: c for p, c in per_page.items() if c}
        print(key, "total", sum(per_page.values()), "pages", bad or "none")


if __name__ == "__main__":
    sys.exit(main())
