"""Paper -> faceted decomposition ("paper as a combinatorial outcome").

DATA MODEL (data/facets.json + data/cards/<slug>.json):
- Axes ("topics", колонки на скетче): fixed registry, each paper picks >=0 instances per axis.
- Instance = a concrete, reproducible choice/solution. Granularity rule: an instance exists
  iff the paper presents it as a SOLUTION to something (ablated / claimed significant / motivated).
  Otherwise it stays inside `params` of the card.
- Hierarchy (ось z): every instance may have `parent` — "DiT" -> parent "transformer".
  Viewer expands parents on demand; the skeleton is first-principles, names are tags.
- Lenses: an instance may carry `lenses`: interpretations through optimization / statistics /
  control theory / geometry & manifolds / inductive biases / information theory — each with
  the assumptions that the lens imposes. Theory papers ATTACH to instances via lenses.
- Merge: instances are canonical; aliases accumulate. Same slot + equivalent definition = same node.

EXTRACTION PROMPT (codified; run via call_llm_json when backend available).
HTML-объяснитель делается по templates/deep-explainer-template.html (см. скилл paper-explainer)."""
import json, os

AXES = [
 {"id": "problem",      "label": "Problem / gap",       "q": "what failure of prior work motivates the paper"},
 {"id": "object",       "label": "Object of study",     "q": "what the paper operates on: weights, activations, explanations, data, policy..."},
 {"id": "mechanism",    "label": "Mechanism / solution","q": "each concrete device introduced or used as a solution; formula/pseudocode-level"},
 {"id": "formalism",    "label": "Formalism / lens",    "q": "mathematical language used and what assumptions it imposes"},
 {"id": "architecture", "label": "Architecture",        "q": "backbone deltas, each as instance with parent"},
 {"id": "training",     "label": "Training recipe",     "q": "objective, signal source, optimizer choices that are claimed significant"},
 {"id": "evidence",     "label": "Evidence / results",  "q": "theorems or measurements: WHAT characteristic, HOW measured/proved, on WHAT"},
 {"id": "assumption",   "label": "Assumptions",         "q": "explicit assumptions the results rest on; mark conjectures"},
]

PROMPT = """You decompose a research paper into a faceted combinatorial structure.

AXES: %s

Rules:
1. Instance granularity: create an instance ONLY for choices the paper presents as a solution
   (ablated, motivated, or claimed significant). Everything else -> `params` on the card.
2. Every instance: id (kebab, canonical & generic so other papers can reuse it), label (<=5 words),
   definition (1 sentence, reproducible: formula or precise statement, no fluff).
   LANGUAGE RULE (hard): definitions/labels NEVER use the paper's own notation (no I_S, P_rep, ...)
   or the paper's coined names — write from first principles in plain words a student would use;
   the paper's names and symbols go ONLY into aliases and quote fields.
   parent (id of the more general instance it specializes, or null),
   solves (id of a problem-instance or 1-line problem, REQUIRED for mechanism/training instances),
   aliases (other names the literature uses).
3. The card: for each chosen instance record {instance, params (exact values), why (why THIS choice
   given what was known - if the paper does not justify it, write "unjustified -> research gap"),
   quote (short exact quote grounding the choice),
   delta: {"before": "what the previous standard/belief was", "after": "what this paper changes it to"}
   - the было/стало pair, half a sentence each, plain language; empty only if the paper changes nothing there}.
3b. PRIOR WORK IS MANDATORY: anything the paper criticizes, measures, replaces or directly builds on
   MUST get its own instance with "origin": "prior" (e.g. the metric a paper attacks). A critique card
   without an instance for the criticized object is invalid.
4. Evidence instances must answer: what property, measured/proved how, result. No adjectives.
5. Do not invent. If unclear, mark "unclear".
6. SYMBOL CLOSURE: every symbol used in any definition/params (S_D, H, eps, d, ...) must either
   resolve to an instance or appear in card.symbols = {"sym": "one-line definition"}. No dangling symbols.
   Distinct tolerances/metrics get distinct names (eps_faith vs eps_refine).
7. CANONICAL OPS (the merge key): every mechanism/training instance gets `ops` — the method as a
   sequence of primitive math operations, syntax-free pseudocode. One op per line, format
   "result = OP(args)" using a fixed vocabulary where possible: matmul, add, scale, softmax, norm,
   sample, expectation, gradient, stop_grad, ema_update, argmin/argmax, kl, mse, mask, concat,
   compose, apply_functor, encode, decode, distance, threshold. Name tensors/objects by ROLE
   (student, teacher, target, context), never by the paper's private notation. Two instances are
   THE SAME iff their ops match after renaming; a difference must be pointable to a specific op line.
8. PROBLEMS MUST BE DIAGNOSABLE: every problem instance gets `diagnosed_by` — the concrete
   quantity/formula/plot that reveals it in THIS paper (e.g. "rank of covariance matrix of
   embeddings drops", "loss reaches its lower bound while linear probe accuracy is random").
   "Batch size sensitivity" without the measurement that shows it is just words — invalid.
9. PAPER'S OWN GAPS are first-class: if the paper acknowledges something unsolved (or fails to
   justify a choice), add an instance on axis "problem" with label suffix "(open)" and list it in
   card.choices with why="left open by the paper". Absence of info must be distinguishable from omission.

Return JSON: {"card": {"slug","title","year","one_liner","choices":[{"axis","instance_id","params","why","quote"}]},
"instances": [{"id","axis","label","definition","parent","solves","aliases","lenses"}]}

PAPER:
%s"""

def decompose(paper_text: str):
    from llm import call_llm_json
    return call_llm_json(PROMPT % (json.dumps(AXES), paper_text))

def merge(outdir: str, result: dict):
    """instances -> facets.json (accumulating), card -> cards/<slug>.json"""
    fpath = os.path.join(outdir, "facets.json")
    facets = {"axes": AXES, "instances": {}}
    if os.path.exists(fpath):
        facets = json.load(open(fpath))
    for inst in result["instances"]:
        ex = facets["instances"].get(inst["id"])
        if ex:
            ex["aliases"] = sorted(set(ex.get("aliases", []) + inst.get("aliases", [])))
        else:
            facets["instances"][inst["id"]] = inst
    card = result["card"]
    for ch in card["choices"]:
        inst = facets["instances"][ch["instance_id"]]
        inst.setdefault("papers", [])
        if card["slug"] not in inst["papers"]:
            inst["papers"].append(card["slug"])
    os.makedirs(os.path.join(outdir, "cards"), exist_ok=True)
    json.dump(facets, open(fpath, "w"), ensure_ascii=False, indent=1)
    json.dump(card, open(os.path.join(outdir, "cards", card["slug"] + ".json"), "w"), ensure_ascii=False, indent=1)
    return facets

if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    from extract import pdf_to_text
    res = decompose(pdf_to_text(sys.argv[1]))
    merge(os.path.join(os.path.dirname(__file__), "..", "data"), res)
    print("decomposed:", res["card"]["slug"])
