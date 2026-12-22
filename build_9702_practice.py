# -*- coding: utf-8 -*-
"""
Build a mixed 9702 practice paper:
  Section A — 20 multiple-choice questions (Paper 1)
  Section B — 2 structured questions (Paper 2)
plus an answer key / mark scheme page.

Questions are drawn from real 9702 Paper 1 / Paper 2 slices (recent sessions),
re-numbered 1-20 (MCQ) and 1-2 (structured), and assembled into one A4 PDF
with a cover page and an answer key.  Output: 9702-Practice-Test.pdf
"""
import html
import json
import os
import re
import sys

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))

A4_W, A4_H = 595.0, 842.0
WHITE = (1, 1, 1)
BLACK = (0, 0, 0)
INK = (0.11, 0.10, 0.08)
MUTED = (0.42, 0.40, 0.36)
ACCENT = (0.45, 0.32, 0.20)

OUT = os.path.join(HERE, "9702-Practice-Test.pdf")

# (paper, qnum) — 20 MCQs, balanced across AS topics 1-11 (see build notes).
MCQ_SELECTION = [
    ("9702_s24_qp_11", 1),    # 1  Physical quantities — SI base unit
    ("9702_s26_qp_11", 3),    # 2  Physical quantities — SI quantities
    ("9702_s24_qp_11", 7),    # 3  Kinematics — equations of motion
    ("9702_s24_qp_11", 8),    # 4  Kinematics — equations of motion
    ("9702_s24_qp_11", 9),    # 5  Dynamics — Newton's laws
    ("9702_w24_qp_11", 9),    # 6  Dynamics — momentum
    ("9702_w24_qp_11", 15),   # 7  Forces — pressure / upthrust
    ("9702_s24_qp_11", 14),   # 8  Forces — pressure
    ("9702_s24_qp_11", 18),   # 9  Work, energy & power
    ("9702_w24_qp_11", 19),   # 10 Work, energy & power
    ("9702_s24_qp_11", 22),   # 11 Deformation of solids
    ("9702_w24_qp_11", 20),   # 12 Deformation of solids
    ("9702_s24_qp_11", 25),   # 13 Waves
    ("9702_s26_qp_11", 24),   # 14 Waves
    ("9702_s24_qp_11", 26),   # 15 Superposition — grating
    ("9702_s26_qp_11", 28),   # 16 Superposition — interference
    ("9702_s24_qp_11", 32),   # 17 Electricity — resistance
    ("9702_w24_qp_11", 31),   # 18 D.C. circuits
    ("9702_s24_qp_11", 35),   # 19 D.C. circuits
    ("9702_w24_qp_11", 39),   # 20 Particle physics
]

# Structured questions (Paper 2), drawn from 9702/22/M/J/24.
STRUCTURED = [
    {"slice": "9702_s24_qp_22_Q2_Dynamics.pdf", "num": 1, "src_num": "2",
     "title": "Skydiver terminal velocity and parachute — acceleration & momentum",
     "topic": "Dynamics", "marks": 10},
    {"slice": "9702_s24_qp_22_Q4_Work_energy_and_power.pdf", "num": 2, "src_num": "4",
     "title": "Pinball spring launch and trapdoor — energy & moments",
     "topic": "Work, energy and power", "marks": 11},
]
STRUCTURED_TOTAL = sum(q["marks"] for q in STRUCTURED)
TOTAL_MARKS = 20 + STRUCTURED_TOTAL

MS_JSON = os.path.join(HERE, "data2024", "9702_s24_qp_22.json")
UNI_FONT = "/System/Library/Fonts/Helvetica.ttc"


def find_slice(paper, qnum):
    for base in (HERE, os.path.join(HERE, "data2026")):
        for f in os.listdir(base):
            if f.startswith(f"{paper}_Q{qnum}_") and f.endswith(".pdf"):
                return os.path.join(base, f)
    raise FileNotFoundError(f"slice not found: {paper} Q{qnum}")


def load_mcq_answer(paper, qnum):
    for rel in (os.path.join(HERE, "_p1_work", f"{paper}.json"),
                os.path.join(HERE, "data2026", f"{paper}.json")):
        if os.path.exists(rel):
            data = json.load(open(rel, encoding="utf-8"))
            for q in data["questions"]:
                if q["qnum"] == qnum:
                    return q["answer"]
    return "?"


