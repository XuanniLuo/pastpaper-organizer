# -*- coding: utf-8 -*-
"""
Build a "Momentum" (动量) topic worksheet for Cambridge IGCSE 0625 Physics,
matching the reference "Moment Topic Question" format (inline section headings,
"Page N of NN" footer, depu-logo cover).

Outputs:
   0625_Momentum_Topic_Question.pdf          — questions only
   0625_Momentum_Topic_Question_Answers.pdf  — MCQ answers + mark scheme
"""
import json
import os

import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter

import build_paper4_by_topic as B

W, H = A4
NAVY = HexColor('#1f2a44')
GOLD = HexColor('#c9a24b')
GREY = HexColor('#5a6470')
INK = HexColor('#262626')
CN = B.CN
MATH_FONT = B.MATH_FONT
MATH_FONT_B = B.MATH_FONT_B

html_to_text = B.html_to_text
wrap = B.wrap
Builder = B.Builder

OUT_Q = '0625_Momentum_Topic_Question.pdf'
OUT_A = '0625_Momentum_Topic_Question_Answers.pdf'
LOGO = 'depu_logo.png'
DATE = '11 Nov. 2026'
STUDENT = 'Abi | ibc physics | 4'

MCQ_SELECT = [
    ('0625/22/F/M/22', 'Q10'), ('0625/21/M/J/22', 'Q9'), ('0625/23/M/J/22', 'Q9'),
    ('0625/21/O/N/22', 'Q7'), ('0625/23/O/N/22', 'Q7'), ('0625/23/O/N/23', 'Q7'),
    ('0625/21/M/J/24', 'Q6'), ('0625/23/M/J/24', 'Q7'), ('0625/21/O/N/24', 'Q7'),
    ('0625/22/F/M/25', 'Q6'), ('0625/22/F/M/25', 'Q8'), ('0625/22/M/J/25', 'Q7'),
    ('0625/23/M/J/25', 'Q8'), ('0625/23/O/N/25', 'Q8'), ('0625/22/F/M/26', 'Q7'),
    ('0625/21/M/J/26', 'Q7'),
]

THEORY_SELECT = [
    'igcse-slices/0625_w22_qp_43_Q02.pdf',   # tennis ball — momentum change & impulse (14m)
    'igcse-slices/0625_m25_qp_42_Q02.pdf',   # trolley collision — conservation of momentum (10m)
    'igcse-slices/0625_w24_qp_42_Q02.pdf',   # golf ball — momentum, impulse & force (7m)
]

SUMMARY = [
    ('1.6  动量Momentum', [
        'definition 定义：momentum = mass × velocity（动量 = 质量 × 速度）',
        '回答定义题：momentum is the product of mass and velocity',
        'equation 公式：p = mv',
        'vector 矢量：momentum is a vector, in the same direction as velocity（动量是矢量，方向与速度相同）',
        'unit 单位：kg m/s（或 N s）',
    ]),
    ('1.6  冲量Impulse', [
        'definition 定义：impulse = force × time（冲量 = 力 × 作用时间）',
        'impulse is the product of the force and the time for which the force acts',
        'equation 公式：impulse = FΔt = Δ(mv)（冲量 = 动量的变化量）',
        '冲量–动量定理：impulse = change in momentum',
        'unit 单位：N s（与动量单位相同）',
    ]),
    ('1.6  动量守恒Conservation of momentum', [
        'principle 原理：when there is no resultant external force, total momentum is conserved',
        '（合外力为零时，系统的总动量守恒）',
        'equation 公式：m₁u₁ + m₂u₂ = m₁v₁ + m₂v₂（一维）',
        'application 应用：碰撞 collisions、爆炸 explosions',
        'note 注意：动量是矢量，要先规定正方向 (take one direction as positive)',
    ]),
    ('1.6  合力与动量变化Force and momentum', [
        'definition 定义：resultant force = change in momentum per unit time（合力 = 单位时间内动量的变化量）',
        'equation 公式：F = Δp / Δt = Δ(mv) / Δt',
        '这是牛顿第二定律的另一种表述 (another form of Newton’s second law)',
    ]),
]


