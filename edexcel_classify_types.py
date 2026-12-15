# -*- coding: utf-8 -*-
"""
Classify every Edexcel IAL Physics Unit 1 *structured* question (大题) by its
command word(s), and write a `types` list into each edexcel-data/{stem}.json.

Multi-label: a question keeps every command word that appears in any of its
sub-parts, so it shows up in several 题型 rows of the 2-D grid.

Command words are detected as *capitalised* tokens (they are the imperative at
the start of a sub-part), plus the two-word "Show that" (case-insensitive).
A few rare command words are folded into the closest bucket:

    Define   -> state     (recall)
    Discuss  -> explain   (reasoned account)
    Comment  -> explain   (reasoned account)
    Complete -> draw      (complete the free-body diagram)

Usage:
    python edexcel_classify_types.py
"""
import glob
import json
import os
import re

DATA_DIR = "edexcel-data"

# Canonical 题型 codes, in the order the 2-D grid shows them (after the MCQ row).
TYPE_ORDER = [
    "state", "describe", "show_that", "calculate", "determine",
    "explain", "deduce", "suggest", "draw", "sketch", "assess",
]

# capitalised imperative command words -> canonical code
SINGLE_WORD = {
    "State": "state",
    "Describe": "describe",
    "Calculate": "calculate",
    "Determine": "determine",
    "Explain": "explain",
    "Deduce": "deduce",
    "Suggest": "suggest",
    "Draw": "draw",
    "Sketch": "sketch",
    "Assess": "assess",
}

# rare command words folded into the closest bucket
ALIASES = {
    "Define": "state",
    "Discuss": "explain",
    "Comment": "explain",
    "Complete": "draw",
}

SHOW_THAT = re.compile(r"\bshow\s+that\b", re.IGNORECASE)

# The 2019oct question paper's text layer encodes command words with a
# Caesar(+3)-shifted font mapping (e.g. "([SODLQ" = "Explain",
# "6WDWH" = "State", "&DOFXODWH" = "Calculate"), so they are hand-decoded here.
MANUAL_OVERRIDES = {
    ("2019oct", 14): ["explain"],
    ("2019oct", 15): ["describe", "explain", "draw", "calculate"],
    ("2019oct", 16): ["explain", "calculate"],
    ("2019oct", 17): ["state", "determine", "explain", "calculate"],
}

# one pattern per word, so we can report which word fired
WORD_PATTERNS = {}
for word, code in {**SINGLE_WORD, **ALIASES}.items():
    WORD_PATTERNS[word] = re.compile(r"\b" + re.escape(word) + r"\b")


def detect_types(body):
    """Return a list of canonical type codes present in a structured body."""
    codes = set()
    if SHOW_THAT.search(body):
        codes.add("show_that")
    for word, pat in WORD_PATTERNS.items():
        if pat.search(body):
            codes.add({**SINGLE_WORD, **ALIASES}[word])
    return [c for c in TYPE_ORDER if c in codes]


def structured_blocks(text):
    """Yield (qnum:int, body:str) for each structured question block."""
    header = re.compile(r"===== \S+ Q(\d+) \(structured\) =====")
    headers = list(header.finditer(text))
    for i, m in enumerate(headers):
        qn = int(m.group(1))
        line_end = text.find("\n", m.end())
        body_start = line_end + 1 if line_end != -1 else m.end()
        body_end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        yield qn, text[body_start:body_end]


def main():
    from collections import Counter

    dist = Counter()
    zero = []
    for txt_path in sorted(glob.glob(os.path.join(DATA_DIR, "*.questions.txt"))):
        stem = os.path.basename(txt_path).replace(".questions.txt", "")
        json_path = os.path.join(DATA_DIR, f"{stem}.json")
        if not os.path.exists(json_path):
            print("MISSING JSON:", stem)
            continue

        text = open(txt_path, encoding="utf-8").read()
        types_by_q = {qn: detect_types(body) for qn, body in structured_blocks(text)}

        data = json.load(open(json_path, encoding="utf-8"))
        for q in data["questions"]:
            if q["type"] == "mcq":
                q["types"] = ["mcq"]
            else:
                q["types"] = types_by_q.get(q["qnum"], [])
                if not q["types"]:
                    q["types"] = MANUAL_OVERRIDES.get((stem, q["qnum"]), [])
                for t in q["types"]:
                    dist[t] += 1
                if not q["types"]:
                    zero.append((stem, q["qnum"]))
        json.dump(data, open(json_path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print(f"{stem}: " + ", ".join(
            f"{t}={sum(1 for v in types_by_q.values() if t in v)}"
            for t in TYPE_ORDER if any(t in v for v in types_by_q.values())))

    print("\n=== structured 题型 distribution (question-row appearances) ===")
    for t in TYPE_ORDER:
        print(f"  {t:11s} {dist[t]}")
    print(f"\nzero-type structured questions: {len(zero)}")
    for s, n in zero:
        print("   ", s, "Q%d" % n)


if __name__ == "__main__":
    main()
