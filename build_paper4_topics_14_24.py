# -*- coding: utf-8 -*-
"""
Build a filtered Cambridge A-Level Physics 9702 **Paper 4** question bank for a
requested subset of A2 topics (14-16, 18-24) covering 2024, 2025 and 2026.

Reuses the full pipeline in build_paper4_by_topic.py, but only emits the topics
listed in TOPICS_WANTED. Outputs the same two-book layout (questions + answers).

Outputs:
   9702_Paper4_2024-2026_Topics14-24.pdf           — question book
   9702_Paper4_2024-2026_Topics14-24_Answers.pdf   — mark-scheme answer key

Usage:
   python build_paper4_topics_14_24.py
"""
import build_paper4_by_topic as B

TOPICS_WANTED = [14, 15, 16, 18, 19, 20, 21, 22, 23, 24]
QBOOK = '9702_Paper4_2024-2026_Topics14-24.pdf'
ABOOK = '9702_Paper4_2024-2026_Topics14-24_Answers.pdf'


def main():
    questions = B.load_questions()
    syllabus = B.load_syllabus()

    by_topic = {}
    for q in questions:
        by_topic.setdefault(int(q['topic']), []).append(q)
    topic_order = [t for t in TOPICS_WANTED if t in by_topic]
    missing = []

    # ---- question book body (per topic) ----
    body = B.Builder()
    toc_entries = []
    idx = 0
    for t in topic_order:
        qs = sorted(by_topic[t], key=B.q_sort_key)
        nq = len(qs)
        start_page = body.pages + 1
        toc_entries.append((t, B.TOPICS[t], nq, start_page))
        body.add_canvas(lambda c, t=t, title=B.TOPICS[t], nq=nq:
                        B.topic_div(c, t, title, nq, None))
        body.add_canvas(lambda c, t=t, title=B.TOPICS[t], pts=syllabus.get(t, []):
                        B.syllabus_page(c, t, title, pts))
        for q in qs:
            src = B.resolve_pdf(q['pdf'])
            if not src:
                missing.append((q['_paper'], q['qnum'], q['pdf']))
                continue
            meta = {
                'paper': q['_paper'],
                'qnum': q['qnum'],
                'marks': q.get('marks', 0),
                'title': B.html_to_text(q.get('title', '')),
                'codes': B.q_codes(q),
            }
            tmp = B.question_pages(src, meta, idx)
            idx += 1
            body.add_pdf(tmp)

    # ---- front matter ----
    front = B.Builder()
    front.add_canvas(lambda c: B.cover(
        c,
        '9702 Physics · Paper 4',
        'Structured questions by topic · 2024 · 2025 · 2026 · Topics 14-24 (excl. 17)',
        'Cambridge International AS & A Level Physics 9702 — Paper 4 (A2)'))
    front.add_canvas(lambda c: B.toc_page(c, toc_entries))

    # ---- combine ----
    final = B.PdfWriter()
    for p in front.writer.pages:
        final.add_page(p)
    for p in body.writer.pages:
        final.add_page(p)

    with open(QBOOK, 'wb') as f:
        final.write(f)
    B.add_page_numbers(QBOOK)

    # ---- answer book ----
    ans = B.Builder()
    ans.add_canvas(B.ans_cover)
    for t in topic_order:
        qs = sorted(by_topic[t], key=B.q_sort_key)
        ans.add_canvas(lambda c, t=t, title=B.TOPICS[t], qs=qs:
                       B.answers_page(c, t, title, qs))
    with open(ABOOK, 'wb') as f:
        ans.writer.write(f)
    B.add_page_numbers(ABOOK)

    print(f'question book : {QBOOK}  ({len(final.pages)} pages, {len(questions)} questions)')
    print(f'answer book   : {ABOOK}  ({ans.pages} pages)')
    print(f'topics        : {topic_order}')
    if missing:
        print(f'\nWARNING {len(missing)} missing PDFs:')
        for m in missing:
            print('   ', m)
    else:
        print('no missing question PDFs')


if __name__ == '__main__':
    main()
