# -*- coding: utf-8 -*-
"""
Merge the 解析 (translation / concept / formula) for every Physics Bowl question
into the per-year JSONs.

  - 2019–2023 解析 is parsed back out of PhysicsBowl_2019-2023_翻译知识点公式.md
  - 2024–2026 解析 lives in _pb_notes_{year}.py
"""
import json
import re

from _pb_notes_2024 import NOTES as N2024
from _pb_notes_2025 import NOTES as N2025
from _pb_notes_2026 import NOTES as N2026

YEARS = ["2019", "2021", "2022", "2023", "2024", "2025", "2026"]

Q_RE = re.compile(r"^### (\d{4}) Q(\d{1,2})（答案 [A-E]）$")
FIELD_RE = re.compile(r"^- \*\*(翻译|关键知识点|公式)\*\*：(.*)$")


def parse_markdown(path):
    notes = {}
    lines = open(path, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        m = Q_RE.match(line.strip())
        if not m:
            continue
        year, qnum = m.group(1), int(m.group(2))
        fields = {}
        for j in range(1, 5):
            if i + j >= len(lines):
                break
            f = FIELD_RE.match(lines[i + j].strip())
            if f:
                fields[f.group(1)] = f.group(2).strip()
        notes[(year, qnum)] = (fields.get("翻译", ""), fields.get("关键知识点", ""), fields.get("公式", ""))
    return notes


def build():
    notes = parse_markdown("PhysicsBowl_2019-2023_翻译知识点公式.md")
    for year, lst in [("2024", N2024), ("2025", N2025), ("2026", N2026)]:
        assert len(lst) == 50, f"{year}: expected 50 notes, got {len(lst)}"
        for i, (tr, co, fo) in enumerate(lst):
            notes[(year, i + 1)] = (tr, co, fo)
    return notes


def apply():
    notes = build()
    n = 0
    for year in YEARS:
        path = f"physicsbowl-data/PB{year}.json"
        data = json.load(open(path, encoding="utf-8"))
        for q in data["questions"]:
            key = (year, q["qnum"])
            if key in notes:
                q["translation"], q["concept"], q["formula"] = notes[key]
                n += 1
        json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Merged 解析 into {n} questions (total notes {len(notes)}).")


if __name__ == "__main__":
    apply()
