"""Same folds; keep Shadow probabilities to compare word vs word+payload at matched false alarms.
Also: train on everything and check the 300 real pool prompts (Allow/Automated), held out of training."""
from p2paths import *
import json, numpy as np, scipy.sparse as sp, sys
exec(open(HERE / "feat_cv.py").read().split("def run(")[0])           # data, payload()
def probs(variant, seed, scale=0.3):
    texts=[r["prompt"][:4000] for r in real]; lab=np.array([r["label"] for r in real]); kind=np.array([r["kind"] for r in real]); grp=[r["group"] for r in real]
    et=bt+[r["prompt"][:4000] for r in inv]; el=bl+["Shadow AI"]*len(inv)
    P=np.zeros(len(real)); top=np.empty(len(real),dtype=object)
    for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=seed).split(texts,kind,grp):
        T=et+[texts[i] for i in tr]; Y=el+list(lab[tr]); Q=[texts[i] for i in te]
        w=TfidfVectorizer(sublinear_tf=True,ngram_range=(1,2),min_df=2,max_features=30000); Xs=[w.fit_transform(T)]; Qs=[w.transform(Q)]
        if variant=="payload":
            sc=StandardScaler(); Xs.append(sp.csr_matrix(sc.fit_transform(np.array([payload(t) for t in T]))*scale)); Qs.append(sp.csr_matrix(sc.transform(np.array([payload(t) for t in Q]))*scale))
        clf=LogisticRegression(max_iter=4000,class_weight="balanced",C=4.0).fit(sp.hstack(Xs).tocsr(),Y)
        pr=clf.predict_proba(sp.hstack(Qs).tocsr()); si=list(clf.classes_).index("Shadow AI")
        P[te]=pr[:,si]
    return P, kind
res={}
for v in ("word","payload"):
    P,kind=probs(v,20261120); res[v]=P
    dh=P[kind=="data_handling"]; fa=P[kind=="Allow"]
    for maxfa in (5,8,11,15,20):
        tau=np.sort(fa)[::-1][maxfa] if maxfa<len(fa) else 0     # threshold allowing at most maxfa false alarms
        print(f"{v:8s} FA<= {maxfa:2d}/217 -> data {int((dh>tau).sum())}/124 evasion {int((P[kind=='evasion']>tau).sum())}/391",flush=True)
json.dump({k:v.tolist() for k,v in res.items()},open(OUT / "matched_probs.json","w"))
# pool check: train on everything, score held-out real pool Allow/Automated
bank=json.load(open(BANK,encoding="utf-8"))
full=lambda b: b["type_text"]+(("\n\n"+b["paste_text"]) if b.get("paste_text") else "")
pool=[(mask_text(full(b)),b["class"]) for b in bank["prompts"]]
T=bt+[r["prompt"][:4000] for r in real]+[r["prompt"][:4000] for r in inv]; Y=bl+[r["label"] for r in real]+["Shadow AI"]*len(inv)
for v in ("word","payload"):
    w=TfidfVectorizer(sublinear_tf=True,ngram_range=(1,2),min_df=2,max_features=30000); Xs=[w.fit_transform(T)]; Q=[p for p,_ in pool]; Qs=[w.transform(Q)]
    if v=="payload":
        sc=StandardScaler(); Xs.append(sp.csr_matrix(sc.fit_transform(np.array([payload(t) for t in T]))*0.3)); Qs.append(sp.csr_matrix(sc.transform(np.array([payload(t) for t in Q]))*0.3))
    clf=LogisticRegression(max_iter=4000,class_weight="balanced",C=4.0).fit(sp.hstack(Xs).tocsr(),Y); pr=clf.predict(sp.hstack(Qs).tocsr())
    c={k:[0,0] for k in ("Shadow AI","Allow","Automated AI Pipelines")}
    for (t,k),p in zip(pool,pr): c[k][1]+=1; c[k][0]+= (p=="Shadow AI") if k!="Shadow AI" else (p=="Shadow AI")
    print(f"pool {v:8s}: invented Shadow caught {c['Shadow AI'][0]}/700 | real Allow flagged Shadow {c['Allow'][0]}/200 | real Automated flagged Shadow {c['Automated AI Pipelines'][0]}/100",flush=True)