def relabel(doc, old_label, new_label, margin_x=62.0, ymax=None):
    """White out the original question number (left margin) and write new_label."""
    page = doc[0]
    best = None
    for w in page.get_text("words"):
        x0, y0, x1, y1, word = w[0], w[1], w[2], w[3], w[4]
        if word.strip() == old_label and x1 < margin_x and (ymax is None or y1 < ymax):
            if best is None or y0 < best[0]:
                best = (y0, x0, y1, x1)
    if best is None:
        return False
    y0, x0, y1, x1 = best
    page.draw_rect(pymupdf.Rect(x0 - 6, y0 - 5, x1 + 6, y1 + 5),
                   color=WHITE, fill=WHITE)
    page.insert_text(pymupdf.Point(x0, y1), new_label,
                     fontsize=max(y1 - y0, 9), fontname="hebo", color=BLACK)
    return True


def strip_html(s):
    s = html.unescape(s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</?(b|i|em|strong|u|sub|sup)>", "", s)
    s = s.replace("ₚ", "p")   # subscript p not in Helvetica; write Eₚ as Ep
    return s.strip()


def center_x(text, fontname, fontsize):
    return (A4_W - pymupdf.get_text_length(text, fontname=fontname, fontsize=fontsize)) / 2


def build_cover():
    doc = pymupdf.open()
    page = doc.new_page(width=A4_W, height=A4_H)
    y = 120
    page.insert_text(pymupdf.Point(center_x("9702  PHYSICS", "hebo", 34), y),
                     "9702  PHYSICS", fontsize=34, fontname="hebo", color=INK)
    y += 32
    page.insert_text(pymupdf.Point(center_x("Practice Test — Paper 1 & Paper 2", "helv", 15), y),
                     "Practice Test — Paper 1 & Paper 2", fontsize=15, fontname="helv", color=MUTED)
    y += 48
    page.draw_line(pymupdf.Point(50, y), pymupdf.Point(A4_W - 50, y), color=ACCENT, width=2.5)
    y += 40
    rows = [
        ("Section A", "20 multiple-choice questions (Paper 1)"),
        ("Section B", "2 structured questions (Paper 2)"),
        ("Total", f"{TOTAL_MARKS} marks"),
    ]
    for label, desc in rows:
        page.insert_text(pymupdf.Point(70, y), label, fontsize=14, fontname="hebo", color=INK)
        page.insert_text(pymupdf.Point(200, y), desc, fontsize=12, fontname="helv", color=MUTED)
        y += 30
    y += 24
    page.insert_text(pymupdf.Point(70, y), "Time allowed: 60 minutes", fontsize=12, fontname="helv", color=INK)
    y += 26
    page.insert_text(pymupdf.Point(70, y), "Name: ____________________________________", fontsize=12, fontname="helv", color=INK)
    y += 26
    page.insert_text(pymupdf.Point(70, y), "Date: ____________________________________", fontsize=12, fontname="helv", color=INK)
    y += 50
    for line in [
        "Answer all questions.",
        "For Section A, circle or tick the correct letter A, B, C or D.",
        "For Section B, show your working; the number of marks is given in brackets [ ].",
        "Give non-exact numerical answers to 3 significant figures.",
        "A calculator may be used.",
    ]:
        page.insert_text(pymupdf.Point(70, y), "•  " + line, fontsize=11.5, fontname="helv", color=INK)
        y += 20
    page.draw_line(pymupdf.Point(50, y + 4), pymupdf.Point(A4_W - 50, y + 4), color=ACCENT, width=1.5)
    y += 24
    page.insert_text(pymupdf.Point(70, y),
                     "Questions sourced from Cambridge 9702 Paper 1 & Paper 2 (2024–2026).",
                     fontsize=10, fontname="helv", color=MUTED)
    return doc


def build_section_a():
    doc = pymupdf.open()
    page = doc.new_page(width=A4_W, height=A4_H)
    y = 52
    page.insert_text(pymupdf.Point(50, y), "Section A", fontsize=18, fontname="hebo", color=INK)
    page.insert_text(pymupdf.Point(160, y), "20 multiple-choice questions · 20 marks",
                     fontsize=11, fontname="helv", color=MUTED)
    page.draw_line(pymupdf.Point(50, y + 6), pymupdf.Point(A4_W - 50, y + 6), color=ACCENT, width=1.2)
    y += 22
    for idx, (paper, qnum) in enumerate(MCQ_SELECTION, start=1):
        path = find_slice(paper, qnum)
        src = pymupdf.open(path)
        h = src[0].rect.height
        relabel(src, str(qnum), str(idx), ymax=40)
        if y + h > A4_H - 40:
            page = doc.new_page(width=A4_W, height=A4_H)
            y = 40
        page.show_pdf_page(pymupdf.Rect(0, y, A4_W, y + h), src, 0)
        src.close()
        y += h + 10
    return doc


def build_section_b():
    doc = pymupdf.open()
    # divider page
    page = doc.new_page(width=A4_W, height=A4_H)
    y = 300
    page.insert_text(pymupdf.Point(center_x("SECTION B", "hebo", 30), y),
                     "SECTION B", fontsize=30, fontname="hebo", color=INK)
    y += 40
    page.insert_text(pymupdf.Point(center_x(f"2 structured questions · {STRUCTURED_TOTAL} marks · answer all questions", "helv", 13), y),
                     f"2 structured questions · {STRUCTURED_TOTAL} marks · answer all questions",
                     fontsize=13, fontname="helv", color=MUTED)
    page.draw_line(pymupdf.Point(80, y + 10), pymupdf.Point(A4_W - 80, y + 10), color=ACCENT, width=2)
    for q in STRUCTURED:
        src = pymupdf.open(os.path.join(HERE, q["slice"]))
        relabel(src, q["src_num"], str(q["num"]), margin_x=62)
        for i in range(src.page_count):
            page = doc.new_page(width=A4_W, height=A4_H)
            page.show_pdf_page(page.rect, src, i)
        src.close()
    return doc


def build_answer_key():
    doc = pymupdf.open()
    page = doc.new_page(width=A4_W, height=A4_H)
    y = 52
    page.insert_text(pymupdf.Point(50, y), "Answer Key & Mark Scheme", fontsize=18, fontname="hebo", color=INK)
    page.draw_line(pymupdf.Point(50, y + 6), pymupdf.Point(A4_W - 50, y + 6), color=ACCENT, width=1.2)
    y += 30

    page.insert_text(pymupdf.Point(50, y), "Section A — Multiple choice", fontsize=13, fontname="hebo", color=INK)
    y += 20
    col_w = (A4_W - 100) / 2
    for i in range(0, 20, 2):
        a = load_mcq_answer(*MCQ_SELECTION[i])
        b = load_mcq_answer(*MCQ_SELECTION[i + 1])
        page.insert_text(pymupdf.Point(60, y), f"{i+1:2d}.  {a}", fontsize=12, fontname="hebo", color=INK)
        page.insert_text(pymupdf.Point(60 + col_w, y), f"{i+2:2d}.  {b}", fontsize=12, fontname="hebo", color=INK)
        y += 21

    y += 14
    page.draw_line(pymupdf.Point(50, y), pymupdf.Point(A4_W - 50, y), color=(0.8, 0.78, 0.72), width=1)
    y += 22

    data = json.load(open(MS_JSON, encoding="utf-8"))
    by_pdf = {item.get("pdf"): item for item in data["questions"]}
    for q in STRUCTURED:
        qq = by_pdf.get(q["slice"])
        if y > A4_H - 120:
            page = doc.new_page(width=A4_W, height=A4_H)
            y = 52
        page.insert_text(pymupdf.Point(50, y),
                         f"Section B · Question {q['num']}  ({q['topic']})  — {q['marks']} marks",
                         fontsize=13, fontname="hebo", color=INK)
        y += 18
        page.insert_text(pymupdf.Point(50, y), strip_html(qq["title"] if qq else q["title"]),
                         fontsize=11, fontfile=UNI_FONT, color=MUTED)
        y += 22
        if qq:
            for p in qq["parts"]:
                txt = strip_html(p["answer"])
                label = f"{p['label']}  "
                page.insert_text(pymupdf.Point(58, y), label, fontsize=10.5, fontname="hebo", color=INK)
                lw = pymupdf.get_text_length(label, fontname="hebo", fontsize=10.5)
                rect = pymupdf.Rect(58 + lw + 2, y - 10, A4_W - 56, y + 200)
                rc = page.insert_textbox(rect, txt, fontsize=10.5, fontfile=UNI_FONT, color=INK)
                y = rect.y0 + rc + 14
        y += 8
    return doc


def main():
    no_key = "--no-key" in sys.argv
    out_path = os.path.join(HERE, "9702-Practice-Test-no-answers.pdf" if no_key else "9702-Practice-Test.pdf")

    cover = build_cover()
    a = build_section_a()
    b = build_section_b()

    parts = [cover, a, b]
    if not no_key:
        parts.append(build_answer_key())

    out = pymupdf.open()
    for d in parts:
        out.insert_pdf(d)
        d.close()
    out.save(out_path, deflate=True)
    out.close()

    print(f"wrote {out_path}")
    print(f"  sections: 20 MCQ + {len(STRUCTURED)} structured, {TOTAL_MARKS} marks"
          + ("" if no_key else "  + answer key"))
    if not no_key:
        print(f"  MCQ answers: {' '.join(load_mcq_answer(p, n) for p, n in MCQ_SELECTION)}")


if __name__ == "__main__":
    main()
