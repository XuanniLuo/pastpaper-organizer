# -*- coding: utf-8 -*-
"""
Convert all Physics Bowl question + solution slice PDFs to PNG images so they
can be embedded in the web page as <img> (no PDF plugin needed).

Output: physicsbowl-png/PB{year}_Q{NN}.png and physicsbowl-png/PB{year}_S{NN}.png

Usage:
    python convert_pb_to_png.py
"""
import glob
import os

import pymupdf

SLICE_DIRS = ["physicsbowl-slices", "physicsbowl-solutions"]
OUT_DIR = "physicsbowl-png"
DPI = 130


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    count = 0
    for d in SLICE_DIRS:
        for pdf in sorted(glob.glob(os.path.join(d, "PB*.pdf"))):
            base = os.path.splitext(os.path.basename(pdf))[0]
            png = os.path.join(OUT_DIR, base + ".png")
            if os.path.exists(png):
                continue  # already converted
            doc = pymupdf.open(pdf)
            pix = doc[0].get_pixmap(dpi=DPI)
            pix.save(png)
            doc.close()
            count += 1
    print(f"Converted {count} PDFs to PNG at {DPI} dpi -> {OUT_DIR}/")


if __name__ == "__main__":
    main()
