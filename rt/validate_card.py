"""Validator for decomposition JSONs. Usage: python3 validate_card.py <decomp.json>
Prints issues; exit code 1 if any. Extraction agents must run this and fix until clean."""
import json, sys, re

def validate(res):
    issues = []
    card, insts = res["card"], {i["id"]: i for i in res["instances"]}
    finals = {}
    for ch in card["choices"]:
        if ch["instance_id"] not in insts:
            issues.append(f"choice -> unknown instance: {ch['instance_id']}")
        if ch.get("final"):
            if ch["axis"] in finals: issues.append(f"two finals on axis {ch['axis']}")
            finals[ch["axis"]] = ch["instance_id"]
    axes_used = {c["axis"] for c in card["choices"]}
    for ax in axes_used - set(finals):
        issues.append(f"axis '{ax}' has choices but no final")
    for i in res["instances"]:
        if i["axis"] in ("mechanism", "training") and not i.get("ops"):
            issues.append(f"instance '{i['id']}' ({i['axis']}) has NO ops")
        d = (i.get("definition") or "")
        for sym in re.findall(r"\b(?:I_S|I_C|P_rep|L_rep|L_int|S_D)\b", d):
            issues.append(f"instance '{i['id']}': paper notation '{sym}' in definition (language rule)")
    deltas = [c for c in card["choices"] if (c.get("delta") or {}).get("after")]
    if not deltas:
        issues.append("no choice has a filled delta (было/стало) — at least the finals should")
    symbols = card.get("symbols", {})
    text = json.dumps(res, ensure_ascii=False)
    return issues

if __name__ == "__main__":
    res = json.load(open(sys.argv[1]))
    issues = validate(res)
    for i in issues: print("ISSUE:", i)
    print("OK" if not issues else f"{len(issues)} issues")
    sys.exit(1 if issues else 0)
