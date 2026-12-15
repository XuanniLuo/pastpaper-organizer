# -*- coding: utf-8 -*-
"""
Build a standalone Edexcel IAL Physics Unit 1 study page (edexcel.html) as a
2-D matrix:

    x-axis (columns) = question type (MCQ + 11 command words)
    y-axis (rows)    = the 7 syllabus topics

Each cell is a circular count bubble (size + colour encode the number of
questions). Clicking a bubble opens a popup whose questions are grouped by
year — one row per paper, the year label on the left, each question a button
showing only its number (Q1, Q2, ...). Clicking a question button opens a modal
with the question image(s) + mark scheme behind a "Show answer" reveal.

Usage:
    python build_edexcel_html.py
"""
import glob
import html as _html
import importlib.util
import json
import math
import os

_spec = importlib.util.spec_from_file_location(
    "edexcel_categorization", "edexcel-data/_categorization.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
TOPICS = _mod.TOPICS

DATA_DIR = "edexcel-data"
PNG_DIR = "edexcel-png"
OUT = "edexcel-teaching.html"

# Morandi (muted, greyish) palette for the 7 topics
TOPIC_COLORS = {
    1: "#7e9397", 2: "#9c7f7c", 3: "#8a9679", 4: "#8b8499",
    5: "#a3946f", 6: "#7c998e", 7: "#967e92",
}

# 题型 rows (columns), top to bottom: (code, label)
TYPE_ROWS = [
    ("mcq", "MCQ"),
    ("state", "State"),
    ("describe", "Describe"),
    ("show_that", "Show that"),
    ("calculate", "Calculate"),
    ("determine", "Determine"),
    ("explain", "Explain"),
    ("deduce", "Deduce"),
    ("suggest", "Suggest"),
    ("draw", "Draw"),
    ("sketch", "Sketch"),
    ("assess", "Assess"),
]
TYPE_LABEL = {code: label for code, label in TYPE_ROWS}

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #e9e6e1; color: #56524c; line-height: 1.6; padding: 20px; max-width: 1080px; margin: 0 auto; }
.header { text-align: center; margin-bottom: 18px; padding-bottom: 14px; border-bottom: 2px solid #d3cec5; }
.header h1 { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-style: italic;
  font-size: 34px; font-weight: 700; letter-spacing: 1.5px; color: #403d38; margin-bottom: 6px; }
.email { position: fixed; top: 14px; left: 14px; z-index: 100; }
.email a { color: #7c8d97; font-size: 13px; text-decoration: none; }
.email a:hover { color: #56524c; text-decoration: underline; }
.theme-toggle { position: fixed; top: 14px; right: 14px; width: 38px; height: 38px; border-radius: 50%;
  border: 1px solid #d3cec5; background: #f7f5f1; color: #56524c; font-size: 17px; cursor: pointer; z-index: 100; }

/* MCQ / Structured toggle */
.filter-bar { display: flex; justify-content: center; gap: 8px; margin: 2px 0 14px; }
.filter-btn { font-size: 13px; font-weight: 700; padding: 7px 18px; border-radius: 20px;
  border: 1px solid #d3cec5; background: #f7f5f1; color: #7c8d97; cursor: pointer; transition: background 0.15s, border-color 0.15s, color 0.15s; }
.filter-btn:hover { border-color: #8497a8; color: #56524c; }
.filter-btn.active { background: #7a3b33; border-color: #7a3b33; color: #fff; }

/* 2-D matrix */
.matrix-wrap { overflow-x: auto; border: 1px solid #dbd7cf; border-radius: 12px; background: #f7f5f1; box-shadow: 0 1px 3px rgba(91,83,76,0.08); }
.matrix { display: grid; grid-template-columns: 150px repeat(12, minmax(80px, 1fr)); grid-auto-rows: minmax(78px, auto); min-width: 1110px; }
.matrix.show-mcq { grid-template-columns: 150px minmax(80px, 1fr); min-width: 0; }
.matrix.show-mcq [data-type="structured"] { display: none; }
.matrix.show-structured { grid-template-columns: 150px repeat(11, minmax(80px, 1fr)); min-width: 1030px; }
.matrix.show-structured [data-type="mcq"] { display: none; }
.corner { grid-column: 1; grid-row: 1; position: sticky; left: 0; top: 0; z-index: 5;
  background: #efece6; border-right: 1px solid #dbd7cf; border-bottom: 1px solid #dbd7cf;
  display: flex; flex-direction: column; justify-content: space-between; padding: 8px 9px;
  box-shadow: 2px 2px 6px -2px rgba(0,0,0,0.18); }
.axis { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-size: 14px; font-weight: 700; letter-spacing: 0.5px; line-height: 1.25; padding: 3px 8px; border-radius: 6px; }
.axis-x { align-self: flex-end; text-align: right; background: #dde6ea; color: #3d5a68; }
.axis-y { align-self: flex-start; text-align: left; background: #dfe6d3; color: #63764c; }
.col-head { position: sticky; top: 0; z-index: 4; color: #fff; padding: 10px 8px; font-size: 12px; line-height: 1.25;
  font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  border-bottom: 1px solid rgba(0,0,0,0.14); box-shadow: 0 2px 6px -2px rgba(0,0,0,0.18); text-align: center; }
.col-head .t-en { font-size: 15px; font-weight: 700; letter-spacing: 0.3px; }
.row-head { position: sticky; left: 0; z-index: 3; color: #fff; border-right: 1px solid rgba(0,0,0,0.1); border-bottom: 1px solid #e4e0d8;
  padding: 9px 10px; font-size: 16px; font-weight: 700; line-height: 1.3;
  font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif;
  display: flex; align-items: center;
  box-shadow: 2px 0 6px -2px rgba(0,0,0,0.18); }
.cell { border-right: 1px solid #e9e5dd; border-bottom: 1px solid #e9e5dd; padding: 6px; min-height: 42px; background: #fbfaf7;
  display: flex; align-items: center; justify-content: center; }
.cell .empty { color: #c8c2b7; font-size: 11px; }
.cell-toggle { display: flex; align-items: center; justify-content: center; margin: 0 auto; padding: 0;
  border-radius: 50%; border: 1px solid rgba(0,0,0,0.14); font-weight: 800;
  cursor: pointer; text-align: center; line-height: 1; flex-shrink: 0;
  transition: box-shadow 0.12s, filter 0.12s; }
.cell-toggle:hover { filter: brightness(1.08) saturate(1.12); box-shadow: 0 2px 8px -1px rgba(0,0,0,0.35); }
.cell-toggle .qunit { font-size: 0.55em; font-weight: 800; margin-left: 1px; }
.cell-body { display: none; }

/* question-list popup */
.list-backdrop { display: none; position: fixed; inset: 0; background: rgba(42,38,33,0.5); z-index: 999; padding: 36px 16px; overflow-y: auto; }
.list-backdrop.show { display: block; }
.list-modal { max-width: 460px; margin: 0 auto; background: #f7f5f1; border-radius: 14px; padding: 16px 18px 18px; position: relative; box-shadow: 0 12px 40px rgba(0,0,0,0.25); }
.list-close { position: absolute; top: 12px; right: 14px; width: 32px; height: 32px; border-radius: 50%; border: 1px solid #d3cec5;
  background: #efece6; color: #6b655b; font-size: 16px; cursor: pointer; line-height: 1; }
.list-close:hover { background: #e6e1d8; }
.list-title { font-size: 13px; font-weight: 800; color: #403d38; line-height: 1.35; padding-right: 34px; }
.list-sub { font-size: 11px; color: #8d877b; margin: 2px 0 12px; }
.list-body { max-height: 58vh; overflow-y: auto; }

/* year-grouped rows inside the popup */
.year-row { display: flex; align-items: flex-start; gap: 10px; padding: 6px 0; border-bottom: 1px solid #eee8dd; }
.year-row:last-child { border-bottom: none; }
.year-label { flex: 0 0 72px; font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif;
  font-size: 12px; font-weight: 700; color: #6b655b; padding-top: 3px; }
.year-questions { flex: 1; display: flex; flex-wrap: wrap; gap: 5px; }
.q-chip { display: inline-flex; align-items: center; justify-content: center; min-width: 34px; padding: 3px 9px;
  border-radius: 6px; border: 1px solid #d5e0e4; background: #e8edf0; color: #5c7a8a; font-weight: 700; font-size: 11px; cursor: pointer;
  transition: background 0.12s, border-color 0.12s, box-shadow 0.12s; }
.q-chip:hover { border-color: #8497a8; background: #dde6ea; box-shadow: 0 1px 3px rgba(0,0,0,0.15); }

/* modal */
.modal-backdrop { display: none; position: fixed; inset: 0; background: rgba(42,38,33,0.55); z-index: 1000; padding: 28px 16px; overflow-y: auto; }
.modal-backdrop.show { display: block; }
.modal { max-width: 780px; margin: 0 auto; background: #f7f5f1; border-radius: 14px; padding: 18px 20px 22px; position: relative; box-shadow: 0 12px 40px rgba(0,0,0,0.25); }
.modal-close { position: absolute; top: 12px; right: 14px; width: 32px; height: 32px; border-radius: 50%; border: 1px solid #d3cec5;
  background: #efece6; color: #6b655b; font-size: 16px; cursor: pointer; line-height: 1; }
.modal-close:hover { background: #e6e1d8; }
.q-card { background: #f2f0ea; border-radius: 10px; padding: 12px; border: 1px solid #dbd7cf; }
.q-meta { display: flex; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }
.q-tag { font-size: 11px; padding: 3px 10px; border-radius: 6px; font-weight: 700; }
.q-tag.paper { background: #dde6ea; color: #5c7a8a; }
.q-tag.qnum { background: #dfe6d3; color: #63764c; }
.q-tag.marks { background: #f3e2bd; color: #a06a1f; }
.q-tag.types { background: #e8dce8; color: #8a5a8f; }
.q-img { width: 100%; height: auto; border-radius: 6px; border: 1px solid #dbd7cf; margin-bottom: 10px; background: #fff; }
.answer-row { margin-bottom: 4px; }
.answer-btn { font-size: 12px; font-weight: 700; padding: 5px 12px; border-radius: 8px; border: 1px solid #bcc7cd;
  background: #e8edf0; color: #5c7a8a; cursor: pointer; transition: background 0.15s, border-color 0.15s; }
.answer-btn:hover { background: #dde6ea; border-color: #8497a8; }
.answer-block { display: none; }
.answer-block.shown { display: block; }
.answer-reveal { display: flex; align-items: center; gap: 8px; margin: 8px 0; font-size: 13px; color: #5c7a8a; }
.answer-letter { display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px;
  border-radius: 50%; background: #7c8d97; color: white; font-weight: 800; font-size: 13px; }
.ms-title { font-size: 12px; font-weight: 700; color: #2f6b2f; margin: 6px 0; }

body.dark { background: #24221e; color: #cfc9bc; }
body.dark .header { border-bottom-color: #423e36; }
body.dark .header h1 { color: #e7e3d8; }
body.dark .email a { color: #9fb0ba; }
body.dark .email a:hover { color: #cfc9bc; }
body.dark .theme-toggle { background: #312e28; border-color: #423e36; color: #cfc9bc; }
body.dark .filter-btn { background: #312e28; border-color: #423e36; color: #9fb0ba; }
body.dark .filter-btn:hover { border-color: #56626b; color: #cfc9bc; }
body.dark .filter-btn.active { background: #7a3b33; border-color: #7a3b33; color: #fff; }
body.dark .matrix-wrap { background: #2e2b26; border-color: #423e36; }
body.dark .corner { background: #35322c; border-color: #423e36; box-shadow: 2px 2px 7px -1px rgba(0,0,0,0.6); }
body.dark .axis-x { background: #333a3e; color: #9db6c4; }
body.dark .axis-y { background: #2f3329; color: #a9bd93; }
body.dark .col-head { border-bottom-color: #423e36; box-shadow: 0 2px 7px -1px rgba(0,0,0,0.6); }
body.dark .row-head { border-right-color: #423e36; border-bottom-color: #423e36; box-shadow: 2px 0 7px -1px rgba(0,0,0,0.6); }
body.dark .cell { background: #2e2b26; border-color: #423e36; }
body.dark .cell .empty { color: #57524a; }
body.dark .cell-toggle { border-color: rgba(255,255,255,0.16); }
body.dark .cell-toggle:hover { box-shadow: 0 2px 8px -1px rgba(0,0,0,0.7); }
body.dark .list-modal { background: #2e2b26; }
body.dark .list-close { background: #35322c; border-color: #423e36; color: #cfc9bc; }
body.dark .list-close:hover { background: #3a372f; }
body.dark .list-title { color: #e7e3d8; }
body.dark .list-sub { color: #8d877b; }
body.dark .year-row { border-bottom-color: #423e36; }
body.dark .year-label { color: #cfc9bc; }
body.dark .q-chip { background: #333a3e; border-color: #4a565e; color: #9fb0ba; }
body.dark .q-chip:hover { border-color: #94a5af; }
body.dark .modal { background: #2e2b26; }
body.dark .modal-close { background: #35322c; border-color: #423e36; color: #cfc9bc; }
body.dark .modal-close:hover { background: #3a372f; }
body.dark .q-card { background: #312e28; border-color: #423e36; }
body.dark .q-tag.paper { background: #333a3e; color: #9db6c4; }
body.dark .q-tag.qnum { background: #2f3329; color: #a9bd93; }
body.dark .q-tag.marks { background: #3a3020; color: #e0b269; }
body.dark .q-tag.types { background: #3a2f3a; color: #d3a4d8; }
body.dark .q-img { border-color: #423e36; background: #24221e; }
body.dark .answer-btn { background: #35322c; border-color: #423e36; color: #cfc9bc; }
body.dark .answer-btn:hover { background: #333a3e; border-color: #56626b; color: #9fb0ba; }
body.dark .answer-reveal { color: #cfc9bc; }
body.dark .answer-letter { background: #94a5af; color: #24221e; }
body.dark .ms-title { color: #9cd09c; }
"""

JS = """
(function () {
  var backdrop = document.getElementById('modal-backdrop');
  var body = document.getElementById('modal-body');
  var listBackdrop = document.getElementById('list-backdrop');
  var listTitle = document.getElementById('list-title');
  var listSub = document.getElementById('list-sub');
  var listBody = document.getElementById('list-body');

  function lockScroll() { document.body.style.overflow = 'hidden'; }
  function unlockScroll() { document.body.style.overflow = ''; }

  function open(qid) {
    var tpl = document.getElementById('templates').querySelector('[data-qid="' + qid + '"]');
    if (!tpl) return;
    body.innerHTML = tpl.innerHTML;
    backdrop.classList.add('show');
    lockScroll();
  }
  function close() {
    backdrop.classList.remove('show');
    unlockScroll();
  }
  function openList(cell) {
    var row = cell.getAttribute('data-row') || '';
    var col = cell.getAttribute('data-col') || '';
    var src = cell.querySelector('.cell-body');
    var n = src ? src.querySelectorAll('.q-chip').length : 0;
    listTitle.textContent = row + ' · ' + col;
    listSub.textContent = n + ' Q';
    listBody.innerHTML = src ? src.innerHTML : '';
    listBackdrop.classList.add('show');
    lockScroll();
  }
  function closeList() {
    listBackdrop.classList.remove('show');
    unlockScroll();
  }

  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t.closest) return;
    var chip = t.closest('.q-chip');
    if (chip) { closeList(); open(chip.getAttribute('data-qid')); return; }
    var ct = t.closest('.cell-toggle');
    if (ct) { openList(ct.closest('.cell')); return; }
    if (t.closest('.modal-close') || t === backdrop) { close(); return; }
    if (t.closest('.list-close') || t === listBackdrop) { closeList(); return; }
    var abtn = t.closest('.answer-btn');
    if (abtn) {
      var block = abtn.closest('.q-card').querySelector('.answer-block');
      var shown = block.classList.toggle('shown');
      abtn.textContent = shown ? 'Hide answer' : 'Show answer';
    }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (backdrop.classList.contains('show')) { close(); }
      else if (listBackdrop.classList.contains('show')) { closeList(); }
    }
  });
  var tg = document.getElementById('theme-toggle');
  tg.addEventListener('click', function () {
    document.body.classList.toggle('dark');
    tg.textContent = document.body.classList.contains('dark') ? '\\u2600\\uFE0F' : '\\uD83C\\uDF19';
  });
  var matrix = document.getElementById('matrix');
  document.querySelectorAll('.filter-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('.filter-btn').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      matrix.classList.remove('show-mcq', 'show-structured');
      matrix.classList.add('show-' + btn.getAttribute('data-mode'));
    });
  });
})();
"""


def esc(s):
    return _html.escape(s or "", quote=False)


def short_label(stem):
    if stem == "sam":
        return "SAM"
    yy, sess = stem[2:4], stem[4:7]
    return f"{yy}{sess.capitalize()}"   # "19Jan", "24Oct"


def pngs_for(pdf_path):
    if not pdf_path:
        return []
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    return sorted(glob.glob(os.path.join(PNG_DIR, f"{base}_p*.png")))


def load():
    by_topic = {}
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.json"))):
        stem = os.path.splitext(os.path.basename(path))[0]
        data = json.load(open(path, encoding="utf-8"))
        for q in data["questions"]:
            if "code" not in q:
                continue
            q["stem"] = stem
            q["short"] = short_label(stem)
            by_topic.setdefault(q["code"], []).append(q)
    for code in by_topic:
        by_topic[code].sort(key=lambda q: (q["stem"], q["qnum"]))
    return by_topic


def qid_of(q):
    return f"{q['stem']}-{q['type']}-Q{q['qnum']:02d}"


def _mix(c0, c1, t):
    return tuple(int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(3))


# fill ramps for the count bubbles: bigger = deeper colour.
# MCQ = warm burgundy/clay; structured = cool teal.
_BUBBLE_STOPS_MCQ = [
    (0.0, (232, 228, 220)),
    (0.5, (196, 138, 112)),
    (1.0, (96, 38, 32)),
]
_BUBBLE_STOPS_STRUCT = [
    (0.0, (224, 231, 230)),
    (0.5, (124, 160, 156)),
    (1.0, (38, 84, 80)),
]


def bubble_style(n, is_mcq):
    """Return (diameter, font_px, background, color) for a count bubble."""
    t = min(1.0, math.sqrt(n) / 8.0)  # 8 = sqrt of the max cell count (64)
    d = max(14, min(66, int(round(6 + 7.9 * math.sqrt(n)))))
    font = max(8, min(20, int(round(6 + 1.5 * math.sqrt(n)))))
    stops = _BUBBLE_STOPS_MCQ if is_mcq else _BUBBLE_STOPS_STRUCT
    c = None
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            c = _mix(c0, c1, (t - t0) / (t1 - t0))
            break
    if c is None:
        c = stops[-1][1]
    lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    fg = "#ffffff" if lum < 150 else "#4a453e"
    return d, font, "#%02x%02x%02x" % c, fg


def type_questions(qs, type_code):
    if type_code == "mcq":
        return [q for q in qs if q["type"] == "mcq"]
    return [q for q in qs if q["type"] == "structured" and type_code in q.get("types", [])]


def question_btn(q):
    qid = qid_of(q)
    return (f'<button type="button" class="q-chip" data-qid="{qid}">'
            f'Q{q["qnum"]}</button>')


def year_grouped(qs):
    """Render questions grouped by calendar year (all sittings combined)."""
    by_year = {}
    for q in qs:
        key = "SAM" if q["stem"] == "sam" else q["stem"][:4]
        by_year.setdefault(key, []).append(q)
    years = sorted(by_year, key=lambda y: (0 if y == "SAM" else 1, y))
    parts = []
    for y in years:
        btns = "".join(question_btn(q) for q in sorted(by_year[y], key=lambda q: (q["stem"], q["qnum"])))
        parts.append(
            f'<div class="year-row"><div class="year-label">{esc(y)}</div>'
            f'<div class="year-questions">{btns}</div></div>')
    return "\n".join(parts)


def cell_for(qs, type_code, row_label="", col_label=""):
    """One grid cell: a circular count bubble whose popup lists Q buttons by year."""
    cell_qs = type_questions(qs, type_code)
    dt = "mcq" if type_code == "mcq" else "structured"
    if not cell_qs:
        return f'<div class="cell" data-type="{dt}"><div class="empty">—</div></div>'
    n = len(cell_qs)
    d, font, bg, fg = bubble_style(n, type_code == "mcq")
    grouped = year_grouped(cell_qs)
    return (f'<div class="cell" data-type="{dt}" data-row="{esc(row_label)}" data-col="{esc(col_label)}">'
            f'<button type="button" class="cell-toggle" '
            f'style="width:{d}px;height:{d}px;font-size:{font}px;background:{bg};color:{fg}">'
            f'{n}<span class="qunit">Q</span></button>'
            f'<div class="cell-body">{grouped}</div>'
            f'</div>')


def imgs_block(pngs):
    return "\n".join(f'<img class="q-img" src="{esc(p)}" loading="lazy" alt="">' for p in pngs)


def question_detail(q):
    qid = qid_of(q)
    qpngs = pngs_for(q.get("pdf", ""))
    mpngs = pngs_for(q.get("ms_pdf", ""))
    answer = q.get("answer", "")
    marks = q.get("marks", 0)
    types = q.get("types", [])
    p = []
    p.append(f'<div class="q-detail" data-qid="{qid}">')
    p.append('  <div class="q-card">')
    type_tags = "".join(
        f'<span class="q-tag types">{esc(TYPE_LABEL.get(t, t))}</span>'
        for t in types if t != "mcq")
    tags = (f'<span class="q-tag paper">{esc(q["short"])}</span>'
            f'<span class="q-tag qnum">Q{q["qnum"]:02d}</span>'
            + (f'<span class="q-tag marks">{marks} mark</span>' if marks else "")
            + type_tags)
    p.append(f'    <div class="q-meta">{tags}</div>')
    p.append('    ' + imgs_block(qpngs))
    if answer or mpngs:
        p.append('    <div class="answer-row"><button type="button" class="answer-btn">Show answer</button></div>')
        p.append('    <div class="answer-block">')
        if answer:
            p.append(f'      <div class="answer-reveal"><span class="answer-letter">{esc(answer)}</span><span>Correct answer</span></div>')
        if mpngs:
            p.append(f'      <div class="ms-title">Mark Scheme</div>')
            p.append('      ' + imgs_block(mpngs))
        p.append('    </div>')
    p.append('  </div>')
    p.append('</div>')
    return "\n".join(p)


def build():
    by_topic = load()
    active_topics = [(c, e, z) for c, e, z in TOPICS if c in by_topic]

    # column headers (x-axis = question types)
    col_heads = ['<div class="corner"><span class="axis axis-x">Type &#8594;</span>'
                 '<span class="axis axis-y">Topic &#8595;</span></div>']
    for i, (type_code, label) in enumerate(TYPE_ROWS):
        if type_code == "mcq":
            color, text = "#7a3b33", "#ffffff"
        else:
            color = "#cbd4d6" if i % 2 == 1 else "#a9b8bb"
            text = "#3d4a4c"
        dt = "mcq" if type_code == "mcq" else "structured"
        col_heads.append(
            f'<div class="col-head" data-type="{dt}" style="background:{color};color:{text}">'
            f'<span class="t-en">{esc(label)}</span></div>')
    col_heads_html = "\n".join(col_heads)

    # rows (y-axis = topics)
    row_html = []
    total_appearances = 0
    for code, en, zh in active_topics:
        qs = by_topic[code]
        color = TOPIC_COLORS.get(code, "#8497a8")
        cells = []
        row_cnt = 0
        for type_code, label in TYPE_ROWS:
            cell_qs = type_questions(qs, type_code)
            row_cnt += len(cell_qs)
            cells.append(cell_for(qs, type_code, en, label))
        total_appearances += row_cnt
        row_html.append(
            f'<div class="row-head" style="background:{color}">{esc(en)}</div>'
            + "\n".join(cells))
    rows_html = "\n".join(row_html)

    details = "\n".join(question_detail(q) for qs in by_topic.values() for q in qs)

    total = sum(len(v) for v in by_topic.values())
    n_mcq = sum(1 for qs in by_topic.values() for q in qs if q["type"] == "mcq")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Edexcel IAL Physics Unit 1</title>
<style>{CSS}</style>
</head>
<body class="dark">
<button id="theme-toggle" class="theme-toggle" title="Toggle theme">&#9728;&#65039;</button>
<div class="email"><a href="mailto:luoxuanni98@gmail.com">luoxuanni98@gmail.com</a></div>
<div class="header">
  <h1>Edexcel IAL Physics &mdash; Unit 1</h1>
</div>
<div class="filter-bar">
  <button type="button" class="filter-btn" data-mode="mcq">MCQ</button>
  <button type="button" class="filter-btn active" data-mode="structured">Structured Question</button>
</div>
<div class="matrix-wrap">
  <div class="matrix show-structured" id="matrix">
    {col_heads_html}
    {rows_html}
  </div>
</div>
<div id="templates" style="display:none">{details}</div>
<div class="list-backdrop" id="list-backdrop">
  <div class="list-modal">
    <button type="button" class="list-close" aria-label="Close">&times;</button>
    <div class="list-title" id="list-title"></div>
    <div class="list-sub" id="list-sub"></div>
    <div class="list-body" id="list-body"></div>
  </div>
</div>
<div class="modal-backdrop" id="modal-backdrop">
  <div class="modal">
    <button type="button" class="modal-close" aria-label="Close">&times;</button>
    <div id="modal-body"></div>
  </div>
</div>
<script>{JS}</script>
</body>
</html>"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote {OUT}: {total} questions ({n_mcq} MCQ / {total - n_mcq} structured), "
          f"{len(active_topics)} topics, {total_appearances} grid appearances, "
          f"{os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    build()
