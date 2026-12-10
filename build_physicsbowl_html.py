# -*- coding: utf-8 -*-
"""
Build a standalone Physics Bowl HTML study page (physicsbowl.html).

16 topic cards; under each topic a horizontal row of small question-number
badges (year + Q#). Clicking a badge shows the question image + translation in
a preview pane above the badges; "查看答案" reveals the official solution image.

Usage:
    python build_physicsbowl_html.py
"""
import json
import os
import html as _html

from physicsbowl_categorize import TOPICS

DATA_DIR = "physicsbowl-data"
OUT = "physicsbowl.html"

TOPIC_COLORS = {
    1: "#8fa3ad", 2: "#93a382", 3: "#c2a878", 4: "#c08974",
    5: "#ba8c95", 6: "#9891ab", 7: "#7fa39a", 8: "#a084a0",
    9: "#c39468", 10: "#a3a578", 11: "#8497a8", 12: "#a58ea6",
    13: "#7f9cb5", 14: "#c89a6d", 15: "#8fa38b", 16: "#b8837a",
}

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background: #e9e6e1; color: #56524c; line-height: 1.6; padding: 20px; max-width: 960px; margin: 0 auto; }
.header { text-align: center; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 2px solid #d3cec5; }
.header h1 { font-family: "Didot","Bodoni 72","Playfair Display",Georgia,serif; font-style: italic;
  font-size: 40px; font-weight: 700; letter-spacing: 1.5px; color: #403d38; margin-bottom: 6px; }
.header .sub { color: #a19b90; font-size: 13px; }
.header .years { color: #7c8d97; font-size: 13px; margin-top: 4px; }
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
.q-grid { display: flex; flex-wrap: wrap; gap: 6px; }
.q-chip { display: inline-flex; align-items: center; gap: 5px; padding: 4px 9px; border-radius: 6px;
  border: 1px solid #d5e0e4; background: #e8edf0; color: #5c7a8a; font-weight: 700; font-size: 11px; cursor: pointer;
  transition: background 0.12s, border-color 0.12s; }
.q-chip:hover { border-color: #8497a8; background: #dde6ea; }
.q-chip.active { background: #8497a8; border-color: #8497a8; color: #fff; }
.q-chip .chip-year { font-weight: 600; opacity: 0.85; }
.q-chip .chip-q { font-weight: 800; }
.q-card { background: #f2f0ea; border-radius: 10px; padding: 12px; border: 1px solid #dbd7cf; }
.q-meta { display: flex; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }
.q-tag { font-size: 11px; padding: 3px 10px; border-radius: 6px; font-weight: 700; }
.q-tag.paper { background: #dde6ea; color: #5c7a8a; }
.q-tag.qnum { background: #dfe6d3; color: #63764c; }
.q-img { width: 100%; height: auto; border-radius: 6px; border: 1px solid #dbd7cf; margin-bottom: 10px; background: #fff; }
.q-trans { font-size: 13px; color: #6b665f; margin-bottom: 10px; line-height: 1.6; }
.q-trans b { color: #8a6d3b; font-weight: 700; }
.q-sol-title { font-size: 12px; font-weight: 700; color: #2f6b2f; margin-bottom: 6px; }
.answer-row { margin-bottom: 10px; }
.answer-btn { font-size: 12px; font-weight: 700; padding: 5px 12px; border-radius: 8px; border: 1px solid #bcc7cd;
  background: #e8edf0; color: #5c7a8a; cursor: pointer; transition: background 0.15s, border-color 0.15s; }
.answer-btn:hover { background: #dde6ea; border-color: #8497a8; }
.trans-btn { font-size: 12px; font-weight: 700; padding: 5px 12px; border-radius: 8px; border: 1px solid #d5c9a8; background: #f3ead8; color: #8a6d3b; cursor: pointer; margin-bottom: 8px; transition: background 0.15s, border-color 0.15s; }
.trans-btn:hover { background: #ede0c4; border-color: #bfa17d; }
.trans-block { display: none; }
.trans-block.shown { display: block; }
.answer-block { display: none; }
.answer-block.shown { display: block; }
.answer-reveal { display: flex; align-items: center; gap: 8px; margin-top: 8px; font-size: 13px; color: #5c7a8a; }
.answer-letter { display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px;
  border-radius: 50%; background: #7c8d97; color: white; font-weight: 800; font-size: 13px; }
.footer { text-align: center; color: #a19b90; font-size: 12px; margin-top: 24px; padding-top: 14px; border-top: 1px solid #d3cec5; }
body.dark { background: #24221e; color: #cfc9bc; }
body.dark .header { border-bottom-color: #423e36; }
body.dark .header h1 { color: #e7e3d8; }
body.dark .header .sub, body.dark .header .years { color: #8d877b; }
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
body.dark .q-img { border-color: #423e36; background: #24221e; }
body.dark .q-trans { color: #b3ada1; }
body.dark .q-trans b { color: #c9a86a; }
body.dark .q-sol-title { color: #9cd09c; }
body.dark .answer-btn { background: #35322c; border-color: #423e36; color: #cfc9bc; }
body.dark .answer-btn:hover { background: #333a3e; border-color: #56626b; color: #9fb0ba; }
body.dark .trans-btn { background: #322e22; border-color: #6b5c3a; color: #c9a86a; }
body.dark .trans-btn:hover { background: #3a3324; border-color: #8a764b; }
body.dark .answer-reveal { color: #cfc9bc; }
body.dark .answer-letter { background: #94a5af; color: #24221e; }
body.dark .footer { color: #6e695f; border-top-color: #423e36; }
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
  // answer + translation buttons (event delegation — cloned into the viewer)
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t.closest) return;
    var abtn = t.closest('.answer-btn');
    if (abtn) {
      var block = abtn.closest('.q-card').querySelector('.answer-block');
      var shown = block.classList.toggle('shown');
      abtn.textContent = shown ? '隐藏答案' : '查看答案';
      return;
    }
    var tbtn = t.closest('.trans-btn');
    if (tbtn) {
      var tblock = tbtn.closest('.q-card').querySelector('.trans-block');
      var tshown = tblock.classList.toggle('shown');
      tbtn.textContent = tshown ? '隐藏翻译' : '显示翻译';
    }
  });
  var tg = document.getElementById('theme-toggle');
  tg.addEventListener('click', function () {
    document.body.classList.toggle('dark');
    tg.textContent = document.body.classList.contains('dark') ? '\\u2600\\uFE0F' : '\\uD83C\\uDF19';
  });
})();
"""


def esc(s):
    return _html.escape(s or "", quote=False)


def to_png(pdf_path):
    return pdf_path.replace("physicsbowl-slices/", "physicsbowl-png/") \
                   .replace("physicsbowl-solutions/", "physicsbowl-png/") \
                   .replace(".pdf", ".png")


def load():
    by_topic = {}
    for year in ["2019", "2021", "2022", "2023", "2024", "2025", "2026"]:
        data = json.load(open(os.path.join(DATA_DIR, f"PB{year}.json"), encoding="utf-8"))
        for q in data["questions"]:
            q["year"] = year
            by_topic.setdefault(q["code"], []).append(q)
    for code in by_topic:
        by_topic[code].sort(key=lambda q: (int(q["year"]), q["qnum"]))
    return by_topic


def qid_of(q):
    return f"{q['year']}-Q{q['qnum']:02d}"


def question_chip(q):
    qid = qid_of(q)
    return (f'<button type="button" class="q-chip" data-qid="{qid}">'
            f'<span class="chip-year">{q["year"]}</span><span class="chip-q">Q{q["qnum"]:02d}</span></button>')


def question_detail(q):
    qid = qid_of(q)
    year, qnum = q["year"], f"Q{q['qnum']:02d}"
    answer = q.get("answer", "") or "?"
    trans = q.get("translation", "").strip().replace("**", "")
    img = to_png(q.get("pdf", ""))
    sol_img = to_png(q.get("ans_pdf", ""))
    p = []
    p.append(f'<div class="q-detail" data-qid="{qid}">')
    p.append('  <div class="q-card">')
    p.append(f'    <div class="q-meta"><span class="q-tag paper">{year}</span><span class="q-tag qnum">{qnum}</span></div>')
    if img:
        p.append(f'    <img class="q-img" src="{esc(img)}" loading="lazy" alt="{year} {qnum}">')
    if trans:
        p.append('    <button type="button" class="trans-btn">显示翻译</button>')
        p.append(f'    <div class="trans-block"><div class="q-trans"><b>翻译</b>：{esc(trans)}</div></div>')
    p.append('    <div class="answer-row"><button type="button" class="answer-btn">查看答案</button></div>')
    p.append('    <div class="answer-block">')
    p.append(f'      <div class="answer-reveal"><span class="answer-letter">{esc(answer)}</span><span>Correct answer</span></div>')
    if sol_img:
        p.append('      <div class="q-sol-title">官方解析</div>')
        p.append(f'      <img class="q-img" src="{esc(sol_img)}" loading="lazy" alt="{year} {qnum} solution">')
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
        color = TOPIC_COLORS.get(code, "#8497a8")
        chips = "\n".join(question_chip(q) for q in qs)
        details = "\n".join(question_detail(q) for q in qs)
        topic_html.append(
            f'<div class="topic-card">'
            f'<div class="topic-header">'
            f'<div class="topic-num" style="background:{color}">{code}</div>'
            f'<div class="topic-info"><div class="topic-name">{code}. {esc(en)} · {esc(zh)}</div>'
            f'<div class="topic-count"><span class="q-count">{len(qs)}</span> 题 · {len(qs)} questions</div></div>'
            f'<div class="chevron">&#9660;</div></div>'
            f'<div class="sub-list">'
            f'<div class="q-viewer"></div>'
            f'<div class="q-grid">{chips}</div>'
            f'<div class="q-templates" style="display:none">{details}</div>'
            f'</div></div>'
        )

    total = sum(len(v) for v in by_topic.values())
    html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>physics bowl</title>
<style>{CSS}</style>
</head>
<body>
<button id="theme-toggle" class="theme-toggle" title="切换夜间模式">&#127769;</button>
<div class="header">
  <h1>Physics Bowl</h1>
  <div class="sub">物理碗 · 历年真题按知识点分类 · Topic-Organized Question Bank</div>
  <div class="years">2019 · 2021 · 2022 · 2023 · 2024 · 2025 · 2026　（2020 卷暂缺）　·　共 {total} 题</div>
</div>
{chr(10).join(topic_html)}
<div class="footer">Physics Bowl 物理碗 · 点击题号查看题目 · 每题附中文翻译与官方解析</div>
<script>{JS}</script>
</body>
</html>"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote {OUT}: {total} questions, {len(topic_html)} topics, {os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    build()
