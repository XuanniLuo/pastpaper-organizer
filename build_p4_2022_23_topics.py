# -*- coding: utf-8 -*-
"""
Build a Cambridge 9702 **Paper 4 (A2)** question compilation for 2022 + 2023,
restricted to three topics:
    12 — Motion in a circle
    13 — Gravitational fields
    17 — Oscillations

Reuses the page-assembly machinery from build_paper4_by_topic.py (uniform A4
pages with a navy header strip, and the DejaVu-sans mark-scheme answer book).

Outputs:
    9702_Paper4_2022-2023_ByTopic_Circular-Gravitational-Oscillations.pdf         (questions)
    9702_Paper4_2022-2023_ByTopic_Circular-Gravitational-Oscillations_Answers.pdf  (answers)

Usage:
    python build_p4_2022_23_topics.py
"""
import glob
import json
import os
import re

from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from pypdf import PdfReader

import build_paper4_by_topic as base

# ---------------------------------------------------------------------------
# configuration
# ---------------------------------------------------------------------------
DATA_DIRS = ['data2022', 'data2023']
TOPIC_KEYS = [12, 13, 17]
QBOOK = '9702_Paper4_2022-2023_ByTopic_Circular-Gravitational-Oscillations.pdf'
ABOOK = '9702_Paper4_2022-2023_ByTopic_Circular-Gravitational-Oscillations_Answers.pdf'

W, H = base.W, base.H
NAVY, GOLD, GREY, INK = base.NAVY, base.GOLD, base.GREY, base.INK
MATH_FONT, MATH_FONT_B = base.MATH_FONT, base.MATH_FONT_B


def load_questions():
    qs = []
    for d in DATA_DIRS:
        for p in sorted(glob.glob(os.path.join(d, '9702_*qp_4*.json'))):
            data = json.load(open(p, encoding='utf-8'))
            for q in data['questions']:
                if int(q.get('topic', 0)) not in TOPIC_KEYS:
                    continue
                q = dict(q)
                q['_paper'] = data['paper']
                q['_paper_full'] = data.get('paper_full', '')
                qs.append(q)
    return qs


def resolve_pdf(fn):
    for c in DATA_DIRS + ['.']:
        fp = os.path.join(c, fn)
        if os.path.exists(fp):
            return fp
    return None


def _fit(text, font, size, maxw):
    while size > 9 and stringWidth(text, font, size) > maxw:
        size -= 1
    return size


