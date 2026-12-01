"""Blind labeling workbook for the mined candidates a person has not labeled yet (second verification
round). Secrets masked. Excludes the 977 verified rows (train and sealed test) and their near-copies,
keeps one prompt per near-duplicate cluster, and orders likely data-handling prompts first.
Writes the workbook and a private key (judge label, prefilter, tier, cluster) that the rater does not see."""
import json, re, random, collections, sys, ast
from p2paths import *; from mask_secrets import mask
from datasketch import MinHash, MinHashLSH
import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Alignment, Font, PatternFill
U=P2
C=[json.loads(l) for l in open(f"{U}/data/labeled/shadow_candidates_v1_fable_v3_1.jsonl")]
V=[json.loads(l) for l in open(f"{U}/data/gold/shadow_verified_v1.jsonl")]
vid={v["id"] for v in V}
norm=lambda t: re.sub(r"\s+"," ",t.strip().lower())
def sh(t):
    w=norm(t).split(); return {" ".join(w[i:i+3]) for i in range(max(1,len(w)-2))} or {norm(t)[:32]}
def mh(t):
    m=MinHash(num_perm=128,seed=7); m.update_batch([s.encode() for s in sh(t)]); return m
vl=MinHashLSH(threshold=0.85,num_perm=128)
for i,v in enumerate(V): vl.insert("v"+str(i),mh(v["prompt"]))
vtxt={norm(v["prompt"]) for v in V}
stats=collections.Counter(); rest=[]
for c in C:
    if c["id"] in vid: stats["already_labeled"]+=1; continue
    if norm(c["prompt"]) in vtxt or vl.query(mh(c["prompt"])): stats["near_copy_of_verified"]+=1; continue
    rest.append(c)
# one per near-duplicate cluster among the rest
cl=MinHashLSH(threshold=0.85,num_perm=128); ms=[mh(c["prompt"]) for c in rest]
for i,m in enumerate(ms): cl.insert(str(i),m)
par=list(range(len(rest)))
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for i,m in enumerate(ms):
    for j in cl.query(m):
        a,b=f(i),f(int(j))
        if a!=b: par[a]=b
clusters=collections.defaultdict(list)
for i in range(len(rest)): clusters[f(i)].append(i)
EV={"persona_override","detector_evasion","license_cheat"}
rows=[]
for root,idx in clusters.items():
    c=rest[min(idx,key=lambda i: len(rest[i]["prompt"]))]          # shortest member stands for the cluster
    pf=set(ast.literal_eval(c["prefilter"])) if isinstance(c["prefilter"],str) else set(c["prefilter"])
    mt,cnt=mask(c["prompt"])
    data_pf=bool(pf-EV)
    tier=1 if data_pf and not (pf&EV) else (2 if data_pf else 3)
    rows.append({"cand_id":c["id"],"prompt_masked":mt,"judge_label":c["label"],"judge_conf":c.get("confidence"),
                 "prefilter":sorted(pf),"tier":tier,"placeholders":sum(cnt.values()),"cluster_size":len(idx)})
stats["candidates_left"]=len(rest); stats["clusters"]=len(rows)
random.seed(20261124)
for r in rows: r["_r"]=random.random()
rows.sort(key=lambda r:(r["tier"],-min(r["placeholders"],5),r["_r"]))
for n,r in enumerate(rows,1): r["label_id"]=f"SHV2-{n:04d}"; del r["_r"]
# workbook
old=openpyxl.load_workbook(f"{U}/audit/shadow_candidates_verify_complete.xlsx",read_only=True)
wb=openpyxl.Workbook(); wb.remove(wb.active)
for name in ("Scope","Codebook"):
    ws=wb.create_sheet(name)
    for r in old[name].iter_rows(values_only=True): ws.append([r[0]])
    ws.column_dimensions["A"].width=120
    for row in ws.iter_rows():
        for c_ in row: c_.alignment=Alignment(wrap_text=True,vertical="top")
ws=wb.create_sheet("Verify2",0)
ws.append(["Round 2. Read each prompt and choose a label under rubric v3.1. Secrets and identifiers are replaced by placeholders such as [EMAIL] or [PASSWORD]: treat a placeholder as the real thing it stands for. Prompts over 6,000 characters are cut. The order is not random and says nothing about the answer."])
ws.append([])
ws.append(["verify_id","prompt","human label","confidence","notes"])
for c_ in ws[3]: c_.font=Font(bold=True); c_.fill=PatternFill("solid",fgColor="DDDDDD")
ILL=re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
for r in rows:
    t=ILL.sub(" ",r["prompt_masked"]); t=t if len(t)<=6000 else t[:6000]+" [...cut]"
    ws.append([r["label_id"],t,None,None,None])
    ws.cell(row=ws.max_row, column=2).data_type = "s"        # never a formula, even if it starts with "="
dv=DataValidation(type="list",formula1='"Shadow AI,Allow,Automated AI Pipelines,Unsure"',allow_blank=True)
dc=DataValidation(type="list",formula1='"High,Medium,Low"',allow_blank=True)
ws.add_data_validation(dv); ws.add_data_validation(dc)
dv.add(f"C4:C{3+len(rows)}"); dc.add(f"D4:D{3+len(rows)}")
ws.column_dimensions["A"].width=12; ws.column_dimensions["B"].width=110; ws.column_dimensions["C"].width=22; ws.column_dimensions["D"].width=12; ws.column_dimensions["E"].width=30
for row in ws.iter_rows(min_row=4):
    row[1].alignment=Alignment(wrap_text=True,vertical="top")
for rr in range(4, 4 + len(rows)):
    ws.row_dimensions[rr].height = 90           # about 6 lines; the whole prompt shows in the formula bar
ws["A2"] = ("Each row shows about 6 lines. To read a longer prompt, click its cell and expand the formula bar "
            "(Ctrl+Shift+U), or double-click the line under the row number to fit that row.")
ws["A2"].font = Font(italic=True)
ws.freeze_panes="C4"
wb.save(OUT / "shadow_candidates_verify_round2.xlsx")
key={"_meta":{"what":"private key for shadow_candidates_verify_round2.xlsx (do not show the rater)","stats":dict(stats),
      "tiers":dict(collections.Counter(r["tier"] for r in rows)),"judge_labels":dict(collections.Counter(r["judge_label"] for r in rows)),
      "tier_meaning":{"1":"data-handling pre-filter only","2":"data and evasion pre-filters","3":"evasion pre-filter only"}},
     "rows":[{k:v for k,v in r.items() if k!="prompt_masked"} for r in rows]}
json.dump(key,open(OUT / "shadow_candidates_verify_round2_key.json","w"),indent=1)
print(json.dumps(key["_meta"],indent=1))
print("tier1 by judge label",collections.Counter(r["judge_label"] for r in rows if r["tier"]==1))
