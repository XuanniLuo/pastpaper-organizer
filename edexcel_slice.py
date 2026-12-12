# -*- coding: utf-8 -*-
"""
Slice Edexcel IAL Physics Unit 1 (WPH11/01 "Mechanics and Materials") question
papers and mark schemes into one PDF per question.

Paper layout (verified):
  - Section A = 10 multiple-choice questions (Q1–10); each ends with a
    "(Total for Question N = 1 mark)" marker.
  - Section B = structured questions (Q11–Nmax, Nmax varies per paper: 18, 19 or
    20). Question numbers sit at the left margin (x~64); page numbers sit
    further right (x~79) at the bottom, and a few questions are asterisk-marked
    ("*14").
  - Mark scheme: a "Question Number / Answer / Mark" table. MCQ rows are
    "N | X is the correct answer …" (no total line); structured rows are "11",
    "12(a)", "12(b)" … ending with "Total for question N".

Usage:
    python edexcel_slice.py [stem ...]

Outputs:
    edexcel-slices/{stem}_Q{NN}.pdf   question-paper slices
    edexcel-ms/{stem}_M{NN}.pdf       mark-scheme slices
    edexcel-data/{stem}.json          JSON index
    edexcel-data/{stem}.questions.txt extracted text for categorization
"""
import json
import os
import re
import sys

import pymupdf

SRC_DIR = "Edexcel pastpaper"
QP_SLICE_DIR = "edexcel-slices"
MS_SLICE_DIR = "edexcel-ms"
DATA_DIR = "edexcel-data"

# (qp_file, ms_file_or_None, stem, label)
PAPERS = [
    ("2019 Jan QP.pdf", "2019 Jan MS.pdf", "2019jan", "January 2019"),
    ("2019 May QP.pdf", "2019 June MS.pdf", "2019jun", "June 2019"),
    ("2019 Oct QP.pdf", "2019 Oct MS.pdf", "2019oct", "October 2019"),
    ("2020 Jan QP.pdf", "2020 Jan MS.pdf", "2020jan", "January 2020"),
    ("2020 May QP.pdf", "2020 May MS.pdf", "2020jun", "June 2020"),
    ("2021 Jan QP.pdf", "2021 Jan MS.pdf", "2021jan", "January 2021"),
    ("2021 June QP.pdf", "2021 June MS.pdf", "2021jun", "June 2021"),
    ("2021 OCT QP.pdf", "2021 OCT MS.pdf", "2021oct", "October 2021"),
    ("2022 Jan QP.pdf", "2022 Jan MS.pdf", "2022jan", "January 2022"),
    ("2022 June QP.pdf", "2022 June MS.pdf", "2022jun", "June 2022"),
    ("2022 OCT QP.pdf", "2022 OCT MS.pdf", "2022oct", "October 2022"),
    ("2023 Jan QP.pdf", "2023 Jan MS.pdf", "2023jan", "January 2023"),
    ("2023 June QP.pdf", "2023 June MS.pdf", "2023jun", "June 2023"),
    ("2023 OCT QP.pdf", "2023 OCT MS.pdf", "2023oct", "October 2023"),
    ("2024 Jan QP.pdf", "2024 Jan MS.pdf", "2024jan", "January 2024"),
    ("2024 June QP.pdf", "2024 June MS.pdf", "2024jun", "June 2024"),
    ("2024 OCT 11 QP.pdf", "2024 OCT 11 MS.pdf", "2024oct", "October 2024"),
    ("2025 Jan QP.pdf", "2025 Jan MS.pdf", "2025jan", "January 2025"),
    ("2025 Jun QP.pdf", "2025 Jun MS.pdf", "2025jun", "June 2025"),
    ("2026 Jun QP.pdf", None, "2026jun", "June 2026"),
    ("WPH11_01_SAM_QU.pdf", "WPH11_01_SAM_MS.pdf", "sam", "Specimen (SAM)"),
]

LEFT_MARGIN = 70.0     # QP question numbers at x~64.7; page numbers at x~79.5
FOOTER_Y = 760.0
MS_FIRST_COL = 80.0    # MS question labels at x~42-78; answer column starts ~x91

TOTAL_QP_RE = re.compile(r"Total for Question\s+(\d+)\s*=\s*(\d+)\s+marks?")
MS_LABEL_RE = re.compile(r"^(\d{1,2})(?:\([a-z]*\))*$")
# MCQ answer phrasings across years:
#   "D is the [only] correct answer" / "The correct answer is A"
MS_ANSWER_PATTERNS = [
    re.compile(r"\b([A-D])\s+is\s+the\s+(?:only\s+)?correct\s+answer\b"),
    re.compile(r"correct\s+answer\s+is\s+([A-D])\b"),
]


