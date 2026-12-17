"""Kiểm thử bộ luật:  python test_extraction.py
Đây là kiểm thử HỒI QUY (câu do người viết luật soạn), KHÔNG phải độ chính xác của KG."""
import extractor as ex

A, T, V, S, I = "AFFECTED_BY", "TREATED_BY", "AVOID_FOR", "HAS_SYMPTOM", "IMPROVES"
CASES = [
    ("Bà con không nên phun thuốc Regent để trị rầy nâu.", {("rầy nâu", V, "regent")}),
    ("Để trị đạo ôn thì dùng Beam, còn rầy nâu thì dùng Chess.", {("đạo ôn", T, "beam"), ("rầy nâu", T, "chess")}),
    ("Cho nên ruộng lúa bị đạo ôn thì phun Filia.", {("lúa", A, "đạo ôn"), ("đạo ôn", T, "filia")}),
    ("Ở trên vai lá lúa có vết đạo ôn.", {("lúa", A, "đạo ôn")}),   # "vai" không được hiểu là cây vải
    ("Bà con cần tri ân, chúng tôi xin chia sẻ về rầy nâu và kali.", set()),
    ("Lúa bị rầy nâu gây hại nặng", {("lúa", A, "rầy nâu")}),
    ("Rầy nâu làm lúa vàng lá, bà con có thể dùng Chess", {("rầy nâu", S, "vàng lá"), ("rầy nâu", T, "chess")}),
    ("Bệnh đạo ôn gây cháy lá lúa", {("đạo ôn", S, "cháy lá")}),
    ("Lúa bị đạo ôn và khô vằn.", {("lúa", A, "đạo ôn"), ("lúa", A, "khô vằn")}),
    ("Năm nay giá cam rẻ, bà con trồng lúa cũng lo lắng.", set()),
    ("Bón vôi để cải tạo đất phèn.", {("vôi", I, "đất phèn")}),
    ("Bà con dùng Beam để trị rầy nâu.", set()),
    ("Chúng tôi cam kết giao hàng, không lo đạo ôn.", set()),
    ("Cây bưởi bị vàng lá thối rễ thì xử lý bằng Ridomil Gold.",
     {("bưởi", A, "vàng lá thối rễ"), ("vàng lá thối rễ", T, "ridomil gold")}),
    ("Đối với đạo ôn thì ngưng bón đạm rồi phun thuốc beam.", {("đạo ôn", V, "phân đạm"), ("đạo ôn", T, "beam")}),
]

if __name__ == "__main__":
    tp = fp = fn = passed = 0
    for text, want in CASES:
        got = {r[:3] for c in ex.split_clauses(text) for r in ex.extract_clause(c)[1]}
        tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
        passed += got == want
        if got != want:
            print("LỖI:", text, "\n  thừa:", got - want, "\n  thiếu:", want - got)
    print(f"{passed}/{len(CASES)} câu đạt | đúng {tp}, thừa {fp}, thiếu {fn}")
