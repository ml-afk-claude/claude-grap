"""Build a white, transparent version of the KickoffPlate logo from the traced SVG.

Output:
  product/assets/logo_white.svg  the solid green paths recoloured white, tile and
                                 tints dropped (vector, no tile)
  product/assets/logo_white.png  2000 px wide, transparent. Made from a render of the
                                 original SVG: green coverage per pixel, softened and
                                 re-thresholded so the traced tint bands become one smooth edge.

shortcut: edge softening is a Gaussian blur plus sigmoid, not a true vector trace;
          upgrade with a proper vectoriser if the logo ever needs print at poster size.
"""
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "KickoffPlate_logo.svg"
OUT_SVG = HERE / "assets" / "logo_white.svg"
OUT_PNG = HERE / "assets" / "logo_white.png"
RENDER_PX = 2000
CANVAS = 1024
GREEN_R = 11                 # red channel of the logo green #0B6623
MARK_WINDOW = (240, 784)     # the mark spans about 286..764 on the 1024 canvas
SOLID_MAX_R = 0x60           # SVG keeps only the solid green paths (no tints)
BLUR_PX = 1.4                # softening before the threshold, in output pixels
SHARPNESS = 6.0              # steepness of the threshold: higher = harder edge


def in_window(d: str) -> bool:
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]
    xs, ys = nums[0::2], nums[1::2]
    lo, hi = MARK_WINDOW
    return not (max(xs) < lo or min(xs) > hi or max(ys) < lo or min(ys) > hi)


def write_svg(svg_text: str) -> None:
    def fix(m: re.Match) -> str:
        tag = m.group(0)
        fill = re.search(r'fill="#([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})"', tag)
        if not fill:
            return tag
        d = re.search(r' d="([^"]*)"', tag).group(1)
        if int(fill.group(1), 16) > SOLID_MAX_R or not in_window(d):
            return ""
        return tag.replace(fill.group(0), 'fill="#FFFFFF"')

    svg = re.sub(r"<path\b[^>]*>(?:</path>)?", fix, svg_text)
    OUT_SVG.write_text(svg, encoding="utf-8")
    print(f"svg paths kept: {svg.count('<path')}")


def render_original_on_white(tmp: Path) -> Image.Image:
    shot = tmp / "_orig_on_white.png"
    html = tmp / "_orig_wrapper.html"
    html.write_text(
        "<!doctype html><html><body style='margin:0;background:#fff'>"
        f"<img src='{SRC.as_uri()}' style='display:block;width:{RENDER_PX}px;height:{RENDER_PX}px'>"
        "</body></html>",
        encoding="utf-8",
    )
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": RENDER_PX, "height": RENDER_PX})
        page.goto(html.as_uri(), wait_until="load")
        page.evaluate("Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => i.onload = r)))")
        page.screenshot(path=str(shot), clip={"x": 0, "y": 0, "width": RENDER_PX, "height": RENDER_PX})
        browser.close()
    img = Image.open(shot).convert("RGB")
    html.unlink()
    shot.unlink()
    return img


def write_png(img: Image.Image) -> None:
    # Green coverage per pixel: white = 0, logo green = 255.
    red = img.getchannel("R")
    cover = red.point(lambda v: max(0, min(255, round((255 - v) * 255 / (255 - GREEN_R)))))
    soft = cover.filter(ImageFilter.GaussianBlur(BLUR_PX))
    alpha = soft.point(lambda v: max(0, min(255, round((v - 128) * SHARPNESS + 128))))

    scale = RENDER_PX / CANVAS
    lo, hi = (round(v * scale) for v in MARK_WINDOW)
    window = Image.new("L", img.size, 0)
    ImageDraw.Draw(window).rectangle([lo, lo, hi, hi], fill=255)
    alpha = ImageChops.multiply(alpha, window)

    out = Image.new("RGBA", img.size, (255, 255, 255, 0))
    out.putalpha(alpha)
    out.save(OUT_PNG, optimize=True)
    print(f"png: {OUT_PNG}")


def main() -> None:
    write_svg(SRC.read_text(encoding="utf-8"))
    tmp = OUT_SVG.parent
    write_png(render_original_on_white(tmp))


if __name__ == "__main__":
    main()
