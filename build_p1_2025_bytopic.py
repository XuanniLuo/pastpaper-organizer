# -*- coding: utf-8 -*-
"""
build_p1_2025_bytopic.py

Build two topic-categorised PDFs for Cambridge 9702 Paper 1 (Multiple Choice),
2025 series, grouped by syllabus topic (1–11):

  1. "9702 Paper1 2025 by topic.pdf"            — questions only
  2. "9702 Paper1 2025 by topic (answers).pdf"  — same, with the correct answer
                                                  letter marked on every question

Papers included (8 distinct — the November Paper 11 / Paper 13 companion pair
shares identical questions, so Paper 11 is folded into Paper 13):
    March 2025    Paper 12
    June 2025     Papers 11, 12, 13, 14
    November 2025 Papers 12, 13, 14

Source of truth:
  * per-question slices     -> {stem}_Q{n}_*.pdf  (already sliced + categorised)
  * answer letters          -> answerKey in main.html (extracted to /tmp/p1_answerKey.json)
  * topic / sub-topic names -> syllabus in main.html  (extracted to /tmp/p1_syllabus.json)
"""

import glob
import json
import re
from collections import defaultdict
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parent

# ----------------------------------------------------------------------------
# Paper metadata: (stem, answer-key paper code, month, paper label)
# ----------------------------------------------------------------------------
PAPERS = [
    ("9702_m25_qp_12", "9702/12/F/M/25", "March 2025", "Paper 12"),
    ("9702_s25_qp_11", "9702/11/M/J/25", "June 2025", "Paper 11"),
    ("9702_s25_qp_12", "9702/12/M/J/25", "June 2025", "Paper 12"),
    ("9702_s25_qp_13", "9702/13/M/J/25", "June 2025", "Paper 13"),
    ("9702_s25_qp_14", "9702/14/M/J/25", "June 2025", "Paper 14"),
    ("9702_w25_qp_12", "9702/12/O/N/25", "November 2025", "Paper 12"),
    ("9702_w25_qp_13", "9702/13/O/N/25", "November 2025", "Paper 13"),
    ("9702_w25_qp_14", "9702/14/O/N/25", "November 2025", "Paper 14"),
]

# A couple of November Paper 14 questions were sliced twice with conflicting
# topic labels; these are the canonical files to use.
CANONICAL = {
    ("9702_w25_qp_14", 1): "9702_w25_qp_14_Q1_Physical quantities and units_1.1.1.pdf",
    ("9702_w25_qp_14", 27): "9702_w25_qp_14_Q27_Waves_7.3.2.pdf",
    ("9702_w25_qp_14", 35): "9702_w25_qp_14_Q35_Electricity_9.1.3.pdf",
}

QNUM_RE = re.compile(r"_Q(\d+)_")
CODE_RE = re.compile(r"_((?:\d+\.\d+\.\d+)(?:_\d+\.\d+\.\d+)*)\.pdf$")

OUT_QUESTIONS = ROOT / "9702 Paper1 2025 by topic.pdf"
OUT_ANSWERS = ROOT / "9702 Paper1 2025 by topic (answers).pdf"


# ----------------------------------------------------------------------------
# Load answer key + syllabus
# ----------------------------------------------------------------------------
def load_answer_key():
    return json.loads((Path("/tmp/p1_answerKey.json")).read_text(encoding="utf-8"))


def load_syllabus():
    syl = json.loads((Path("/tmp/p1_syllabus.json")).read_text(encoding="utf-8"))
    topic_title = {}
    sub_title = {}
    for t in syl:
        topic_title[t["topic"]] = t["title"]
        for s in t["subs"]:
            sub_title[s["code"]] = s["title"]
    return topic_title, sub_title


def parse_codes(filename):
    m = CODE_RE.search(filename)
    codes = m.group(1).split("_")
    major = codes[0].split(".")[0]
    sub = codes[0].rsplit(".", 1)[0]
    return major, sub, codes


