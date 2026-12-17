import json
import os
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import doi_chieu
import evaluate
import qa

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)


def kg():
    if not os.path.exists("kg.json"):
        raise FileNotFoundError("Chưa có kg.json. Chạy: python build_kg.py")
    return qa.load("kg.json")


def reviews():
    return evaluate.load_json("reviews.json", {})


def api(path, args, body):
    k = kg()
    if path == "/api/summary":
        return {"meta": k["meta"], "nodes": len(k["nodes"]), "edges": len(k["edges"]),
                "types": Counter(e["type"] for e in k["edges"]), "rejected": k["rejected"][:100],
                "n_rejected": len(k["rejected"]), "names": sorted(n["id"] for n in k["nodes"]),
                "labels": qa.LABEL}
    if path == "/api/ask":
        return qa.ask(k, args.get("q", ""), reviews())
    if path == "/api/eval":
        qs = evaluate.load_json("questions.json", [])
        out = {"res": evaluate.run_questions(k, qs), "precision": evaluate.precision(k, reviews())}
        return out
    if path == "/api/check":
        out = {"res": doi_chieu.report(k)}
        return out
    if path == "/api/sample":
        which = "kg.json"
        rv = reviews()
        return [{**e, "key": qa.key(e), "verdict": rv.get(qa.key(e))}
                for e in evaluate.sample_edges(qa.load(which))]
    if path == "/api/review" and body is not None:
        rv = reviews()
        rv[str(body["key"])] = bool(body["ok"])
        with open("reviews.json", "w", encoding="utf-8") as f:
            json.dump(rv, f, ensure_ascii=False, indent=1)
        return {"ok": True}
    if path == "/api/graph":
        name = args.get("id", "")
        return [{"source": e["source"], "type": e["type"], "target": e["target"], "score": e["score"]}
                for e in k["edges"] if name in (e["source"], e["target"])]
    return None


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def handle_request(self, body=None):
        u = urlparse(self.path)
        if u.path == "/":
            with open("index.html", "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        try:
            res = api(u.path, {k: v[0] for k, v in parse_qs(u.query).items()}, body)
            code = 200 if res is not None else 404
        except Exception as e:
            res, code = {"error": str(e)}, 500
        self.send(code, json.dumps(res, ensure_ascii=False).encode())

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        # chỉ nhận JSON -> trang web lạ không gửi được vào đây
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send(415, b"{}")
        self.handle_request(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Mở trình duyệt: http://127.0.0.1:8000   (Ctrl+C để tắt)")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
