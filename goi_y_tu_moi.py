"""Gợi ý từ MỚI chưa có trong từ điển
   python goi_y_tu_moi.py                  # quét mọi phụ đề
   python goi_y_tu_moi.py ID_VIDEO ...     # chỉ quét video mới thêm
Tự đọc danh sách, nghe lại video, từ nào đúng thì thêm vào lexicon.py.
"""
import collections
import json
import sys

import extractor as ex


TRIGGERS = ["thuốc", "sản phẩm", "hoạt chất", "bệnh", "rầy", "sâu", "nấm", "giống"]
FILLER = set(("thì là mà và của cái này đó nó một các những cho có không được bà con mình nè ạ nha à ờ như với trừ để do hại rất bảo "
              "xuống phòng giống bệnh nấm sâu rầy thuốc trị chị ở trong trên đối cũng đã đang sẽ nữa thế nào gì gây khác nhiều hay khi từ về vào ra lên tiền sản").split())


def candidates(text):
    tok = ex.tokenize(text)
    known = {i for a, b, _ in ex.find_mentions(tok) for i in range(a, b)}
    for i, word in enumerate(tok):
        if word not in TRIGGERS:
            continue
        phrase = []
        for j in range(i + 1, min(i + 3, len(tok))):
            if j in known or tok[j] in FILLER or not tok[j].isalnum():
                break
            phrase.append(tok[j])
            yield f"{word} {' '.join(phrase)}", " ".join(tok[max(0, i - 8):j + 8])


def main():
    count, videos, example = collections.Counter(), collections.defaultdict(set), {}
    with open("phu_de.json", encoding="utf-8") as f:
        cache = json.load(f)
    for vid, raw in cache.items():
        if sys.argv[1:] and vid not in sys.argv[1:]:
            continue
        text = " ".join(x["text"] for x in raw)
        for phrase, context in candidates(text):
            count[phrase] += 1
            videos[phrase].add(vid)
            example.setdefault(phrase, f"{vid}: ...{context}...")
    top = [(p, n) for p, n in count.most_common() if n >= 2][:60]
    with open("tu_moi.txt", "w", encoding="utf-8") as f:
        for p, n in top:
            f.write(f"{p}  ({n} lần, {len(videos[p])} video)\n    {example[p]}\n")
    print(f"Đã ghi {len(top)} gợi ý vào tu_moi.txt")


if __name__ == "__main__":
    main()