def sub_key(code):
    return tuple(int(x) for x in code.split("."))


# ----------------------------------------------------------------------------
# Assemble the question list
# ----------------------------------------------------------------------------
def assemble(answer_key):
    session_order = {"m": 0, "s": 1, "w": 2}
    questions = []
    missing = []
    for stem, paper_code, month, pnum in PAPERS:
        m = re.match(r"9702_([msw])\d\d_qp_(\d\d)", stem)
        sess, variant = m.group(1), int(m.group(2))
        sort_key = (session_order[sess], variant)
        keymap = answer_key[paper_code]
        for qnum in range(1, 41):
            files = [f for f in glob.glob(f"{stem}_Q{qnum}_*.pdf") if " copy" not in f]
            canon = CANONICAL.get((stem, qnum))
            if canon is not None and canon in files:
                pdf = canon
            else:
                if not files:
                    missing.append((stem, qnum))
                    continue
                pdf = sorted(files)[0]
                if len(files) > 1:
                    print(f"  [warn] {stem} Q{qnum}: {len(files)} slices, using {pdf}")
            major, sub, codes = parse_codes(pdf)
            ans = keymap.get(f"Q{qnum}", "?")
            questions.append(dict(
                stem=stem, paper_code=paper_code, month=month, pnum=pnum,
                qnum=qnum, pdf=pdf, major=major, sub=sub, codes=codes,
                ans=ans, sort_key=sort_key,
            ))
    return questions, missing


# ----------------------------------------------------------------------------
# Drawing helpers
# ----------------------------------------------------------------------------
PAGE_W, PAGE_H = 595.27, 841.89
MARGIN_L, MARGIN_R = 30.0, 30.0
MARGIN_TOP, MARGIN_BOT = 48.0, 48.0
Q_GAP = 16.0
LABEL_H = 14.0           # height reserved for the per-question paper label
CHIP_COL = 52.0          # right-hand column reserved for the answer chip

WHITE = (0.973, 0.980, 0.988)
INK = (0.102, 0.129, 0.180)
MUTED = (0.580, 0.620, 0.680)
NAVY = (0.043, 0.071, 0.125)
NAVY2 = (0.078, 0.122, 0.208)
CYAN = (0.133, 0.827, 0.933)
MAGENTA = (0.957, 0.447, 0.714)
GREEN = (0.133, 0.690, 0.360)


def text_width(text, fontname, size):
    return fitz.Font(fontname).text_length(text, size)


def draw_text(page, point, text, fontname="helv", size=11, color=INK):
    page.insert_text(point, text, fontsize=size, fontname=fontname, color=color)


def draw_centered(page, cx, y, text, fontname="helv", size=11, color=INK):
    w = text_width(text, fontname, size)
    page.insert_text((cx - w / 2, y), text, fontsize=size, fontname=fontname, color=color)


def new_page(doc):
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, PAGE_H), fill=WHITE, color=None)
    return page


