"""Citation snowballing via OpenAlex (free, no key, no LLM).
Usage: python3 snowball.py <arxiv_id> [depth]
Builds data/citegraph.json: backward (references) + forward (citations)."""
import sys, json, time, os
import urllib.request, urllib.parse

OA = "https://api.openalex.org"
CAP_REFS, CAP_CITS, CAP_TOTAL = 60, 60, 500
MAIL = "mailto=research-tree@example.com"

def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-tree/0.1"}), timeout=40) as r:
                return json.load(r)
        except Exception as e:
            time.sleep(3 * (attempt + 1))
    print(f"  failed: {url[:100]}")
    return None

def slim(w):
    return {"title": w.get("title"), "year": w.get("publication_year"),
            "cites": w.get("cited_by_count"),
            "refs": w.get("referenced_works", []),
            "oa_id": w["id"].rsplit("/", 1)[-1]}

def batch_works(ids):
    out = {}
    for i in range(0, len(ids), 50):
        chunk = "|".join(ids[i:i+50])
        r = get(f"{OA}/works?filter=openalex_id:{chunk}&per-page=50&{MAIL}")
        if r:
            for w in r["results"]: out[w["id"].rsplit("/",1)[-1]] = slim(w)
        time.sleep(0.3)
    return out

def main():
    arxiv = (sys.argv[1] if len(sys.argv) > 1 else "2604.28158").replace("arXiv:", "")
    depth = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    seed = get(f"{OA}/works/https://doi.org/10.48550/arXiv.{arxiv}?{MAIL}") or get(f"{OA}/works/https://arxiv.org/abs/{arxiv}?{MAIL}")
    if not seed: print("seed not found"); return
    seed = slim(seed)
    nodes, edges = {seed["oa_id"]: {**seed, "depth": 0, "seed": True}}, []
    frontier = [(seed["oa_id"], 0)]
    done = set()
    while frontier and len(nodes) < CAP_TOTAL:
        oid, d = frontier.pop(0)
        if oid in done: continue
        done.add(oid)
        cur = nodes[oid]
        # backward: references
        refs = (cur.get("refs") or [])[:CAP_REFS]
        ref_ids = [r.rsplit("/",1)[-1] for r in refs]
        fetched = batch_works([i for i in ref_ids if i not in nodes])
        for k, w in fetched.items(): nodes[k] = {**w, "depth": d+1}
        for k in ref_ids:
            if k in nodes: edges.append({"src": oid, "dst": k, "rel": "cites"})
        # forward: citations
        r = get(f"{OA}/works?filter=cites:{oid}&per-page={CAP_CITS}&sort=cited_by_count:desc&{MAIL}")
        if r:
            for w in r["results"]:
                k = w["id"].rsplit("/",1)[-1]
                if k not in nodes: nodes[k] = {**slim(w), "depth": d+1}
                edges.append({"src": k, "dst": oid, "rel": "cites"})
        if d + 1 < depth:
            frontier += [(k, d+1) for k in ref_ids if k in nodes]
        print(f"[d{d}] {cur['title'][:60]}... -> total {len(nodes)} papers")
        time.sleep(0.3)
    for n in nodes.values(): n.pop("refs", None)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "citegraph.json")
    json.dump({"seed_arxiv": arxiv, "nodes": nodes, "edges": edges}, open(out, "w"), ensure_ascii=False, indent=1)
    print(f"{len(nodes)} papers, {len(edges)} citation edges -> {out}")

if __name__ == "__main__":
    main()
