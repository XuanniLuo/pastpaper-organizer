# -*- coding: utf-8 -*-
"""
Build the combined Physics Bowl PDF collection (合集).

Structure:
  - Cover / 目录 (topic index).
  - Answer-key page.
  - Per topic: a chapter front page consolidating that topic's 知识点 & 公式,
    then every question with the official solution pasted underneath.

Output: PhysicsBowl_2019-2026_按知识点合集.pdf
"""
import json
import os
import re

import pymupdf

DATA_DIR = "physicsbowl-data"
OUT = "PhysicsBowl_2019-2026_按知识点合集.pdf"

YEARS = ["2019", "2021", "2022", "2023", "2024", "2025", "2026"]

PAGE_W, PAGE_H = 612.0, 792.0
MARGIN = 40.0
TOP_MARGIN = 56.0
HEADER_H = 24.0
GAP = 10.0
BOTTOM_MARGIN = 44.0
SEP_H = 10.0        # thin black separator line above each question
BLANK_H = 100.0     # blank space below each question (student work)
BLANK_LINES = 4

CJK = "HGR"            # Hiragino Sans GB (professional Latin + full CJK)
CJK_FILE = "/System/Library/Fonts/Hiragino Sans GB.ttc"
_cjk_font = pymupdf.Font(fontfile=CJK_FILE)
LATIN = "helv"
LATIN_B = "hebo"

INK = (0.16, 0.16, 0.16)
GREY = (0.45, 0.42, 0.38)
ACCENT = (0.24, 0.38, 0.55)
ACCENT_DARK = (0.16, 0.26, 0.38)
ANSWER_GREEN = (0.11, 0.42, 0.22)
LABEL = (0.62, 0.34, 0.16)
DIVIDER_BG = (0.95, 0.94, 0.91)

SUP_CHARS = '⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ'
SUB_CHARS = '₀₁₂₃₄₅₆₇₈₉ₖₑₙₜₛₐₒₓₚᵥᵢᵣᵤ₊₋'
SUP_TO = dict(zip(SUP_CHARS, '0123456789-+n'))
SUB_TO = dict(zip(SUB_CHARS, '0123456789kentsaoxpviru+-'))
# Hiragino lacks these glyphs -> ASCII equivalents
MISC_REPL = {'⇒': '=>', '½': '1/2', '¾': '3/4', '⅓': '1/3', '⅖': '2/5', '↔': '/'}


def norm(s):
    s = s.replace('−', '-').replace('ṁ', 'dm/dt').replace('v̄', 'v_avg')
    for k, v in MISC_REPL.items():
        s = s.replace(k, v)
    return s


def tlen(s, font, size):
    if font == CJK:
        return _cjk_font.text_length(s, fontsize=size)
    return pymupdf.get_text_length(s, fontname=font, fontsize=size)


def _atoms(s):
    """Split text into (text, mode) atoms; mode in {'n','sup','sub'}."""
    atoms = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in SUP_TO:
            j = i + 1
            while j < n and s[j] in SUP_TO:
                j += 1
            atoms.append((''.join(SUP_TO[x] for x in s[i:j]), 'sup'))
            i = j
        elif c in SUB_TO:
            j = i + 1
            while j < n and s[j] in SUB_TO:
                j += 1
            atoms.append((''.join(SUB_TO[x] for x in s[i:j]), 'sub'))
            i = j
        elif ord(c) > 0x2E80:
            atoms.append((c, 'n'))
            i += 1
        else:
            j = i
            buf = ''
            while j < n and ord(s[j]) <= 0x2E80 and s[j] not in SUP_TO and s[j] not in SUB_TO:
                buf += s[j]
                j += 1
            atoms.append((buf, 'n'))
            i = j
    return atoms


def _atom_w(text, mode, size):
    fs = size * 0.72 if mode != 'n' else size
    return _cjk_font.text_length(text, fontsize=fs)


def _wrap_atoms(atoms, width, size):
    lines, cur, cur_w = [], [], 0.0
    for atom in atoms:
        w = _atom_w(atom[0], atom[1], size)
        if cur and cur_w + w > width:
            lines.append(cur)
            cur, cur_w = [atom], w
        else:
            cur.append(atom)
            cur_w += w
    if cur:
        lines.append(cur)
    return lines


def _line_h(size):
    return size * 1.6


def rich_height(text, width, size):
    return len(_wrap_atoms(_atoms(norm(text)), width, size)) * _line_h(size)