# ----------------------------------------------------------------------------
# Cover, TOC, topic divider
# ----------------------------------------------------------------------------
def make_cover(doc, with_answers):
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    # background
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, PAGE_H), fill=NAVY, color=None)
    # faint grid
    for x in range(0, int(PAGE_W) + 1, 48):
        page.draw_line((x, 0), (x, PAGE_H), color=(0.19, 0.08, 0.26), width=0.5)
    for y in range(0, int(PAGE_H) + 1, 48):
        page.draw_line((0, y), (PAGE_W, y), color=(0.19, 0.08, 0.26), width=0.5)
    # ghost "9702"
    draw_centered(page, PAGE_W / 2, 520, "9702", "hebo", 150, MAGENTA)
    # accent bars
    page.draw_rect(fitz.Rect(0, PAGE_H - 6, PAGE_W, 6), fill=MAGENTA, color=None)
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, 4), fill=CYAN, color=None)
    # eyebrow
    draw_centered(page, PAGE_W / 2, 730, "CAMBRIDGE INTERNATIONAL  ·  AS & A LEVEL PHYSICS",
                  "hebo", 10, CYAN)
    # title
    draw_centered(page, PAGE_W / 2, 470, "PAPER 1", "hebo", 46, WHITE)
    draw_centered(page, PAGE_W / 2, 350, "2025", "hebo", 72, CYAN)
    # rule
    page.draw_line((PAGE_W / 2 - 80, 296), (PAGE_W / 2 + 80, 296), color=CYAN, width=3)
    # subtitle
    draw_centered(page, PAGE_W / 2, 250, "MULTIPLE CHOICE  ·  BY TOPIC", "helv", 13, MUTED)
    badge = "WITH ANSWER KEY" if with_answers else "QUESTIONS ONLY"
    draw_centered(page, PAGE_W / 2, 200, badge, "hebo", 12, WHITE)
    draw_centered(page, PAGE_W / 2, 64, "PHYSICS (9702)  ·  8 PAPERS  ·  320 QUESTIONS",
                  "helv", 9, MUTED)
    return page


def make_toc(doc, topic_title, counts):
    page = new_page(doc)
    draw_centered(page, PAGE_W / 2, PAGE_H - 70, "Contents", "hebo", 24, INK)
    page.draw_line((70, PAGE_H - 82), (PAGE_W - 70, PAGE_H - 82), color=INK, width=1.5)
    y = PAGE_H - 120
    draw_text(page, (70, y + 4), "Topic", "hebo", 11, MUTED)
    draw_text(page, (PAGE_W - 130, y + 4), "Questions", "hebo", 11, MUTED)
    y -= 26
    for major in sorted(counts, key=int):
        label = f"{major}   {topic_title[major]}"
        draw_text(page, (70, y), label, "hebo", 12, INK)
        draw_text(page, (PAGE_W - 130, y), str(counts[major]), "helv", 12, MUTED)
        y -= 30
        if y < 60:
            page = new_page(doc)
            y = PAGE_H - 70
    draw_text(page, (70, y + 20), "Total", "hebo", 12, INK)
    draw_text(page, (PAGE_W - 130, y + 20), str(sum(counts.values())), "hebo", 12, INK)
    return page


def make_topic_divider(doc, major, title, count):
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, PAGE_H), fill=NAVY2, color=None)
    page.draw_rect(fitz.Rect(0, PAGE_H - 6, PAGE_W, 6), fill=MAGENTA, color=None)
    # big topic number
    draw_centered(page, PAGE_W / 2, 470, major, "hebo", 200, MAGENTA)
    draw_centered(page, PAGE_W / 2, 330, title, "hebo", 30, WHITE)
    page.draw_line((PAGE_W / 2 - 60, 300), (PAGE_W / 2 + 60, 300), color=CYAN, width=3)
    draw_centered(page, PAGE_W / 2, 250, f"{count} questions", "helv", 13, MUTED)
    return page


