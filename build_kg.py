import argparse
import glob
import json
import os
import re
import time

import doi_chieu
import extractor as ex

VIDEO_LIST = "videos.txt"
CACHE = "phu_de.json"     

DEMO = {"DEMO_VIDEO_1": [
    "Bệnh đạo ôn lá trên lúa gây cháy lá.", "Để trị đạo ôn thì bà con phun Beam hoặc Filia.",
    "Lúa bị rầy nâu gây hại nặng.", "Bà con dùng Chess để trị rầy nâu.",
    "Ruộng lúa bị đạo ôn thì không nên bón phân đạm.", "Rầy nâu làm lúa vàng lá.",
    "Bón vôi để cải tạo đất phèn.", "Nên sạ thưa cho ruộng lúa."],
    "DEMO_VIDEO_2": ["Cây lúa nhiễm đạo ôn thì dùng Beam.",
                     "Vàng lá thối rễ gây hại trên bưởi, bà con xử lý bằng Ridomil Gold."]}


def chunk(raw, max_sec=40, gap_sec=2.0, overlap=2):
    """Gộp các dòng phụ đề thành đoạn, lưu mốc thời gian."""
    out, buf, start, prev_end = [], [], 0.0, 0.0
    for it in raw:
        text = it["text"].replace("\n", " ").strip()
        if not text or text.startswith("["):
            continue
        s = float(it["start"])
        if buf and (s - prev_end >= gap_sec or s - start >= max_sec):
            out.append((int(start), " ".join(buf)))
            buf = []
        if not buf:
            start = s
        buf.append(text)
        prev_end = s + float(it.get("duration", 0))
    if buf:
        out.append((int(start), " ".join(buf)))
    return out


def video_id(link):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|live/)([0-9A-Za-z_-]{11})", link)
    if m:
        return m.group(1)
    if re.fullmatch(r"[0-9A-Za-z_-]{11}", link):
        return link
    raise SystemExit(f"Link không đúng: {link}")


def read_list():
    with open(VIDEO_LIST, encoding="utf-8-sig") as f:
        lines = [x.strip() for x in f if x.strip() and not x.startswith("#")]
    return list(dict.fromkeys(video_id(x) for x in lines))


def read_cache():
    if not os.path.exists(CACHE):
        return {}
    with open(CACHE, encoding="utf-8") as f:
        return json.load(f)


