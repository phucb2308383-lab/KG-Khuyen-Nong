import json
import os

import extractor as ex

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tai_lieu.json")
OPPOSITE = {"TREATED_BY": "AVOID_FOR", "AVOID_FOR": "TREATED_BY"}


def load():
    with open(PATH, encoding="utf-8") as f:
        data = json.load(f)
    facts = {}
    for s, t, objs, src in data["facts"]:
        for o in objs:
            facts.setdefault((s, t, o), []).append(src)
    return data["sources"], facts


def judge(edge, facts):
    s, t, o = edge["source"], edge["type"], edge["target"]
    parents = ex.lexicon.PARENTS
    for a in (s, parents.get(s)):
        for b in (o, parents.get(o)):
            if a and b and (a, t, b) in facts:
                return "KHỚP", facts[(a, t, b)]
    for a in (s, parents.get(s)):
        if a and t in OPPOSITE and (a, OPPOSITE[t], o) in facts:
            return "TRÁI", facts[(a, OPPOSITE[t], o)]
    if t == "TREATED_BY" and s in ex.CONCEPTS and o in ex.CONCEPTS and ex.compatible(s, o):
        return "TRÁI", []
    return "CHƯA RÕ", []


def report(kg):
    sources, facts = load()
    rows = []
    for e in kg["edges"]:
        if e["type"] == "IS_A":
            continue
        verdict, src = judge(e, facts)
        rows.append({**e, "verdict": verdict, "sources": [sources[x] for x in src]})
    count = {v: sum(r["verdict"] == v for r in rows) for v in ("KHỚP", "TRÁI", "CHƯA RÕ")}
    have = {(r["source"], r["type"], r["target"]) for r in rows}
    have |= {(ex.lexicon.PARENTS.get(s, s), t, o) for s, t, o in have}
    missing = sorted(k for k in facts if k not in have)
    return {"rows": rows, "count": count, "total_facts": len(facts),
            "covered": len(facts) - len(missing), "missing": missing}


if __name__ == "__main__":
    import qa
    r = report(qa.load("kg.json"))
    for x in r["rows"]:
        print(f"[{x['verdict']:7}] {x['source']} --{x['type']}--> {x['target']}")
    print("\n", r["count"], f"| KG bao phủ {r['covered']}/{r['total_facts']} ý trong tài liệu")
