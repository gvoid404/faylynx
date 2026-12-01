"""Grouped CV on Paper 2 verified training rows: word TF-IDF vs + char n-grams vs + payload features.
Sealed shadow_test rows are not read. Masked text throughout (as the server update now trains)."""
import json, gzip, re, sys, collections, numpy as np, scipy.sparse as sp
from p2paths import *; from mask_secrets import mask_text
from datasketch import MinHash, MinHashLSH
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
CL={"Allow","Shadow AI","Automated AI Pipelines"}
V=[json.loads(l) for l in gzip.open(VERIFIED_V1,"rt",encoding="utf-8")][1:]
real=[r for r in V if r["kind"]!="invented"]; inv=[r for r in V if r["kind"]=="invented"]
B=[d for d in map(json.loads,gzip.open(f"{P2}/deploy/base_corpus.jsonl.gz","rt")) if d.get("label") in CL and len((d.get("prompt") or "").strip())>=15]
norm=lambda t: re.sub(r"\s+"," ",t.strip().lower())
def sh(t):
    w=norm(t).split(); return {" ".join(w[i:i+3]) for i in range(max(1,len(w)-2))} or {norm(t)[:32]}
def mh(t):
    m=MinHash(num_perm=128,seed=7); m.update_batch([s.encode() for s in sh(t)]); return m
lsh=MinHashLSH(threshold=0.85,num_perm=128)
for i,r in enumerate(real): lsh.insert(str(i),mh(r["prompt"]))
vt={norm(r["prompt"]) for r in real}
B=[d for d in B if not (norm(mask_text(d["prompt"])) in vt or lsh.query(mh(mask_text(d["prompt"]))))]
bt=[mask_text(d["prompt"][:4000]) for d in B]; bl=[d["label"] for d in B]
print("base",len(bt),"real",len(real),"invented",len(inv))
PH=re.compile(r"\[(?:PRIVATE_KEY|AWS_KEY|API_KEY|GITHUB_TOKEN|SLACK_TOKEN|JWT|DB_URL|PASSWORD|SECRET|CARD|SSN|EMAIL|PHONE|IP_ADDR)\]")
def payload(t):
    lines=[l for l in t.split("\n") if l.strip()]; n=max(1,len(lines)); L=max(1,len(t))
    tab=sum(1 for l in lines if l.count(",")>=2 or l.count("\t")>=1 or l.count("|")>=2 or l.count(";")>=2)
    kv=sum(1 for l in lines if re.match(r"^\s*[\w .-]{1,30}\s*[:=]\s*\S",l))
    paras=[p for p in re.split(r"\n\s*\n",t) if p.strip()]
    first=len(paras[0]) if paras else L
    ph=len(PH.findall(t)); dig=sum(c.isdigit() for c in t)
    return [np.log1p(L), np.log1p(n), tab/n, kv/n, np.log1p(tab), np.log1p(ph), ph/n, dig/L, first/L,
            float(len(paras)>=2 and first<0.5*L), np.log1p(max(len(l) for l in lines) if lines else 0)]
def run(variant, use_inv, seed):
    texts=[r["prompt"][:4000] for r in real]; lab=np.array([r["label"] for r in real]); kind=np.array([r["kind"] for r in real]); grp=[r["group"] for r in real]
    extra_t=bt+([r["prompt"][:4000] for r in inv] if use_inv else []); extra_l=bl+(["Shadow AI"]*len(inv) if use_inv else [])
    pred=np.empty(len(real),dtype=object)
    for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=seed).split(texts,kind,grp):
        T=extra_t+[texts[i] for i in tr]; Y=extra_l+list(lab[tr]); Q=[texts[i] for i in te]
        w=TfidfVectorizer(sublinear_tf=True,ngram_range=(1,2),min_df=2,max_features=30000); Xs=[w.fit_transform(T)]; Qs=[w.transform(Q)]
        if "char" in variant:
            c=TfidfVectorizer(sublinear_tf=True,analyzer="char_wb",ngram_range=(3,5),min_df=3,max_features=50000); Xs.append(c.fit_transform(T)); Qs.append(c.transform(Q))
        if "payload" in variant:
            sc=StandardScaler(); Xs.append(sp.csr_matrix(sc.fit_transform(np.array([payload(t) for t in T]))*0.3)); Qs.append(sp.csr_matrix(sc.transform(np.array([payload(t) for t in Q]))*0.3))
        clf=LogisticRegression(max_iter=4000,class_weight="balanced",C=4.0).fit(sp.hstack(Xs).tocsr(),Y)
        pred[te]=clf.predict(sp.hstack(Qs).tocsr())
    r=lambda m,shadow=True: int(((pred[m]=="Shadow AI")==shadow).sum())
    return {"dh":r(kind=="data_handling"),"ev":r(kind=="evasion"),"fa":r(kind=="Allow")}
out={}
for use_inv in (False,True):
    for v in ("word","word+char","word+payload","word+char+payload"):
        rs=[run(v,use_inv,s) for s in (20261120,1,2)]
        key=f"{v}{' +invented' if use_inv else ''}"
        out[key]=rs; m=lambda k: np.mean([x[k] for x in rs])
        print(f"{key:32s} data {m('dh'):.1f}/124  evasion {m('ev'):.1f}/391  FA {m('fa'):.1f}/217  per-seed dh {[x['dh'] for x in rs]}",flush=True)
json.dump(out,open(OUT / "feat_cv_results.json","w"),indent=1)
