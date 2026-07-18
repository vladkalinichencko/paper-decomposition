"""data/ -> data/papers-index.json: история обработанных статей (новые сверху)."""
import json, os, glob

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

def main():
    papers = {}
    def entry(slug):
        return papers.setdefault(slug, {"slug": slug, "title": slug, "mtime": 0})
    for cp in glob.glob(f"{DATA}/cards/*.json"):
        card = json.load(open(cp))
        slug = card.get("slug") or os.path.basename(cp)[:-5]
        p = entry(slug)
        p["title"] = card.get("title", slug)
        p["card"] = True
        p["mtime"] = max(p["mtime"], os.path.getmtime(cp))
    for g in glob.glob(f"{DATA}/citegraphs/*.json"):
        slug = os.path.basename(g)[:-5]
        p = entry(slug)
        p["citegraph"] = True
        p["mtime"] = max(p["mtime"], os.path.getmtime(g))
        if p["title"] == slug:
            try:
                cg = json.load(open(g))
                seed = next((n for n in cg["nodes"].values() if n.get("seed")), None)
                if seed and seed.get("title"): p["title"] = seed["title"]
            except Exception:
                pass
    for t in glob.glob(f"{DATA}/paper-text-*.txt"):
        slug = os.path.basename(t)[len("paper-text-"):-4]
        if slug in papers:
            papers[slug]["mtime"] = max(papers[slug]["mtime"], os.path.getmtime(t))
    for d in glob.glob(f"{DATA}/*.deep.html"):
        slug = os.path.basename(d)[:-len(".deep.html")]
        if slug in papers:
            papers[slug]["deep"] = True
            papers[slug]["mtime"] = max(papers[slug]["mtime"], os.path.getmtime(d))
    json.dump({"papers": sorted(papers.values(), key=lambda p: -p["mtime"])},
              open(f"{DATA}/papers-index.json", "w"), ensure_ascii=False, indent=1)
    print(len(papers), "papers")

if __name__ == "__main__":
    main()
