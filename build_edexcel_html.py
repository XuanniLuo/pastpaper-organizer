# -*- coding: utf-8 -*-
"""
Build a standalone Edexcel IAL Physics Unit 1 study page (edexcel.html).

7 topic cards; each card is split into two sub-rows — 选择题 (MCQ) and
大题 (Structured) — of question chips. Clicking a chip shows the question image(s)
+ the mark-scheme image(s) behind a "查看答案" reveal (MCQ chips also show the
correct answer letter).

Usage:
    python build_edexcel_html.py
"""
import glob
import html as _html
import importlib.util
import json
import os

_spec = importlib.util.spec_from_file_location(
    "edexcel_categorization", "edexcel-data/_categorization.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
TOPICS = _mod.TOPICS

DATA_DIR = "edexcel-data"
PNG_DIR = "edexcel-png"
OUT = "edexcel.html"

TOPIC_COLORS = {
    1: "#8fa3ad", 2: "#c08974", 3: "#93a382", 4: "#9891ab",
    5: "#c2a878", 6: "#7fa39a", 7: "#a084a0",
}

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #e9e6e1; color: #56524c; line-height: 1.6; padding: 20px; max-width: 980px; margin: 0 auto; }
.header { text-align: center; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 2px solid #d3cec5; }
.header h1 { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-style: italic;
  font-size: 34px; font-weight: 700; letter-spacing: 1.5px; color: #403d38; margin-bottom: 6px; }
.header .years { color: #7c8d97; font-size: 13px; margin-top: 4px; }
.email { position: fixed; top: 14px; left: 14px; z-index: 100; }
.email a { color: #7c8d97; font-size: 13px; text-decoration: none; }
.email a:hover { color: #56524c; text-decoration: underline; }
.side-nav { position: fixed; left: 14px; top: 46px; z-index: 90; }
.side-nav .toggle { display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; color: #5c7a8a; background: #f7f5f1; border: 1px solid #dbd7cf; border-radius: 8px; padding: 6px 10px; cursor: pointer; box-shadow: 0 1px 3px rgba(91,83,76,0.08); }
.side-nav .toggle:hover { background: #f0eee8; }
.side-nav .chev { display: inline-block; font-size: 9px; transition: transform 0.2s; }
.side-nav.expanded .chev { transform: rotate(90deg); }
.side-nav .content { display: none; margin-top: 6px; background: #f7f5f1; border: 1px solid #dbd7cf; border-radius: 8px; padding: 8px 10px; box-shadow: 0 1px 3px rgba(91,83,76,0.08); }
.side-nav.expanded .content { display: block; }
.side-links { list-style: none; margin: 0; padding: 0; }
.side-links li { margin: 4px 0; }
.side-links a { color: #5c7a8a; font-size: 12px; text-decoration: none; }
.side-links a:hover { color: #2f6690; text-decoration: underline; }
.theme-toggle { position: fixed; top: 14px; right: 14px; width: 38px; height: 38px; border-radius: 50%;
  border: 1px solid #d3cec5; background: #f7f5f1; color: #56524c; font-size: 17px; cursor: pointer; z-index: 100; }
.topic-card { background: #f7f5f1; border-radius: 12px; margin-bottom: 12px; box-shadow: 0 1px 3px rgba(91,83,76,0.08);
  overflow: hidden; border: 1px solid #dbd7cf; }
.topic-header { display: flex; align-items: center; gap: 12px; padding: 12px 16px; cursor: pointer; user-select: none; }
.topic-header:hover { background: #f0eee8; }
.topic-num { width: 32px; height: 32px; border-radius: 8px; display: flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 800; color: white; flex-shrink: 0; }
.topic-info { flex: 1; }
.topic-name { font-size: 14px; font-weight: 700; color: #403d38; }
.topic-count { font-size: 11px; color: #a19b90; margin-top: 1px; }
.topic-count .q-count { color: #7c8d97; font-weight: 700; }
.chevron { font-size: 12px; color: #b3aea5; transition: transform 0.2s; }
.topic-card.expanded .chevron { transform: rotate(180deg); }
.sub-list { display: none; padding: 0 16px 14px 16px; }
.topic-card.expanded .sub-list { display: block; }
.q-viewer { display: none; margin-bottom: 12px; }
.q-viewer.has { display: block; }
.q-section { font-size: 12px; font-weight: 800; color: #7c8d97; letter-spacing: 0.5px; margin: 10px 0 6px; }
.q-section .sub-count { font-weight: 600; opacity: 0.8; }
.q-grid { display: flex; flex-wrap: wrap; gap: 6px; }
.q-chip { display: inline-flex; align-items: center; gap: 5px; padding: 4px 9px; border-radius: 6px;
  border: 1px solid #d5e0e4; background: #e8edf0; color: #5c7a8a; font-weight: 700; font-size: 11px; cursor: pointer;
  transition: background 0.12s, border-color 0.12s; }
.q-chip:hover { border-color: #8497a8; background: #dde6ea; }
.q-chip.active { background: #8497a8; border-color: #8497a8; color: #fff; }
.q-chip .chip-year { font-weight: 600; opacity: 0.85; }
.q-chip .chip-q { font-weight: 800; }
.chip-ans { font-size: 9px; font-weight: 800; padding: 1px 5px; border-radius: 4px; background: #dfe6d3; color: #63764c; }
.q-chip.active .chip-ans { background: rgba(255,255,255,0.25); color: #fff; }
.q-card { background: #f2f0ea; border-radius: 10px; padding: 12px; border: 1px solid #dbd7cf; }
.q-meta { display: flex; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }
.q-tag { font-size: 11px; padding: 3px 10px; border-radius: 6px; font-weight: 700; }
.q-tag.paper { background: #dde6ea; color: #5c7a8a; }
.q-tag.qnum { background: #dfe6d3; color: #63764c; }
.q-tag.marks { background: #f3e2bd; color: #a06a1f; }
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
body.dark .header .years { color: #8d877b; }
body.dark .email a { color: #9fb0ba; }
body.dark .email a:hover { color: #cfc9bc; }
body.dark .side-nav .toggle { background: #312e28; border-color: #423e36; color: #9fb0ba; }
body.dark .side-nav .toggle:hover { background: #35322c; }
body.dark .side-nav .content { background: #312e28; border-color: #423e36; }
body.dark .side-links a { color: #9fb0ba; }
body.dark .side-links a:hover { color: #8fc1de; }
body.dark .theme-toggle { background: #312e28; border-color: #423e36; color: #cfc9bc; }
body.dark .topic-card { background: #2e2b26; border-color: #423e36; }
body.dark .topic-header:hover { background: #35322c; }
body.dark .topic-name { color: #e7e3d8; }
body.dark .topic-count { color: #8d877b; }
body.dark .topic-count .q-count { color: #9fb0ba; }
body.dark .q-chip { background: #333a3e; border-color: #4a565e; color: #9fb0ba; }
body.dark .q-chip:hover { border-color: #94a5af; }
body.dark .q-chip.active { background: #94a5af; border-color: #94a5af; color: #24221e; }
body.dark .q-card { background: #312e28; border-color: #423e36; }
body.dark .q-tag.paper { background: #333a3e; color: #9db6c4; }
body.dark .q-tag.qnum { background: #2f3329; color: #a9bd93; }
body.dark .q-tag.marks { background: #3a3020; color: #e0b269; }
body.dark .q-img { border-color: #423e36; background: #24221e; }
body.dark .answer-btn { background: #35322c; border-color: #423e36; color: #cfc9bc; }
body.dark .answer-btn:hover { background: #333a3e; border-color: #56626b; color: #9fb0ba; }
body.dark .answer-reveal { color: #cfc9bc; }
body.dark .answer-letter { background: #94a5af; color: #24221e; }
body.dark .ms-title { color: #9cd09c; }
"""

JS = """
(function () {
  document.querySelectorAll('.topic-header').forEach(function (h) {
    h.addEventListener('click', function () { h.closest('.topic-card').classList.toggle('expanded'); });
  });
  document.querySelectorAll('.q-chip').forEach(function (chip) {
    chip.addEventListener('click', function () {
      var sub = chip.closest('.sub-list');
      var viewer = sub.querySelector('.q-viewer');
      var qid = chip.getAttribute('data-qid');
      var tpl = sub.querySelector('.q-templates').querySelector('[data-qid="' + qid + '"]');
      viewer.innerHTML = tpl ? tpl.innerHTML : '';
      viewer.classList.toggle('has', !!tpl);
      sub.querySelectorAll('.q-chip').forEach(function (c) { c.classList.remove('active'); });
      chip.classList.add('active');
      viewer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    });
  });
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t.closest) return;
    var abtn = t.closest('.answer-btn');
    if (abtn) {
      var block = abtn.closest('.q-card').querySelector('.answer-block');
      var shown = block.classList.toggle('shown');
      abtn.textContent = shown ? '隐藏答案' : '查看答案';
    }
  });
  var tg = document.getElementById('theme-toggle');
  tg.addEventListener('click', function () {
    document.body.classList.toggle('dark');
    tg.textContent = document.body.classList.contains('dark') ? '\\u2600\\uFE0F' : '\\uD83C\\uDF19';
  });
  var sideToggle = document.getElementById('side-nav-toggle');
  if (sideToggle) {
    sideToggle.addEventListener('click', function () {
      document.getElementById('side-nav').classList.toggle('expanded');
    });
  }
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


def question_chip(q):
    qid = qid_of(q)
    ans = f'<span class="chip-ans">{esc(q.get("answer", ""))}</span>' if q.get("answer") else ""
    return (f'<button type="button" class="q-chip" data-qid="{qid}">'
            f'<span class="chip-year">{q["short"]}</span>'
            f'<span class="chip-q">Q{q["qnum"]:02d}</span>{ans}</button>')


def imgs_block(pngs):
    return "\n".join(f'<img class="q-img" src="{esc(p)}" loading="lazy" alt="">' for p in pngs)


def question_detail(q):
    qid = qid_of(q)
    qpngs = pngs_for(q.get("pdf", ""))
    mpngs = pngs_for(q.get("ms_pdf", ""))
    answer = q.get("answer", "")
    marks = q.get("marks", 0)
    p = []
    p.append(f'<div class="q-detail" data-qid="{qid}">')
    p.append('  <div class="q-card">')
    tags = (f'<span class="q-tag paper">{esc(q["short"])}</span>'
            f'<span class="q-tag qnum">Q{q["qnum"]:02d}</span>'
            + (f'<span class="q-tag marks">{marks} mark</span>' if marks else ""))
    p.append(f'    <div class="q-meta">{tags}</div>')
    p.append('    ' + imgs_block(qpngs))
    if answer or mpngs:
        p.append('    <div class="answer-row"><button type="button" class="answer-btn">查看答案</button></div>')
        p.append('    <div class="answer-block">')
        if answer:
            p.append(f'      <div class="answer-reveal"><span class="answer-letter">{esc(answer)}</span><span>正确答案</span></div>')
        if mpngs:
            p.append(f'      <div class="ms-title">Mark Scheme</div>')
            p.append('      ' + imgs_block(mpngs))
        p.append('    </div>')
    p.append('  </div>')
    p.append('</div>')
    return "\n".join(p)


def build():
    by_topic = load()
    topic_html = []
    for code, en, zh in TOPICS:
        qs = by_topic.get(code, [])
        if not qs:
            continue
        mcq = [q for q in qs if q["type"] == "mcq"]
        struct = [q for q in qs if q["type"] == "structured"]
        color = TOPIC_COLORS.get(code, "#8497a8")
        parts = []
        for label, group in (("选择题 · MCQ", mcq), ("大题 · Structured", struct)):
            if not group:
                continue
            chips = "\n".join(question_chip(q) for q in group)
            parts.append(f'<div class="q-section">{label} <span class="sub-count">({len(group)})</span></div>'
                         f'<div class="q-grid">{chips}</div>')
        details = "\n".join(question_detail(q) for q in qs)
        topic_html.append(
            f'<div class="topic-card">'
            f'<div class="topic-header">'
            f'<div class="topic-num" style="background:{color}">{code}</div>'
            f'<div class="topic-info"><div class="topic-name">{code}. {esc(en)} · {esc(zh)}</div>'
            f'<div class="topic-count"><span class="q-count">{len(qs)}</span> 题 · MCQ <span class="q-count">{len(mcq)}</span> / 大题 <span class="q-count">{len(struct)}</span></div></div>'
            f'<div class="chevron">&#9660;</div></div>'
            f'<div class="sub-list">'
            f'<div class="q-viewer"></div>'
            + "\n".join(parts) +
            f'<div class="q-templates" style="display:none">{details}</div>'
            f'</div></div>'
        )

    total = sum(len(v) for v in by_topic.values())
    html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Edexcel IAL Physics Unit 1</title>
<style>{CSS}</style>
</head>
<body>
<button id="theme-toggle" class="theme-toggle" title="切换夜间模式">&#127769;</button>
<div class="email"><a href="mailto:luoxuanni98@gmail.com">luoxuanni98@gmail.com</a></div>
<div class="side-nav" id="side-nav">
  <button type="button" class="toggle" id="side-nav-toggle"><span class="chev">&#9656;</span> Useful Resources</button>
  <div class="content">
    <ul class="side-links">
      <li><a href="https://qualifications.pearson.com/en/qualifications/edexcel-international-advanced-levels/physics-2018.html" target="_blank" rel="noopener">Edexcel IAL Physics</a></li>
      <li><a href="https://qualifications.pearson.com/en/qualifications/edexcel-international-advanced-levels/physics-2018.coursematerials.html" target="_blank" rel="noopener">Past papers &amp; mark schemes</a></li>
    </ul>
  </div>
</div>
<div class="header">
  <h1>Edexcel IAL Physics &mdash; Unit 1</h1>
  <div class="years">Mechanics and Materials (WPH11/01) &middot; 2019&ndash;2026 &middot; 共 {total} 题</div>
</div>
{chr(10).join(topic_html)}
<script>{JS}</script>
</body>
</html>"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote {OUT}: {total} questions, {len(topic_html)} topics, {os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    build()
