# -*- coding: utf-8 -*-
"""
Render every Edexcel question-paper + mark-scheme slice PDF to PNG(s) so they can
be embedded in the web page as <img> (no PDF plugin needed).

Multi-page slices produce one PNG per page: {base}_p0.png, {base}_p1.png, ...

Usage:
    python edexcel_to_png.py
"""
import glob
import os

import pymupdf

SLICE_DIRS = ["edexcel-slices", "edexcel-ms"]
OUT_DIR = "edexcel-png"
DPI = 130


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    count = 0
    for d in SLICE_DIRS:
        for pdf in sorted(glob.glob(os.path.join(d, "*.pdf"))):
            base = os.path.splitext(os.path.basename(pdf))[0]
            doc = pymupdf.open(pdf)
            for pi in range(len(doc)):
                png = os.path.join(OUT_DIR, f"{base}_p{pi}.png")
                if os.path.exists(png):
                    continue
                pix = doc[pi].get_pixmap(dpi=DPI)
                pix.save(png)
                count += 1
            doc.close()
    print(f"Converted {count} page images at {DPI} dpi -> {OUT_DIR}/")


if __name__ == "__main__":
    main()
