"""Does adding round-2 rows help? Grouped 5-fold CV over round-1 train + round-2 train (shadow_test_v2 not read).
A = base + invented + round-1 folds (current recipe);  B = A + round-2 folds. Masked text, deployed word recipe."""
import json, gzip, numpy as np, collections, sys
from p2paths import *; from mask_secrets import mask_text
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
CL={"Allow","Shadow AI","Automated AI Pipelines"}
V=[json.loads(l) for l in gzip.open(VERIFIED_V1,"rt",encoding="utf-8")][1:]
r1=[r for r in V if r["kind"]!="invented"]; inv=[r["prompt"][:4000] for r in V if r["kind"]=="invented"]
r2=[json.loads(l) for l in open(ROUND2_JSONL)]
r2=[dict(r,prompt=mask_text(r["prompt"]),group="r2:"+r["id"]) for r in r2 if r["verify_split"]=="train"]
import re
B=[d for d in map(json.loads,gzip.open(f"{P2}/deploy/base_corpus.jsonl.gz","rt")) if d.get("label") in CL and len((d.get("prompt") or "").strip())>=15]
# drop base rows identical to any verified/round-2 prompt (near-dups were removed for round 1 earlier)
allv={re.sub(r"\s+"," ",r["prompt"].strip().lower()) for r in r1+r2}
bt=[];bl=[]
for d in B:
    t=mask_text(d["prompt"][:4000])
    if re.sub(r"\s+"," ",t.strip().lower()) in allv: continue
    bt.append(t); bl.append(d["label"])
ids2={r["id"] for r in r2}; nb_overlap=sum(1 for d in B if d.get("id") in ids2)
print("base",len(bt),"| base rows sharing an id with round 2:",nb_overlap)
U=[dict(r,src="r1") for r in r1]+[dict(r,src="r2") for r in r2]
texts=[r["prompt"][:4000] for r in U]; lab=np.array([r["label"] for r in U]); kind=np.array([r["kind"] for r in U])
src=np.array([r["src"] for r in U]); grp=[r["group"] for r in U]
out={}
for seed in (20261125,1,2):
    pa=np.empty(len(U),dtype=object); pb=np.empty(len(U),dtype=object)
    for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=seed).split(texts,[f"{s}|{k}" for s,k in zip(src,kind)],grp):
        Q=[texts[i] for i in te]
        for name,keep in (("A",[i for i in tr if src[i]=="r1"]),("B",list(tr))):
            T=bt+inv+[texts[i] for i in keep]; Y=bl+["Shadow AI"]*len(inv)+list(lab[keep])
            w=TfidfVectorizer(sublinear_tf=True,ngram_range=(1,2),min_df=2,max_features=30000)
            clf=LogisticRegression(max_iter=4000,class_weight="balanced",C=4.0).fit(w.fit_transform(T),Y)
            (pa if name=="A" else pb)[te]=clf.predict(w.transform(Q))
    res={}
    for name,p in (("A",pa),("B",pb)):
        for s in ("r1","r2"):
            m=src==s
            res[f"{name}|{s}"]={k:f"{int(((p[m&(kind==k)]=='Shadow AI')).sum())}/{int((m&(kind==k)).sum())}" for k in ("data_handling","evasion","Allow")}
    out[seed]=res; print(seed,json.dumps(res),flush=True)
json.dump(out,open(OUT / "cv_round2_results.json","w"),indent=1)