def load_mcq():
    data = json.load(open('/tmp/igcse_momentum_mcq.json', encoding='utf-8'))
    ans = json.load(open('/tmp/igcse_ans.json', encoding='utf-8'))
    by_key = {}
    for e in data:
        by_key.setdefault((e['paper'], e['qnum']), e)
    sel = []
    for key in MCQ_SELECT:
        e = dict(by_key.get(key))
        e['ans'] = (ans.get(e['paper']) or {}).get(e['qnum'], '?')
        sel.append(e)
    return sel


def load_theory():
    data = json.load(open('/tmp/igcse_momentum_theory.json', encoding='utf-8'))
    by_pdf = {q['pdf']: q for q in data}
    return [by_pdf[p] for p in THEORY_SELECT]


def wrap_measured(text, font, size, maxw):
    lines, cur = [], ''
    for ch in text:
        if not cur:
            cur = ch
        elif stringWidth(cur + ch, font, size) <= maxw:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def section_heading(c, en, cn, y):
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 16)
    c.drawString(55, y, en)
    en_w = stringWidth(en, 'Helvetica-Bold', 16)
    c.setFont(CN, 14)
    c.drawString(55 + en_w + 6, y - 1, cn)
    c.setStrokeColor(GOLD); c.setLineWidth(2)
    c.line(55, y - 8, 180, y - 8)


def pdf_to_pngs(src, base, dpi):
    d = pymupdf.open(src)
    paths = []
    for i in range(d.page_count):
        pix = d[i].get_pixmap(matrix=pymupdf.Matrix(dpi / 72, dpi / 72))
        p = f'/tmp/{base}_{i}.png'
        pix.save(p)
        paths.append(p)
    d.close()
    return paths


def draw_fitted(c, png, cx, top_y, max_w, max_h):
    """Draw image centered horizontally, top-aligned at top_y; return actual height."""
    ir = ImageReader(png)
    iw, ih = ir.getSize()
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    c.drawImage(png, cx - w / 2, top_y - h, width=w, height=h,
                preserveAspectRatio=True, mask='auto')
    return h


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------
def cover(c):
    c.setFillColor(HexColor('#ffffff')); c.rect(0, 0, W, H, fill=1, stroke=0)
    logo_w = 340.0
    ir = ImageReader(LOGO)
    iw, ih = ir.getSize()
    logo_h = logo_w * ih / iw
    c.drawImage(LOGO, (W - logo_w) / 2, H - 90 - logo_h, width=logo_w, height=logo_h,
                preserveAspectRatio=True, mask='auto')
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 30)
    c.drawCentredString(W / 2, H - 190, 'Momentum Topic Question')
    c.setFillColor(GREY); c.setFont('Helvetica', 14)
    c.drawCentredString(W / 2, H - 245, DATE)
    c.setFont('Helvetica-Bold', 13); c.setFillColor(INK)
    c.drawCentredString(W / 2, H - 275, STUDENT)
    c.setFont('Helvetica-Bold', 12); c.setFillColor(NAVY)
    c.drawString(110, 400, 'Name:')
    c.drawString(110, 370, 'Class:')
    c.setStrokeColor(HexColor('#b9bfc8')); c.setLineWidth(1)
    c.line(175, 404, W - 110, 404)
    c.line(175, 374, W - 110, 374)
    c.showPage()


