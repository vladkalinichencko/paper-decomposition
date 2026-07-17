import json, re, sys
from gliner import GLiNER

TXT = "/Users/vladislavkalinichenko/VSCodeProjects/Research Tree/data/paper-text-compositional-interpretability.txt"
OUT = "/Users/vladislavkalinichenko/VSCodeProjects/Research Tree/fnmn/fnmn_out/gliner_entities.json"

text = open(TXT).read()
# de-hyphenate line breaks, join lines
text = re.sub(r"-\n", "", text)
text = re.sub(r"\s*\n\s*", " ", text)
sents = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text)
sents = [s.strip() for s in sents if len(s.strip()) > 20][:150]
print(f"{len(sents)} sentences", flush=True)

model = GLiNER.from_pretrained("urchade/gliner_medium-v2.1")
labels = ["method", "mathematical concept", "problem", "assumption", "metric", "theory"]

results = []
for i, s in enumerate(sents):
    for e in model.predict_entities(s[:1000], labels, threshold=0.4):
        results.append({"entity": e["text"], "label": e["label"], "score": round(e["score"], 3), "sent_idx": i})
    if i % 30 == 0: print(i, flush=True)

json.dump({"sentences": sents, "entities": results}, open(OUT, "w"), indent=1, ensure_ascii=False)
print(f"saved {len(results)} entities")
