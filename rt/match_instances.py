"""Ops/definition-level instance matcher: finds 'same thing, different words' across cards.
Candidates: bge-base cosine over (definition + ops) within the same axis, cross-paper only.
Arbiter: tasksource/deberta-base-long-nli, bidirectional entailment on definitions.
Auto-merge if entail both ways; log everything to data/merge-log.json."""
import json, os, sys, re
import numpy as np

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
COS_THR, NLI_THR = 0.62, 0.60

def text_of(inst):
    t = inst.get("definition", "") or ""
    if inst.get("ops"): t += " Operations: " + " ; ".join(inst["ops"])
    return inst.get("label", "") + ". " + t

def main():
    fac = json.load(open(f"{DATA}/facets.json"))
    insts = [dict(v, id=k) for k, v in fac["instances"].items()]
    from sentence_transformers import SentenceTransformer
    emb_model = SentenceTransformer("BAAI/bge-base-en-v1.5")
    texts = [text_of(i) for i in insts]
    E = emb_model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    sims = E @ E.T
    cands = []
    for a in range(len(insts)):
        for b in range(a + 1, len(insts)):
            A, B = insts[a], insts[b]
            if A["axis"] != B["axis"]: continue
            pa, pb = set(A.get("papers") or []), set(B.get("papers") or [])
            if pa & pb: continue                      # same paper -> not a merge case
            if sims[a, b] >= COS_THR:
                cands.append((float(sims[a, b]), A, B))
    cands.sort(reverse=True, key=lambda x: x[0])
    print(f"{len(cands)} candidate pairs (cos >= {COS_THR})")

    from transformers import pipeline
    nli = pipeline("text-classification", model="tasksource/deberta-base-long-nli", device=-1, top_k=None)
    def entail(p, h):
        r = nli({"text": p, "text_pair": h})
        d = {x["label"].lower(): x["score"] for x in r}
        return d.get("entailment", 0.0)
    def ops_overlap(A, B):
        """token-level jaccard over normalized op lines; 0 if either lacks ops"""
        oa, ob = A.get("ops") or [], B.get("ops") or []
        if not oa or not ob: return None
        def toks(ops):
            s = " ".join(ops).lower()
            s = re.sub(r"#.*?$", "", s, flags=re.M)
            return set(re.findall(r"[a-z_]{3,}", s))
        ta, tb = toks(oa), toks(ob)
        return len(ta & tb) / max(1, len(ta | tb))

    log, merged, families = [], 0, 0
    for cos, A, B in cands:
        e1 = entail(A["definition"], B["definition"])
        e2 = entail(B["definition"], A["definition"])
        ov = ops_overlap(A, B)
        if min(e1, e2) >= NLI_THR:
            verdict = "MERGE"
        elif A["axis"] in ("mechanism", "training") and cos >= 0.70 and (
                max(e1, e2) >= 0.35 or (ov is not None and ov >= 0.45)):
            verdict = "SIBLING"   # same op family, differs in specific slots -> shared parent
        elif max(e1, e2) >= NLI_THR:
            verdict = "NEAR"
        else:
            verdict = "reject"
        log.append({"a": A["id"], "b": B["id"], "axis": A["axis"], "cos": round(cos, 3),
                    "entail_ab": round(e1, 3), "entail_ba": round(e2, 3), "verdict": verdict})
        print(f"[{verdict}] cos={cos:.2f} e→{e1:.2f} e←{e2:.2f} ov={ov} : {A['id']} ~ {B['id']}")
        if verdict == "SIBLING":
            fid = "family-" + "-".join(sorted([A["id"], B["id"]]))[:60].rstrip("-")
            if fid not in fac["instances"]:
                fac["instances"][fid] = {"id": fid, "axis": A["axis"],
                    "label": "семейство: " + A["label"][:20] + " / " + B["label"][:20],
                    "definition": "Авто-кандидат семейства: два механизма с общей операцией, различающиеся конкретными слотами (см. детей). Требует ручной/LLM доводки шаблона ops.",
                    "parent": None, "solves": A.get("solves") or B.get("solves"), "aliases": [],
                    "papers": sorted(set((A.get("papers") or []) + (B.get("papers") or []))),
                    "auto_family": True}
                for cid in (A["id"], B["id"]):
                    if not fac["instances"][cid].get("parent"):
                        fac["instances"][cid]["parent"] = fid
                families += 1
        if verdict == "MERGE":
            keep, drop = (A, B) if len(A.get("papers", [])) >= len(B.get("papers", [])) else (B, A)
            K = fac["instances"][keep["id"]]; D = fac["instances"].get(drop["id"])
            if D is None: continue
            K["aliases"] = sorted(set(K.get("aliases", []) + D.get("aliases", []) + [D["label"]]))
            K["papers"] = sorted(set((K.get("papers") or []) + (D.get("papers") or [])))
            if not K.get("ops") and D.get("ops"): K["ops"] = D["ops"]
            del fac["instances"][drop["id"]]
            for inst in fac["instances"].values():
                if inst.get("parent") == drop["id"]: inst["parent"] = keep["id"]
                if inst.get("solves") == drop["id"]: inst["solves"] = keep["id"]
            for slug in D.get("papers") or []:
                cp = f"{DATA}/cards/{slug}.json"
                if os.path.exists(cp):
                    card = json.load(open(cp))
                    for ch in card["choices"]:
                        if ch["instance_id"] == drop["id"]: ch["instance_id"] = keep["id"]
                    json.dump(card, open(cp, "w"), ensure_ascii=False, indent=1)
            merged += 1
    json.dump(log, open(f"{DATA}/merge-log.json", "w"), ensure_ascii=False, indent=1)
    json.dump(fac, open(f"{DATA}/facets.json", "w"), ensure_ascii=False, indent=1)
    print(f"merged {merged} pairs; families {families}; instances now: {len(fac['instances'])}; log -> data/merge-log.json")

if __name__ == "__main__":
    main()
