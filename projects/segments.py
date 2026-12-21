"""Segment purchase histories with log-scaled RFM features."""
from collections import defaultdict
from datetime import date
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from .common import rows, table, report, require, number


def run(d):
    history = defaultdict(list)
    for user,day,amount in rows(d['orders'],'customer,date,amount'):
        history[user].append((date.fromisoformat(day),number(amount,.01)))
    cutoff = max(t for orders in history.values() for t,_ in orders)
    ids = list(history)
    X = np.array([[(cutoff-max(t for t,_ in h)).days,len(h),sum(v for _,v in h)] for h in history.values()])
    z = StandardScaler().fit_transform(np.log1p(X))
    maxk = min(6,len(z)-1,len(np.unique(z,axis=0)))
    require(maxk>=2,"Add at least three customers with differing purchase patterns.")
    choice = number(d['groups'],0,maxk,True)
    require(choice!=1,"Choose auto (0) or at least two groups.")
    results = []
    for k in [choice] if choice else range(2,maxk+1):
        labels = KMeans(n_clusters=k,n_init=8,random_state=9).fit_predict(z)
        score = silhouette_score(z,labels,sample_size=min(len(z),1000),random_state=42) if len(z)<=1000 else float('nan')
        if len(z)>1000:
            idx = np.unique(np.r_[np.random.default_rng(1).choice(len(z),900,replace=False),
                                  [np.where(labels==i)[0][0] for i in range(k)]])
            score = silhouette_score(z[idx],labels[idx])
        results.append((float(score),k,labels))
    score,k,labels = max(results,key=lambda r:r[0])
    total = X[:,2].sum()
    summary,full = [],[]
    for rank,i in enumerate(sorted(range(k),key=lambda j:-X[labels==j,2].sum()),1):
        mask = labels==i
        rec,freq,value = X[mask].mean(axis=0)
        older = rec>np.median(X[:,0])
        loyal = freq>np.median(X[:,1])
        name = f"{rank} · "+("Lapsed regulars" if loyal else "Dormant") if older else f"{rank} · "+("Regulars" if loyal else "Recent buyers")
        action = ("Win back" if older else "Reward loyalty") if loyal else ("Check interest" if older else "Invite a second order")
        summary.append([name,int(mask.sum()),round(rec,1),round(freq,1),round(value,2),f"{X[mask,2].sum()/total:.1%}",action])
        full.extend([[ids[j],name,int(X[j,0]),int(X[j,1]),round(float(X[j,2]),2)] for j in np.where(mask)[0]])
    return report(f"Top revenue group · {summary[0][0]}",
        f"Recency is measured from {cutoff}. Each row represents one positive order. K-means uses standardized log recency, frequency and spend. Auto selects by silhouette.",
        {"Customers":len(ids),"Revenue":f"{total:,.2f}","Groups":k,"Silhouette":f"{score:.3f}"},
        tables=[table("Segment profiles","Group|Buyers|Days|Orders|Avg spend|Share|Action",summary),
                table("Customer assignments","Customer|Group|Days|Orders|Spend",full)])
