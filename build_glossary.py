# -*- coding: utf-8 -*-
"""
Build a flashcard page (glossary.html) from "Physics Glossary(10 list).pdf".

The PDF organises ~230 physics vocabulary terms into 10 lists (chapters). Each
term has a 释义 (meaning), an optional 点拨 (tip), an 例句 (example sentence with
paper reference) and a 译文 (translation). We extract those, group them by list,
and render them as flip-to-reveal flashcards.

Usage:
    python build_glossary.py
"""
import html as _html
import json
import os
import re

import pymupdf

SRC = "Physics Glossary(10 list).pdf"
OUT = "glossary.html"
DATA_OUT = "glossary-data.json"

LISTS = [
    (1, "General Knowledge 1", "基础知识(一)", 2, 7),
    (2, "General Knowledge 2", "基础知识(二)", 8, 13),
    (3, "Kinematics & Dynamics 1", "运动学 · 动力学(一)", 14, 18),
    (4, "Dynamics 2", "动力学(二)", 19, 23),
    (5, "Fluids and Materials", "流体与材料", 24, 29),
    (6, "Waves", "波", 30, 36),
    (7, "Electric Circuits", "电路", 37, 42),
    (8, "Advanced Mechanics · Thermodynamics · Electromagnetism", "进阶力学 · 热力学 · 电磁学", 43, 49),
    (9, "Modern Physics 1", "近代物理学(一)", 50, 55),
    (10, "Modern Physics 2 · Astrophysics", "近代物理学(二) · 天体物理学", 56, 62),
]

HEADER_KW = ["General Knowledge", "Kinematics", "Dynamics", "Fluids and Materials",
             "Waves", "Electric Circuits", "Advanced Mechanics", "Thermodynamics",
             "Electromagnetism", "Modern Physics", "Astrophysics"]
HEADER_TAIL = re.compile(r'\s*(?:' + '|'.join(map(re.escape, HEADER_KW)) + r')\s*[^\n]*[一-鿿][^\n]*$')


def clean(s):
    return re.sub(r'\s+', ' ', s).strip(' .-·•．　 ')


def strip_header_tail(s):
    return HEADER_TAIL.sub('', s).strip()


def norm_term(t):
    return t.lower() if (' ' not in t and "'" not in t and '-' not in t) else t


def norm_meaning(m):
    m = m.replace('．', '.')
    return re.sub(r'^(n|v|adj|adv|vt|vi|prep|conj|pron|num|abbr)\.?\s*', r'\1. ', m).strip()


def trim_translation(tr):
    # cut at the last Chinese sentence-ending punctuation (before the next
    # term's garbled phonetic leaks in); "。" is the reliable sentence end,
    # whereas "，"/"、" also appear inside the garbled phonetic dots.
    last = -1
    for i, c in enumerate(tr):
        if c in '。；！？':
            last = i
    return tr[:last + 1].strip() if last >= 0 else tr.strip()


def trim_example(ex):
    return re.sub(r'\s+\d{1,3}\s*$', '', ex).strip()


def extract_term(before):
    for line in reversed(before.strip().split('\n')):
        line = line.strip()
        if not line or re.fullmatch(r'[.．·•\s]+', line):
            continue
        m = re.match(r"([A-Za-z][A-Za-z'\-]*(?:\s+[A-Za-z'\-]+)*)", line)
        if m:
            return m.group(1).strip()
        if re.search(r'[一-鿿]', line):
            break
    return ""


def parse_content(content):
    r = {"meaning": "", "tip": "", "example": "", "translation": ""}
    tip_m = re.search(r'点拨', content)
    ex_m = re.search(r'例句', content)
    tr_m = re.search(r'译文', content)
    end = min([m.start() for m in (tip_m, ex_m, tr_m) if m] or [len(content)])
    r["meaning"] = clean(content[:end])
    if tip_m:
        e = min([m.start() for m in (ex_m, tr_m) if m] or [len(content)])
        r["tip"] = clean(content[tip_m.end():e])
    if ex_m:
        e = tr_m.start() if tr_m else len(content)
        r["example"] = clean(content[ex_m.end():e])
    if tr_m:
        r["translation"] = clean(content[tr_m.end():])
    return r


