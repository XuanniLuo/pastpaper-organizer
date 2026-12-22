# -*- coding: utf-8 -*-
"""
Build Word (.docx) versions of the 0625 Momentum topic worksheet:
   0625_Momentum_Topic_Question.docx          — summary + MCQs + structured questions
   0625_Momentum_Topic_Question_Answers.docx  — MCQ answers + structured mark scheme
"""
import json
import os

import pymupdf
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

LOGO = 'depu_logo.png'
OUT_Q = '0625_Momentum_Topic_Question.docx'
OUT_A = '0625_Momentum_Topic_Question_Answers.docx'
DATE = '11 Nov. 2026'
STUDENT = 'Abi | ibc physics | 4'

NAVY = RGBColor(0x1F, 0x2A, 0x44)
GREY = RGBColor(0x5A, 0x64, 0x70)

MCQ_SELECT = [
    ('0625/22/F/M/22', 'Q10'), ('0625/21/M/J/22', 'Q9'), ('0625/23/M/J/22', 'Q9'),
    ('0625/21/O/N/22', 'Q7'), ('0625/23/O/N/22', 'Q7'), ('0625/23/O/N/23', 'Q7'),
    ('0625/21/M/J/24', 'Q6'), ('0625/23/M/J/24', 'Q7'), ('0625/21/O/N/24', 'Q7'),
    ('0625/22/F/M/25', 'Q6'), ('0625/22/F/M/25', 'Q8'), ('0625/22/M/J/25', 'Q7'),
    ('0625/23/M/J/25', 'Q8'), ('0625/23/O/N/25', 'Q8'), ('0625/22/F/M/26', 'Q7'),
    ('0625/21/M/J/26', 'Q7'),
]

THEORY_SELECT = [
    'igcse-slices/0625_w22_qp_43_Q02.pdf',
    'igcse-slices/0625_m25_qp_42_Q02.pdf',
    'igcse-slices/0625_w24_qp_42_Q02.pdf',
]

