#!/usr/bin/env python3
"""
Paste each Section B question's mark scheme into its answer area (blank lines)
of 'with notes 2020 Jan QP.pdf', producing a new PDF.

Section B = questions 11..19 of Edexcel IAL Physics Unit 1 (WPH11) Jan 2020.

Unlike the 2019 Oct run (which reused pre-sliced edexcel-ms/*.pdf), this one
re-slices the mark scheme DIRECTLY from the original 'Edexcel pastpaper/2020
Jan MS.pdf' with explicit per-question crop rectangles, because the existing
2020jan_M*.pdf slices are inaccurate: M11 bleeds Q10's MCQ answer into it, and
M19 is cut off before 'Total for question 19'.

Crop rectangles are (page index 0-based, x0, y0, x1, y1) in the mark-scheme PDF.
The mark scheme is rendered at a uniform scale and flowed top-to-bottom across
the question's dotted answer-line regions (in reading order).
"""
import pymupdf

SRC = "with notes 2020 Jan QP.pdf"
OUT = "with notes 2020 Jan QP (Section B answers).pdf"
MS = "Edexcel pastpaper/2020 Jan MS.pdf"

ZOOM = 3           # render scale (216 dpi), grayscale
COL_X0 = 42.0      # left edge of the QP answer column
MIN_REGION_H = 20.0

# QP page span (1-indexed, inclusive) and mark-scheme crop rectangles for each
# Section B question. MS crop x-range [34, 548] covers the table borders (the
# table content lies in x ~36..545). y-ranges run from just above the
# 'Question Number / Answer / Mark' header to just below 'Total for question N'.
QUESTIONS = {
    11: {'pages': (8, 8),    'ms': [(6, 34, 165, 548, 492)]},
    12: {'pages': (9, 9),    'ms': [(7, 34, 50, 548, 502)]},
    13: {'pages': (10, 11),  'ms': [(8, 34, 50, 548, 568)]},
    14: {'pages': (12, 13),  'ms': [(9, 34, 48, 548, 780)]},
    15: {'pages': (14, 15),  'ms': [(10, 34, 77, 548, 376), (11, 34, 50, 548, 762)]},
    16: {'pages': (16, 17),  'ms': [(12, 34, 50, 548, 808), (13, 34, 50, 548, 470)]},
    17: {'pages': (18, 19),  'ms': [(14, 34, 50, 548, 672)]},
    18: {'pages': (20, 21),  'ms': [(15, 34, 50, 548, 630)]},
    19: {'pages': (22, 23),  'ms': [(16, 34, 50, 548, 796)]},
}


def dotted_regions(page):
    """Return list of (y0, y1) contiguous dotted answer-line regions on a page."""
    rows = []
    for b in page.get_text("blocks"):
        s = b[4].strip()
        if s and set(s) == {"."} and len(s) >= 6:
            rows.append((b[1], b[3]))
    if not rows:
        return []
    rows.sort()
    regions = []
    ry0, ry1 = rows[0]
    for y0, y1 in rows[1:]:
        if y0 - ry1 > 60:  # ~21pt between answer lines; >60pt = a real block break
            regions.append((ry0, ry1))
            ry0, ry1 = y0, y1
        else:
            ry1 = max(ry1, y1)
    regions.append((ry0, ry1))
    return regions


def place_band(qp_page, x, y_target, stack_y0, stack_y1, s, src_regions):
    """Render the stacked mark-scheme y-range [stack_y0, stack_y1) and insert it
    onto qp_page starting at (x, y_target), scaled by s.

    src_regions is a list of (ms_page, x0, y0, x1, y1); they are stacked
    vertically in order to form one continuous image."""
    offset = 0.0
    for (mpg, x0, ry0, x1, ry1) in src_regions:
        rh = ry1 - ry0
        a = max(stack_y0, offset)
        b = min(stack_y1, offset + rh)
        if a < b - 0.5:
            pa = ry0 + (a - offset)
            pb = ry0 + (b - offset)
            clip = pymupdf.Rect(x0, pa, x1, pb)
            pix = mpg.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=clip,
                                 colorspace=pymupdf.csGRAY)
            t_y0 = y_target + (a - stack_y0) * s
            t_h = (b - a) * s
            t_w = (x1 - x0) * s
            rect = pymupdf.Rect(x, t_y0, x + t_w, t_y0 + t_h)
            qp_page.insert_image(rect, pixmap=pix, keep_proportion=True)
        offset += rh


def main():
    src = pymupdf.open(SRC)
    ms = pymupdf.open(MS)
    page_w = src[0].rect.width

    for q in range(11, 20):
        cfg = QUESTIONS[q]
        s, e = cfg['pages']
        ms_regions = [(ms[pi], x0, y0, x1, y1) for (pi, x0, y0, x1, y1) in cfg['ms']]

        H_ms = sum(y1 - y0 for (_, _, y0, _, y1) in ms_regions)
        W_ms = ms_regions[0][3] - ms_regions[0][1]  # x1 - x0

        # QP answer regions for this question (reading order)
        regions = []
        for pi in range(s - 1, e):
            for (ry0, ry1) in dotted_regions(src[pi]):
                if ry1 - ry0 >= MIN_REGION_H:
                    regions.append((pi, ry0, ry1))
        regions.sort(key=lambda r: (r[0], r[1]))

        R = sum(y1 - y0 for _, y0, y1 in regions)
        fill_w = (page_w - 2 * COL_X0) / W_ms
        s_scale = min(fill_w, (R / H_ms) if H_ms > 0 else 1.0)
        if s_scale <= 0:
            s_scale = fill_w

        cur = 0.0
        for (pi, ry0, ry1) in regions:
            if cur >= H_ms - 0.5:
                break
            take_h = min((ry1 - ry0) / s_scale, H_ms - cur)
            place_band(src[pi], COL_X0, ry0, cur, cur + take_h, s_scale, ms_regions)
            cur += take_h

        print(f"Q{q}: MS {len(ms_regions)} crop(s) H={H_ms:.0f}pt, "
              f"regions={len(regions)} (R={R:.0f}pt), scale={s_scale:.2f}, "
              f"filled {cur:.0f}/{H_ms:.0f}pt")

    src.save(OUT)
    print("saved:", OUT, "-> pages:", src.page_count)
    src.close()
    ms.close()


if __name__ == "__main__":
    main()