def find_qp_starts(doc):
    """{qnum: (page, y0)} for question numbers 1..Nmax at the left margin."""
    starts = {}
    for pi in range(len(doc)):
        for w in doc[pi].get_text("words"):
            t = w[4].strip().strip("*:.").strip()
            if t.isdigit() and w[0] < LEFT_MARGIN and w[1] < FOOTER_Y:
                n = int(t)
                if n not in starts:
                    starts[n] = (pi, w[1])
    return starts


def find_qp_totals(doc):
    """{qnum: (page, y_bottom, marks)} from 'Total for Question N = X marks'."""
    totals = {}
    for pi in range(len(doc)):
        for b in doc[pi].get_text("blocks"):
            m = TOTAL_QP_RE.search(b[4])
            if m:
                n = int(m.group(1))
                totals[n] = (pi, b[3], int(m.group(2)))
    return totals


def find_ms_starts(doc):
    """{qnum: (page, y0)} for MCQ labels 1..10 (leftmost column only).

    The structured-question labels are NOT detected here — those slices use the
    "Total for question N" markers, which are far more reliable. The label column
    x varies by paper, so it is taken as the minimum x of any standalone 1..10
    digit (excluding the page-number footer), and labels are kept within 15 pt."""
    xs = []
    for pi in range(len(doc)):
        for w in doc[pi].get_text("words"):
            t = w[4].strip().strip("*")
            if re.fullmatch(r"\d{1,2}", t) and 1 <= int(t) <= 10 and w[1] < FOOTER_Y:
                xs.append(w[0])
    if not xs:
        return {}
    col_x = min(xs)

    starts = {}
    for pi in range(len(doc)):
        for w in doc[pi].get_text("words"):
            t = w[4].strip().strip("*")
            if (re.fullmatch(r"\d{1,2}", t) and 1 <= int(t) <= 10
                    and w[0] <= col_x + 15.0 and w[1] < FOOTER_Y):
                n = int(t)
                if n not in starts:
                    starts[n] = (pi, w[1])
    return starts


def structured_ms_bounds(totals):
    """{qnum: (start, end)} for structured questions, chained on 'Total for question'.

    Q11 starts at the top of its total's page (its table header); each later
    question starts right after the previous question's total. This works for
    level-of-response questions too, which have no label row."""
    bounds = {}
    nums = sorted(totals.keys())
    for i, n in enumerate(nums):
        end = totals[n]
        if i == 0:
            start = (end[0], 0.0)
        else:
            pp, py = totals[nums[i - 1]]
            start = (pp, py + 15.0)  # below the previous "Total for question" text
        bounds[n] = (start, end)
    return bounds


def find_ms_totals(doc):
    """{qnum: (page, y_bottom)} for structured-question 'Total for question N'."""
    totals = {}
    for pi in range(len(doc)):
        for n in range(11, 41):
            rects = doc[pi].search_for(f"Total for question {n}")
            if rects:
                totals[n] = (pi, rects[0].y1 + 6.0)
    return totals


def find_ms_headers(doc):
    """Sorted [(page, y0)] of 'Question Number' table-header rows."""
    headers = []
    for pi in range(len(doc)):
        for b in doc[pi].get_text("blocks"):
            t = b[4].lower()
            if "question" in t and "number" in t:
                headers.append((pi, b[1]))
    return sorted(headers)


def find_mcq_answers(doc):
    """{qnum: letter} from MS MCQ rows (multiple phrasings + bare-letter table)."""
    answers = {}
    # 1) block-level phrase patterns ("X is the [only] correct answer", "The correct answer is X")
    for pi in range(len(doc)):
        for b in doc[pi].get_text("blocks"):
            first = b[4].strip().split("\n")[0].strip().strip("*:")
            lm = MS_LABEL_RE.match(first)
            if not lm or int(lm.group(1)) > 10:
                continue
            n = int(lm.group(1))
            for pat in MS_ANSWER_PATTERNS:
                m = pat.search(b[4])
                if m:
                    answers[n] = m.group(1)
                    break
    # 2) word-level fallback: bare-letter tables ("1 | A | 1" — e.g. SAM), where a
    #    single A-D letter sits on the same row (same y) as the question number.
    for pi in range(len(doc)):
        words = doc[pi].get_text("words")
        for w in words:
            t = w[4].strip().strip("*:")
            if not (t.isdigit() and 1 <= int(t) <= 10 and w[0] < 100):
                continue
            n = int(t)
            if n in answers:
                continue
            y = w[1]
            for w2 in words:
                if (w2[0] > 100 and abs(w2[1] - y) < 5
                        and re.fullmatch(r"[A-D]", w2[4].strip())):
                    answers[n] = w2[4].strip()
                    break
    return answers