def render_rich(flow, x, y_top, width, text, size, color):
    """Render text with real superscripts/subscripts, wrapping to `width`. Return bottom y."""
    lines = _wrap_atoms(_atoms(norm(text)), width, size)
    tw = pymupdf.TextWriter(flow.page.rect, color=color)
    baseline = y_top + size
    for line in lines:
        cx = x
        for t, mode in line:
            fs = size * 0.72 if mode != 'n' else size
            dy = -size * 0.28 if mode == 'sup' else (size * 0.16 if mode == 'sub' else 0.0)
            tw.append((cx, baseline + dy), t, font=_cjk_font, fontsize=fs)
            cx += _cjk_font.text_length(t, fontsize=fs)
        baseline += _line_h(size)
    tw.write_text(flow.page)
    return y_top + len(lines) * _line_h(size)


def load_questions():
    by_topic = {}
    answer_keys = {}
    for year in YEARS:
        data = json.load(open(os.path.join(DATA_DIR, f"PB{year}.json"), encoding="utf-8"))
        answer_keys[year] = {}
        for q in data["questions"]:
            q["year"] = year
            by_topic.setdefault(q["code"], []).append(q)
            answer_keys[year][q["qnum"]] = q["answer"]
    for code in by_topic:
        by_topic[code].sort(key=lambda q: (int(q["year"]), q["qnum"]))
    return by_topic, answer_keys


def topic_list():
    from physicsbowl_categorize import TOPICS
    return TOPICS


class Flow:
    def __init__(self):
        self.doc = pymupdf.open()
        self.scratch = pymupdf.open()
        self.page = None
        self.y = 0.0
        self.n = 0
        self.slice_cache = {}
        self._new_page()

    def _new_page(self):
        if self.page is not None:
            self._footer()
        self.page = self.doc.new_page(width=PAGE_W, height=PAGE_H)
        self.n += 1
        self.y = TOP_MARGIN

    def _footer(self):
        r = f"第 {self.n} 页"
        w = tlen(r, CJK, 8)
        self.page.insert_text((PAGE_W - MARGIN - w, PAGE_H - 26), r, fontname=CJK, fontfile=CJK_FILE, fontsize=8, color=GREY)

    def ensure(self, h):
        if self.y + h > PAGE_H - BOTTOM_MARGIN:
            self._new_page()

    def measure(self, text, width, size):
        sp = self.scratch.new_page(width=PAGE_W, height=PAGE_H)
        r = pymupdf.Rect(0, 0, width, 600)
        unused = sp.insert_textbox(r, text, fontname=CJK, fontfile=CJK_FILE, fontsize=size)
        return max(600 - unused, size * 1.2)

    def get_slice(self, pdf):
        if pdf not in self.slice_cache:
            self.slice_cache[pdf] = pymupdf.open(pdf)
        return self.slice_cache[pdf]

    def finish(self):
        self._footer()
        for d in self.slice_cache.values():
            d.close()
        self.scratch.close()
        self.doc.save(OUT, deflate=True, garbage=3)
        self.doc.close()


def stamp_footer(flow, label=""):
    r = f"第 {flow.n} 页"
    w = tlen(r, CJK, 8)
    flow.page.insert_text((PAGE_W - MARGIN - w, PAGE_H - 26), r, fontname=CJK, fontfile=CJK_FILE, fontsize=8, color=GREY)
    if label:
        lw = tlen(label, CJK, 8)
        flow.page.insert_text(((PAGE_W - lw) / 2, PAGE_H - 26), label, fontname=CJK, fontfile=CJK_FILE, fontsize=8, color=GREY)


