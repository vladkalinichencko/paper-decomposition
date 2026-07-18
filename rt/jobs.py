"""Job runner: обработка статьи по этапам с прогрессом для UI.
Состояние: data/jobs/<id>.json — UI поллит его раз в секунду."""
import json, os, re, sys, time, threading, subprocess, urllib.request

RT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(RT)
DATA = os.path.join(ROOT, "data")
sys.path.insert(0, RT)

STAGES = [
    ("fetch",     "Скачиваю статью и извлекаю текст", 15),
    ("citegraph", "Строю дерево цитирований (OpenAlex)", 120),
    ("decompose", "Раскладываю по осям (нужен Claude)", 240),
    ("deep",      "Готовлю глубокий разбор", 5),
    ("finalize",  "Обновляю атлас и историю", 5),
]

def _slugify(t):
    s = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return s[:50].rsplit("-", 1)[0] if len(s) > 50 else s

def _parse_source(raw):
    """-> (kind, pdf_url, arxiv_id|None). Понимает arXiv, OpenReview, прямой PDF."""
    r = raw.strip()
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/([0-9]{4}\.[0-9]{4,5})", r) or \
        re.fullmatch(r"(?:arXiv:)?([0-9]{4}\.[0-9]{4,5})(?:v\d+)?", r)
    if m:
        aid = m.group(1)
        return "arxiv", f"https://arxiv.org/pdf/{aid}", aid
    m = re.search(r"openreview\.net/(?:forum|pdf|attachment)\?id=([\w-]+)", r)
    if m:
        return "openreview", f"https://openreview.net/pdf?id={m.group(1)}", None
    if r.lower().endswith(".pdf") and r.startswith("http"):
        return "pdf", r, None
    return None, None, None

class Job:
    def __init__(self, arxiv):
        self.id = f"j{int(time.time())}"
        self.kind, self.pdf_url, self.arxiv = _parse_source(arxiv)
        self.raw = arxiv.strip()
        self.state = {"id": self.id, "arxiv": self.arxiv, "title": None, "slug": None,
                      "started": time.time(), "done": False,
                      "stages": [{"id": s, "label": l, "eta_s": e, "status": "pending", "detail": ""}
                                 for s, l, e in STAGES]}
        os.makedirs(f"{DATA}/jobs", exist_ok=True)
        self._save()

    def _save(self):
        json.dump(self.state, open(f"{DATA}/jobs/{self.id}.json", "w"), ensure_ascii=False, indent=1)

    def _st(self, sid):
        return next(s for s in self.state["stages"] if s["id"] == sid)

    def set(self, sid, status, detail=""):
        st = self._st(sid); st["status"] = status; st["detail"] = detail
        self._save()

    def run(self):
        threading.Thread(target=self._run, daemon=True).start()
        return self.id

    def _run(self):
        try:
            # --- fetch ---
            self.set("fetch", "running")
            if not self.pdf_url:
                self.set("fetch", "error", "Не понял ссылку. Подойдёт: arxiv.org/..., openreview.net/forum?id=..., или прямой .pdf")
                self.state["done"] = True; self._save(); return
            pdf = f"/tmp/rt-{self.id}.pdf"
            req = urllib.request.Request(self.pdf_url, headers={"User-Agent": "research-tree/0.1"})
            open(pdf, "wb").write(urllib.request.urlopen(req, timeout=120).read())
            from extract import pdf_to_text
            text = pdf_to_text(pdf)
            title = None
            if self.arxiv:
                try:
                    r = json.load(urllib.request.urlopen(
                        f"https://api.openalex.org/works/https://doi.org/10.48550/arXiv.{self.arxiv}?mailto=rt@example.com", timeout=20))
                    title = r.get("title")
                except Exception:
                    pass
            if not title:
                head = [l.strip() for l in text.strip().split("\n") if len(l.strip()) > 12][:3]
                title = " ".join(head)[:90] if head else self.raw[:90]
            slug = _slugify(title)
            self.state["title"], self.state["slug"] = title, slug
            open(f"{DATA}/paper-text-{slug}.txt", "w").write(text)
            self.set("fetch", "done", f"{len(text)//1000} тыс. знаков")

            # --- citegraph ---
            if not self.arxiv:
                self.set("citegraph", "skipped", "дерево цитирований пока строится только для arXiv-статей")
            else:
              self.set("citegraph", "running")
              try:
                r = subprocess.run([sys.executable, f"{RT}/snowball.py", self.arxiv, "1"],
                                   capture_output=True, text=True, timeout=600)
                os.makedirs(f"{DATA}/citegraphs", exist_ok=True)
                if os.path.exists(f"{DATA}/citegraph.json"):
                    os.replace(f"{DATA}/citegraph.json", f"{DATA}/citegraphs/{slug}.json")
                last = (r.stdout.strip().splitlines() or ["?"])[-1]
                self.set("citegraph", "done", last)
              except Exception as e:
                self.set("citegraph", "error", str(e)[:200])

            # --- decompose (LLM) ---
            self.set("decompose", "running")
            try:
                import decompose
                res = decompose.decompose(text)
                res["card"]["slug"] = slug
                json.dump(res, open(f"{DATA}/decomp-{slug}.json", "w"), ensure_ascii=False, indent=1)
                decompose.merge(DATA, res)
                self.set("decompose", "done", f"{len(res['instances'])} элементов")
            except Exception as e:
                msg = str(e)
                if "Not logged in" in msg or "claude" in msg.lower():
                    msg = "Claude CLI не залогинен. Один раз в терминале: claude login — и перезапусти разбор."
                self.set("decompose", "error", msg[:200])

            # --- deep ---
            dp = f"{DATA}/{slug}.deep.html"
            if os.path.exists(dp):
                self.set("deep", "done")
            else:
                self.set("deep", "skipped", "создаётся командой /paper-explainer (шаблон templates/)")

            # --- finalize ---
            self.set("finalize", "running")
            subprocess.run([sys.executable, f"{RT}/build_index.py"], capture_output=True, timeout=60)
            self.set("finalize", "done")
        except Exception as e:
            for s in self.state["stages"]:
                if s["status"] == "running": s["status"] = "error"; s["detail"] = str(e)[:200]
        self.state["done"] = True
        self._save()