def page_content_bottom(src, pi):
    """Bottom y of the last real content block on a page (above any footer)."""
    h = src[pi].rect.height
    maxy = 0.0
    for b in src[pi].get_text("blocks"):
        if b[3] < h - 25 and b[3] > maxy:
            maxy = b[3]
    return maxy if maxy > 0 else h - 55


def build_pieces(start, end, page_w, page_h):
    """(page, clip_rect|None) covering [start, end] across pages."""
    ps, ys = start
    pe, ye = end
    pieces = []
    for pi in range(ps, pe + 1):
        if pi == ps and pi == pe:
            pieces.append((pi, pymupdf.Rect(0, max(ys - 6.0, 0.0), page_w, ye)))
        elif pi == ps:
            pieces.append((pi, pymupdf.Rect(0, max(ys - 6.0, 0.0), page_w, page_h)))
        elif pi == pe:
            pieces.append((pi, pymupdf.Rect(0, 0, page_w, ye)))
        else:
            pieces.append((pi, None))
    return pieces


FURNITURE_RE = re.compile(r"DO NOT WRITE|Turn over|Total for Question|\*P\d", re.IGNORECASE)
CONTENT_LEFT = 55.0
CONTENT_RIGHT = 540.0


def content_bbox(src, page_index, clip):
    """Tight bounding box of the question content within `clip`, excluding page
    furniture (margin 'DO NOT WRITE' bands, page refs, page numbers, page frame)."""
    page = src[page_index]
    clip = pymupdf.Rect(clip) if clip is not None else page.rect
    region = pymupdf.Rect(CONTENT_LEFT, clip.y0,
                          min(CONTENT_RIGHT, page.rect.width), clip.y1) & clip
    rects = []

    def add(r):
        r = pymupdf.Rect(r) & region
        if not r.is_empty and r.width > 1 and r.height > 1:
            rects.append(r)

    for b in page.get_text("blocks", clip=clip):
        t = b[4].strip()
        if FURNITURE_RE.search(b[4]):
            continue
        if re.fullmatch(r"\d{1,2}", t) and b[1] > 700:   # page number at bottom
            continue
        if re.fullmatch(r"[.·\s]+", t):             # answer-space dotted lines
            continue
        add(pymupdf.Rect(b[0], b[1], b[2], b[3]))
    for d in page.get_drawings():
        r = pymupdf.Rect(d["rect"])
        if r.height > 400 or r.width > 480:              # page frame / table border
            continue
        if r.y0 > 760:                                   # footer icon
            continue
        add(r)
    for im in page.get_image_info():
        add(pymupdf.Rect(im["bbox"]))
    if not rects:
        return None
    return pymupdf.Rect(min(r.x0 for r in rects), min(r.y0 for r in rects),
                        max(r.x1 for r in rects), max(r.y1 for r in rects))


def slice_pieces(src, pieces, out_path, pad=10.0):
    """Slice (page, clip) pieces into tightly-cropped pages (content only)."""
    new_doc = pymupdf.open()
    for pi, clip in pieces:
        bbox = content_bbox(src, pi, clip)
        if bbox is None:
            continue
        page = src[pi]
        bbox = pymupdf.Rect(max(bbox.x0 - pad, 0), max(bbox.y0 - pad, 0),
                            min(bbox.x1 + pad, page.rect.width),
                            min(bbox.y1 + pad, page.rect.height))
        new_page = new_doc.new_page(width=bbox.width, height=bbox.height)
        new_page.show_pdf_page(new_page.rect, src, pi, clip=bbox)
    new_doc.save(out_path)
    new_doc.close()


def _piece_text_len(src, piece):
    pi, clip = piece
    t = src[pi].get_text(clip=clip) if clip else src[pi].get_text()
    return len(t.strip())


def piece_text(src, pieces):
    parts = []
    for pi, clip in pieces:
        t = src[pi].get_text(clip=clip) if clip else src[pi].get_text()
        parts.append(t)
    return "\n".join(parts)


