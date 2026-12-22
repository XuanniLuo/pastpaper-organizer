# -*- coding: utf-8 -*-
"""
Build a 60-minute Cambridge 9702 A2 topic test covering three topics:
   12  Motion in a circle
   13  Gravitational fields
   17  Oscillations

Outputs two A4 PDFs:
   A2_TopicTest_60min_CircularMotion_Gravitation_Oscillations.pdf          (question paper)
   A2_TopicTest_60min_CircularMotion_Gravitation_Oscillations_MarkScheme.pdf (answer key)

Questions are real Cambridge past-paper Paper 4 questions, renumbered Q1..Q5,
each stamped with a header showing the question number, marks and its source paper.
"""
import json
import glob
import os
import re
import html as _html

import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from pypdf import PdfReader, PdfWriter

import build_paper4_by_topic as B

W, H = A4
PAGE_W = B.PAGE_W
NAVY = B.NAVY
GOLD = B.GOLD
GREY = B.GREY
INK = B.INK
CN = B.CN
MATH_FONT = B.MATH_FONT
MATH_FONT_B = B.MATH_FONT_B
DEJAVU_TTF = B.DEJAVU_TTF
DEJAVU_BOLD_TTF = B.DEJAVU_BOLD_TTF

fix_symbols = B.fix_symbols
html_to_text = B.html_to_text
wrap = B.wrap
_fit = B._fit
resolve_pdf = B.resolve_pdf
add_page_numbers = B.add_page_numbers
q_codes = B.q_codes
Builder = B.Builder

# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------
MINUTES = 60

SELECT = [
    '9702_s24_qp_42_Q1_Motion_in_a_circle.pdf',      # Q1  disc with modelling clay
    '9702_s23_qp_42_Q1_Gravitational_fields.pdf',    # Q2  geostationary height & angular speed
    '9702_w23_qp_41_Q1_Gravitational_fields.pdf',    # Q3  field lines & field strength of uniform sphere
    '9702_m22_qp_42_Q3_Oscillations.pdf',            # Q4  floating block SHM & damped energy loss
    '9702_s26_qp_44_Q5_Oscillations.pdf',            # Q5  ball on a spring — v–x graph & resonance
]

OUT_Q = 'A2_TopicTest_60min_CircularMotion_Gravitation_Oscillations.pdf'
OUT_A = 'A2_TopicTest_60min_CircularMotion_Gravitation_Oscillations_MarkScheme.pdf'

DATA_DIRS = ['data2022', 'data2023', 'data2024', 'data2026', '_work/data2025']


def load_all():
    qs = []
    for d in DATA_DIRS:
        for p in sorted(glob.glob(os.path.join(d, '9702_*qp_4*.json'))):
            data = json.load(open(p, encoding='utf-8'))
            for q in data['questions']:
                q = dict(q)
                q['_paper'] = data['paper']
                q['_paper_full'] = data.get('paper_full', '')
                qs.append(q)
    return qs


def paper_short(paper):
    t = paper.split('/')
    if len(t) != 5:
        return paper
    sess = {'F': 'M', 'M': 'J', 'O': 'O'}.get(t[2], t[2])
    return f'{sess}{t[4]} · Paper {t[1]}'


# ---------------------------------------------------------------------------
# question page rendering (pymupdf) with a custom header
# ---------------------------------------------------------------------------
HEADER_H = 44.0
MARGIN_X = 24.0
MARGIN_Y = 14.0


