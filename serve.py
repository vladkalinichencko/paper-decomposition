"""CORS-enabled static server for Research Tree. Run from project root: python3 serve.py [port]
- extensionless URLs resolve to .html (/viewer/citetree -> /viewer/citetree.html)
- / redirects to /viewer/
"""
import sys, os, http.server

class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_head(self):
        path = self.path.split("?", 1)[0]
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
print(f"http://localhost:{port}/  (оглавление)")
http.server.ThreadingHTTPServer(("", port), H).serve_forever()
