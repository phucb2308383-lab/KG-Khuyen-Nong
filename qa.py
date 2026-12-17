"""Hỏi đáp trên KG bằng luật: nhận câu hỏi tiếng Việt -> truy vấn kg.json (không LLM)."""
import json

import extractor as ex

LABEL = {"AFFECTED_BY": "bị hại bởi", "TREATED_BY": "phòng trị bằng", "AVOID_FOR": "nên tránh",
         "HAS_SYMPTOM": "có triệu chứng", "GROWN_ON": "trồng trên", "IMPROVES": "cải thiện",
         "RECOMMENDED_IN": "được khuyến cáo cho", "IS_A": "là một dạng của"}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def key(e):
    return f"{e['source']}|{e['type']}|{e['target']}"


def family(kg, name):
    """tên + các dạng con (đạo ôn -> đạo ôn lá, đạo ôn cổ bông)"""
    return {name} | {e["source"] for e in kg["edges"] if e["type"] == "IS_A" and e["target"] == name}


def query(kg, rel, name, reverse=False):
    """reverse=False: name là nguồn, trả đích. reverse=True: ngược lại. -> {đáp án: [cạnh]}"""
    fam, out = family(kg, name), {}
    for e in kg["edges"]:
        if e["type"] != rel:
            continue
        a, b = (e["target"], e["source"]) if reverse else (e["source"], e["target"])
        if a in fam:
            out.setdefault(b, []).append(e)
    return dict(sorted(out.items(), key=lambda kv: -max(x["score"] for x in kv[1])))


def parse(question):
    """-> dict truy vấn hoặc None nếu không hiểu."""
    tok = ex.tokenize(question)
    q = " " + " ".join(tok) + " "
    ents = {}
    for *_, name in ex.find_mentions(tok):
        ents.setdefault(ex.CONCEPTS[name]["type"], []).append(name)

    def asks(*words):
        return any(f" {w} " in q for w in words)

    pest = ents.get("Pest_Disease", [None])[0]
    crop = ents.get("Crop", [None])[0]
    symp = ents.get("Symptom", [None])[0]
    soil = ents.get("Soil", [None])[0]
    treat = (ents.get("Pesticide_Fertilizer", []) + ents.get("Technique", []) or [None])[0]
    yesno = asks("không ?", "được không", "phải không", "đúng không", "chưa ?")
    avoid = asks("không nên", "tránh", "kiêng", "đừng", "ngưng")
    control = asks("trị", "trừ", "phòng", "thuốc", "xử lý", "diệt", "chữa", "làm sao", "làm gì", "dùng gì")

    def Q(rel, name, reverse=False, expect_target=None):
        return {"rel": rel, "name": name, "reverse": reverse, "target": expect_target}

    if pest and treat and yesno:
        return Q("TREATED_BY", pest, expect_target=treat)
    if pest and avoid:
        return Q("AVOID_FOR", pest)
    if soil and asks("cải tạo", "bằng gì", "làm gì", "xử lý", "bón gì"):
        return Q("IMPROVES", soil, True)
    if soil:
        return Q("GROWN_ON", soil, True)
    if pest and asks("triệu chứng", "biểu hiện", "dấu hiệu", "gây ra", "gây gì", "thế nào"):
        return Q("HAS_SYMPTOM", pest)
    if pest and control:
        return Q("TREATED_BY", pest)
    if symp and not pest:
        return Q("HAS_SYMPTOM", symp, True)
    if pest and asks("cây nào", "cây gì", "hại gì"):
        return Q("AFFECTED_BY", pest, True)
    if treat and asks("trị", "trừ", "phòng", "diệt", "chữa"):
        return Q("TREATED_BY", treat, True)
    if crop and asks("kỹ thuật", "biện pháp", "nên", "canh tác"):
        return Q("RECOMMENDED_IN", crop, True)
    if crop:
        return Q("AFFECTED_BY", crop)
    if treat:
        return Q("TREATED_BY", treat, True)
    if pest:
        return Q("TREATED_BY", pest)
    return None


def ask(kg, question, reviews=None):
    p = parse(question)
    if not p:
        return {"understood": False, "message": "Chưa hiểu câu hỏi. Hãy nêu tên cây, sâu bệnh, thuốc, đất hoặc "
                "triệu chứng (có dấu). Ví dụ: Rầy nâu trị bằng gì?"}
    res = query(kg, p["rel"], p["name"], p["reverse"])
    if p["target"]:
        res = {k: v for k, v in res.items() if k == p["target"]}
    answers = []
    for name, edges in res.items():
        verdicts = [(reviews or {}).get(key(e)) for e in edges]
        if all(v is False for v in verdicts):      # người kiểm tra đã đánh dấu SAI
            continue
        answers.append({"name": name, "score": max(e["score"] for e in edges),
                        "n_videos": max(e["n_videos"] for e in edges), "checked": True in verdicts,
                        "evidence": [x for e in edges for x in e["evidence"]][:3]})
    how = f"Hiểu là: “{p['name']}” – {LABEL[p['rel']]}" + (" (hỏi ngược)" if p["reverse"] else "")
    if p["target"]:
        msg = (f"CÓ: KG ghi nhận {p['name']} phòng trị bằng {p['target']}." if answers else
               f"KG KHÔNG ghi nhận {p['target']} trị {p['name']} (không có nghĩa chắc chắn là không trị được).")
    else:
        msg = "" if answers else "KG chưa có thông tin cho câu hỏi này."
    return {"understood": True, "interpretation": how, "message": msg, "answers": answers, "query": p}
