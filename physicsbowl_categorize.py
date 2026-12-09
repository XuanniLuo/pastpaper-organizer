# -*- coding: utf-8 -*-
"""
Assign a topic (knowledge point) to every sliced Physics Bowl question and write
the code + topic_name back into each physicsbowl-data/PB{year}.json.

Topic taxonomy (16 knowledge points) — one flat level, matched to the standard
US high-school physics syllabus the Physics Bowl draws on.
"""
import json
import os

DATA_DIR = "physicsbowl-data"

# code, English title, Chinese title
TOPICS = [
    (1,  "Measurement, Units & Estimation",   "测量、单位与估算"),
    (2,  "Physics History & General Knowledge", "物理史与常识"),
    (3,  "Kinematics",                         "运动学"),
    (4,  "Dynamics & Newton's Laws",           "动力学·牛顿定律"),
    (5,  "Work, Energy & Power",               "功、能量与功率"),
    (6,  "Momentum & Impulse",                 "动量与冲量"),
    (7,  "Circular Motion & Gravitation",      "圆周运动与万有引力"),
    (8,  "Rotation & Equilibrium",             "转动与平衡"),
    (9,  "Oscillations & Waves",               "振动与波"),
    (10, "Optics",                             "光学"),
    (11, "Electrostatics",                     "静电学"),
    (12, "Electric Circuits",                  "电路"),
    (13, "Magnetism & EM Induction",           "磁学与电磁感应"),
    (14, "Thermodynamics & Heat",              "热力学与热"),
    (15, "Fluids",                             "流体"),
    (16, "Modern Physics",                     "近代物理"),
]

TOPIC_BY_CODE = {c: (en, zh) for c, en, zh in TOPICS}

# year -> list of 50 codes, index 0 = Q1
CATEGORIES = {
    "2019": [1, 2, 11, 7, 4, 1, 7, 10, 5, 9,
             3, 7, 14, 16, 2, 6, 1, 3, 6, 9,
             10, 4, 5, 12, 12, 9, 13, 7, 10, 8,
             9, 15, 3, 1, 14, 12, 12, 3, 9, 14,
             13, 14, 4, 9, 14, 16, 12, 13, 16, 14],
    "2021": [1, 5, 5, 3, 15, 2, 5, 8, 5, 1,
             3, 9, 10, 9, 11, 15, 14, 9, 3, 7,
             11, 7, 7, 5, 3, 3, 12, 16, 7, 3,
             16, 5, 8, 3, 8, 5, 12, 6, 14, 14,
             16, 16, 12, 12, 13, 14, 12, 11, 10, 16],
    "2022": [5, 2, 7, 6, 4, 4, 10, 14, 5, 9,
             2, 3, 1, 3, 9, 12, 5, 3, 6, 4,
             4, 7, 11, 4, 9, 7, 6, 5, 5, 3,
             3, 8, 9, 11, 10, 10, 3, 12, 16, 8,
             14, 12, 10, 16, 13, 11, 4, 12, 7, 14],
    "2023": [7, 4, 1, 9, 1, 7, 3, 15, 4, 9,
             15, 3, 8, 16, 7, 2, 10, 3, 3, 4,
             5, 7, 7, 9, 11, 9, 7, 1, 6, 8,
             7, 15, 12, 14, 12, 10, 7, 5, 14, 11,
             13, 7, 4, 1, 13, 8, 6, 10, 12, 16],
    "2024": [3, 3, 8, 5, 6, 1, 1, 5, 4, 3,
             9, 3, 6, 2, 8, 16, 4, 9, 7, 3,
             5, 5, 8, 14, 4, 9, 7, 3, 6, 9,
             14, 12, 3, 16, 12, 15, 7, 3, 14, 11,
             4, 12, 14, 5, 7, 10, 8, 11, 13, 16],
    "2025": [3, 3, 3, 2, 4, 1, 1, 3, 6, 6,
             8, 6, 5, 2, 3, 4, 14, 6, 2, 7,
             6, 12, 3, 9, 14, 2, 4, 15, 6, 16,
             4, 4, 14, 9, 7, 8, 6, 11, 16, 14,
             9, 13, 10, 6, 1, 12, 16, 16, 11, 9],
    "2026": [1, 3, 9, 6, 6, 3, 3, 4, 6, 14,
             3, 4, 14, 5, 8, 2, 10, 14, 7, 7,
             15, 6, 7, 8, 5, 9, 5, 16, 14, 8,
             15, 12, 5, 3, 11, 7, 14, 5, 3, 8,
             10, 8, 5, 9, 13, 12, 13, 1, 15, 6],
}


def apply():
    for year, codes in CATEGORIES.items():
        assert len(codes) == 50, f"{year}: expected 50 codes, got {len(codes)}"
        path = os.path.join(DATA_DIR, f"PB{year}.json")
        data = json.load(open(path, encoding="utf-8"))
        for q in data["questions"]:
            code = codes[q["qnum"] - 1]
            en, zh = TOPIC_BY_CODE[code]
            q["code"] = code
            q["topic_name"] = en
            q["topic_name_zh"] = zh
        json.dump(data, open(path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        # distribution
        dist = {}
        for q in data["questions"]:
            dist[q["code"]] = dist.get(q["code"], 0) + 1
        summary = ", ".join(f"{c}:{dist.get(c, 0)}" for c, _, _ in TOPICS)
        print(f"{year}: {summary}")

    print("Done. Wrote code/topic_name into all PB JSONs.")


if __name__ == "__main__":
    apply()
