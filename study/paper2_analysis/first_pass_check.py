"""First-pass check (refinement split only; holdout rows are filtered out by the key's split field before any label is used).
Blind labels: human_labeling_1k.xlsx scored by code/score_human_vs_ai.py --split refine -> human_labeling_1k_gold.jsonl.
Reconciled labels: results/audit/audit_wc48m_refine_reconciled_gold.jsonl. Judge labels (rubric v3) from the sealed key."""
from p2paths import *
import json, collections, sys
U = P2; blind_gold = sys.argv[1]   # gold jsonl from code/score_human_vs_ai.py --split refine on the blind workbook
K = {k["prompt_id"]: k for k in json.load(open(f"{U}/data/gold/sealed/human_labeling_1k_key.json"))["key"] if k.get("split", "refine") == "refine"}
B = {g["prompt_id"]: g["gold_allow3"] for g in map(json.loads, open(blind_gold))}
R = {g["prompt_id"]: g["gold_allow3"] for g in map(json.loads, open(f"{U}/results/audit/audit_wc48m_refine_reconciled_gold.jsonl"))}
C3 = ["Allow", "Shadow AI", "Automated AI Pipelines"]
def score(L, core_only=False):
    pr = [(L[p], K[p]["judge_label"]) for p in L if p in K and L[p] in C3 and K[p]["judge_label"] in C3
          and (not core_only or K[p]["stratum"] == "proportional")]
    n = len(pr); ag = sum(a == b for a, b in pr); pa = collections.Counter(a for a, _ in pr); pb = collections.Counter(b for _, b in pr)
    pe = sum(pa[c] * pb[c] for c in C3) / n / n; po = ag / n
    return {"agree": ag, "n": n, "agreement": round(po, 4), "kappa": round((po - pe) / (1 - pe), 3),
            "disagreement_cells_human_to_judge": {f"{a} -> {b}": c for (a, b), c in collections.Counter((a, b) for a, b in pr if a != b).most_common()}}
moves = collections.Counter((B.get(p) or "(skipped)", R[p]) for p in R if B.get(p) != R[p])
out = {"blind_all_refine": score(B), "blind_core": score(B, True), "reconciled_all_refine": score(R), "reconciled_core": score(R, True),
       "labels_changed": sum(moves.values()), "changes": {f"{a} -> {b}": c for (a, b), c in moves.most_common()},
       "changed_to_judge_label": sum(1 for p in R if B.get(p) != R[p] and R[p] == K[p]["judge_label"])}
print(json.dumps(out, indent=1))
