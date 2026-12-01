"""One-time scoring of shadow_test_v2 (round-2 rows sealed before any training): A = current recipe, B = + round-2 train."""
from p2paths import *
import numpy as np, json, math
code=open(HERE / "cv_round2.py").read().split("out={}")[0]; exec(code)
T2=[json.loads(l) for l in open(ROUND2_JSONL)]; T2=[r for r in T2 if r["verify_split"]=="shadow_test_v2"]
Q=[mask_text(r["prompt"][:4000]) for r in T2]; qk=np.array([r["kind"] for r in T2])
def wil(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return [round((c-h)/d,4),round((c+h)/d,4)]
res={}
for name,rows in (("A_current_recipe",[r for r in U if r["src"]=="r1"]),("B_plus_round2",U)):
    T=bt+inv+[r["prompt"][:4000] for r in rows]; Y=bl+["Shadow AI"]*len(inv)+[r["label"] for r in rows]
    w=TfidfVectorizer(sublinear_tf=True,ngram_range=(1,2),min_df=2,max_features=30000)
    clf=LogisticRegression(max_iter=4000,class_weight="balanced",C=4.0).fit(w.fit_transform(T),Y)
    p=clf.predict(w.transform(Q)); res[name]={}
    for k in ("data_handling","evasion","Allow","Automated AI Pipelines"):
        m=qk==k; n=int(m.sum()); kk=int((p[m]=="Shadow AI").sum()) if k!="Automated AI Pipelines" else int((p[m]==k).sum())
        res[name][k]={"k":kk,"n":n,"rate":round(kk/n,4),"ci95":wil(kk,n)}
    print(name,{k:f'{v["k"]}/{v["n"]} ({v["rate"]*100:.1f}%)' for k,v in res[name].items()},flush=True)
json.dump(res,open(OUT / "test_v2_results.json","w"),indent=1)
