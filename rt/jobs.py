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

class Job:
    def __init__(self, arxiv):
        self.id = f"j{int(time.time())}"
        self.arxiv = re.sub(r".*arxiv\.org/(?:abs|pdf|html)/", "", arxiv.strip()).replace("arXiv:", "").split("v")[0]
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
            pdf = f"/tmp/rt-{self.arxiv.replace('/','-')}.pdf"
            urllib.request.urlretrieve(f"https://arxiv.org/pdf/{self.arxiv}", pdf)
            from extract import pdf_to_text
            text = pdf_to_text(pdf)
            title = None
            try:
                r = json.load(urllib.request.urlopen(
                    f"https://api.openalex.org/works/https://doi.org/10.48550/arXiv.{self.arxiv}?mailto=rt@example.com", timeout=20))
                title = r.get("title")
            except Exception:
                pass
            title = title or text.strip().split("\n")[0][:90]
            slug = _slugify(title)
            self.state["title"], self.state["slug"] = title, slug
            open(f"{DATA}/paper-text-{slug}.txt", "w").write(text)
            self.set("fetch", "done", f"{len(text)//1000} тыс. знаков")

            # --- citegraph ---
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
