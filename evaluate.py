import json
import math
import os
import sys

import qa


def run_questions(kg, questions):
    rows = []
    for q in questions:
        r = qa.ask(kg, q["question"])
        got = [a["name"] for a in r.get("answers", [])]
        wrong = [x for x in got if x in q.get("forbid", [])]
        found = [x for x in got if x in q.get("expect_any", [])]
        if q["kind"] == "trap":          # câu bẫy: chỉ cần KHÔNG trả lời sai
            status = "SAI" if wrong else "ĐÚNG"
        elif q["kind"] == "oos":         # ngoài nội dung video: KG phải im lặng, trả lời gì cũng là bịa
            wrong = got
            status = "SAI" if got else "ĐÚNG"
        elif wrong:
            status = "SAI"
        elif found:
            status = "ĐÚNG"
        else:
            status = "THIẾU"
        rows.append({**q, "got": got, "wrong": wrong, "found": found, "status": status})

    def part(kind):
        xs = [r for r in rows if r["kind"] == kind]
        return {"total": len(xs), "ĐÚNG": sum(r["status"] == "ĐÚNG" for r in xs),
                "SAI": sum(r["status"] == "SAI" for r in xs), "THIẾU": sum(r["status"] == "THIẾU" for r in xs)}

    return {"rows": rows, "normal": part("normal"), "trap": part("trap"), "oos": part("oos")}


def wilson(ok, n, z=1.96):
    """Khoảng tin cậy 95% cho tỉ lệ đúng."""
    if not n:
        return (0.0, 1.0)
    p = ok / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, mid - half), min(1, mid + half))


def sample_edges(kg, n=60, seed=42):
    """Mẫu ngẫu nhiên cố định để chấm tay (cùng seed -> cùng mẫu)."""
    import random
    edges = sorted((e for e in kg["edges"] if e["type"] != "IS_A"), key=qa.key)
    random.Random(seed).shuffle(edges)
    return edges[:n]


def precision(kg, reviews):
    sample = sample_edges(kg)
    done = [reviews[qa.key(e)] for e in sample if qa.key(e) in reviews]
    ok, n = sum(done), len(done)
    lo, hi = wilson(ok, n)
    return {"sample": len(sample), "reviewed": n, "correct": ok,
            "precision": ok / n if n else None, "low": lo, "high": hi}


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    kg = qa.load(sys.argv[1] if len(sys.argv) > 1 else "kg.json")
    res = run_questions(kg, load_json("questions.json", []))
    for r in res["rows"]:
        print(f"[{r['status']:5}] {r['id']:3} {r['question']}\n        KG trả lời: {', '.join(r['got']) or '—'}"
              + (f"   <-- SAI: {', '.join(r['wrong'])}" if r["wrong"] else ""))
    print("\nCâu thường  :", res["normal"], "\nCâu bẫy     :", res["trap"], "\nNgoài video :", res["oos"])
    p = precision(kg, load_json("reviews.json", {}))
    if p["reviewed"]:
        print(f"Precision (chấm tay {p['reviewed']}/{p['sample']}): {p['precision']:.0%} "
              f"[95%: {p['low']:.0%}–{p['high']:.0%}]")
    else:
        print("Chưa chấm tay quan hệ nào (mở web, tab Chấm đúng/sai).")
