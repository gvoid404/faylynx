from p2paths import *
import numpy as np, json
code=open(HERE / "cv_round2.py").read().split("out={}")[0]
exec(code)
seed=20261125; P={"A":np.zeros(len(U)),"B":np.zeros(len(U))}
for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=seed).split(texts,[f"{s}|{k}" for s,k in zip(src,kind)],grp):
    Q=[texts[i] for i in te]
    for name,keep in (("A",[i for i in tr if U[i]["src"]=="r1"]),("B",list(tr))):
        T=bt+inv+[texts[i] for i in keep]; Y=bl+["Shadow AI"]*len(inv)+list(lab[keep])
        w=TfidfVectorizer(sublinear_tf=True,ngram_range=(1,2),min_df=2,max_features=30000)
        clf=LogisticRegression(max_iter=4000,class_weight="balanced",C=4.0).fit(w.fit_transform(T),Y)
        P[name][te]=clf.predict_proba(w.transform(Q))[:,list(clf.classes_).index("Shadow AI")]
S=np.array([r["src"] for r in U]); allow=kind=="Allow"; n_allow=int(allow.sum())
for maxfa in (30,45,60,80):
    line=[]
    for name in ("A","B"):
        tau=np.sort(P[name][allow])[::-1][maxfa]
        d1=int((P[name][(kind=="data_handling")&(S=="r1")]>tau).sum()); d2=int((P[name][(kind=="data_handling")&(S=="r2")]>tau).sum())
        ev=int((P[name][kind=="evasion"]>tau).sum())
        line.append(f"{name}: data r1 {d1}/124 r2 {d2}/267 evasion {ev}/662")
    print(f"look-alike Allow flagged <= {maxfa}/{n_allow}: "+" | ".join(line),flush=True)
