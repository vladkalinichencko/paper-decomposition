"""Pipeline 2 (FNMN / twitter-for-learning): document -> atomic claims -> scores ->
compressed & personalized -> feed posts. Faithfulness pass checks claims against source."""
import json, os
from llm import call_llm_json

USER_KNOWLEDGE = """The reader knows: transformer basics, backprop, common losses, pytorch.
Does NOT reliably know: interpretability internals (SAE math, circuits), category theory,
causal abstraction, advanced probability. Skip explanations of known things, bridge the gaps."""

def extract_claims(paper_text: str) -> list:
    return call_llm_json(f"""Step 1-2 of a compression pipeline. Break this document into atomic claims.
Each claim: one self-contained factual statement (claim/definition/argument/example/caveat/result).
Score each 0-10 on: novelty, usefulness, confidence (how well supported in the doc), action_relevance,
risk_if_omitted. Also list dependency claim ids (claims that must be understood first).

JSON: [{{"id":"c1","type":"claim|definition|argument|example|caveat|result","text":"...",
"source_quote":"<short exact quote from doc supporting it>",
"scores":{{"novelty":0,"usefulness":0,"confidence":0,"action_relevance":0,"risk_if_omitted":0}},
"deps":["c0"]}}]
Aim for 30-80 claims covering the whole document.

DOCUMENT:
{paper_text}""")

def make_posts(claims: list, title_hint: str) -> list:
    return call_llm_json(f"""{USER_KNOWLEDGE}

Steps 3-5: from these scored atomic claims build a feed of posts (twitter-for-learning).
Keep high-value claims, merge duplicates, sharpen vague ones, personalize (skip known, bridge gaps).
Every post must be faithful: list the claim ids it is based on. Post kinds:
- "take": one small sharp fact/insight (1-3 sentences, markdown, $...$ for math)
- "thread": ordered list of takes building one idea (respect claim deps)
- "quote": exact quote post from the source, with 1-line context
- "quiz": one question + 3 options + correct index, testing a high-value claim
Mix kinds. Order feed so prerequisites come before things that depend on them. 12-25 posts.

JSON: [{{"id":"p1","kind":"take|thread|quote|quiz","title":"...","body_md":"...",
"parts":["..."],"options":["..."],"answer":0,"claim_ids":["c1"],"difficulty":1}}]
(parts only for thread, options/answer only for quiz)

Source: {title_hint}
CLAIMS:
{json.dumps(claims, ensure_ascii=False)}""")

def run(paper_text: str, title_hint: str, outdir: str, slug: str):
    os.makedirs(outdir, exist_ok=True)
    print("[p2] extracting atomic claims...")
    claims = extract_claims(paper_text)
    json.dump(claims, open(f"{outdir}/{slug}.claims.json", "w"), ensure_ascii=False, indent=1)
    print(f"[p2] {len(claims)} claims")
    print("[p2] building feed posts...")
    posts = make_posts(claims, title_hint)
    json.dump({"source": title_hint, "slug": slug, "posts": posts},
              open(f"{outdir}/{slug}.feed.json", "w"), ensure_ascii=False, indent=1)
    print(f"[p2] {len(posts)} posts -> {outdir}/{slug}.feed.json")
