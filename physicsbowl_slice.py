# -*- coding: utf-8 -*-
"""
Slice AAPT Physics Bowl question papers (2019–2026) into one PDF per question,
parse the answer key, and emit a JSON index + text dump.

Layout notes (verified 2026-12):
  - US Letter (612 x 792 pt); question headings are "1." ... "50." at x0 < 120.
  - Figures/diagrams sit in the right column and often extend above/below the
    question number, so they are detected by bounding box: a figure whose
    vertical CENTER falls in [heading_N, heading_{N+1}] belongs to question N.
    Figures that extend outside the heading span are extracted and prepended to
    the slice, and the text is strip-clipped around them so no figure is cut.
  - Shared stems ("Questions X & Y refer to ...") add their figure to every
    question in the group.

Usage:
    python physicsbowl_slice.py [year ...]
"""
import json
import os
import re
import sys

import pymupdf

PAPERS = {
    "2019": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2019/2019 PhysicsBowl Exam.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2019/2019-PhysicsBowl-Solutions.pdf",
        "bottom": 735.0,
    },
    "2021": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2021/paper.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2021/2021-Answers-with-solutions-2.pdf",
        "bottom": 735.0,
    },
    "2022": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2022/PB-Exam-2022-2.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2022/2022-Answers-solutions-2.pdf",
        "bottom": 735.0,
    },
    "2023": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2023/PB-Exam-Draft-J-2023.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2023/2023-Answers-with-solutions.pdf",
        "bottom": 735.0,
    },
    "2024": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2024/PB-Exam-Draft-I-Final-version-2024.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2024/2024-Answers-solutions_v2-2.pdf",
        "bottom": 735.0,
    },
    "2025": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2025/PB-Exam-25-2.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2025/PB25-Answers-solutions_v2.pdf",
        "bottom": 710.0,
    },
    "2026": {
        "qp": "PhysicsBowl 历年真题/PhysicsBowl-2026/PB-Exam-2026-2.pdf",
        "ans": "PhysicsBowl 历年真题/PhysicsBowl-2026/2026-Answers-solutions-2.pdf",
        "bottom": 735.0,
    },
}

SLICE_DIR = "physicsbowl-slices"
DATA_DIR = "physicsbowl-data"
LEFT_MARGIN = 120.0
PAGE_W = 612.0

HEAD_RE = re.compile(r"^\d{1,2}\.$")
ANSWER_RE = re.compile(r"^\s*(\d{1,2})\.\s+([A-E])\b")
STEM_RE = re.compile(r"Questions?\s+(\d{1,2})\s*(?:[-–—&]|\band\b)\s*(\d{1,2})\s+refer", re.IGNORECASE)


def find_questions(doc):
    found = {}
    for pi in range(len(doc)):
        for w in doc[pi].get_text("words"):
            t = w[4].strip()
            if HEAD_RE.match(t) and 1 <= int(t[:-1]) <= 50 and w[0] < LEFT_MARGIN:
                found.setdefault(int(t[:-1]), (pi, w[1]))
    return found


def find_shared_groups(doc, headings):
    """Return [(a, b, page, stem_y)] for 'Questions a & b refer to ...' stems."""
    groups = []
    for pi in range(len(doc)):
        for b in doc[pi].get_text("blocks"):
            t = b[4].replace("\n", " ")
            m = STEM_RE.search(t)
            if m:
                a, bb = int(m.group(1)), int(m.group(2))
                if a in headings and headings[a][0] == pi:
                    groups.append((a, bb, pi, b[1]))
    return groups


def page_figures(doc, pi):
    figs = []
    for im in doc[pi].get_image_info():
        x0, y0, x1, y1 = im["bbox"]
        if (x1 - x0) > 30 and (y1 - y0) > 15:
            figs.append((x0, y0, x1, y1))
    return figs


def parse_answers(path):
    doc = pymupdf.open(path)
    ans = {}
    for page in doc:
        for line in page.get_text().splitlines():
            m = ANSWER_RE.match(line)
            if m:
                n = int(m.group(1))
                if 1 <= n <= 50 and n not in ans:
                    ans[n] = m.group(2)
    doc.close()
    return ans


