# -*- coding: utf-8 -*-
"""
Write the topic code/name into every edexcel-data/{stem}.json, from the manual
categorization in edexcel-data/_categorization.py.

Usage:
    python edexcel_categorize.py
"""
import importlib.util
import json
import os

_spec = importlib.util.spec_from_file_location(
    "edexcel_categorization", "edexcel-data/_categorization.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
CATEGORIZATION = _mod.CATEGORIZATION
TOPICS = _mod.TOPICS

DATA_DIR = "edexcel-data"
TOPIC_BY_CODE = {c: (en, zh) for c, en, zh in TOPICS}


def apply():
    missing = []
    for stem, codes in CATEGORIZATION.items():
        path = os.path.join(DATA_DIR, f"{stem}.json")
        if not os.path.exists(path):
            missing.append(stem)
            continue
        data = json.load(open(path, encoding="utf-8"))
        for q in data["questions"]:
            n = q["qnum"]
            if n not in codes:
                continue
            code = codes[n]
            en, zh = TOPIC_BY_CODE[code]
            q["code"] = code
            q["topic_name"] = en
            q["topic_name_zh"] = zh
        json.dump(data, open(path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        # distribution
        dist = {}
        for q in data["questions"]:
            if "code" in q:
                dist[q["code"]] = dist.get(q["code"], 0) + 1
        summary = ", ".join(f"{c}:{dist.get(c, 0)}" for c, _, _ in TOPICS)
        print(f"{stem} ({len(data['questions'])}q): {summary}")

    if missing:
        print("MISSING JSON:", missing)
    print("Done.")


if __name__ == "__main__":
    apply()