# Manual spelling corrections for OCR-corrupted terms (key = extracted term, lowercased).
TERM_FIXES = {
    "hydrogen i'hardmd": "hydrogen",
    "magnitude i'm": "magnitude",
    "satellite l's": "satellite",
    "d istance": "distance",
    "equi librium": "equilibrium",
    "power l'pau": "power",
    "tensile t'tensa": "tensile",
    "pro pa g ati on": "propagation",
    "resistance in": "resistance",
    "resonance f'rez": "resonance",
    "cathode l'kib": "cathode",
    "fie id": "field",
    "induced e": "induced e.m.f.",
    "magnet i'm": "magnet",
    "magnetic im": "magnetic",
    "motor f'ffi": "motor",
    "fission i'fiin": "fission",
    "ion ised": "ionised",
    "re": "relativity",
    "scattering i'sk": "scattering",
    "astronom ical object": "astronomical object",
}

# Common OCR character confusions in the Chinese text (ordered: specific before general).
TEXT_FIXES = [
    ("分拆卒", "分辨率"), ("针卒", "斜率"), ("电，无表", "电流表"),
    ("设各", "设备"), ("皮峰", "波峰"), ("扛伸", "拉伸"),
    ("全笱", "金箔"), ("闽值", "阈值"), ("筠", "箔"),
    ("氨", "氦"), ("溫", "温"), ("ad丿", "adj. "),
    ("庥", "源"), ("籵", "料"), ("卒", "率"),
]


def fix_term(t):
    return TERM_FIXES.get(t.lower(), t)


def fix_text(s):
    for k, v in TEXT_FIXES:
        s = s.replace(k, v)
    return s


def extract():
    doc = pymupdf.open(SRC)
    entries = []
    for lnum, en, zh, p0, p1 in LISTS:
        text = "\n".join(doc[i].get_text() for i in range(p0, p1 + 1))
        markers = [(m.start(), m.end()) for m in re.finditer('释义', text)]
        for i, (ms, me) in enumerate(markers):
            bs = markers[i - 1][1] if i > 0 else 0
            term = extract_term(text[bs:ms])
            content = text[me: markers[i + 1][0]] if i + 1 < len(markers) else text[me:]
            c = parse_content(content)
            if term:
                entries.append({
                    "list": lnum, "term": fix_term(norm_term(term)),
                    "meaning": fix_text(norm_meaning(strip_header_tail(c["meaning"]))),
                    "tip": fix_text(strip_header_tail(c["tip"])),
                    "example": fix_text(trim_example(strip_header_tail(c["example"]))),
                    "translation": fix_text(trim_translation(strip_header_tail(c["translation"]))),
                })
    doc.close()
    return entries


# Physics quantities (物理量): term -> vector or scalar.
QUANTITY_TYPES = {
    # vectors
    "acceleration": "vector", "displacement": "vector", "velocity": "vector",
    "terminal velocity": "vector", "drift velocity": "vector",
    "friction": "vector", "tension": "vector", "drag": "vector",
    "upthrust": "vector", "repulsion": "vector", "resultant force": "vector",
    "impulse": "vector", "momentum": "vector", "linear momentum": "vector",
    # scalars
    "distance": "scalar", "speed": "scalar", "energy": "scalar", "efficiency": "scalar",
    "power": "scalar", "pressure": "scalar", "density": "scalar", "extension": "scalar",
    "stiffness": "scalar", "strain": "scalar", "stress": "scalar", "viscosity": "scalar",
    "young modulus": "scalar", "amplitude": "scalar", "frequency": "scalar",
    "intensity": "scalar", "wavelength": "scalar", "current": "scalar",
    "potential": "scalar", "resistance": "scalar", "resistivity": "scalar",
    "voltage": "scalar", "capacitance": "scalar", "boiling point": "scalar",
    "specific heat capacity": "scalar", "flux": "scalar", "magnetic flux linkage": "scalar",
    "permittivity": "scalar", "binding energy": "scalar", "luminosity": "scalar",
    "circumference": "scalar",
}


