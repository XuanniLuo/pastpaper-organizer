# -*- coding: utf-8 -*-
"""
Slice the official AAPT Physics Bowl solutions PDFs into one PDF per question,
so the official answer + explanation can be pasted under each question.

2021 has no solutions PDF (only a bare answer list), so it is skipped.

Output: physicsbowl-solutions/PB{year}_S{NN}.pdf  (+ ans_pdf field in the JSON)
"""
import json
import os
import re

import pymupdf

SOLUTIONS = {
    "2019": "PhysicsBowl 历年真题/PhysicsBowl-2019/2019-PhysicsBowl-Solutions.pdf",
    "2021": "PhysicsBowl 历年真题/PhysicsBowl-2021/2021-Answers-with-solutions-2.pdf",
    "2022": "PhysicsBowl 历年真题/PhysicsBowl-2022/2022-Answers-solutions-2.pdf",
    "2023": "PhysicsBowl 历年真题/PhysicsBowl-2023/2023-Answers-with-solutions.pdf",
    "2024": "PhysicsBowl 历年真题/PhysicsBowl-2024/2024-Answers-solutions_v2-2.pdf",
    "2025": "PhysicsBowl 历年真题/PhysicsBowl-2025/PB25-Answers-solutions_v2.pdf",
    "2026": "PhysicsBowl 历年真题/PhysicsBowl-2026/2026-Answers-solutions-2.pdf",
}

SOL_DIR = "physicsbowl-solutions"
DATA_DIR = "physicsbowl-data"
LEFT_MARGIN = 120.0
PAGE_W = 612.0
CONTENT_BOTTOM = 735.0
HEAD_RE = re.compile(r"^\d{1,2}\.$")


def find_solutions(doc):
    found = {}
    for pi in range(len(doc)):
        for w in doc[pi].get_text("words"):
            t = w[4].strip()
            if HEAD_RE.match(t) and 1 <= int(t[:-1]) <= 50 and w[0] < LEFT_MARGIN:
                found.setdefault(int(t[:-1]), (pi, w[1]))
    return found


def slice_solution(src, page_index, top, bottom, out_path):
    clip = pymupdf.Rect(0, top, PAGE_W, bottom)
    new_doc = pymupdf.open()
    new_page = new_doc.new_page(width=PAGE_W, height=max(bottom - top, 10))
    new_page.show_pdf_page(new_page.rect, src, page_index, clip=clip)
    new_doc.save(out_path)
    new_doc.close()


def main():
    os.makedirs(SOL_DIR, exist_ok=True)
    for year, path in SOLUTIONS.items():
        src = pymupdf.open(path)
        nums = find_solutions(src)
        assert len(nums) == 50, f"{year}: found {len(nums)} solution headings"
        by_page = {}
        for n, (pi, y0) in nums.items():
            by_page.setdefault(pi, []).append((y0, n))
        for pi in by_page:
            by_page[pi].sort()

        data = json.load(open(os.path.join(DATA_DIR, f"PB{year}.json"), encoding="utf-8"))
        qmap = {q["qnum"]: q for q in data["questions"]}
        for pi in sorted(by_page):
            items = by_page[pi]
            for k, (y0, n) in enumerate(items):
                top = max(y0 - 6.0, 0.0)
                bottom = items[k + 1][0] - 6.0 if k + 1 < len(items) else CONTENT_BOTTOM
                out_name = f"PB{year}_S{n:02d}.pdf"
                out_path = os.path.join(SOL_DIR, out_name)
                slice_solution(src, pi, top, bottom, out_path)
                qmap[n]["ans_pdf"] = f"{SOL_DIR}/{out_name}"
        src.close()
        json.dump(data, open(os.path.join(DATA_DIR, f"PB{year}.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print(f"OK {year}: 50 solutions -> {SOL_DIR}")

if __name__ == "__main__":
    main()