def render_composite(src, page_index, top, bottom, prepend, out_path):
    """Render prepend figures (clipped by bbox, centered) above the full-width
    text region [top, bottom]."""
    new_doc = pymupdf.open()
    prepend_h = sum((y1 - y0) + 8 for (_, y0, _, y1) in prepend)
    page_h = max(prepend_h + (bottom - top), 10)
    new_page = new_doc.new_page(width=PAGE_W, height=page_h)
    y_cur = 0.0
    for (x0, y0, x1, y1) in prepend:
        w, h = x1 - x0, y1 - y0
        fx = (PAGE_W - w) / 2
        new_page.show_pdf_page(pymupdf.Rect(fx, y_cur, fx + w, y_cur + h), src, page_index,
                               clip=pymupdf.Rect(x0, y0, x1, y1))
        y_cur += h + 8
    new_page.show_pdf_page(pymupdf.Rect(0, y_cur, PAGE_W, y_cur + (bottom - top)), src, page_index,
                           clip=pymupdf.Rect(0, top, PAGE_W, bottom))
    new_doc.save(out_path)
    new_doc.close()


def question_text(src, page_index, top, bottom):
    return src[page_index].get_text(clip=pymupdf.Rect(0, top, PAGE_W, bottom)).strip()


def run(year, cfg):
    os.makedirs(SLICE_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    src = pymupdf.open(cfg["qp"])
    nums = find_questions(src)
    assert len(nums) == 50, f"{year}: found {len(nums)} headings"
    answers = parse_answers(cfg["ans"]) if os.path.exists(cfg["ans"]) else {}

    # shared-stem figures -> prepend to every question in the group EXCEPT the
    # owner (the question whose heading span contains the figure center); the
    # owner keeps it in-place via the bottom-extension below.
    shared_for_q = {}
    for (a, b, pi, stem_y) in find_shared_groups(src, nums):
        h_b = nums[b][1]
        for f in page_figures(src, pi):
            cy = (f[1] + f[3]) / 2
            if cy < h_b + 5 and f[3] > stem_y - 5:
                for q in range(a, b + 1):
                    h_q = nums[q][1]
                    h_next = nums[q + 1][1] if q + 1 in nums else h_q + 1000.0
                    if h_q <= cy <= h_next:
                        continue  # owner keeps it in-place
                    shared_for_q.setdefault(q, []).append(f)

    by_page = {}
    for n, (pi, y0) in nums.items():
        by_page.setdefault(pi, []).append((y0, n))
    for pi in by_page:
        by_page[pi].sort()

    questions = []
    txt_lines = []
    n_cut = 0
    for pi in sorted(by_page):
        items = by_page[pi]
        figs = page_figures(src, pi)
        for k, (y0, n) in enumerate(items):
            top = max(y0 - 6.0, 0.0)
            if k + 1 < len(items):
                bottom = items[k + 1][0] - 6.0
                center_hi = items[k + 1][0]
            else:
                bottom = cfg["bottom"]
                center_hi = bottom + 300.0

            # own figures whose center falls in [heading, next heading] and which
            # extend below the cut -> extend bottom to keep the figure whole.
            for f in figs:
                cy = (f[1] + f[3]) / 2
                if y0 <= cy <= center_hi and f[3] > bottom + 1:
                    bottom = max(bottom, f[3] + 2)
                    n_cut += 1

            # shared-stem figures are prepended (full bbox) so both questions see them
            prepend = shared_for_q.get(n, [])

            pdf_name = f"PB{year}_Q{n:02d}.pdf"
            out_path = os.path.join(SLICE_DIR, pdf_name)
            render_composite(src, pi, top, bottom, prepend, out_path)
            qtxt = question_text(src, pi, top, bottom)
            questions.append({
                "qnum": n,
                "code": "",
                "topic_name": "",
                "topic_name_zh": "",
                "answer": answers.get(n, ""),
                "pdf": f"{SLICE_DIR}/{pdf_name}",
                "src_page": pi,
                "src_top": round(top, 1),
                "src_bottom": round(bottom, 1),
            })
            txt_lines.append(f"===== {year} Q{n} (page {pi}) =====\n{qtxt}\n")

    src.close()

    index = {
        "paper": year,
        "paper_full": f"Physics Bowl {year}",
        "questions": sorted(questions, key=lambda q: q["qnum"]),
    }
    json.dump(index, open(os.path.join(DATA_DIR, f"PB{year}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, f"PB{year}.questions.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(txt_lines))
    print(f"OK {year}: {len(questions)} questions, {len(answers)} answers, {n_cut} figures extracted")


def main():
    years = sys.argv[1:] or list(PAPERS)
    for year in years:
        run(year, PAPERS[year])


if __name__ == "__main__":
    main()