def _norm(t):
    return re.sub(r'[^a-z]', '', t.lower())


_QT_NORM = {_norm(k): v for k, v in QUANTITY_TYPES.items()}


def quantity_type(term):
    """Return 'vector', 'scalar' or None for a glossary term."""
    n = _norm(term)
    if n in _QT_NORM:
        return _QT_NORM[n]
    first = (term or "").lower().split()
    if first:
        return _QT_NORM.get(_norm(first[0]))
    return None


CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #e9e6e1; color: #56524c; line-height: 1.6; padding: 20px; max-width: 1120px; margin: 0 auto; }
.header { text-align: center; margin-bottom: 18px; padding-bottom: 14px; border-bottom: 2px solid #d3cec5; }
.header h1 { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-style: italic;
  font-size: 34px; font-weight: 700; letter-spacing: 1.5px; color: #403d38; }
.header .sub { color: #7c8d97; font-size: 13px; margin-top: 4px; }
.theme-toggle { position: fixed; top: 14px; right: 14px; width: 38px; height: 38px; border-radius: 50%;
  border: 1px solid #d3cec5; background: #f7f5f1; color: #56524c; font-size: 17px; cursor: pointer; z-index: 100; }
.email { position: fixed; top: 16px; left: 14px; z-index: 100; }
.email a { color: #7c8d97; font-size: 13px; text-decoration: none; }
.email a:hover { color: #56524c; text-decoration: underline; }
.pdf-link { display: inline-block; margin-top: 8px; font-size: 12px; font-weight: 700; color: #5c7a8a;
  text-decoration: none; border: 1px solid #d3cec5; background: #f7f5f1; border-radius: 16px; padding: 4px 14px; }
.pdf-link:hover { border-color: #8497a8; color: #2f6690; }

.browse-layout { display: flex; gap: 18px; align-items: flex-start; }
.sidebar { flex: 0 0 205px; position: sticky; top: 8px; display: flex; flex-direction: column; gap: 3px;
  background: #f7f5f1; border: 1px solid #dbd7cf; border-radius: 10px; padding: 8px; box-shadow: 0 1px 3px rgba(91,83,76,0.08); }
.side-item { font-size: 13px; font-weight: 700; color: #5c7a8a; text-decoration: none; padding: 7px 11px; border-radius: 7px; cursor: pointer; }
.side-item:hover { background: #e8edf0; color: #2f6690; }
.side-item.active { background: #7e9397; color: #fff; }
.content { flex: 1; min-width: 0; }
.browse .chapter { display: none; }
.browse .chapter.active { display: block; }

.chapter { margin-bottom: 26px; }
.chapter-head { display: flex; align-items: baseline; gap: 10px; margin-bottom: 12px; }
.chapter-num { width: 30px; height: 30px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 800; color: #fff; flex-shrink: 0; }
.chapter-title { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-size: 22px; font-weight: 700; color: #403d38; }
.chapter-title .zh { font-size: 13px; color: #8d877b; font-weight: 600; margin-left: 8px; font-family: -apple-system, BlinkMacSystemFont, sans-serif; }
.chapter-count { font-size: 12px; color: #a19b90; margin-left: auto; }
.quant-group { margin-bottom: 20px; }
.quant-head { display: flex; align-items: center; gap: 9px; margin-bottom: 10px; }
.quant-badge { font-size: 13px; font-weight: 800; color: #fff; padding: 4px 13px; border-radius: 8px; letter-spacing: 0.3px; }
.quant-count { font-size: 12px; color: #a19b90; }

.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 12px; }
.card { perspective: 1200px; height: 250px; cursor: pointer; }
.card-inner { position: relative; width: 100%; height: 100%; transition: transform 0.5s; transform-style: preserve-3d; }
.card.flipped .card-inner { transform: rotateY(180deg); }
.card-face { position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden;
  border-radius: 12px; border: 1px solid #dbd7cf; background: #f7f5f1; box-shadow: 0 1px 3px rgba(91,83,76,0.08);
  display: flex; flex-direction: column; }
.card-front { align-items: center; justify-content: center; padding: 18px; }
.card-front .term { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-size: 22px; font-weight: 700;
  color: #403d38; text-align: center; line-height: 1.25; }
.card-front .hint { position: absolute; bottom: 10px; font-size: 10px; color: #c3bdb2; letter-spacing: 0.5px; }
.qbadge { display: inline-block; font-size: 11px; font-weight: 800; letter-spacing: 0.5px; padding: 3px 10px; border-radius: 10px; margin-top: 8px; }
.qbadge.vector { background: #ecd9d3; color: #7a3b33; }
.qbadge.scalar { background: #d9e7e4; color: #3f6b68; }
.qbadge-line { font-size: 11px; font-weight: 800; letter-spacing: 0.3px; margin-bottom: 6px; }
.qbadge-line.vector { color: #b0562c; }
.qbadge-line.scalar { color: #2f6b6b; }
.card.quantity .card-face { border-top: 3px solid transparent; }
.card.vector .card-face { border-top-color: #c08974; }
.card.scalar .card-face { border-top-color: #7fa39a; }
.card-back { transform: rotateY(180deg); padding: 14px 15px; overflow-y: auto; }
.card-back .def { font-size: 15px; font-weight: 700; color: #403d38; margin-bottom: 6px; }
.card-back .def .label { color: #c08974; font-weight: 800; font-size: 11px; margin-right: 5px; letter-spacing: 0.5px; }
.card-back .tip { font-size: 12px; color: #7c8d97; margin-bottom: 6px; }
.card-back .tip .label { color: #93a382; font-weight: 800; font-size: 10px; margin-right: 4px; letter-spacing: 0.5px; }
.card-back .ex { font-size: 12px; color: #6b655b; margin-bottom: 6px; font-style: italic; }
.card-back .ex .label { color: #7c998e; font-weight: 800; font-size: 10px; margin-right: 4px; letter-spacing: 0.5px; font-style: normal; }
.card-back .tr { font-size: 12px; color: #8d877b; }
.card-back .tr .label { color: #967e92; font-weight: 800; font-size: 10px; margin-right: 4px; letter-spacing: 0.5px; }

/* review mode (single centered card, reuses .card styles) */
.review { max-width: 620px; margin: 4px auto 18px; }
.review .card { height: 440px; }
.review .card-front .term { font-size: 32px; }
.review .card-back .def { font-size: 18px; }
.review .card-back .tip, .review .card-back .ex, .review .card-back .tr { font-size: 14px; }
.review-controls { display: flex; align-items: center; justify-content: center; gap: 14px; margin-top: 12px; }
.next-btn { font-size: 13px; font-weight: 700; padding: 7px 20px; border-radius: 18px; border: 1px solid #d3cec5; background: #f7f5f1; color: #5c7a8a; cursor: pointer; transition: border-color 0.15s, color 0.15s; }
.next-btn:hover { border-color: #8497a8; color: #2f6690; }
.counter { font-size: 12px; color: #8d877b; font-variant-numeric: tabular-nums; }
.browse-toggle { position: fixed; top: 46px; left: 14px; z-index: 100; font-size: 12px; font-weight: 700; padding: 6px 14px; border-radius: 16px; border: 1px solid #d3cec5; background: #f7f5f1; color: #5c7a8a; cursor: pointer; }
.browse-toggle:hover { border-color: #8497a8; }

body.dark { background: #24221e; color: #cfc9bc; }
body.dark .header { border-bottom-color: #423e36; }
body.dark .header h1 { color: #e7e3d8; }
body.dark .header .sub { color: #8d877b; }
body.dark .theme-toggle { background: #312e28; border-color: #423e36; color: #cfc9bc; }
body.dark .email a { color: #9fb0ba; }
body.dark .email a:hover { color: #cfc9bc; }
body.dark .pdf-link { background: #312e28; border-color: #423e36; color: #9fb0ba; }
body.dark .pdf-link:hover { border-color: #56626b; color: #8fc1de; }
body.dark .sidebar { background: #2e2b26; border-color: #423e36; }
body.dark .side-item { color: #9fb0ba; }
body.dark .side-item:hover { background: #333a3e; color: #8fc1de; }
body.dark .side-item.active { background: #7e9397; color: #fff; }
body.dark .chapter-title { color: #e7e3d8; }
body.dark .chapter-title .zh { color: #8d877b; }
body.dark .chapter-count { color: #8d877b; }
body.dark .quant-count { color: #8d877b; }
body.dark .card-face { background: #2e2b26; border-color: #423e36; }
body.dark .card-front .term { color: #e7e3d8; }
body.dark .card-front .hint { color: #57524a; }
body.dark .qbadge.vector { background: #4a3230; color: #e8b4aa; }
body.dark .qbadge.scalar { background: #2f3f3d; color: #a4c8c4; }
body.dark .qbadge-line.vector { color: #d98c7a; }
body.dark .qbadge-line.scalar { color: #8fc1b8; }
body.dark .card-back .def { color: #e7e3d8; }
body.dark .card-back .tip { color: #9fb0ba; }
body.dark .card-back .ex { color: #cfc9bc; }
body.dark .card-back .tr { color: #8d877b; }
body.dark .next-btn { background: #312e28; border-color: #423e36; color: #9fb0ba; }
body.dark .next-btn:hover { border-color: #56626b; color: #8fc1de; }
body.dark .counter { color: #8d877b; }
body.dark .browse-toggle { background: #312e28; border-color: #423e36; color: #9fb0ba; }
body.dark .browse-toggle:hover { border-color: #56626b; }
"""

JS = """
(function () {
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  // ---- review mode (single centered card) ----
  var card = document.getElementById('review-card');
  var rterm = document.getElementById('r-term');
  var rbadge = document.getElementById('r-badge');
  var rback = document.getElementById('r-back');
  var counter = document.getElementById('counter');
  var nextBtn = document.getElementById('next-btn');

  var deck = [];
  var idx = 0;
  var timer = null;

  function shuffle(a) {
    var b = a.slice();
    for (var i = b.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = b[i]; b[i] = b[j]; b[j] = t;
    }
    return b;
  }

  function qtLabel(q) {
    return q === 'vector' ? 'Vector · 矢量' : (q === 'scalar' ? 'Scalar · 标量' : '');
  }

  function show(i) {
    var e = deck[i];
    rterm.textContent = e.t;
    rbadge.textContent = qtLabel(e.q);
    rbadge.className = 'qbadge ' + (e.q || '');
    rbadge.style.display = e.q ? '' : 'none';
    rback.innerHTML = (e.q ? '<div class="qbadge-line ' + e.q + '">' + qtLabel(e.q) + '</div>' : '')
      + '<div class="def"><span class="label">释义</span>' + esc(e.m) + '</div>'
      + (e.p ? '<div class="tip"><span class="label">点拨</span>' + esc(e.p) + '</div>' : '')
      + (e.e ? '<div class="ex"><span class="label">例句</span>' + esc(e.e) + '</div>' : '')
      + (e.r ? '<div class="tr"><span class="label">译文</span>' + esc(e.r) + '</div>' : '');
    counter.textContent = (i + 1) + ' / ' + deck.length;
    card.classList.remove('flipped');
  }

  function advance() {
    clearTimeout(timer);
    idx += 1;
    if (idx >= deck.length) { deck = shuffle(DATA); idx = 0; }
    show(idx);
  }

  card.addEventListener('click', function () {
    if (!card.classList.contains('flipped')) {
      card.classList.add('flipped');
      timer = setTimeout(advance, 2500);
    } else {
      advance();
    }
  });
  nextBtn.addEventListener('click', advance);

  deck = shuffle(DATA);
  show(0);

  // ---- browse toggle ----
  var browse = document.getElementById('browse');
  var browseToggle = document.getElementById('browse-toggle');
  browseToggle.addEventListener('click', function () {
    var open = browse.style.display !== 'none';
    browse.style.display = open ? 'none' : 'block';
    browseToggle.textContent = open ? '\\uD83D\\uDCDA Browse' : '\\uD83D\\uDCDA Hide';
  });

  // ---- sidebar chapter selection ----
  document.querySelectorAll('.side-item').forEach(function (item) {
    item.addEventListener('click', function () {
      document.querySelectorAll('.side-item').forEach(function (s) { s.classList.remove('active'); });
      item.classList.add('active');
      var target = item.getAttribute('data-target');
      browse.querySelectorAll('.chapter').forEach(function (ch) {
        ch.classList.toggle('active', ch.id === target);
      });
    });
  });

  // ---- cards flip (exclude the review card) ----
  document.addEventListener('click', function (e) {
    var c = e.target.closest('.card');
    if (c && !c.classList.contains('review-card')) c.classList.toggle('flipped');
  });

  // ---- theme ----
  var tg = document.getElementById('theme-toggle');
  tg.addEventListener('click', function () {
    document.body.classList.toggle('dark');
    tg.textContent = document.body.classList.contains('dark') ? '\\u2600\\uFE0F' : '\\uD83C\\uDF19';
  });
})();
"""

CHAPTER_COLORS = ["#7e9397", "#9c7f7c", "#8a9679", "#8b8499", "#a3946f",
                  "#7c998e", "#967e92", "#c08974", "#93a382", "#9891ab"]


def esc(s):
    return _html.escape(s or "", quote=False)


def card_html(e):
    qtype = quantity_type(e["term"])
    cls = f"quantity {qtype}" if qtype else ""
    if qtype == "vector":
        label = "Vector · 矢量"
    elif qtype == "scalar":
        label = "Scalar · 标量"
    else:
        label = ""
    badge = f'<div class="qbadge {qtype}">{label}</div>' if qtype else ""
    back_parts = []
    if qtype:
        back_parts.append(f'<div class="qbadge-line {qtype}">{label}</div>')
    back_parts.append(f'<div class="def"><span class="label">释义</span>{esc(e["meaning"])}</div>')
    if e["tip"]:
        back_parts.append(f'<div class="tip"><span class="label">点拨</span>{esc(e["tip"])}</div>')
    if e["example"]:
        back_parts.append(f'<div class="ex"><span class="label">例句</span>{esc(e["example"])}</div>')
    if e["translation"]:
        back_parts.append(f'<div class="tr"><span class="label">译文</span>{esc(e["translation"])}</div>')
    back = "\n".join(back_parts)
    return (f'<div class="card {cls}">'
            f'<div class="card-inner">'
            f'<div class="card-face card-front"><div class="term">{esc(e["term"])}</div>'
            f'{badge}<div class="hint">click to flip</div></div>'
            f'<div class="card-face card-back">{back}</div>'
            f'</div></div>')


def build():
    entries = extract()
    by_list = {}
    for e in entries:
        by_list.setdefault(e["list"], []).append(e)

    vectors = [e for e in entries if quantity_type(e["term"]) == "vector"]
    scalars = [e for e in entries if quantity_type(e["term"]) == "scalar"]

    side_items = ['<a class="side-item active" data-target="quantities">★ Quantities</a>']
    chapter_html = []
    for lnum, en, zh, _, _ in LISTS:
        cards = by_list.get(lnum, [])
        if not cards:
            continue
        side_items.append(f'<a class="side-item" data-target="list-{lnum}">{lnum}. {esc(en.split(" · ")[0])}</a>')
        color = CHAPTER_COLORS[(lnum - 1) % len(CHAPTER_COLORS)]
        cards_html = "\n".join(card_html(e) for e in cards)
        chapter_html.append(
            f'<div class="chapter" id="list-{lnum}">'
            f'<div class="chapter-head">'
            f'<span class="chapter-num" style="background:{color}">{lnum}</span>'
            f'<span class="chapter-title">{esc(en)}<span class="zh">{esc(zh)}</span></span>'
            f'<span class="chapter-count">{len(cards)} cards</span></div>'
            f'<div class="cards">{cards_html}</div>'
            f'</div>')

    def quant_sub(title, color, qentries):
        cards_html = "\n".join(card_html(e) for e in qentries)
        return (f'<div class="quant-group">'
                f'<div class="quant-head"><span class="quant-badge" style="background:{color}">{title}</span>'
                f'<span class="quant-count">{len(qentries)}</span></div>'
                f'<div class="cards">{cards_html}</div>'
                f'</div>')

    quant_html = (
        f'<div class="chapter active" id="quantities">'
        f'<div class="chapter-head">'
        f'<span class="chapter-num" style="background:#b0562c">Q</span>'
        f'<span class="chapter-title">Physics Quantities<span class="zh">物理量</span></span>'
        f'<span class="chapter-count">{len(vectors)} vectors / {len(scalars)} scalars</span></div>'
        f'{quant_sub("Vectors · 矢量", "#c08974", vectors)}'
        f'{quant_sub("Scalars · 标量", "#7fa39a", scalars)}'
        f'</div>')
    chapter_html.insert(0, quant_html)
    side_html = "\n".join(side_items)

    total = len(entries)
    n_vector = len(vectors)
    n_scalar = len(scalars)
    data_js = json.dumps(
        [{"t": e["term"], "m": e["meaning"], "p": e["tip"], "e": e["example"],
          "r": e["translation"], "q": quantity_type(e["term"])} for e in entries],
        ensure_ascii=False)
    html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Physics Glossary · Flashcards</title>
<style>{CSS}</style>
</head>
<body>
<button id="theme-toggle" class="theme-toggle" title="Toggle theme">&#x1F319;</button>
<div class="email"><a href="mailto:luoxuanni@gmail.com">luoxuanni@gmail.com</a></div>
<div class="header">
  <h1>Physics Glossary</h1>
  <a class="pdf-link" href="{esc(SRC)}" target="_blank" rel="noopener">&#128196; Source PDF · Physics Glossary</a>
</div>
<div class="review">
  <div class="card review-card" id="review-card">
    <div class="card-inner">
      <div class="card-face card-front">
        <div class="term" id="r-term"></div>
        <div class="qbadge" id="r-badge"></div>
        <div class="hint">click to flip</div>
      </div>
      <div class="card-face card-back" id="r-back"></div>
    </div>
  </div>
  <div class="review-controls">
    <button type="button" class="next-btn" id="next-btn">Next</button>
    <span class="counter" id="counter"></span>
  </div>
</div>
<button type="button" class="browse-toggle" id="browse-toggle">&#128218; Browse</button>
<div class="browse" id="browse" style="display:none">
  <div class="browse-layout">
    <div class="sidebar" id="sidebar">{side_html}</div>
    <div class="content">{chr(10).join(chapter_html)}</div>
  </div>
</div>
<script>var DATA = {data_js};</script>
<script>{JS}</script>
</body>
</html>"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    json.dump(entries, open(DATA_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Wrote {OUT}: {total} terms, {len(chapter_html)} chapters, "
          f"{n_vector} vectors / {n_scalar} scalars, {os.path.getsize(OUT)} bytes")
    print(f"Wrote {DATA_OUT}: {len(entries)} entries")


if __name__ == "__main__":
    build()
