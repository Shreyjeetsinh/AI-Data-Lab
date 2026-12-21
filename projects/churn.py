"""Linear interventional SHAP in log-odds space, with an explicit training background."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from .common import report, number, table, rows, require

keys = ['months','tickets','inactive_days','monthly_fee','annual']
bounds = [600,1000,3650,100000,1]
actions = ["Schedule onboarding", "Resolve open tickets", "Ask about usage barriers",
           "Review plan fit", "Discuss contract options"]


def sample():
    r = np.random.default_rng(32)
    X = np.column_stack([r.integers(1,60,1400), r.poisson(2,1400), r.poisson(9,1400),
                         r.integers(10,120,1400),r.binomial(1,.4,1400)])
    y = r.binomial(1,1/(1+np.exp(-(-2+X@[-.04,.38,.11,.009,-1.15]))))
    return X,y


def parse(r):
    return [number(s,0,b,i!=3) for i,(s,b) in enumerate(zip(r,bounds))]


def run(d):
    if d['training'].strip():
        data = list(rows(d['training'],','.join(keys)+',churn'))
        X = np.array([parse(r) for r in data])
        y = np.array([number(r[-1],0,1,True) for r in data])
        require(min(np.bincount(y,minlength=2))>=10,"Include at least 10 training rows for each outcome.")
        mode = "Uploaded"
    else:
        X,y = sample()
        mode = "Synthetic"
    a,b,c,e = train_test_split(X,y,test_size=.25,stratify=y,random_state=27)
    scale = StandardScaler().fit(a)
    model = LogisticRegression(max_iter=500).fit(scale.transform(a),c)
    test = model.predict_proba(scale.transform(b))[:,1]
    inputs = list(rows(d['accounts'],'id,'+','.join(keys),500))
    z = scale.transform(np.array([parse(r[1:]) for r in inputs]))
    risk = model.predict_proba(z)[:,1]
    phi = z*model.coef_[0]
    base = float(model.intercept_[0])
    ranked = risk.argsort()[::-1]
    i = ranked[0]
    return report(f"{inputs[i][0]} has the highest estimated risk",
        f"{mode} training data. Each signed contribution adds to the baseline log odds ({base:.4f}). These are model associations, not causes. Evaluation uses a stratified 25% holdout.",
        {"Highest risk":f"{risk[i]:.1%}","Holdout AUC":f"{roc_auc_score(e,test):.3f}","Brier loss":f"{brier_score_loss(e,test):.3f}","Accounts":len(risk)},
        tables=[table("Review queue","Account|Risk|Suggested follow-up",[
            [inputs[j][0],f"{risk[j]:.2%}",actions[phi[j].argmax()] if phi[j].max()>0 else "Monitor usage"] for j in ranked]),
            table("SHAP contributions","Account|Factor|Value|Log odds",[
            [inputs[j][0],keys[k],inputs[j][k+1],round(float(phi[j,k]),6)] for j in ranked for k in np.argsort(-abs(phi[j]))])],
        baseline=base,probabilities=risk.tolist())
