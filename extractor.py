import re
import unicodedata

import lexicon

CONCEPTS, ALIASES = lexicon.load()


def normalize(text):
    t = unicodedata.normalize("NFC", text).lower()
    for a, b in [("oà", "òa"), ("oá", "óa"), ("oả", "ỏa"), ("oã", "õa"), ("oạ", "ọa"),
                 ("oè", "òe"), ("oé", "óe"), ("uỳ", "ùy"), ("uý", "úy"), ("uỷ", "ủy")]:
        t = re.sub(a + r"(?!\w)", b, t)
    return re.sub(r"[ \t]+", " ", t).strip()


FILLERS = {"cái", "à", "ờ", "ừ", "ạ", "nè", "nha", "ha", "á", "hen", "dạ", "vâng", "ơ", "ồ"}


def tokenize(text):
    """Tách từ; bỏ từ đệm của văn nói (phụ đề tự động đầy 'cái', 'à', 'nè'...)."""
    return [t for t in re.findall(r"\w+|[^\w\s]", normalize(text)) if t not in FILLERS]


_PHRASES = {tuple(tokenize(a)): c for a, c in ALIASES.items()}
_PHRASES.update({tuple(tokenize(p)): None for p in lexicon.IGNORE_PHRASES})
_MAXLEN = max(map(len, _PHRASES))


def _starts_soil_or_product(tokens, i):
    return any(CONCEPTS.get(_PHRASES.get(tuple(tokens[i:i + n])), {}).get("type") in ("Soil", "Pesticide_Fertilizer")
               for n in range(2, _MAXLEN + 1) if i + n <= len(tokens))


def find_mentions(tokens):
    """Khớp cụm dài nhất trước. Trả về list (bắt_đầu, kết_thúc, tên_chuẩn)."""
    out, i = [], 0
    while i < len(tokens):
        for n in range(min(_MAXLEN, len(tokens) - i), 0, -1):
            key = tuple(tokens[i:i + n])
            if key in _PHRASES:
                if n > 1 and _starts_soil_or_product(tokens, i + n - 1):
                    continue
                if _PHRASES[key]:
                    out.append((i, i + n, _PHRASES[key]))
                i += n
                break
        else:
            i += 1
    return out


# ------------------------------------------------------------------ tách mệnh đề
_SPLIT = re.compile(
    r"(?<=[.!?…;])\s+|\n+|(?<!mà)\s+(?=(?:còn|nhưng|tuy nhiên|ngoài ra|bên cạnh đó|đối với|thứ hai|thứ ba|tiếp theo)\b)")


def split_clauses(text):
    return [c.strip() for c in _SPLIT.split(normalize(text)) if len(c.strip()) > 3]


AFFECT_PRE = ["bị", "nhiễm", "mắc", "xuất hiện", "phát sinh", "gặp", "có vết", "có bệnh"]          
AFFECT_POST = ["hại", "gây hại", "tấn công", "phá", "chích hút", "xâm nhiễm", "trên", "ở"]  
USE = ["dùng", "sử dụng", "phun", "xịt", "rải", "bón", "xử lý", "áp dụng", "bằng"]
CONTROL = ["trị", "trừ", "phòng", "diệt", "chữa", "ngừa", "phòng ngừa", "kiểm soát", "khống chế", "hạn chế", "quản lý", "đặc trị", "ngăn chặn"]
CAUSE = ["làm", "gây", "khiến", "biểu hiện", "triệu chứng", "dấu hiệu", "xuất hiện", "dẫn tới", "dẫn đến", "để lại", "làm cho", "gây ra"]
DUE = ["do"]
ON_SOIL = ["trên đất", "trên nền", "ở đất", "vùng", "trên"]
IMPROVE = ["cải tạo", "hạ", "giảm", "rửa", "xử lý"]
ADVISE = ["nên", "cần", "áp dụng", "khuyến cáo", "khuyến khích"]
NEG = ["không", "chưa", "đừng", "chớ", "ngưng", "ngừng", "tránh", "cấm", "chẳng", "hạn chế"]
NEG_EXCEPT = ["không chỉ", "không những", "không thể không"]
COORD = {",", "và", "hoặc", "hay", "với", "cùng"}

