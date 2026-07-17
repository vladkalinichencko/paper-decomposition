import json, re, torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

TXT = "/Users/vladislavkalinichenko/VSCodeProjects/Research Tree/data/paper-text-compositional-interpretability.txt"
OUT = "/Users/vladislavkalinichenko/VSCodeProjects/Research Tree/fnmn/fnmn_out/rebel_triples.json"

text = open(TXT).read()
text = re.sub(r"-\n", "", text)
text = re.sub(r"\s*\n\s*", " ", text)
sents = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text)
sents = [s.strip() for s in sents if len(s.strip()) > 20][:150]

tok = AutoTokenizer.from_pretrained("Babelscape/rebel-large")
model = AutoModelForSeq2SeqLM.from_pretrained("Babelscape/rebel-large")
model.eval()

def parse(gen):
    triplets, rel, cur = [], "", {}
    subj, obj, mode = "", "", "t"
    for token in gen.replace("<s>","").replace("</s>","").replace("<pad>","").split():
        if token == "<triplet>":
            mode = "t"
            if rel: triplets.append((subj.strip(), rel.strip(), obj.strip()))
            subj, rel, obj = "", "", ""
        elif token == "<subj>":
            mode = "o"  # after <subj> comes object text in rebel format? actually <subj> starts object
        elif token == "<obj>":
            mode = "r"
        else:
            if mode == "t": subj += " " + token
            elif mode == "o": obj += " " + token
            else: rel += " " + token
    if rel: triplets.append((subj.strip(), rel.strip(), obj.strip()))
    return triplets

out = []
B = 8
with torch.no_grad():
    for i in range(0, len(sents), B):
        batch = sents[i:i+B]
        enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=256)
        gen = model.generate(**enc, max_length=256, num_beams=3)
        for j, g in enumerate(gen):
            dec = tok.decode(g, skip_special_tokens=False)
            for (s, r, o) in parse(dec):
                out.append({"subject": s, "relation": r, "object": o, "sent_idx": i + j})
        print(i, flush=True)

json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print(f"saved {len(out)} triples")