def draw_header(page, meta):
    band = pymupdf.Rect(0, 0, PAGE_W, HEADER_H)
    page.draw_rect(band, color=None, fill=(0.122, 0.165, 0.267))
    page.draw_rect(pymupdf.Rect(0, HEADER_H - 2.5, PAGE_W, HEADER_H),
                   color=None, fill=(0.788, 0.635, 0.294))
    left = f"Question {meta['num']}   ·   {meta['marks']} marks"
    page.insert_text((MARGIN_X + 12, 18), left, fontsize=11,
                     fontfile=DEJAVU_BOLD_TTF, color=(1, 1, 1))
    codes = '   ·   '.join(meta['codes']) if meta.get('codes') else ''
    if codes:
        tw = pymupdf.get_text_length(codes, fontname='helv', fontsize=8.5)
        page.insert_text((PAGE_W - MARGIN_X - 12 - tw, 18), codes, fontsize=8.5,
                         fontfile=DEJAVU_TTF, color=(0.86, 0.80, 0.62))
    sub = f"{meta['title']}    ·    {meta['source']}"
    page.insert_text((MARGIN_X + 12, 33), sub, fontsize=8,
                     fontfile=DEJAVU_TTF, color=(0.80, 0.82, 0.86))


def render_question(src_path, meta, idx):
    src = pymupdf.open(src_path)
    out = pymupdf.open()
    n = src.page_count
    for i in range(n):
        page = src[i]
        pw, ph = page.rect.width, page.rect.height
        np = out.new_page(width=PAGE_W, height=H)
        top = HEADER_H if i == 0 else 0.0
        avail_w = PAGE_W - 2 * MARGIN_X
        avail_h = H - top - 2 * MARGIN_Y
        scale = min(avail_w / pw, avail_h / ph)
        dw, dh = pw * scale, ph * scale
        x = (PAGE_W - dw) / 2
        y = top + (H - top - dh) / 2
        if i == 0:
            draw_header(np, meta)
        np.show_pdf_page(pymupdf.Rect(x, y, x + dw, y + dh), src, page.number)
    tmp = f'/tmp/_test_q{idx}.pdf'
    out.save(tmp)
    out.close()
    src.close()
    return tmp


# ---------------------------------------------------------------------------
# reportlab front-matter + answer pages
# ---------------------------------------------------------------------------
NAVY2 = HexColor('#141d33')
GOLD2 = HexColor('#c9a24b')


def cover(c, total_marks):
    c.setFillColor(NAVY2); c.rect(0, 0, W, H, fill=1, stroke=0)
    # double gold frame
    c.setStrokeColor(GOLD2); c.setLineWidth(1.4)
    c.rect(34, 34, W - 68, H - 68, fill=0, stroke=1)
    c.setLineWidth(0.7)
    c.rect(40, 40, W - 80, H - 80, fill=0, stroke=1)

    # eyebrow
    c.setFillColor(GOLD2); c.setFont('Helvetica-Bold', 11)
    c.drawCentredString(W / 2, H - 118, 'CAMBRIDGE INTERNATIONAL  ·  A LEVEL PHYSICS')
    # title
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 54)
    c.drawCentredString(W / 2, H - 205, 'TOPIC TEST')
    c.setFont('Helvetica-Bold', 15); c.setFillColor(GOLD2)
    c.drawCentredString(W / 2, H - 246, '9702')
    # subtitle
    c.setFont('Helvetica', 14); c.setFillColor(HexColor('#c8cede'))
    c.drawCentredString(W / 2, H - 288,
                        'Circular Motion   ·   Gravitational Fields   ·   Oscillations')

    # gold rule
    c.setStrokeColor(GOLD2); c.setLineWidth(2)
    c.line(W / 2 - 70, H - 308, W / 2 + 70, H - 308)

    # topic chips
    topics = ['CIRCULAR MOTION', 'GRAVITATIONAL FIELDS', 'OSCILLATIONS']
    chip_y = H - 362
    for t in topics:
        tw = stringWidth(t, 'Helvetica-Bold', 12)
        cw = tw + 40
        cx = W / 2 - cw / 2
        c.setFillColor(HexColor('#24304f')); c.setStrokeColor(GOLD2); c.setLineWidth(0.8)
        c.roundRect(cx, chip_y, cw, 27, 13.5, fill=1, stroke=1)
        c.setFillColor(GOLD2); c.setFont('Helvetica-Bold', 12)
        c.drawCentredString(W / 2, chip_y + 9, t)
        chip_y -= 40

    # time / marks box
    box_w = 300; box_h = 96
    bx = W / 2 - box_w / 2; by = 208
    c.setFillColor(HexColor('#1a2440')); c.setStrokeColor(GOLD2); c.setLineWidth(1.2)
    c.roundRect(bx, by, box_w, box_h, 10, fill=1, stroke=1)
    c.setStrokeColor(GOLD2); c.setLineWidth(1)
    c.line(W / 2, by + 16, W / 2, by + box_h - 16)
    # time
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 30)
    c.drawCentredString(bx + box_w / 4, by + 52, str(MINUTES))
    c.setFont('Helvetica', 11); c.setFillColor(GOLD2)
    c.drawCentredString(bx + box_w / 4, by + 28, 'MINUTES')
    # marks
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 30)
    c.drawCentredString(W / 2 + box_w / 4, by + 52, str(total_marks))
    c.setFont('Helvetica', 11); c.setFillColor(GOLD2)
    c.drawCentredString(W / 2 + box_w / 4, by + 28, 'MARKS')

    # name / class
    c.setFont('Helvetica-Bold', 12); c.setFillColor(HexColor('#ffffff'))
    c.drawString(70, 148, 'Name')
    c.drawString(70, 112, 'Class')
    c.setStrokeColor(HexColor('#8a93a0')); c.setLineWidth(1)
    c.line(150, 152, W - 70, 152)
    c.line(150, 116, W - 70, 116)

    # footer
    c.setFont('Helvetica', 8.5); c.setFillColor(HexColor('#8a93a0'))
    c.drawCentredString(W / 2, 58, 'Cambridge International AS & A Level Physics 9702 — Paper 4 (A2)')
    c.setFont(CN, 10); c.setFillColor(GOLD2)
    c.drawCentredString(W / 2, 34, 'A-Level 物理 · 专题测试卷')


