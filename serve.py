"""Research Tree server. python3 serve.py [port]
Static + API: POST /api/process {"arxiv": "..."} -> {"job": id}; GET /api/job/<id> -> прогресс."""
import sys, os, json, http.server

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "rt"))

JOBS = {}

class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/api/process":
            n = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
            arxiv = (req.get("arxiv") or "").strip()
            if not arxiv:
                return self._json({"error": "пустая ссылка"}, 400)
            from jobs import Job
            job = Job(arxiv)
            JOBS[job.id] = job
            job.run()
            return self._json({"job": job.id})
        self.send_error(404)

    def send_head(self):
        path = self.path.split("?", 1)[0]
        if path.startswith("/api/job/"):
            jid = path.rsplit("/", 1)[-1]
            p = os.path.join(ROOT, "data", "jobs", jid + ".json")
            if os.path.exists(p):
                return self._json(json.load(open(p))) or None
            return self._json({"error": "нет такой задачи"}, 404) or None
        if path in ("", "/"):
            self.send_response(302)
            self.send_header("Location", "/viewer/")
            self.end_headers()
            return None
        local = self.translate_path(path)
        if not os.path.exists(local) and not path.endswith("/") and os.path.exists(local + ".html"):
            self.path = path + ".html" + ("?" + self.path.split("?", 1)[1] if "?" in self.path else "")
        return super().send_head()

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
os.chdir(ROOT)
print(f"http://localhost:{port}/")
http.server.ThreadingHTTPServer(("", port), H).serve_forever()
