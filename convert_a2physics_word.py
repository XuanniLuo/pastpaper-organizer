# -*- coding: utf-8 -*-
"""
Convert the cleaned a2physics book (a2physics_clean.pdf) to a Word (.docx) file.

Text is extracted in reading order (top-to-bottom per page), images (figures)
are embedded inline at their position, running headers and page-number footers
are dropped, and a page break is inserted between pages.
"""
import pymupdf
from docx import Document
from docx.shared import Inches, Pt, Mm
from docx.oxml.ns import qn

SRC = 'a2physics_clean.pdf'
OUT = 'a2physics_clean.docx'


def setup_page(doc):
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(18)
    sec.bottom_margin = Mm(18)
    sec.left_margin = Mm(18)
    sec.right_margin = Mm(18)


def add_text(doc, text, size=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    if size:
        r.font.size = Pt(size)
    return p


def convert():
    doc = Document()
    setup_page(doc)
    d = pymupdf.open(SRC)
    total = d.page_count
    img_idx = 0

    for pno in range(total):
        page = d[pno]
        ph = page.rect.height
        blocks = page.get_text('dict')['blocks']
        blocks = [b for b in blocks if b.get('type') is not None]
        blocks.sort(key=lambda b: (round(b['bbox'][1], 1), b['bbox'][0]))

        for b in blocks:
            if b['type'] == 0:  # text block
                y0, y1 = b['bbox'][1], b['bbox'][3]
                if y0 < 30 or y1 > ph - 45:   # skip running header / page-number footer
                    continue
                lines = []
                for line in b['lines']:
                    line_text = ''.join(s['text'] for s in line['spans'])
                    if line_text.strip():
                        lines.append(line_text.rstrip())
                text = '\n'.join(lines)
                if text.strip():
                    add_text(doc, text)
            elif b['type'] == 1:  # image block
                try:
                    ext = b.get('ext', 'png')
                    path = f'/tmp/_img_{pno}_{img_idx}.{ext}'
                    open(path, 'wb').write(b['image'])
                    img_idx += 1
                    p = doc.add_paragraph()
                    p.add_run().add_picture(path, width=Inches(4.5))
                except Exception:
                    pass

        if pno < total - 1:
            doc.add_page_break()

    d.close()
    doc.save(OUT)
    print(f'saved {OUT}')


if __name__ == '__main__':
    convert()