def run(qp_file, ms_file, stem, label):
    os.makedirs(QP_SLICE_DIR, exist_ok=True)
    os.makedirs(MS_SLICE_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    src = pymupdf.open(os.path.join(SRC_DIR, qp_file))
    w, h = src[0].rect.width, src[0].rect.height
    qp_starts = find_qp_starts(src)
    qp_totals = find_qp_totals(src)

    mcq_answers = {}
    ms_starts = {}
    ms_totals = {}
    ms_bounds = {}
    ms_doc = None
    if ms_file and os.path.exists(os.path.join(SRC_DIR, ms_file)):
        ms_doc = pymupdf.open(os.path.join(SRC_DIR, ms_file))
        ms_starts = find_ms_starts(ms_doc)
        ms_totals = find_ms_totals(ms_doc)
        ms_bounds = structured_ms_bounds(ms_totals)
        mcq_answers = find_mcq_answers(ms_doc)

    questions = []
    txt_lines = []
    n_max = max(qp_starts.keys())
    for n in sorted(qp_starts):
        qtype = "mcq" if n <= 10 else "structured"

        # --- QP slice ---
        start = qp_starts[n]
        end = qp_totals.get(n)
        if end is None:
            # fallback: next question start, or page content bottom
            if n + 1 in qp_starts:
                end = qp_starts[n + 1]
            else:
                end = (start[0], page_content_bottom(src, start[0]))
            marks = 0
        else:
            marks = end[2]
            end = (end[0], end[1])
        qp_pieces = build_pieces(start, end, w, h)
        qp_pdf = f"{stem}_Q{n:02d}.pdf"
        slice_pieces(src, qp_pieces, os.path.join(QP_SLICE_DIR, qp_pdf))
        qtxt = piece_text(src, qp_pieces)

        # --- MS slice ---
        ms_pdf = ""
        if ms_doc is not None:
            mw, mh = ms_doc[0].rect.width, ms_doc[0].rect.height
            if n in ms_bounds:
                # structured question: chained on "Total for question" markers
                mstart, mend = ms_bounds[n]
            elif n in ms_starts:
                # MCQ: label row to the next label (or page content bottom)
                mstart = ms_starts[n]
                if n + 1 in ms_starts and ms_starts[n + 1][0] == mstart[0]:
                    mend = (mstart[0], ms_starts[n + 1][1])
                else:
                    mend = (mstart[0], page_content_bottom(ms_doc, mstart[0]))
            else:
                mstart = None
            if mstart is not None:
                ms_pieces = build_pieces(mstart, mend, mw, mh)
                if n >= 11:
                    # drop leading blank pages (a structured question's MS can start
                    # on the page after the previous question's total)
                    while ms_pieces and _piece_text_len(ms_doc, ms_pieces[0]) < 30:
                        ms_pieces.pop(0)
                if ms_pieces:
                    ms_pdf = f"{stem}_M{n:02d}.pdf"
                    slice_pieces(ms_doc, ms_pieces, os.path.join(MS_SLICE_DIR, ms_pdf))

        questions.append({
            "qnum": n,
            "type": qtype,
            "marks": marks,
            "answer": mcq_answers.get(n, ""),
            "pdf": f"{QP_SLICE_DIR}/{qp_pdf}",
            "ms_pdf": f"{MS_SLICE_DIR}/{ms_pdf}" if ms_pdf else "",
        })
        txt_lines.append(f"===== {stem} Q{n} ({qtype}) =====\n{qtxt}\n")

    if src:
        src.close()
    if ms_doc:
        ms_doc.close()

    index = {
        "paper": f"WPH11/01 {label}",
        "paper_full": label,
        "questions": questions,
    }
    with open(os.path.join(DATA_DIR, f"{stem}.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, f"{stem}.questions.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(txt_lines))

    n_mcq = sum(1 for q in questions if q["type"] == "mcq")
    n_str = len(questions) - n_mcq
    print(f"OK {stem}: {len(questions)} questions ({n_mcq} mcq, {n_str} structured), "
          f"{len(mcq_answers)} mcq answers, {len(ms_totals)} ms totals, n_max={n_max}")


def main():
    stems = sys.argv[1:]
    for qp, ms, stem, label in PAPERS:
        if stems and stem not in stems:
            continue
        run(qp, ms, stem, label)


if __name__ == "__main__":
    main()