def summary_page(c):
    c.setFillColor(HexColor('#ffffff')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(NAVY); c.setFont(CN, 17)
    c.drawString(55, H - 70, '知识点总结・ Momentum（动量）')
    c.setStrokeColor(GOLD); c.setLineWidth(2)
    c.line(55, H - 82, 145, H - 82)

    y = H - 112
    for heading, bullets in SUMMARY:
        if y < 80:
            c.showPage(); y = H - 60
        c.setFillColor(NAVY); c.setFont(CN, 12)
        c.drawString(55, y, heading)
        y -= 18
        c.setFillColor(INK); c.setFont(CN, 10.5)
        for b in bullets:
            for ln in wrap_measured('●  ' + b, CN, 10.5, W - 120):
                if y < 60:
                    c.showPage(); y = H - 60
                c.drawString(70, y, ln)
                y -= 15.5
            y -= 1
        y -= 8
    c.showPage()


def mcq_page(c, items, section_title=None):
    c.setFillColor(HexColor('#ffffff')); c.rect(0, 0, W, H, fill=1, stroke=0)
    top = 46.0
    if section_title:
        section_heading(c, 'Section A · Multiple Choice', '（选择题）', H - 56)
        top = 88.0
    n = len(items)
    bot = 40.0
    gap = 14.0
    slot_h = (H - top - bot - (n - 1) * gap) / n
    for i, (num, png, paper_full) in enumerate(items):
        y_top = H - top - i * (slot_h + gap)
        c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 13)
        c.drawString(55, y_top - 4, f'Question {num}')
        c.setFillColor(GREY); c.setFont(CN, 9)
        c.drawString(55, y_top - 21, '（' + paper_full.replace('·', '・') + '）')
        img_h = slot_h - 34
        draw_fitted(c, png, W / 2, y_top - 26, W - 110, img_h)
    c.showPage()


def structured_pages(c, q, num, first):
    c.setFillColor(HexColor('#ffffff')); c.rect(0, 0, W, H, fill=1, stroke=0)
    top = 56.0
    if first:
        section_heading(c, 'Section B · Structured Questions', '（大题）', H - 56)
        top = 100.0
    y = H - top
    # question header
    title = html_to_text(q.get('title', ''))
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 12.5)
    for ln in wrap(f'Question {num} — {title}', 76):
        c.drawString(55, y, ln)
        y -= 16
    c.setFillColor(INK); c.setFont('Helvetica', 11)
    c.drawString(55, y, f'[{q["marks"]} marks]')
    y -= 16
    c.setFillColor(GREY); c.setFont(CN, 9)
    c.drawString(55, y, '（' + q['paper_full'].replace('·', '・') + '）')
    y -= 22
    # images
    pngs = q['_pngs']
    for png in pngs:
        h = draw_fitted(c, png, W / 2, y, W - 110, H - y - 40)
        y -= (h + 20)
        if y < 60:
            c.showPage()
            c.setFillColor(HexColor('#ffffff')); c.rect(0, 0, W, H, fill=1, stroke=0)
            y = H - 40
    c.showPage()


def mcq_answer_page(c, mcqs):
    c.setFillColor(HexColor('#5b1f2e')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(HexColor('#d9b98c')); c.rect(0, H - 10, W, 10, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 30)
    c.drawString(55, H - 120, 'Answer Key  ·  Multiple choice')
    c.setFont(CN, 13); c.setFillColor(HexColor('#e9d6c2'))
    c.drawString(55, H - 150, '选择题答案')
    y = H - 190
    for i in range(0, len(mcqs), 6):
        row = mcqs[i:i + 6]
        c.setFont(MATH_FONT_B, 12); c.setFillColor(HexColor('#ffffff'))
        c.drawString(70, y, '    '.join(f'{m["num"]:>2}  {m["ans"]}' for m in row))
        y -= 26
    c.showPage()


def structured_answer_page(c, qs):
    y = H - 60
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 16)
    c.drawString(55, y, 'Mark scheme  ·  Structured questions')
    c.setStrokeColor(GOLD); c.setLineWidth(2); c.line(55, y - 8, 150, y - 8)
    y -= 30
    for q in qs:
        head = (f"Q{q['num']}  —  {html_to_text(q.get('title', ''))}"
                f"   [{q['marks']} marks]   ·   {q.get('paper_full', '')}")
        for ln in wrap(head, 96):
            if y < 70:
                c.showPage(); y = H - 60
            c.setFont(MATH_FONT_B, 10.5); c.setFillColor(NAVY)
            c.drawString(55, y, ln)
            y -= 16
        c.setFont(MATH_FONT, 9.5); c.setFillColor(INK)
        for p in q.get('parts', []):
            label = p.get('label', '')
            marks = p.get('marks', '')
            ans = html_to_text(p.get('answer', '') or '')
            segs = ans.split('\n') or ['']
            labelstr = f'{label}  [{marks}]'
            lw = stringWidth(labelstr + '  ', MATH_FONT_B, 9.5)
            for j, ln in enumerate(wrap(segs[0], 94)):
                if y < 58:
                    c.showPage(); y = H - 60
                if j == 0:
                    c.setFont(MATH_FONT_B, 9.5); c.setFillColor(HexColor('#8a6d1f'))
                    c.drawString(70, y, labelstr)
                    c.setFont(MATH_FONT, 9.5); c.setFillColor(INK)
                    c.drawString(70 + lw, y, ln)
                else:
                    c.setFont(MATH_FONT, 9.5); c.setFillColor(INK)
                    c.drawString(70 + lw, y, ln)
                y -= 13
            for seg in segs[1:]:
                for ln in wrap(seg, 94):
                    if y < 58:
                        c.showPage(); y = H - 60
                    c.setFont(MATH_FONT, 9.5); c.setFillColor(INK)
                    c.drawString(70, y, ln)
                    y -= 13
        y -= 8
    c.showPage()