SUMMARY = [
    ('1.6  动量 Momentum', [
        'definition 定义：momentum = mass × velocity（动量 = 质量 × 速度）',
        '回答定义题：momentum is the product of mass and velocity',
        'equation 公式：p = mv',
        'vector 矢量：momentum is a vector, in the same direction as velocity（动量是矢量，方向与速度相同）',
        'unit 单位：kg m/s（或 N s）',
    ]),
    ('1.6  冲量 Impulse', [
        'definition 定义：impulse = force × time（冲量 = 力 × 作用时间）',
        'impulse is the product of the force and the time for which the force acts',
        'equation 公式：impulse = FΔt = Δ(mv)（冲量 = 动量的变化量）',
        '冲量–动量定理：impulse = change in momentum',
        'unit 单位：N s（与动量单位相同）',
    ]),
    ('1.6  动量守恒 Conservation of momentum', [
        'principle 原理：when there is no resultant external force, total momentum is conserved',
        '（合外力为零时，系统的总动量守恒）',
        'equation 公式：m₁u₁ + m₂u₂ = m₁v₁ + m₂v₂（一维）',
        'application 应用：碰撞 collisions、爆炸 explosions',
        'note 注意：动量是矢量，要先规定正方向 (take one direction as positive)',
    ]),
    ('1.6  合力与动量变化 Force and momentum', [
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


def set_run(run, size=None, bold=False, color=None, eastasia='宋体', name='Calibri'):
    run.font.name = name
    if size:
        run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = rpr.makeelement(qn('w:rFonts'), {})
        rpr.append(rf)
    rf.set(qn('w:eastAsia'), eastasia)


def add_par(doc, text, size=11, bold=False, color=None, align=None, space_after=6):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    set_run(r, size=size, bold=bold, color=color)
    return p


def render_pngs(src, base, dpi):
    d = pymupdf.open(src)
    paths = []
    for i in range(d.page_count):
        pix = d[i].get_pixmap(matrix=pymupdf.Matrix(dpi / 72, dpi / 72))
        p = f'/tmp/{base}_{i}.png'
        pix.save(p)
        paths.append(p)
    d.close()
    return paths


def setup_page(doc):
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(18)
    sec.bottom_margin = Mm(18)
    sec.left_margin = Mm(18)
    sec.right_margin = Mm(18)


def add_pic_center(doc, path, width_in):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Inches(width_in))


def build_worksheet(mcqs, theory):
    doc = Document()
    setup_page(doc)

    # ---- cover ----
    add_par(doc, '', size=6)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(LOGO, width=Inches(3.2))
    add_par(doc, 'Momentum Topic Question', size=26, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    add_par(doc, DATE, size=13, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    add_par(doc, STUDENT, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=30)
    add_par(doc, 'Name:  ________________________________________', size=12, space_after=14)
    add_par(doc, 'Class:  ________________________________________', size=12, space_after=0)
    doc.add_page_break()

    # ---- summary ----
    add_par(doc, '知识点总结· Momentum（动量）', size=17, bold=True, color=NAVY, space_after=12)
    for heading, bullets in SUMMARY:
        add_par(doc, heading, size=12, bold=True, color=NAVY, space_after=4)
        for b in bullets:
            add_par(doc, '●  ' + b, size=10.5, space_after=2)
        add_par(doc, '', size=4)
    doc.add_page_break()

    # ---- MCQ ----
    add_par(doc, 'Section A · Multiple Choice（选择题）', size=16, bold=True, color=NAVY, space_after=10)
    for i, m in enumerate(mcqs, 1):
        add_par(doc, f'Question {i}', size=12, bold=True, color=NAVY, space_after=1)
        add_par(doc, f'（{m["paper_full"]}）', size=9, color=GREY, space_after=3)
        add_pic_center(doc, render_pngs(m['pdf'], f'mcq_{i}', 180)[0], 6.3)
        add_par(doc, '', size=4)
    doc.add_page_break()

    # ---- structured ----
    add_par(doc, 'Section B · Structured Questions（大题）', size=16, bold=True, color=NAVY, space_after=10)
    for i, q in enumerate(theory, 1):
        add_par(doc, f'Question {i} — {q["title"]}', size=12, bold=True, color=NAVY, space_after=1)
        add_par(doc, f'[{q["marks"]} marks]', size=11, space_after=1)
        add_par(doc, f'（{q["paper_full"]}）', size=9, color=GREY, space_after=3)
        for png in render_pngs(q['pdf'], f'th_{i}', 200):
            add_pic_center(doc, png, 6.4)
        add_par(doc, '', size=4)

    doc.save(OUT_Q)
    print(f'saved {OUT_Q}')


def build_answers(mcqs, theory):
    doc = Document()
    setup_page(doc)
    add_par(doc, 'Answer Key · Multiple Choice（选择题答案）', size=16, bold=True, color=NAVY, space_after=10)
    for i in range(0, len(mcqs), 6):
        row = mcqs[i:i + 6]
        add_par(doc, '    '.join(f'{m["num"]:>2}  {m["ans"]}' for m in row), size=12, space_after=6)

    add_par(doc, '', size=6)
    add_par(doc, 'Mark Scheme · Structured Questions（大题评分标准）', size=16, bold=True, color=NAVY, space_after=10)
    for q in theory:
        add_par(doc, f'Q{q["num"]} — {q["title"]}   [{q["marks"]} marks]   （{q["paper_full"]}）',
                size=11, bold=True, color=NAVY, space_after=4)
        for p in q.get('parts', []):
            label = p.get('label', '')
            marks = p.get('marks', '')
            ans = p.get('answer', '') or ''
            add_par(doc, f'{label}  [{marks}]  {ans}', size=10, space_after=3)
        add_par(doc, '', size=4)

    doc.save(OUT_A)
    print(f'saved {OUT_A}')


if __name__ == '__main__':
    mcqs = load_mcq()
    theory = load_theory()
    for i, m in enumerate(mcqs, 1):
        m['num'] = i
    for i, q in enumerate(theory, 1):
        q['num'] = i
    build_worksheet(mcqs, theory)
    build_answers(mcqs, theory)
    print('done')