# ----------------------------------------------------------------------------
# Flowing question layout
# ----------------------------------------------------------------------------
class Flow:
    def __init__(self, doc, with_answers):
        self.doc = doc
        self.with_answers = with_answers
        self.content_w = PAGE_W - MARGIN_L - MARGIN_R - (CHIP_COL if with_answers else 0.0)
        self.page = None
        self.y = MARGIN_TOP

    def new_page(self):
        self.page = new_page(self.doc)
        self.y = MARGIN_TOP

    def ensure(self, height):
        if self.page is None or self.y + height > PAGE_H - MARGIN_BOT:
            self.new_page()

    def add_subheader(self, text):
        h = 24.0
        self.ensure(h)
        draw_text(self.page, (MARGIN_L, self.y + 4), text, "hebo", 12, CYAN)
        self.page.draw_line((MARGIN_L, self.y + 13), (MARGIN_L + self.content_w, self.y + 13),
                            color=(0.85, 0.88, 0.92), width=0.8)
        self.y += h

    def add_question(self, pdf_path, qnum, ans, label):
        src = fitz.open(pdf_path)
        sp = src[0]
        sr = sp.rect
        scale = self.content_w / sr.width
        h = sr.height * scale
        total = LABEL_H + h
        self.ensure(total)
        # paper / question label
        draw_text(self.page, (MARGIN_L, self.y + 10.0), label, "hebo", 9, (0.42, 0.48, 0.58))
        # question slice
        top = self.y + LABEL_H
        rect = fitz.Rect(MARGIN_L, top, MARGIN_L + self.content_w, top + h)
        self.page.show_pdf_page(rect, src, 0, keep_proportion=True)
        if self.with_answers and ans and ans != "?":
            self.draw_chip(ans, top + h / 2.0)
        self.y += total + Q_GAP
        src.close()

    def draw_chip(self, ans, cy):
        cx = PAGE_W - MARGIN_R - CHIP_COL / 2.0
        r = 15.0
        self.page.draw_circle((cx, cy), r, fill=GREEN, color=None)
        self.page.draw_circle((cx, cy), r, color=WHITE, width=1.2)
        draw_centered(self.page, cx, cy - 6.0, ans, "hebo", 15, WHITE)


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
def build(with_answers, out_path, topic_title, sub_title, questions):
    by_topic = defaultdict(list)
    for q in questions:
        by_topic[q["major"]].append(q)

    counts = {m: len(v) for m, v in by_topic.items()}

    doc = fitz.open()
    toc = []  # (level, title, page_1based)

    make_cover(doc, with_answers)
    toc.append((1, "Cover", 1))

    page_no = 2  # 1-based page the next content starts on (cover=1)
    flow = Flow(doc, with_answers)

    for major in sorted(by_topic, key=int):
        qs = by_topic[major]
        # order: sub-topic -> paper session -> variant -> qnum
        qs.sort(key=lambda q: (sub_key(q["sub"]), q["sort_key"], q["qnum"]))
        start_page = page_no
        make_topic_divider(doc, major, topic_title[major], len(qs))
        toc.append((1, f"{major}  {topic_title[major]}", page_no))
        page_no += 1

        flow.page = None
        flow.y = MARGIN_TOP
        current_sub = None
        for q in qs:
            if q["sub"] != current_sub:
                current_sub = q["sub"]
                label = f"{current_sub}   {sub_title.get(current_sub, '')}"
                flow.add_subheader(label)
            qlabel = f"{q['month']} · {q['pnum']} · Q{q['qnum']}"
            flow.add_question(q["pdf"], q["qnum"], q["ans"], qlabel)
        # advance page counter by pages actually emitted in this topic
        pages_emitted = doc.page_count - (page_no - 1)
        page_no += pages_emitted

    doc.set_toc(toc)
    doc.save(str(out_path), garbage=4, deflate=True)
    print(f"Wrote {out_path.name}  ({doc.page_count} pages)")
    doc.close()


def main():
    answer_key = load_answer_key()
    topic_title, sub_title = load_syllabus()

    questions, missing = assemble(answer_key)
    print(f"Assembled {len(questions)} questions.")
    if missing:
        print("MISSING slices:")
        for m in missing:
            print("  ", m)
    # sanity
    assert len(questions) == 320, f"expected 320 questions, got {len(questions)}"
    assert all(q["ans"] != "?" for q in questions), "some answers missing"
    per_paper = defaultdict(int)
    for q in questions:
        per_paper[q["stem"]] += 1
    assert all(v == 40 for v in per_paper.values()), f"bad per-paper counts: {dict(per_paper)}"

    build(False, OUT_QUESTIONS, topic_title, sub_title, questions)
    build(True, OUT_ANSWERS, topic_title, sub_title, questions)


if __name__ == "__main__":
    main()
