# -*- coding: utf-8 -*-
"""
Rebuild a2physics.pdf:
  - remove watermarks / author / dates / Practical Issues (as before)
  - keep ONLY the "Contents" page and everything after it (chapters)
  - add a fresh simple cover "9702 A2"
Outputs a2physics_clean.pdf
"""
import os

import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas as rl_canvas

import build_paper4_by_topic as B

SRC = 'a2physics.pdf'
BODY = '/tmp/a2_body.pdf'
COVER = '/tmp/a2_cover.pdf'
OUT = 'a2physics_clean.pdf'

W, H = A4
NAVY = HexColor('#1f2a44')
GOLD = HexColor('#c9a24b')
GREY = HexColor('#5a6470')

CHAPTERS = [
    'Circular Motion', 'Gravitational Fields', 'Oscillation', 'Ideal Gases',
    'Thermodynamics', 'Electrostatics', 'Capacitors', 'Magnetic Fields',
    'Electromagnetic Induction', 'Alternating Currents', 'Quantum Physics Basics',
    'Nuclear Physics', 'Medical Imaging', 'Astrophysics', 'Electronics (*)',
    'Telecommunication (*)',
]


def clean_body():
    doc = pymupdf.open(SRC)
    for i in range(doc.page_count):
        page = doc[i]
        for s in ['Yuhao Yang', 'Shanghai Easyday Education', 'July 10, 2026',
                  'Last Update:', 'The latest update can be found via:',
                  'github.com/yuhao-yang-cy/a2physics', 'https://']:
            for r in page.search_for(s):
                page.add_redact_annot(r)
        if i == 0:
            for r in page.search_for('BY'):
                page.add_redact_annot(r)
        if 'Practical Issues' in page.get_text():
            for r in page.search_for('About the Lecture Notes'):
                page.add_redact_annot(pymupdf.Rect(0, 0, page.rect.width, r.y0 - 2))
                break
        for im in page.get_image_info():
            if im['bbox'][1] > page.rect.height - 70:
                page.add_redact_annot(pymupdf.Rect(im['bbox']))
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE)

    doc.delete_page(0)   # title
    doc.delete_page(0)   # contact
    doc.set_metadata({'title': 'Cambridge International A-Level Physics 9702 A2',
                      'author': '', 'subject': 'A-Level Physics 9702'})
    doc.save(BODY, garbage=4, deflate=True)
    n = doc.page_count
    doc.close()
    print(f'body cleaned: {n} pages')


def cover(path):
    BG = HexColor('#f7f2ea')      # warm cream
    TITLE = HexColor('#4f6b7d')   # soft slate blue
    ACCENT = HexColor('#7fa896')  # soft sage green
    SUB = HexColor('#9a948a')     # warm grey
    TEXT = HexColor('#55524d')    # soft charcoal
    RULE = HexColor('#d9cbb8')    # soft beige

    c = rl_canvas.Canvas(path, pagesize=A4)
    c.setFillColor(BG); c.rect(0, 0, W, H, fill=1, stroke=0)

    # top label
    c.setFillColor(ACCENT); c.setFont('Helvetica-Bold', 11)
    c.drawCentredString(W / 2, H - 108, 'C A M B R I D G E   I N T E R N A T I O N A L   ·   A   L E V E L   P H Y S I C S')
    # title
    c.setFillColor(TITLE); c.setFont('Helvetica-Bold', 66)
    c.drawCentredString(W / 2, H - 226, '9702  A2')
    # subtitle
    c.setFillColor(SUB); c.setFont('Helvetica', 17)
    c.drawCentredString(W / 2, H - 272, 'Physics · Lecture Notes')
    # soft rule
    c.setStrokeColor(RULE); c.setLineWidth(1.2)
    c.line(W / 2 - 60, H - 306, W / 2 + 60, H - 306)
    # topics heading
    c.setFillColor(TITLE); c.setFont('Helvetica-Bold', 18)
    c.drawCentredString(W / 2, H - 350, 'Topics')

    col_w = (W - 120 - 40) / 2
    for idx, name in enumerate(CHAPTERS):
        col = idx // 8
        row = idx % 8
        x = 60 + col * (col_w + 40)
        y = H - 392 - row * 34
        c.setFillColor(ACCENT); c.setFont('Helvetica-Bold', 12)
        c.drawString(x, y, f'{idx + 1:>2}')
        c.setFillColor(TEXT); c.setFont('Helvetica', 12)
        c.drawString(x + 30, y, name)

    c.setFillColor(SUB); c.setFont('Helvetica', 9.5)
    c.drawCentredString(W / 2, 70, 'Cambridge International AS & A Level Physics 9702 · A2')
    c.showPage()
    c.save()
    print('cover written')


def merge():
    body = pymupdf.open(BODY)
    contents_idx = None
    for i in range(body.page_count):
        if 'CONTENTS' in body[i].get_text():   # exact uppercase heading (not "the contents of …")
            contents_idx = i
            break
    if contents_idx is None:
        raise SystemExit('Contents page not found')

    out = pymupdf.open()
    out.insert_pdf(pymupdf.open(COVER))
    out.insert_pdf(body, from_page=contents_idx, to_page=body.page_count - 1)
    out.save(OUT, garbage=4, deflate=True)
    n = out.page_count
    out.close(); body.close()
    print(f'merged -> {OUT} ({n} pages, kept from Contents page {contents_idx})')


if __name__ == '__main__':
    clean_body()
    cover(COVER)
    merge()

    d = pymupdf.open(OUT)
    bad = 0
    for i in range(d.page_count):
        t = d[i].get_text()
        for s in ['Yuhao', 'Easyday', 'July 10', 'Last Update', 'Practical Issues', 'github',
                  'Syllabus content', 'About the Lecture Notes', 'Literature', 'Copyright']:
            if s in t:
                bad += 1
                print(f'  leftover "{s}" on page {i}')
    print(f'remaining unwanted refs: {bad}')
    d.close()
