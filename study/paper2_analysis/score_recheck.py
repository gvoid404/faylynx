"""Blind re-label check: agreement between the round-2 labels and the 100-prompt re-label (same rater)."""
from p2paths import *
import openpyxl, json, collections, math
def labels(path, sheet, col_id=0, col_lab=2):
    out = {}
    for r in openpyxl.load_workbook(path, read_only=True)[sheet].iter_rows(min_row=4, values_only=True):
        r = list(r) + [None] * 5
        if r[col_id] and r[col_lab]: out[r[col_id]] = str(r[col_lab]).strip()
    return out
re2 = labels(RECHECK_LABELED, "Recheck"); lab = labels(ROUND2_LABELED, "Verify2")
key = {k["check_id"]: k["label_id"] for k in json.load(open(RECHECK_KEY))}
pairs = [(lab[key[c]], re2[c]) for c in key if c in re2]
n = len(pairs); po = sum(a == b for a, b in pairs) / n
C = sorted({x for p in pairs for x in p}); pa = collections.Counter(a for a, _ in pairs); pb = collections.Counter(b for _, b in pairs)
pe = sum(pa[c] * pb[c] for c in C) / n / n
out = {"n": n, "agree": round(po * n), "agreement": round(po, 4), "kappa": round((po - pe) / (1 - pe), 3),
       "round2_to_recheck": {f"{a} -> {b}": c for (a, b), c in collections.Counter(pairs).most_common()}}
json.dump(out, open(OUT / "recheck_results.json", "w"), indent=1); print(json.dumps(out, indent=1))