def add_cover(flow):
    p = flow.page
    p.draw_rect(pymupdf.Rect(0, 0, PAGE_W, 10), color=ACCENT, fill=ACCENT)
    # main title: "Physics Bowl  物理碗"
    title_en = "Physics Bowl"
    title_zh = "物理碗"
    size = 36
    w_en = tlen(title_en, LATIN_B, size)
    w_zh = tlen(title_zh, CJK, size)
    gap = 22
    x = (PAGE_W - (w_en + gap + w_zh)) / 2
    p.insert_text((x, 250), title_en, fontname=LATIN_B, fontsize=size, color=INK)
    p.insert_text((x + w_en + gap, 250), title_zh, fontname=CJK, fontfile=CJK_FILE, fontsize=size, color=INK)
    date = "December 2026"
    p.insert_text(((PAGE_W - tlen(date, LATIN, 17)) / 2, 312), date, fontname=LATIN, fontsize=17, color=ACCENT_DARK)
    subtitle = "Topic-Organized Question Bank"
    p.insert_text(((PAGE_W - tlen(subtitle, LATIN, 14)) / 2, 352), subtitle, fontname=LATIN, fontsize=14, color=GREY)
    years = "2019 · 2021 · 2022 · 2023 · 2024 · 2025 · 2026   （2020 卷暂缺）"
    p.insert_text(((PAGE_W - tlen(years, CJK, 12)) / 2, 392), years, fontname=CJK, fontfile=CJK_FILE, fontsize=12, color=INK)
    note = "每章首页附知识点清单 · 每题附官方解析"
    p.insert_text(((PAGE_W - tlen(note, CJK, 11)) / 2, 422), note, fontname=CJK, fontfile=CJK_FILE, fontsize=11, color=GREY)


def add_toc(flow, by_topic, topics):
    flow._new_page()
    p = flow.page
    p.insert_text((MARGIN, 70), "目录", fontname=CJK, fontfile=CJK_FILE, fontsize=20, color=INK)
    p.insert_text((MARGIN + tlen("目录", CJK, 20) + 14, 70), "Contents",
                  fontname=LATIN_B, fontsize=20, color=INK)
    y = 120
    positions = []
    for code, en, zh in topics:
        count = len(by_topic.get(code, []))
        name = f"{code:2d}. {en}   {zh}"
        p.insert_text((MARGIN, y), name, fontname=CJK, fontfile=CJK_FILE, fontsize=11.5, color=INK)
        cstr = f"{count} 题"
        p.insert_text((MARGIN + tlen(name, CJK, 11.5) + 12, y), cstr, fontname=CJK, fontfile=CJK_FILE, fontsize=9, color=GREY)
        positions.append((code, y))
        y += 30
    total = sum(len(v) for v in by_topic.values())
    p.insert_text((MARGIN, y + 6), f"共 {total} 题 · {total} questions · 7 papers",
                  fontname=CJK, fontfile=CJK_FILE, fontsize=11, color=ACCENT_DARK)
    return positions


def fill_toc(positions, topic_pages, answer_pages):
    doc = pymupdf.open(OUT)
    p = doc[1]
    for code, y in positions:
        pg = topic_pages.get(code)
        if pg is None:
            continue
        apg = answer_pages.get(code)
        # topic start page (right-aligned, bold)
        s = str(pg)
        w = pymupdf.get_text_length(s, fontname="hebo", fontsize=11.5)
        x_topic = PAGE_W - MARGIN - w
        p.insert_text((x_topic, y), s, fontname="hebo", fontsize=11.5, color=ACCENT_DARK)
        # answer page (grey, left of topic page)
        if apg is not None:
            astr = f"答案 {apg}"
            aw = tlen(astr, CJK, 10)
            p.insert_text((x_topic - aw - 14, y + 1), astr, fontname=CJK, fontfile=CJK_FILE, fontsize=10, color=GREY)
    tmp = OUT + ".tmp"
    doc.save(tmp, deflate=True, garbage=3)
    doc.close()
    os.replace(tmp, OUT)


def collect_concepts(qs):
    concepts = []
    for q in qs:
        co = norm(q.get("concept", "").strip()).rstrip('。').strip()
        if co and co not in concepts:
            concepts.append(co)
    return concepts


def add_divider(flow, code, en, zh, count, concepts):
    flow._new_page()
    p = flow.page
    p.draw_rect(pymupdf.Rect(0, 0, PAGE_W, PAGE_H), color=DIVIDER_BG, fill=DIVIDER_BG)
    p.draw_rect(pymupdf.Rect(MARGIN, 70, 150, 78), color=ACCENT, fill=ACCENT)
    p.insert_text((MARGIN + 26, 77), f"{code}", fontname=LATIN_B, fontsize=34, color=(1, 1, 1))
    p.insert_text((170, 66), en, fontname=LATIN_B, fontsize=22, color=INK)
    p.insert_text((170, 98), zh, fontname=CJK, fontfile=CJK_FILE, fontsize=18, color=ACCENT_DARK)
    p.insert_text((170, 128), f"{count} questions · {count} 题", fontname=CJK, fontfile=CJK_FILE, fontsize=11, color=GREY)
    stamp_footer(flow, f"{code}. {zh}")

    # 知识点 bullet list (formulas removed)
    content_w = PAGE_W - 2 * MARGIN
    flow.y = 172
    p = flow.page
    p.insert_text((MARGIN, flow.y), "知识点", fontname=CJK, fontfile=CJK_FILE, fontsize=12, color=ACCENT_DARK)
    flow.y += 18
    for co in concepts:
        w = PAGE_W - MARGIN - (MARGIN + 18)
        ch = rich_height(co, w, 10)
        flow.ensure(ch + 4)
        p = flow.page
        p.insert_text((MARGIN, flow.y + 10), "•", fontname=LATIN_B, fontsize=11, color=ACCENT)
        flow.y = render_rich(flow, MARGIN + 18, flow.y, w, co, 10, INK) + 4


