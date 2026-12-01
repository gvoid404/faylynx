"""Join round-2 human labels to the key, assign kinds, seal 20% of round-2 rows (by group, stratified by
kind) as shadow_test_v2 BEFORE any training, and write the private training additions."""
import openpyxl, json, collections, random, gzip, sys
from p2paths import *; from mask_secrets import mask_text
U=P2
EV={"persona_override","detector_evasion","license_cheat"}
wb=openpyxl.load_workbook(ROUND2_LABELED,read_only=True)
lab={}
for r in wb["Verify2"].iter_rows(min_row=4,values_only=True):
    r=list(r)+[None]*5
    if r[0] and r[2]: lab[r[0]]=str(r[2]).strip()
K={r["label_id"]:r for r in json.load(open(ROUND2_KEY))["rows"]}
C={json.loads(l)["id"]:json.loads(l) for l in open(f"{U}/data/labeled/shadow_candidates_v1_fable_v3_1.jsonl")}
rows=[]
for lid,l in lab.items():
    if l not in ("Allow","Shadow AI","Automated AI Pipelines"): continue
    k=K[lid]; c=C[k["cand_id"]]
    kind=l if l!="Shadow AI" else ("evasion" if EV & set(k["prefilter"]) else "data_handling")
    rows.append({"id":c["id"],"label_id":lid,"prompt":c["prompt"],"label":l,"kind":kind,"judge_label":k["judge_label"],
                 "prefilter":k["prefilter"],"source":"human_verified_round2"})
random.seed(20261125)
byk=collections.defaultdict(list)
for r in rows: byk[r["kind"]].append(r)
for k,L in byk.items():
    random.shuffle(L); n=round(0.2*len(L))
    for i,r in enumerate(L): r["verify_split"]="shadow_test_v2" if i<n else "train"
print("labels",collections.Counter(r["label"] for r in rows))
print("split x kind",sorted(collections.Counter((r["verify_split"],r["kind"]) for r in rows).items()))
with open(OUT / "shadow_verified_round2.jsonl","w") as f:
    for r in rows: f.write(json.dumps(r,ensure_ascii=False)+"\n")
