"""Export the KickoffPlate cover (product/cover.html) to PNG.

Outputs:
  product/KickoffPlate_cover.png          1600 px wide (A4 portrait)
  product/preview/cover_phone.png         400 px wide (phone check)
  product/KickoffPlate_cover_square.png   1080 x 1080, logo + title + series (no accent/subtitle)
"""
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
COVER_HTML = HERE / "cover.html"
OUT_FULL = HERE / "KickoffPlate_cover.png"
OUT_PHONE = HERE / "preview" / "cover_phone.png"
OUT_SQUARE = HERE / "KickoffPlate_cover_square.png"

TARGET_WIDTH = 1600
SQUARE_BOTTOM_PX = 110  # min space under the text block in the 1080 px square
SQUARE_TOP_PX = 40     # min space above the logo in the 1080 px square
CSS_WIDTH = 794   # A4 width at 96 dpi
CSS_HEIGHT = 1123  # A4 height at 96 dpi
SCALE = TARGET_WIDTH / CSS_WIDTH  # ~2.015


def main() -> None:
    OUT_PHONE.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": CSS_WIDTH, "height": CSS_HEIGHT},
            device_scale_factor=SCALE,
        )
        page.goto(COVER_HTML.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.evaluate("Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => i.onload = r)))")

        # Bounding box of the logo + title group, in CSS px.
        box = page.evaluate(
            """() => {
                const top = document.querySelector('.logo').getBoundingClientRect();
                const bot = document.querySelector('.series').getBoundingClientRect();
                return { top: top.top, bottom: bot.bottom };
            }"""
        )

        cover = page.locator("#cover")
        cover.screenshot(path=str(OUT_FULL))
        # Square only: the accent bar and subtitle sit below the series line and cannot fit
        # in a 1600 px square with the required bottom margin, so they are hidden for this crop.
        page.add_style_tag(content=".accent, .subtitle { visibility: hidden }")
        square_src = Image.open(BytesIO(cover.screenshot())).convert("RGB")
        browser.close()

    full = Image.open(OUT_FULL).convert("RGB")
    w, h = full.size
    print(f"full: {w}x{h}")

    # Phone check: downscale to 400 px wide.
    phone_h = round(h * 400 / w)
    full.resize((400, phone_h), Image.LANCZOS).save(OUT_PHONE)

    # Square crop: side = full page width, window moved so logo + title + series keep at least
    # SQUARE_BOTTOM_PX of space under them (in the 1080 px output) and the logo stays inside.
    side = w
    k = 1080 / side                       # output px per full-res px
    text_top = box["top"] * (h / CSS_HEIGHT)
    text_bottom = box["bottom"] * (h / CSS_HEIGHT)
    top = text_bottom + SQUARE_BOTTOM_PX / k - side
    top = min(top, text_top - SQUARE_TOP_PX / k)
    top = int(round(max(0, min(top, h - side))))
    square = square_src.crop((0, top, side, top + side)).resize((1080, 1080), Image.LANCZOS)
    square.save(OUT_SQUARE)

    print(f"phone: {OUT_PHONE}")
    print(f"square crop top={top} side={side} -> {OUT_SQUARE}")


if __name__ == "__main__":
    main()