# ---------------------------------------------------------------------------
# reportlab pages (2022–2023 text)
# ---------------------------------------------------------------------------
def cover(c):
    c.setFillColor(HexColor('#f3ece4')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(HexColor('#1f2a44')); c.rect(0, H - 170, W, 170, fill=1, stroke=0)
    c.setFillColor(HexColor('#c9a24b')); c.rect(0, H - 170, W, 5, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff'))
    title = '9702 Physics · Paper 4'
    size = _fit(title, 'Helvetica-Bold', 30, W - 110)
    c.setFont('Helvetica-Bold', size); c.drawString(55, H - 100, title)
    c.setFont('Helvetica', 12); c.setFillColor(HexColor('#c9d3e0'))
    c.drawString(55, H - 130, 'Motion in a circle · Gravitational fields · Oscillations')
    c.setFont('Helvetica-Bold', 13); c.setFillColor(HexColor('#1f2a44'))
    c.drawString(55, H - 205, 'Name:')
    c.drawString(55, H - 250, 'Class:')
    c.setStrokeColor(HexColor('#b09a85')); c.setLineWidth(1)
    c.line(130, H - 210, 520, H - 210)
    c.line(130, H - 255, 520, H - 255)
    c.setFont('Helvetica', 10); c.setFillColor(HexColor('#5a4a42'))
    c.drawString(55, 70, 'Cambridge International AS & A Level Physics 9702 — Paper 4 (A2) · 2022 · 2023')
    c.setFont('Helvetica-Bold', 12); c.setFillColor(HexColor('#1f2a44'))
    c.drawString(55, 46, 'A-Level Physics · Paper 4 — Topic compilation')


def topic_div(c, topic, title, nq):
    c.setFillColor(HexColor('#eef1f5')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(NAVY); c.rect(0, H - 14, W, 14, fill=1, stroke=0)
    c.setFillColor(GOLD); c.rect(0, H - 18, W, 4, fill=1, stroke=0)
    c.setFillColor(NAVY)
    text = f'{topic}  {title}'
    size = _fit(text, 'Helvetica-Bold', 30, W - 110)
    c.setFont('Helvetica-Bold', size); c.drawString(55, H - 160, text)
    c.setFont('Helvetica', 13); c.setFillColor(GREY)
    c.drawString(55, H - 195, f'{nq} questions · Paper 4 · 2022–2023')
    c.setFont('Helvetica', 11); c.setFillColor(HexColor('#8a93a0'))
    c.drawString(55, H - 220, 'Questions ordered chronologically (2022 → 2023), oldest first.')


def ans_cover(c):
    c.setFillColor(HexColor('#1f2a44')); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(HexColor('#c9a24b')); c.rect(0, H - 10, W, 10, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica-Bold', 36)
    c.drawString(55, H - 180, 'Answer Key')
    c.setFont('Helvetica', 14); c.setFillColor(HexColor('#c9d3e0'))
    c.drawString(55, H - 216, '9702 Physics · Paper 4 · 2022–2023 · By Topic')
    c.setFont('Helvetica', 11); c.setFillColor(HexColor('#c9d3e0'))
    c.drawString(55, H - 246, 'Motion in a circle · Gravitational fields · Oscillations')


# ---------------------------------------------------------------------------
# assembly
# ---------------------------------------------------------------------------
def main():
    questions = load_questions()

    by_topic = {}
    for q in questions:
        by_topic.setdefault(int(q['topic']), []).append(q)
    topic_order = [t for t in TOPIC_KEYS if t in by_topic]
    missing = []

    body = base.Builder()
    idx = 0
    for t in topic_order:
        qs = sorted(by_topic[t], key=base.q_sort_key)
        body.add_canvas(lambda c, t=t, title=base.TOPICS[t], nq=len(qs):
                        topic_div(c, t, title, nq))
        for q in qs:
            src = resolve_pdf(q['pdf'])
            if not src:
                missing.append((q['_paper'], q['qnum'], q['pdf']))
                continue
            meta = {
                'paper': q['_paper'],
                'qnum': q['qnum'],
                'marks': q.get('marks', 0),
                'title': base.html_to_text(q.get('title', '')),
                'codes': base.q_codes(q),
            }
            tmp = base.question_pages(src, meta, idx)
            idx += 1
            body.add_pdf(tmp)

    front = base.Builder()
    front.add_canvas(cover)

    final = base.Builder()
    for p in front.writer.pages:
        final.writer.add_page(p)
        final.pages += 1
    for p in body.writer.pages:
        final.writer.add_page(p)
        final.pages += 1

    with open(QBOOK, 'wb') as f:
        final.writer.write(f)
    base.add_page_numbers(QBOOK)

    ans = base.Builder()
    ans.add_canvas(ans_cover)
    for t in topic_order:
        qs = sorted(by_topic[t], key=base.q_sort_key)
        ans.add_canvas(lambda c, t=t, title=base.TOPICS[t], qs=qs:
                       base.answers_page(c, t, title, qs))
    with open(ABOOK, 'wb') as f:
        ans.writer.write(f)
    base.add_page_numbers(ABOOK)

    print(f'question book : {QBOOK}  ({final.pages} pages, {len(questions)} questions)')
    print(f'answer book   : {ABOOK}  ({ans.pages} pages)')
    for t in topic_order:
        qs = sorted(by_topic[t], key=base.q_sort_key)
        tot = sum(q.get('marks', 0) for q in qs)
        print(f'   topic {t} {base.TOPICS[t]}: {len(qs)} questions, {tot} marks')
    if missing:
        print(f'\nWARNING {len(missing)} missing PDFs:')
        for m in missing:
            print('   ', m)
    else:
        print('no missing question PDFs')


if __name__ == '__main__':
    main()