def add_footer(path):
    doc = pymupdf.open(path)
    total = doc.page_count
    for i in range(1, total):
        page = doc[i]
        txt = f'Page {i} of {total}'
        tw = pymupdf.get_text_length(txt, fontname='helv', fontsize=10)
        page.insert_text((page.rect.width / 2 - tw / 2, page.rect.height - 38), txt,
                         fontsize=10, fontname='helv', color=(0.42, 0.42, 0.42))
    doc.saveIncr()
    doc.close()


# ---------------------------------------------------------------------------
# assembly (reportlab canvas -> single PDF, then footer)
# ---------------------------------------------------------------------------
def build_question_pdf(mcqs, theory, out_path):
    c = rl_canvas.Canvas(out_path, pagesize=A4)
    cover(c)
    summary_page(c)

    # MCQ section
    first = True
    items = []
    for m in mcqs:
        png = pdf_to_pngs(m['pdf'], f"mcq_{m['num']}", 180)[0]
        items.append((m['num'], png, m['paper_full']))
        if len(items) == 2:
            mcq_page(c, items, section_title='Section A ・ Multiple Choice（选择题）' if first else None)
            first = False
            items = []
    if items:
        mcq_page(c, items, section_title='Section A ・ Multiple Choice（选择题）' if first else None)

    # structured section
    for i, q in enumerate(theory):
        q['_pngs'] = pdf_to_pngs(q['pdf'], f"th_{q['num']}", 200)
        structured_pages(c, q, q['num'], first=(i == 0))

    c.save()


def build_answer_pdf(mcqs, theory, out_path):
    c = rl_canvas.Canvas(out_path, pagesize=A4)
    mcq_answer_page(c, mcqs)
    structured_answer_page(c, theory)
    c.save()


def main():
    mcqs = load_mcq()
    theory = load_theory()
    for i, m in enumerate(mcqs, 1):
        m['num'] = i
    for i, q in enumerate(theory, 1):
        q['num'] = i

    print(f'MCQ: {len(mcqs)} | Theory: {len(theory)} questions, {sum(q["marks"] for q in theory)} marks')
    build_question_pdf(mcqs, theory, OUT_Q)
    add_footer(OUT_Q)
    build_answer_pdf(mcqs, theory, OUT_A)

    d = pymupdf.open(OUT_Q)
    print(f'question paper : {OUT_Q}  ({d.page_count} pages)')
    d.close()
    d = pymupdf.open(OUT_A)
    print(f'answers        : {OUT_A}  ({d.page_count} pages)')
    d.close()


if __name__ == '__main__':
    main()
