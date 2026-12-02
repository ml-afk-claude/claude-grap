"""Render every page of a PDF to PNG (about 100 dpi) for visual checks.

Usage: python product/preview_pdf.py <pdf> [outdir]
Default outdir: product/preview/v2/ (named p01.png, p02.png, ...).
"""
import os
import sys

import pypdfium2 as pdfium

DPI = 100


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__.strip())
    pdf_path = sys.argv[1]
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "preview", "v2")
    os.makedirs(outdir, exist_ok=True)

    pdf = pdfium.PdfDocument(pdf_path)
    count = len(pdf)
    for i in range(count):
        page = pdf[i]
        img = page.render(scale=DPI / 72).to_pil()
        name = os.path.join(outdir, f"p{i + 1:02d}.png")
        img.save(name)
        print(name, img.size)
    print(f"{count} pages rendered to {outdir}")


if __name__ == "__main__":
    main()