def add_question_header(flow, y, year, qnum, answer):
    p = flow.page
    p.insert_text((MARGIN, y + 14), f"{year} · Q{qnum:02d}", fontname=LATIN_B, fontsize=12, color=INK)
    if not answer:
        return
    box_w, box_h = 30, 20
    bx = PAGE_W - MARGIN - box_w
    p.draw_rect(pymupdf.Rect(bx, y, bx + box_w, y + box_h), color=ANSWER_GREEN, fill=ANSWER_GREEN)
    letter = answer or "?"
    lw = tlen(letter, LATIN_B, 12)
    p.insert_text((bx + (box_w - lw) / 2, y + 14.5), letter, fontname=LATIN_B, fontsize=12, color=(1, 1, 1))
    lw2 = tlen("答案", CJK, 9)
    p.insert_text((bx - lw2 - 6, y + 14), "答案", fontname=CJK, fontfile=CJK_FILE, fontsize=9, color=GREY)


def render_question(flow, q, full=True):
    qd = flow.get_slice(q["pdf"])
    qh = qd[0].rect.height
    has_sol = full and bool(q.get("ans_pdf"))
    sd = flow.get_slice(q["ans_pdf"]) if has_sol else None
    sh = sd[0].rect.height if has_sol else 0

    trans = q.get("translation", "").strip() if full else ""
    content_w = PAGE_W - 2 * MARGIN
    trans_lw = tlen("翻译：", CJK, 10)
    trans_w = PAGE_W - MARGIN - (MARGIN + trans_lw)
    trans_h = rich_height(trans, trans_w, 10) + 4 if trans else 0

    sol_label_h = 18 if has_sol else 0
    fixed = SEP_H + HEADER_H + trans_h + sol_label_h + BLANK_H + GAP + 10
    usable = PAGE_H - TOP_MARGIN - BOTTOM_MARGIN
    avail = usable - fixed
    total_slices = qh + (sh + 6 if has_sol else 0)
    scale = min(1.0, avail / total_slices)
    rqh = qh * scale
    rsh = sh * scale

    flow.ensure(SEP_H + HEADER_H + rqh + trans_h + sol_label_h + rsh + BLANK_H + GAP + 10)

    # thin black separator line above each question
    flow.page.draw_line(pymupdf.Point(MARGIN, flow.y + 4), pymupdf.Point(PAGE_W - MARGIN, flow.y + 4),
                        color=(0.0, 0.0, 0.0), width=0.6)
    flow.y += SEP_H

    y = flow.y
    add_question_header(flow, y, q["year"], q["qnum"], q["answer"] if full else "")
    y += HEADER_H

    qw = PAGE_W * scale
    x = (PAGE_W - qw) / 2
    flow.page.show_pdf_page(pymupdf.Rect(x, y, x + qw, y + rqh), qd, 0)
    y += rqh + 3

    if trans:
        flow.page.insert_text((MARGIN, y + 10), "翻译：", fontname=CJK, fontfile=CJK_FILE, fontsize=10, color=LABEL)
        y = render_rich(flow, MARGIN + trans_lw, y, trans_w, trans, 10, INK) + 2

    if has_sol:
        flow.page.insert_text((MARGIN, y + 2), "官方解析", fontname=CJK, fontfile=CJK_FILE, fontsize=10, color=ANSWER_GREEN)
        y += sol_label_h
        sw = PAGE_W * scale
        x = (PAGE_W - sw) / 2
        flow.page.show_pdf_page(pymupdf.Rect(x, y, x + sw, y + rsh), sd, 0)
        y += rsh

    # blank ruled space for student work
    y += 6
    for i in range(BLANK_LINES):
        ly = y + i * (BLANK_H / BLANK_LINES)
        flow.page.draw_line(pymupdf.Point(MARGIN, ly), pymupdf.Point(PAGE_W - MARGIN, ly),
                            color=(0.88, 0.88, 0.88), width=0.4)
    flow.y = y + BLANK_H