def instructions_page(c, qs, total_marks):
    c.setFillColor(HexColor('#ffffff')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(NAVY); c.rect(0, H - 64, W, 64, fill=1, stroke=0)
    c.setFillColor(GOLD); c.rect(0, H - 64, W, 4, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 19)
    c.drawString(55, H - 42, 'Instructions and information')

    y = H - 100
    c.setFont(MATH_FONT_B, 11); c.setFillColor(NAVY)
    c.drawString(55, y, f'Time allowed: {MINUTES} minutes        Total marks: {total_marks}')
    y -= 22
    c.setFont(MATH_FONT, 10); c.setFillColor(INK)
    rules = [
        'Answer all questions.',
        'The number of marks for each question or part is shown in square brackets [ ].',
        'Show all your working. Numerical answers should be given to an appropriate number of significant figures.',
        'A calculator may be used.',
        'Useful data:  gravitational constant G = 6.67 × 10⁻¹¹ N m² kg⁻²;  acceleration of free fall g = 9.81 m s⁻².',
    ]
    for r in rules:
        for ln in wrap(r, 100):
            c.drawString(55, y, '•  ' + ln)
            y -= 15
        y -= 2

    y -= 10
    c.setFont(MATH_FONT_B, 11); c.setFillColor(NAVY)
    c.drawString(55, y, 'Mark allocation')
    y -= 20
    c.setFont(MATH_FONT_B, 10); c.setFillColor(GREY)
    c.drawString(55, y, 'Question'); c.drawString(130, y, 'Topic'); c.drawString(400, y, 'Marks')
    y -= 6
    c.setStrokeColor(HexColor('#c9cdd4')); c.setLineWidth(0.7)
    c.line(55, y, 520, y)
    y -= 16
    for q in qs:
        c.setFont(MATH_FONT_B, 10); c.setFillColor(NAVY)
        c.drawString(55, y, f'Q{q["num"]}')
        c.setFont(MATH_FONT, 10); c.setFillColor(INK)
        c.drawString(130, y, q['topic_label'])
        c.setFont(MATH_FONT_B, 10); c.setFillColor(INK)
        c.drawString(400, y, str(q['marks']))
        y -= 16
    c.setStrokeColor(HexColor('#c9cdd4')); c.line(55, y + 10, 520, y + 10)
    c.setFont(MATH_FONT_B, 11); c.setFillColor(NAVY)
    c.drawString(55, y - 4, 'Total')
    c.drawString(400, y - 4, str(total_marks))
    c.showPage()


def ans_cover(c, total_marks):
    c.setFillColor(HexColor('#5b1f2e')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(HexColor('#d9b98c')); c.rect(0, H - 10, W, 10, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 36)
    c.drawString(55, H - 180, 'Mark Scheme')
    c.setFont('Helvetica', 14); c.setFillColor(HexColor('#e9d6c2'))
    c.drawString(55, H - 216, '9702 Physics · Topic Test · Circular motion · Gravitational fields · Oscillations')
    c.setFont(CN, 16); c.setFillColor(HexColor('#e9d6c2'))
    c.drawString(55, H - 256, f'答案 / 评分标准   ·   {total_marks} marks')


def answers_page(c, qs):
    y = H - 60
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 16)
    c.drawString(55, y, 'Mark scheme')
    c.setFillColor(GOLD); c.setLineWidth(2); c.line(55, y - 8, 130, y - 8)
    y -= 30
    for q in qs:
        head = (f"Q{q['num']}  —  {html_to_text(q.get('title', ''))}"
                f"   [{q['marks']} marks]   ·   {q['_paper_full']}")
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


def main():
    all_qs = load_all()
    by_pdf = {q['pdf']: q for q in all_qs}

    selected = []
    missing = []
    for i, pdf in enumerate(SELECT, start=1):
        q = by_pdf.get(pdf)
        if not q:
            missing.append(pdf)
            continue
        q = dict(q)
        q['num'] = i
        q['topic_label'] = f"{q['topic']}  {B.TOPICS.get(int(q['topic']), '')}"
        selected.append(q)

    if missing:
        print('WARNING missing source JSON for:', missing)

    total_marks = sum(q.get('marks', 0) for q in selected)
    print('Selected questions:')
    for q in selected:
        print(f"  Q{q['num']}  topic {q['topic']}  {q['marks']:>2} marks  "
              f"{q['_paper_full']:<24} {q['pdf']}")
    print(f'TOTAL {total_marks} marks  ({MINUTES} minutes)')

    # ---- question paper ----
    body = Builder()
    idx = 0
    for q in selected:
        src = resolve_pdf(q['pdf'])
        if not src:
            print('  MISSING sliced PDF:', q['pdf'])
            continue
        meta = {
            'num': q['num'],
            'marks': q.get('marks', 0),
            'title': html_to_text(q.get('title', '')),
            'source': q['_paper_full'] or paper_short(q['_paper']),
            'codes': q_codes(q),
        }
        tmp = render_question(src, meta, idx)
        idx += 1
        body.add_pdf(tmp)

    front = Builder()
    front.add_canvas(lambda c: cover(c, total_marks))
    front.add_canvas(lambda c: instructions_page(c, selected, total_marks))

    final = PdfWriter()
    for p in front.writer.pages:
        final.add_page(p)
    for p in body.writer.pages:
        final.add_page(p)
    with open(OUT_Q, 'wb') as f:
        final.write(f)
    add_page_numbers(OUT_Q)

    # ---- mark scheme ----
    ans = Builder()
    ans.add_canvas(lambda c: ans_cover(c, total_marks))
    ans.add_canvas(lambda c: answers_page(c, selected))
    with open(OUT_A, 'wb') as f:
        ans.writer.write(f)
    add_page_numbers(OUT_A)

    print(f'\nquestion paper : {OUT_Q}  ({len(final.pages)} pages)')
    print(f'mark scheme    : {OUT_A}  ({ans.pages} pages)')


if __name__ == '__main__':
    main()