def write_cache(cache):
    with open(CACHE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    os.replace(CACHE + ".tmp", CACHE)


def fetch_missing(ids, cache, sleep=45):
    todo = [v for v in ids if v not in cache]
    if not todo:
        return
    from youtube_transcript_api import YouTubeTranscriptApi
    print(f"Cần tải {len(todo)} video, khoảng {len(todo) * sleep // 60 + 1} phút.")
    for i, vid in enumerate(todo, 1):
        try:
            cache[vid] = YouTubeTranscriptApi().fetch(vid, languages=["vi"]).to_raw_data()
            write_cache(cache)         
            print(f"[{i}/{len(todo)}] đã tải {vid} ({len(cache[vid])} dòng)", flush=True)
        except Exception as e:
            print(f"[{i}/{len(todo)}] LỖI {vid}: {type(e).__name__}", flush=True)
            if "blocked" in type(e).__name__.lower():
                print("YouTube đang chặn IP. Đổi mạng (vd 4G) rồi chạy lại lệnh cũ, sẽ tải tiếp.")
                break
        if i < len(todo):
            time.sleep(sleep)


def agrovoc_uris():
    path = "agrovoc_cache.json"
    if not os.path.exists(path):
        print("Không thấy agrovoc_cache.json -> bỏ qua liên kết AGROVOC")
        return {}
    with open(path, encoding="utf-8") as f:
        uri = {ex.normalize(k): v for k, v in json.load(f)["uri_map"].items()}
    out = {}
    for name, c in ex.CONCEPTS.items():
        for term in c["agrovoc_terms"]:
            if ex.normalize(term) in uri:
                out[name] = uri[ex.normalize(term)]
                break
    return out


def score(evidence):
    """Điểm bằng chứng: càng nhiều VIDEO khác nhau nói thì càng cao (mỗi video tính 1 lần)."""
    best = {}
    for e in evidence:
        best[e["video"]] = max(best.get(e["video"], 0), e["weight"])
    miss = 1.0
    for w in best.values():
        miss *= 1 - w
    return round(1 - miss, 3), len(best)


def snippet(clause, *names, limit=400):
    """Cắt câu dài sao cho vẫn thấy được cả hai thực thể của quan hệ."""
    tok = ex.tokenize(clause)
    if len(clause) <= limit:
        return clause
    ms = ex.find_mentions(tok)
    spots = [[(a, b) for a, b, n in ms if n == name] for name in names]
    if not all(spots):          # cây suy luận không có trong câu
        spots = [x for x in spots if x]
    if not spots:
        return clause[:limit]
    # cặp lần nhắc gần nhau nhất
    first = spots[0]
    pairs = [(x, y) for x in first for y in spots[-1]]
    x, y = min(pairs, key=lambda p: abs(p[0][0] - p[1][0]))
    lo, hi = max(0, min(x[0], y[0]) - 15), max(x[1], y[1]) + 15
    return ("… " if lo else "") + " ".join(tok[lo:hi]) + (" …" if hi < len(tok) else "")


def build(videos, demo=False, inferred=False):
    """videos: {video_id: [(giây, đoạn_text)]}"""
    uris, nodes, edges, rejected = agrovoc_uris(), {}, {}, []

    def node(name):
        c = ex.CONCEPTS[name]
        return nodes.setdefault(name, {"id": name, "type": c["type"], "kind": c["kind"],
                                       "agrovoc_uri": uris.get(name, ""), "videos": []})

    for vid, chunks in videos.items():
        main = ex.main_crop_of(t for _, t in chunks)
        focus, ttl = None, 0
        for start, text in chunks:
            url = "" if demo else f"https://www.youtube.com/watch?v={vid}&t={start}s"
            for clause in ex.split_clauses(text):
                ms, rels, rej = ex.extract_clause(clause, main, focus if ttl else None)
                focus, ttl = ex.update_focus(ms, focus, ttl)
                for *_, name in ms:
                    if vid not in node(name)["videos"]:
                        node(name)["videos"].append(vid)
                for s, t, o, w, rule in rels:
                    if rule.startswith("SUY LUẬN") and not inferred:
                        continue
                    node(s), node(o)
                    ev = edges.setdefault((s, t, o), [])
                    item = {"video": vid, "start": start, "url": url, "sentence": snippet(clause, s, o),
                            "weight": w, "rule": rule}
                    if not any(x["video"] == vid and x["sentence"] == item["sentence"] for x in ev):
                        ev.append(item)
                rejected += [{"source": s, "type": t, "target": o, "reason": why,
                              "sentence": clause[:300], "url": url} for s, t, o, why in rej]

    for child, parent in ex.lexicon.PARENTS.items():
        if child in nodes:
            node(parent)
            edges[(child, "IS_A", parent)] = []

    _, facts = doi_chieu.load()
    out = []
    for (s, t, o), ev in sorted(edges.items()):
        sc, nv = (1.0, 0) if t == "IS_A" else score(ev)
        out.append({"source": s, "type": t, "target": o, "score": sc, "n_videos": nv,
                    "evidence": sorted(ev, key=lambda e: -e["weight"])})
        out[-1]["verdict"] = doi_chieu.judge(out[-1], facts)[0]
    return {"meta": {"demo": demo, "n_videos": len(videos), "built": time.strftime("%Y-%m-%d %H:%M")},
            "nodes": list(nodes.values()), "edges": out, "rejected": rejected}


def to_neo4j(kg):
    from dotenv import load_dotenv
    from neo4j import GraphDatabase
    load_dotenv()
    driver = GraphDatabase.driver(os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                                  auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD")))
    with driver.session(database=os.getenv("NEO4J_DATABASE", "neo4j")) as s:
        if s.run("MATCH (n) RETURN count(n) AS c").single()["c"]:
            if input("Neo4j đang có dữ liệu. XÓA HẾT rồi nạp mới? (y/N): ").strip().lower() != "y":
                print("Không nạp Neo4j.")
                return
            s.run("MATCH (n) DETACH DELETE n").consume()
        s.run("CREATE CONSTRAINT kg_id IF NOT EXISTS FOR (n:KG) REQUIRE n.id IS UNIQUE").consume()
        for n in kg["nodes"]:      
            s.run(f"MERGE (x:KG {{id:$id}}) SET x:{n['type']}, x.agrovoc_uri=$agrovoc_uri, x.videos=$videos",
                  n).consume()
        for e in kg["edges"]:
            ev = e["evidence"]
            s.run(f"""MATCH (a:KG {{id:$source}}), (b:KG {{id:$target}})
                      MERGE (a)-[r:{e['type']}]->(b)
                      SET r.score=$score, r.n_videos=$n_videos, r.verdict=$verdict, r.urls=$urls, r.sentences=$sentences""",
                  {**e, "urls": [x["url"] for x in ev], "sentences": [x["sentence"] for x in ev]}).consume()
    driver.close()
    print("Đã nạp Neo4j.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--neo4j", action="store_true", help="nạp vào Neo4j (hỏi trước khi xóa dữ liệu cũ)")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--add", nargs="+", metavar="LINK", help="thêm video vào videos.txt")
    ap.add_argument("--tai-lai", action="store_true", help="xóa phụ đề đã tải, tải lại từ YouTube")
    ap.add_argument("--nhap", metavar="THU_MUC", help="dự phòng: lấy phụ đề từ thư mục .json cũ")
    ap.add_argument("--suy-luan", action="store_true", help="giữ cả quan hệ suy luận (nhiều hơn, kém chắc hơn)")
    a = ap.parse_args()

    if a.demo:
        videos = {v: [(i * 10, t) for i, t in enumerate(ts)] for v, ts in DEMO.items()}
    else:
        if a.add:
            new = [f"https://www.youtube.com/watch?v={video_id(x)}" for x in a.add]
            with open(VIDEO_LIST, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(new) + "\n")
        if a.tai_lai and os.path.exists(CACHE):
            os.remove(CACHE)
        ids, cache = read_list(), read_cache()
        if a.nhap:
            for path in glob.glob(os.path.join(a.nhap, "*.json")):
                with open(path, encoding="utf-8") as f:
                    cache[os.path.splitext(os.path.basename(path))[0]] = json.load(f)
            write_cache(cache)
        fetch_missing(ids, cache)
        videos = {v: chunk(cache[v]) for v in ids if v in cache}
        missing = [v for v in ids if v not in cache]
        if missing:
            print(f"CHÚ Ý: thiếu phụ đề {len(missing)}/{len(ids)} video: {' '.join(missing)}")
        if not videos:
            raise SystemExit("Không có phụ đề nào, giữ nguyên kg.json cũ.")

    kg = build(videos, demo=a.demo, inferred=a.suy_luan)
    with open("kg.json", "w", encoding="utf-8") as f:
        json.dump(kg, f, ensure_ascii=False, indent=1)
    print(f"kg.json: {kg['meta']['n_videos']} video | {len(kg['nodes'])} nút | {len(kg['edges'])} quan hệ | "
          f"{len(kg['rejected'])} quan hệ bị loại | {sum(bool(n['agrovoc_uri']) for n in kg['nodes'])} nút có AGROVOC")
    if a.neo4j:
        to_neo4j(kg)


if __name__ == "__main__":
    main()