COORD_PROD = COORD | {"cả", "là", "như", "loại", "thuốc", "sản", "phẩm"}
IMPROVE_PHRASES = ["nâng ph", "tăng ph", "giảm độ", "giảm phèn", "hạ phèn", "rửa phèn", "rửa mặn", "cải tạo",
                   "xử lý chua", "khử chua", "giảm chua", "hạ ph", "trung hòa"]

FOCUS_CUES = ["biện pháp", "phòng trừ", "phòng bệnh", "phòng ngừa", "khuyến cáo", "sử dụng", "dùng", "phun", "tránh"]
GENERIC_TECH = {"thăm đồng", "bón phân", "phun thuốc", "tưới nước"}   # quá chung, không gắn theo chủ đề
FOCUS_TTL = 6   # sau khi nói về một sâu bệnh, tối đa 6 mệnh đề kế tiếp còn "bàn về" nó
# "nghe không?", "đúng không?" là câu hỏi đuôi, KHÔNG phải phủ định
TAG_QUESTIONS = ["nghe không", "thấy không", "đúng không", "phải không", "có không", "được không", "hiểu không"]


def has(seg, cues):
    s = " " + " ".join(seg) + " "
    return any(f" {c} " in s for c in cues)


def negated(tokens, lo, hi):
    """Có từ phủ định đứng trong đoạn tokens[lo:hi] không."""
    seg = tokens[max(0, lo):max(0, hi)]
    s = " ".join(seg)
    for i in range(len(seg) - 1, -1, -1):      # "ngưng bón đạm RỒI phun beam": phủ định dừng ở "rồi"
        if seg[i] in ("rồi", "mới"):
            seg = seg[i + 1:]
            s = " ".join(seg)
            break
    for e in NEG_EXCEPT + TAG_QUESTIONS:
        s = s.replace(e, " ")
    return has(s.split(), NEG)


def groups(mentions, tokens, label, coord=None):
    """Gộp 'đạo ôn, khô vằn và bạc lá' thành một nhóm."""
    out, coord = [], coord or (COORD | {"bệnh", "thuốc"})
    for m in (m for m in mentions if CONCEPTS[m[2]]["type"] in label):
        if out and set(tokens[out[-1][-1][1]:m[0]]) <= coord:
            out[-1].append(m)
        else:
            out.append([m])
    return out


def span(g):
    return g[0][0], g[-1][1]


def gap(a, b):
    """số token giữa hai nhóm (a, b không chồng nhau)"""
    (a0, a1), (b0, b1) = span(a), span(b)
    return b0 - a1 if a1 <= b0 else a0 - b1


def compatible(pest, product):
    """Luật chuyên môn: thuốc trừ nấm không trị rầy, thuốc trừ sâu không trị bệnh, phân không phải thuốc."""
    pk, tk = CONCEPTS[pest]["kind"], CONCEPTS[product]["kind"]
    if tk == "fertilizer":
        return "phân bón không phải thuốc trị sâu bệnh"
    if tk == "insecticide" and pk == "disease":
        return "thuốc trừ sâu không trị bệnh"
    if tk == "fungicide" and pk in ("insect", "mite", "snail"):
        return "thuốc trừ bệnh không trị sâu rầy"
    return ""