def render_answer_entry(flow, q):
    trans = q.get("translation", "").strip()
    trans_lw = tlen("翻译：", CJK, 10)
    trans_w = PAGE_W - MARGIN - (MARGIN + trans_lw)
    trans_h = rich_height(trans, trans_w, 10) + 4 if trans else 0
    has_sol = bool(q.get("ans_pdf"))
    sd = flow.get_slice(q["ans_pdf"]) if has_sol else None
    sh = sd[0].rect.height if has_sol else 0
    usable = PAGE_H - TOP_MARGIN - BOTTOM_MARGIN
    scale = min(1.0, (usable - 24 - trans_h - 18) / max(sh, 1)) if has_sol else 1.0
    rsh = sh * scale if has_sol else 0

    total = 24 + trans_h + (18 + rsh if has_sol else 0) + 12
    flow.ensure(total)

    y = flow.y
    p = flow.page
    head = f"{q['year']} · Q{q['qnum']:02d} · 答案"
    p.insert_text((MARGIN, y + 12), head, fontname=CJK, fontfile=CJK_FILE, fontsize=12, color=INK)
    p.insert_text((MARGIN + tlen(head, CJK, 12) + 6, y + 12), q.get("answer", "?"),
                  fontname=LATIN_B, fontsize=12, color=ANSWER_GREEN)
    y += 24

    if trans:
        p = flow.page
        p.insert_text((MARGIN, y + 9), "翻译：", fontname=CJK, fontfile=CJK_FILE, fontsize=10, color=LABEL)
        y = render_rich(flow, MARGIN + trans_lw, y, trans_w, trans, 10, INK) + 6

    if has_sol:
        p = flow.page
        p.insert_text((MARGIN, y + 9), "官方解析", fontname=CJK, fontfile=CJK_FILE, fontsize=10, color=ANSWER_GREEN)
        y += 16
        sw = PAGE_W * scale
        x = (PAGE_W - sw) / 2
        flow.page.show_pdf_page(pymupdf.Rect(x, y, x + sw, y + rsh), sd, 0)
        y += rsh + 14
    else:
        y += 6
    flow.y = y


def add_answer_section(flow, qs):
    flow._new_page()
    p = flow.page
    p.insert_text((MARGIN, TOP_MARGIN), "答案与解析", fontname=CJK, fontfile=CJK_FILE, fontsize=18, color=ACCENT_DARK)
    p.insert_text((MARGIN + tlen("答案与解析", CJK, 18) + 14, TOP_MARGIN), "Answers & Solutions",
                  fontname=LATIN_B, fontsize=18, color=ACCENT_DARK)
    flow.y = TOP_MARGIN + 34
    for q in qs:
        render_answer_entry(flow, q)
    return flow.n


def build():
    topics = topic_list()
    by_topic, _ = load_questions()
    flow = Flow()

    add_cover(flow)
    toc_positions = add_toc(flow, by_topic, topics)

    topic_pages = {}
    answer_pages = {}
    for code, en, zh in topics:
        qs = by_topic.get(code, [])
        if not qs:
            continue
        concepts = collect_concepts(qs)
        add_divider(flow, code, en, zh, len(qs), concepts)
        topic_pages[code] = flow.n
        flow._new_page()
        examples, practice = qs[:4], qs[4:]
        for q in examples:
            render_question(flow, q, full=True)
        if practice:
            lab = "练 习"
            flow.ensure(30)
            flow.page.insert_text(((PAGE_W - tlen(lab, CJK, 12)) / 2, flow.y + 12),
                                  lab, fontname=CJK, fontfile=CJK_FILE, fontsize=12, color=GREY)
            flow.y += 28
            for q in practice:
                render_question(flow, q, full=False)
            answer_pages[code] = add_answer_section(flow, practice)

    flow.finish()
    fill_toc(toc_positions, topic_pages, answer_pages)
    print("Wrote", OUT, "with", flow.n, "pages")


if __name__ == "__main__":
    build()
