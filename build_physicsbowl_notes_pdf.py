# -*- coding: utf-8 -*-
"""
Render PhysicsBowl_2019-2023_翻译知识点公式.md into a PDF.

Normalizes superscript/subscript Unicode to caret/underscore notation (the CJK
fallback font lacks those glyphs), then lays the markdown out with PyMuPDF.

Output: PhysicsBowl_2019-2023_翻译知识点公式.pdf
"""
import pymupdf

SRC = "PhysicsBowl_2019-2023_翻译知识点公式.md"
OUT = "PhysicsBowl_2019-2023_翻译知识点公式.pdf"

PAGE_W, PAGE_H = 612.0, 792.0
ML, MR, MT, MB = 56.0, 56.0, 60.0, 56.0
CW = PAGE_W - ML - MR  # content width

CJK = "china-s"

INK = (0.16, 0.16, 0.16)
GREY = (0.45, 0.42, 0.38)
ACCENT = (0.24, 0.38, 0.55)
ACCENT_DARK = (0.16, 0.26, 0.38)
LABEL = (0.62, 0.34, 0.16)
RULE = (0.85, 0.83, 0.79)

SUP_CHARS = '⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺'
SUB_CHARS = '₀₁₂₃₄₅₆₇₈₉ₖₑₙₜₛₐₒₓₚᵥᵢᵣᵤ₊₋'
SUP_TO = dict(zip(SUP_CHARS, '0123456789-+'))
SUB_TO = dict(zip(SUB_CHARS, '0123456789kentsaoxpviru+-'))

import re


def norm(s):
    s = s.replace('−', '-').replace('ṁ', 'dm/dt').replace('v̄', 'v_avg')
    s = re.sub(f'[{SUP_CHARS}]+',
               lambda m: '^' + ''.join(SUP_TO[c] for c in m.group()), s)
    s = re.sub(f'[{SUB_CHARS}]+',
               lambda m: '_' + ''.join(SUB_TO[c] for c in m.group()), s)
    return s


def tlen(s, size):
    return pymupdf.get_text_length(s, fontname=CJK, fontsize=size)


class Flow:
    def __init__(self):
        self.doc = pymupdf.open()
        self.page = None
        self.y = 0.0
        self.n = 0
        self._new_page()

    def _new_page(self):
        if self.page is not None:
            self._footer()
        self.page = self.doc.new_page(width=PAGE_W, height=PAGE_H)
        self.n += 1
        self.y = MT

    def _footer(self):
        w = tlen(f"第 {self.n} 页", 8)
        self.page.insert_text((PAGE_W - MR - w, PAGE_H - 30), f"第 {self.n} 页",
                              fontname=CJK, fontsize=8, color=GREY)

    def ensure(self, h):
        if self.y + h > PAGE_H - MB:
            self._new_page()

    def text(self, s, size, color, y=None, bold_offset=0.0):
        self.page.insert_text((ML, (y if y is not None else self.y)),
                              s, fontname=CJK, fontsize=size, color=color)
        if bold_offset:
            self.page.insert_text((ML + bold_offset, (y if y is not None else self.y)),
                                  s, fontname=CJK, fontsize=size, color=color)

    def wrapped(self, rect, s, size, color):
        return rect.height - self.page.insert_textbox(rect, s, fontname=CJK,
                                                      fontsize=size, color=color)

    def rule(self, y):
        self.page.draw_line(pymupdf.Point(ML, y), pymupdf.Point(PAGE_W - MR, y),
                            color=RULE, width=0.8)

    def finish(self):
        self._footer()
        self.doc.save(OUT, deflate=True, garbage=3)
        self.doc.close()


def render():
    lines = open(SRC, encoding="utf-8").read().splitlines()
    f = Flow()
    first = True
    for raw in lines:
        line = norm(raw)
        s = line.strip()

        if s == '':
            f.y += 4
            continue
        if s == '---':
            f.ensure(14)
            f.rule(f.y + 2)
            f.y += 14
            continue

        if s.startswith('# '):
            title = s[2:]
            f.ensure(60)
            f.text(title, 21, INK, bold_offset=0.5)
            f.y += 34
            continue

        if s.startswith('> '):
            note = s[2:]
            f.ensure(20)
            r = pymupdf.Rect(ML, f.y, PAGE_W - MR, f.y + 60)
            used = f.wrapped(r, note, 10, GREY)
            f.y += used + 3
            continue

        if s.startswith('## '):
            topic = s[3:]
            f.ensure(46)
            if not first:
                f.y += 10
            f.text(topic, 15, ACCENT_DARK, bold_offset=0.4)
            f.y += 24
            f.rule(f.y - 3)
            f.y += 8
            first = False
            continue

        if s.startswith('### '):
            qh = s[4:]
            f.ensure(24)
            f.y += 4
            # small accent tick
            f.page.draw_rect(pymupdf.Rect(ML, f.y + 2, ML + 3, f.y + 12),
                             color=ACCENT, fill=ACCENT)
            f.text(qh, 12, INK, y=f.y + 1)
            # right-aligned (already in the heading text)
            f.y += 20
            continue

        if s.startswith('- **'):
            body = s[2:].replace('**', '')
            label, sep, content = body.partition('：')
            label = label + sep
            f.ensure(16)
            lw = tlen(label, 10.5)
            f.page.insert_text((ML, f.y + 1), label, fontname=CJK, fontsize=10.5, color=LABEL)
            r = pymupdf.Rect(ML + lw, f.y, PAGE_W - MR, f.y + 200)
            used = f.wrapped(r, content, 10.5, INK)
            h = max(used, 13.0)
            f.y += h + 3
            continue

        # fallback: plain paragraph
        f.ensure(16)
        r = pymupdf.Rect(ML, f.y, PAGE_W - MR, f.y + 200)
        used = f.wrapped(r, s, 10.5, INK)
        f.y += used + 3

    f.finish()
    print("Wrote", OUT, "with", f.n, "pages")


if __name__ == "__main__":
    render()