def extract_clause(clause, main_crop=None, focus=None):
    """-> (mentions, relations, rejected). relation = (source, type, target, weight, rule)"""
    tok = tokenize(clause)
    ms = find_mentions(tok)
    rels, rejected = [], []

    def add(src, typ, dst, w, rule):
        for a in src:
            for b in dst:
                x, y = a[2], b[2]
                if x == y:
                    continue
                if typ in ("TREATED_BY", "AVOID_FOR"):
                    why = compatible(x, y)
                    if why and typ == "TREATED_BY":
                        rejected.append((x, typ, y, why))
                        continue
                rels.append((x, typ, y, w, rule))

    crops = groups(ms, tok, ["Crop"])
    pests = groups(ms, tok, ["Pest_Disease"])
    symps = groups(ms, tok, ["Symptom"])
    soils = groups(ms, tok, ["Soil"])
    techs = groups(ms, tok, ["Technique"])
    treats = [g for g in (groups([m for m in ms if CONCEPTS[m[2]]["kind"] != "generic"], tok, [t],
                                 COORD_PROD if t == "Pesticide_Fertilizer" else None)
                          for t in ("Pesticide_Fertilizer", "Technique")) for g in g]

    # câu đang HỎI không phải là khẳng định -> không tạo quan hệ
    if clause.rstrip().endswith("?") or has(tok, ["được không", "hay không", "hay là không", "hay chưa"]):
        return ms, rels, rejected

    # 1) Cây AFFECTED_BY sâu bệnh
    for p in pests:
        p0, p1 = span(p)
        best = None
        for c in crops:
            c0, c1 = span(c)
            if gap(c, p) > 12:
                continue
            if c1 <= p0:                      
                mid = tok[c1:p0]
                ok = has(mid, AFFECT_PRE)
                neg = negated(tok, c1, p0)
                compound = False
            else:                             
                mid = tok[p1:c0]
                compound = all(t in ("cây", "trên") for t in mid)
                ok = has(mid, AFFECT_POST) or compound
                neg = negated(tok, p0 - 3, c0)
            if ok and not neg and (best is None or gap(c, p) < best[0]):
                best = (gap(c, p), c, 0.75 if compound else 0.85)
        if best:
            add(best[1], "AFFECTED_BY", p, best[2], "cây + từ tín hiệu (bị/hại) + sâu bệnh")
        elif not crops and main_crop and not negated(tok, p0 - 4, p0) and (
                has(tok[max(0, p0 - 4):p0], AFFECT_PRE)
                or has(tok[p1:p1 + 6], ["hại", "gây hại", "tấn công", "xuất hiện", "phát sinh"])):
            add([(0, 0, main_crop)], "AFFECTED_BY", p, 0.4, "SUY LUẬN: câu không nêu cây, lấy cây chính của video")

    # 2) Sâu bệnh TREATED_BY thuốc / kỹ thuật 
    for t in treats:
        t0, t1 = span(t)
        best = None
        for p in pests:
            p0, p1 = span(p)
            d = gap(t, p)
            between = tok[span(p)[1]:t0]
            if d > (24 if has(between, ["bằng", "như là", "sản phẩm"]) else 14):
                continue
            if t1 <= p0:                      
                mid = tok[t1:p0]
                if not has(mid, CONTROL):
                    continue
                w, neg = 0.85, negated(tok, t0 - 5, t0)
            else:                             
                mid = tok[p1:t0]
                before = tok[max(0, p0 - 4):p0]
                if has(before, CONTROL) and (has(mid, USE) or has(mid, ["thì", "là"]) or ":" in mid):
                    w = 0.85
                elif has(mid, USE) and not has(tok[t1:t1 + 3], CONTROL):
                    w = 0.7
                else:
                    continue
                neg = negated(tok, p1, t0) or negated(tok, p0 - 5, p0 - 1)
            score = (d, -w)
            if best is None or score < best[0]:
                best = (score, p, w, neg)
        if best:
            _, p, w, neg = best
            if neg:
                add(p, "AVOID_FOR", t, w, "có từ phủ định (không/đừng/tránh)")
            else:
                add(p, "TREATED_BY", t, w, "sâu bệnh + từ tín hiệu (trị/phòng/phun) + biện pháp")

    # 2b) Biện pháp/thuốc KHÔNG nêu sâu bệnh trong câu -> gắn với sâu bệnh video đang bàn (xem update_focus)
    
    if focus and not pests and treats and has(tok, FOCUS_CUES):
        for t in treats:
            t0, t1 = span(t)
            t = [m for m in t if m[2] not in GENERIC_TECH]
            if not t:
                continue
            if negated(tok, t0 - 4, t0):
                add([(0, 0, focus)], "AVOID_FOR", t, 0.45, "THEO CHỦ ĐỀ + có từ phủ định")
            else:
                add([(0, 0, focus)], "TREATED_BY", t, 0.45, "THEO CHỦ ĐỀ: câu nêu biện pháp, sâu bệnh đang bàn ở các câu trước")

    # 3) Triệu chứng
    for s in symps:
        s0, s1 = span(s)
        best = None
        for p in pests:
            p0, p1 = span(p)
            if gap(s, p) > 14:
                continue
            if p1 <= s0:
                ok = has(tok[p1:s0], CAUSE) or has(tok[max(0, p0 - 4):p0], ["triệu chứng", "dấu hiệu", "biểu hiện"])
                neg = negated(tok, p1, s0)
            else:
                ok = has(tok[s1:p0], DUE) or has(tok[s1:p0], ["là bệnh", "của bệnh"])
                neg = negated(tok, s1, p0)
            if ok and not neg and (best is None or gap(s, p) < best[0]):
                best = (gap(s, p), p)
        if best:
            add(best[1], "HAS_SYMPTOM", s, 0.75, "sâu bệnh + gây/biểu hiện/do + triệu chứng")

    # 4) Đất
    for so in soils:
        s0, s1 = span(so)
        for c in crops:
            c0, c1 = span(c)
            if c1 <= s0 and s0 - c1 <= 8 and has(tok[c1:s0 + 1], ON_SOIL) and not negated(tok, c0 - 4, s0):
                add(c, "GROWN_ON", so, 0.7, "cây + trên đất")
        for t in treats:
            t0, t1 = span(t)
            kinds = {CONCEPTS[m[2]]["kind"] for m in t}
            if gap(t, so) > (20 if kinds & {"amendment"} else 12):     # vôi hay được nói xa chỗ nhắc đất
                continue
            lo, hi = min(t0, s0), max(t1, s1)
            mid = tok[t1:s0] if t1 <= s0 else tok[max(0, s0 - 3):s0]
            wide = tok[max(0, lo - 3):hi + 8]
            # "bón vôi ... để tăng pH ... đất chua": vôi/dolomite là chất cải tạo đất nên chỉ cần có cụm nói về nâng pH, giảm phèn/mặn
            ok = has(mid, IMPROVE) or (kinds & {"amendment"} and has(wide, IMPROVE_PHRASES + ["bón", "bón lót"]))
            if ok and not negated(tok, min(t0, s0) - 4, max(t0, s0)):
                add(t, "IMPROVES", so, 0.7, "biện pháp + cải tạo/hạ/giảm/nâng pH + đất")

    # 5) Kỹ thuật khuyến cáo cho cây
    for t in groups([m for m in ms if CONCEPTS[m[2]]["kind"] != "generic"], tok, ["Technique"]):
        t0, t1 = span(t)
        for c in crops:
            if gap(t, c) <= 8 and has(tok[max(0, t0 - 5):t0], ADVISE) and not negated(tok, t0 - 5, t0):
                add(t, "RECOMMENDED_IN", c, 0.55, "nên/cần + kỹ thuật + cây")

    return ms, rels, rejected


