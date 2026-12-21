"""Item affinities from browsing and product descriptions, with a held-out last event."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .common import number, rows, require, table, report


def run(d):
    catalog = list(rows(d['catalog'],'item,description',400))
    ids = [r[0] for r in catalog]
    require(len(ids)==len(set(ids)) and len(ids)>1,"Use unique item names and at least two items.")
    pos = {x:i for i,x in enumerate(ids)}
    history = {}
    for person,item in rows(d['events'],'shopper,item',3000):
        require(item in pos, f"Missing from catalogue: {item}")
        history.setdefault(person,[]).append(pos[item])
    weight = number(d['weight'],0,100)/100
    diversity = number(d['diversity'],0,100)/100
    content = cosine_similarity(TfidfVectorizer(analyzer='char_wb',ngram_range=(3,4)).fit_transform([r[1] for r in catalog]))
    def signals(omit):
        features = np.zeros((len(history),len(ids)))
        for i,h in enumerate(history.values()):
            for j in (h[:-1] if omit and len(h)>1 else h):
                features[i,j] += 1
        return cosine_similarity(features.T),features.sum(0)/features.sum()
    def rank(h,signals,w):
        cf,pop = signals
        candidates = sorted(set(range(len(ids)))-set(h))
        c = content[h].mean(0) if h else pop
        f = cf[h].mean(0) if h else pop
        blend = w*f+(1-w)*c
        picks = []
        while candidates and len(picks)<5:
            def score(i):
                return (blend[i]-diversity*max((content[i,j] for j in picks),default=0),pop[i])
            best = max(candidates,key=score)
            candidates.remove(best)
            picks.append(best)
        return picks,c,f,blend
    h = history.get(d['shopper'].strip(),[])
    picks,c,f,s = rank(h,signals(False),weight)
    require(picks,"This shopper has seen the entire catalogue. Try a different shopper.")
    train = signals(True)
    eligible = [v for v in history.values() if len(v)>1 and v[-1] not in v[:-1]][:300]
    checks = []
    for name,w in [('Description',0),('Browsing',1),('Blend',weight)]:
        lists = [rank(v[:-1],train,w)[0] for v in eligible]
        ranks = [a.index(v[-1])+1 if v[-1] in a else 0 for a,v in zip(lists,eligible)]
        if ranks:
            checks.append([name, f"{np.mean(np.array(ranks)>0):.1%}",f"{np.mean([1/x if x else 0 for x in ranks]):.3f}"])
    return report("Suggestions for "+d['shopper'] if h else "Popular items for a new shopper",
        "Already viewed items are excluded. The diversity penalty changes rank, not the displayed blend. Validation hides the final event per shopper and scores unseen targets only.",
        {"Catalogue":len(ids),"Viewed":len(set(h)),"Validation users":len(eligible),"Mode":"Hybrid" if h else "Popularity"},
        tables=[table("Ranked selection","Item|Description|Browsing|Blend",[[ids[i],round(float(c[i]),3),round(float(f[i]),3),round(float(s[i]),3)] for i in picks]),
                table("Last-event validation","Model|Hit rate @5|MRR @5",checks)])
