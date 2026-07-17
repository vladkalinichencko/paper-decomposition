"""Pipeline 1: paper -> (a) explainer HTML with prerequisites & math appendices,
(b) a 'leaf' for the research tree: classification along independent axes + typed graph nodes/edges.
The tree lives in data/tree.json and grows with each ingested paper."""
import json, os, re
from llm import call_llm, call_llm_json

USER_PROFILE = """The reader is an ML practitioner/student. Knows well: basic linear algebra,
backprop, MLP/CNN/Transformer basics, cross-entropy, SGD/Adam, python/pytorch.
Shaky on: measure theory, SDEs, score matching derivations, variational bounds, RL theory,
category theory, advanced probability. Explain shaky things from scratch in appendices."""

AXES = """Classify the paper along independent axes (a paper may touch several values per axis):
A_backbone: tensor->tensor body (MLP, CNN, Transformer/DiT, SSM/Mamba, RNN, GNN, none/other)
B_objective: what is predicted / how p(x) or representations are modeled (autoregression, diffusion/score,
  flow matching, JEPA/latent prediction, contrastive, masked modeling, other)
C_paradigm: signal source (supervised, self-supervised, RL, hybrid)
D_losses: concrete differentiable scalars incl. regularizers
E_data: datasets / data regime
Plus: problem_addressed (what failure/limitation of prior work motivates it),
assumptions (explicit mathematical/empirical assumptions the results rest on),
measurements (what characteristics were measured, how, on what),
lineage (papers/methods it builds on, by name)."""

def make_leaf(paper_text: str, title_hint: str) -> dict:
    prompt = f"""{AXES}

Read this paper and return JSON:
{{
 "paper": {{"id": "<kebab-slug>", "title": "...", "one_liner": "...", "field_path": ["field","subfield","topic"],
   "A_backbone": [...], "B_objective": [...], "C_paradigm": [...], "D_losses": [...], "E_data": [...],
   "problem_addressed": "...", "assumptions": ["..."], "measurements": ["..."], "lineage": ["..."]}},
 "nodes": [{{"id":"<slug>","label":"...","kind":"field|concept|method|problem|assumption|paper"}}],
 "edges": [{{"src":"<id>","dst":"<id>","rel":"prerequisite_of|addresses|assumes|builds_on|instance_of|part_of"}}]
}}
Nodes must include the paper itself (kind=paper) and the concepts/problems/assumptions it connects to,
so the paper becomes a leaf reachable via a path field -> ... -> paper. Use stable generic slugs for shared
concepts (e.g. "transformer", "sparse-autoencoder") so future papers attach to the same nodes.

Title hint: {title_hint}

PAPER TEXT:
{paper_text}"""
    return call_llm_json(prompt)

def make_explainer_html(paper_text: str, title_hint: str) -> str:
    prompt = f"""{USER_PROFILE}

Write a single self-contained HTML document (KaTeX via CDN for formulas) explaining this paper:
- TL;DR and why it exists (what problem in prior work it addresses)
- Prerequisites section: split into "you likely know" (one line each) vs "you likely don't" (short friendly tutorial each)
- Main content: walk through the method, following the paper's actual assumptions and mathematical transitions step by step;
  every non-obvious derivation gets a numbered step
- What was measured and how (experiments as claims: what characteristic, what metric, what setup)
- Appendices: deep but friendly math tutorials for each shaky prerequisite, self-contained
- Friendly tone, no fluff. Russian language for prose, keep math/terms in English where standard.
Return ONLY the HTML, starting with <!DOCTYPE html>.

Title hint: {title_hint}

PAPER TEXT:
{paper_text}"""
    out = call_llm(prompt)
    m = re.search(r"<!DOCTYPE html>.*", out, re.S | re.I)
    return m.group(0) if m else out

def merge_into_tree(tree_path: str, leaf: dict):
    tree = {"nodes": [], "edges": []}
    if os.path.exists(tree_path):
        tree = json.load(open(tree_path))
    have = {n["id"] for n in tree["nodes"]}
    for n in leaf["nodes"]:
        if n["id"] not in have:
            tree["nodes"].append(n)
            have.add(n["id"])
    ekeys = {(e["src"], e["dst"], e["rel"]) for e in tree["edges"]}
    for e in leaf["edges"]:
        k = (e["src"], e["dst"], e["rel"])
        if k not in ekeys:
            tree["edges"].append(e)
            ekeys.add(k)
    papers = tree.setdefault("papers", {})
    papers[leaf["paper"]["id"]] = leaf["paper"]
    json.dump(tree, open(tree_path, "w"), ensure_ascii=False, indent=1)
    return tree

def run(paper_text: str, title_hint: str, outdir: str):
    os.makedirs(outdir, exist_ok=True)
    print("[p1] classifying paper into tree leaf...")
    leaf = make_leaf(paper_text, title_hint)
    slug = leaf["paper"]["id"]
    json.dump(leaf, open(f"{outdir}/{slug}.leaf.json", "w"), ensure_ascii=False, indent=1)
    merge_into_tree(f"{outdir}/tree.json", leaf)
    print(f"[p1] leaf merged into tree: {slug}")
    print("[p1] generating explainer HTML (takes a while)...")
    html = make_explainer_html(paper_text, title_hint)
    open(f"{outdir}/{slug}.explainer.html", "w").write(html)
    print(f"[p1] wrote {outdir}/{slug}.explainer.html")
    return slug