def update_focus(mentions, focus, ttl):
    """Sâu bệnh đang được bàn.
    - câu nhắc đúng MỘT sâu bệnh -> chọn nó
    - nhắc nhiều: nếu sâu bệnh đầu tiên đứng ở đầu câu (làm chủ ngữ, vd 'rầy nâu truyền bệnh vàng lùn') -> chọn nó, nếu không thì mơ hồ, bỏ
    - không nhắc -> hết hạn dần sau FOCUS_TTL câu"""
    pests = [(st, lexicon.PARENTS.get(n, n)) for st, _, n in mentions if CONCEPTS[n]["type"] == "Pest_Disease"]
    names = {n for _, n in pests}
    if len(names) == 1:
        return pests[0][1], FOCUS_TTL
    if len(names) > 1:
        return (pests[0][1], FOCUS_TTL) if pests[0][0] <= 5 else (None, 0)
    return (focus, ttl - 1) if ttl > 1 else (None, 0)


def main_crop_of(texts):
    """Cây được nhắc nhiều nhất trong video (phải >= 2 lần)."""
    count = {}
    for text in texts:
        for *_, name in find_mentions(tokenize(text)):
            if CONCEPTS[name]["type"] == "Crop":
                count[name] = count.get(name, 0) + 1
    if not count:
        return None
    name = max(count, key=count.get)
    return name if count[name] >= 2 else None
