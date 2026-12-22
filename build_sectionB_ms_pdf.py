#!/usr/bin/env python3
"""
Paste each Section B question's mark scheme into its answer area (blank lines)
of 'with notes 2019 Oct QP.pdf', producing a new PDF.

Section B = questions 11..17 of Edexcel IAL Physics Unit 1 (WPH11) Oct 2019.
Per-question mark schemes live in edexcel-ms/2019oct_M{11..17}.pdf.

The mark scheme is rendered at a uniform scale and flowed top-to-bottom across
the question's dotted answer-line regions (in reading order), so every blank
answer area is filled with the corresponding chunk of the mark scheme.
"""
import pymupdf

SRC = "with notes 2019 Oct QP.pdf"
OUT = "with notes 2019 Oct QP (Section B answers).pdf"

# 1-indexed page numbers (inclusive) for each Section B question.
SPANS = {
    11: (9, 9),
    12: (10, 11),
    13: (12, 13),
    14: (14, 16),
    15: (18, 20),
    16: (21, 23),
    17: (24, 26),
}

ZOOM = 3  # render scale for the mark scheme (216 dpi), grayscale to keep size down
COL_X0 = 42.0      # left edge of answer column
MIN_REGION_H = 40.0  # skip tiny dotted slivers


def dotted_regions(page):
    """Return list of (y0, y1) contiguous dotted answer-line regions on a page."""
    rows = []
    for b in page.get_text("blocks"):
        x0, y0, x1, y1, txt = b[0], b[1], b[2], b[3], b[4]
        s = txt.strip()
        if s and set(s) == {"."} and len(s) >= 6:
            rows.append((y0, y1))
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


def place_band(target_page, x, y_target, y0_ms, y1_ms, s, ms_doc):
    """Render the mark-scheme y-range [y0_ms, y1_ms) (stacked MS points) and
    insert it onto target_page starting at (x, y_target), scaled by s."""
    top = 0.0
    for pj in ms_doc:
        ph = pj.rect.height
        pw = pj.rect.width
        a = max(y0_ms, top)
        b = min(y1_ms, top + ph)
        if a < b - 0.5:
            pa, pb = a - top, b - top
            clip = pymupdf.Rect(0, pa, pw, pb)
            pix = pj.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=clip,
                                colorspace=pymupdf.csGRAY)
            t_y0 = y_target + (a - y0_ms) * s
            t_h = (b - a) * s
            t_w = pw * s
            rect = pymupdf.Rect(x, t_y0, x + t_w, t_y0 + t_h)
            target_page.insert_image(rect, pixmap=pix, keep_proportion=True)
        top += ph


def main():
    src = pymupdf.open(SRC)
    for q in range(11, 18):
        ms_path = f"edexcel-ms/2019oct_M{q}.pdf"
        ms = pymupdf.open(ms_path)

        # mark-scheme total stacked height + uniform width
        H_ms = sum(p.rect.height for p in ms)
        W_ms = ms[0].rect.width

        # collect the question's answer regions (reading order)
        regions = []  # (src_page_index, y0, y1)
        s, e = SPANS[q]
        for pi in range(s - 1, e):
            for (ry0, ry1) in dotted_regions(src[pi]):
                if ry1 - ry0 >= MIN_REGION_H:
                    regions.append((pi, ry0, ry1))
        regions.sort(key=lambda r: (r[0], r[1]))

        R = sum(y1 - y0 for _, y0, y1 in regions)
        fill_w = (src[0].rect.width - 2 * COL_X0) / W_ms  # scale to fill column
        s_scale = min(fill_w, (R / H_ms) if H_ms > 0 else 1.0)
        if s_scale <= 0:
            s_scale = fill_w

        # flow the mark scheme across the regions
        cur = 0.0
        for (pi, ry0, ry1) in regions:
            if cur >= H_ms - 0.5:
                break
            reg_h = ry1 - ry0
            need_h = reg_h / s_scale
            take_h = min(need_h, H_ms - cur)
            place_band(src[pi], COL_X0, ry0, cur, cur + take_h, s_scale, ms)
            cur += take_h

        print(f"Q{q}: MS {ms.page_count}p, regions={len(regions)} "
              f"(R={R:.0f}pt), scale={s_scale:.2f}, filled {cur:.0f}/{H_ms:.0f}pt")
        ms.close()

    src.save(OUT)
    print("saved:", OUT, "-> pages:", src.page_count)
    src.close()


if __name__ == "__main__":
    main()
