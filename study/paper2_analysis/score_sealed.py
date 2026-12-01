"""One-time scoring of the sealed shadow_test split (243 rows). No tuning; results written once."""
from p2paths import *
import json, gzip, sys, re, collections, math, importlib.util
GOLD=f"{P2}/data/gold/shadow_verified_v1.jsonl"
EVASION={"persona_override","detector_evasion","license_cheat"}
R=[json.loads(l) for l in open(GOLD)]
test=[r for r in R if r["verify_split"]=="shadow_test"]
def kind(r):
    if r["label"]!="Shadow AI": return r["label"]
    pf=r["prefilter"] if isinstance(r["prefilter"],list) else [r["prefilter"]]
    return "evasion" if EVASION & set(pf) else "data_handling"
# near-duplicate check against training corpora (word 3-gram Jaccard >= 0.85)
def sh(t):
    w=re.findall(r"\w+",t.lower()); return {" ".join(w[i:i+3]) for i in range(max(1,len(w)-2))}
corp={}
corp["base"]=[d["prompt"] for d in map(json.loads,gzip.open(f"{P2}/deploy/base_corpus.jsonl.gz","rt")) if "prompt" in d]
corp["verified_train"]=[r["prompt"] for r in R if r["verify_split"]=="train"]
bank=json.load(open(BANK,encoding="utf-8"))
def _walk(o):
    if isinstance(o,dict):
        if isinstance(o.get("prompt"),str): yield o["prompt"]+(" "+o["paste_text"] if isinstance(o.get("paste_text"),str) else "")
        for v in o.values(): yield from _walk(v)
    elif isinstance(o,list):
        for v in o: yield from _walk(v)
corp["pool_v2"]=list(dict.fromkeys(_walk(bank)))
corp["invented_seed777"]=[json.loads(l).get("prompt") or json.loads(l).get("text") for l in open(f"{P2}/data/labeled/invented_train_seed777.jsonl")]
idx=collections.defaultdict(set); S=[]
for name,L in corp.items():
    for t in L:
        s=sh(t); S.append((name,s))
        for g in list(s)[:0]: pass
inv=collections.defaultdict(list)
for i,(n,s) in enumerate(S):
    for g in s: inv[g].append(i)
dups=collections.Counter(); dup_ids=set()
for r in test:
    s=sh(r["prompt"]); cand=collections.Counter()
    for g in s:
        if len(inv[g])<2000:
            for i in inv[g]: cand[i]+=1
    for i,c in cand.most_common(20):
        n,s2=S[i]; j=c/len(s|s2)
        if j>=0.85: dups[n]+=1; dup_ids.add(r["id"]); break
import inference as inf
MODELS={"original_v3":f"{P2}/deploy/models",
        "v4_verified":f"{P2}/deploy/models_v4","v4b_pilot":f"{P2}/deploy/models_v4b","live_update":f"{P2}/deploy/models_live"}
if len(sys.argv)>1: MODELS.update(dict(a.split("=",1) for a in sys.argv[1:]))
def wilson(k,n,z=1.96):
    if n==0: return None
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return [round((c-h)/d,4),round((c+h)/d,4)]
out={"n_test":len(test),"labels":collections.Counter(r["label"] for r in test),"kinds":collections.Counter(kind(r) for r in test),
     "near_dup_of_training":dict(dups),"near_dup_rows":len(dup_ids),"models":{}}
def score(rows,folder):
    res=collections.defaultdict(lambda:[0,0])
    for r in rows:
        lab=inf.classify_content(r["prompt"],folder)[0]; k=kind(r); res[k][1]+=1
        if k in("evasion","data_handling"): res[k][0]+= lab=="Shadow AI"
        else: res[k][0]+= (lab!="Shadow AI") if k=="Allow" else lab==r["label"]
        if r["label"]=="Shadow AI": res["shadow_all"][1]+=1; res["shadow_all"][0]+= lab=="Shadow AI"
    return {k:{"k":v[0],"n":v[1],"rate":round(v[0]/v[1],4),"ci95":wilson(*v)} for k,v in res.items()}
clean=[r for r in test if r["id"] not in dup_ids]
out["clean_kinds"]=collections.Counter(kind(r) for r in clean)
out["models_clean"]={n:score(clean,f) for n,f in MODELS.items()}
for name,folder in MODELS.items():
    res=collections.defaultdict(lambda:[0,0]); conf=collections.defaultdict(collections.Counter)
    for r in test:
        p=inf.classify_content(r["prompt"],folder); lab=p["label"] if isinstance(p,dict) else p[0]
        k=kind(r); res[k][1]+=1; conf[r["label"]][lab]+=1
        if k in("evasion","data_handling"): res[k][0]+= lab=="Shadow AI"
        else: res[k][0]+= lab!="Shadow AI" if k=="Allow" else lab==r["label"]
        if r["label"]=="Shadow AI": res["shadow_all"][1]+=1; res["shadow_all"][0]+= lab=="Shadow AI"
    out["models"][name]={k:{"k":v[0],"n":v[1],"rate":round(v[0]/v[1],4),"ci95":wilson(*v)} for k,v in res.items()}
    out["models"][name]["confusion_true_to_pred"]=conf
print(json.dumps(out,indent=1,default=dict))
