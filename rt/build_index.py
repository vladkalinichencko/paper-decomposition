"""Scan data/ -> data/papers-index.json: history of processed papers with their artifacts."""
import json, os, glob

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

def main():
    papers = {}
    for cp in glob.glob(f"{DATA}/cards/*.json"):
        card = json.load(open(cp))
        slug = card.get("slug") or os.path.basename(cp)[:-5]
        papers[slug] = {
            "slug": slug,
            "title": card.get("title", slug),
            "year": card.get("year"),
            "card": f"data/cards/{os.path.basename(cp)}",
        }
    for slug, p in papers.items():
        for kind, pattern in [
            ("deep", f"{DATA}/{slug}.deep.html"),
            ("explainer", f"{DATA}/{slug}.explainer.html"),
            ("decomp", f"{DATA}/decomp-{slug.replace('-2019','').replace('-2020','').replace('-2021','').replace('-2022','').replace('-2024','')}.json"),
        ]:
            if os.path.exists(pattern):
                p[kind] = pattern.replace(DATA, "data")
    # citation graphs
    graphs = [os.path.basename(g) for g in glob.glob(f"{DATA}/citegraph*.json")]
    json.dump({"papers": sorted(papers.values(), key=lambda p: -(p.get("year") or 0)),
               "citegraphs": graphs},
              open(f"{DATA}/papers-index.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(papers)} papers, {len(graphs)} citegraphs -> data/papers-index.json")

if __name__ == "__main__":
    main()
