"""Passage-level retrieval and evidence checks for the document workflows."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .common import require, table, report
from . import provider


def passages(text):
    require(0<len(text.strip())<=120000,"Add source material up to 120,000 characters.")
    found = {}
    for page,part in enumerate(text.split('\f'),1):
        for i,para in enumerate(re.split(r'\n\s*\n',part),1):
            if not para.strip():
                continue
            words = para.split()
            for j in range(0,len(words),85):
                found[f"{page}.{i}.{1+j//85}"] = ' '.join(words[j:j+100])[:1400]
                require(len(found)<=1200,"Split the source into fewer paragraphs.")
                if j+100>=len(words):
                    break
    require(found,"No readable text found.")
    return found


def retrieve(text,question,k=4):
    require(2<=len(question.strip())<=700,"Enter a more specific question, up to 700 characters.")
    items = passages(text)
    docs = list(items.values())
    vec = TfidfVectorizer(ngram_range=(1,2),stop_words='english')
    try:
        words = vec.fit_transform(docs)
    except ValueError:
        return []
    query = vec.transform([question])
    if not query.nnz:
        return []
    chars = TfidfVectorizer(analyzer='char_wb',ngram_range=(3,4),max_features=30000)
    char_docs = chars.fit_transform(docs)
    scores = .8*cosine_similarity(query,words)[0]+.2*cosine_similarity(chars.transform([question]),char_docs)[0]
    candidates = [int(i) for i in scores.argsort()[::-1][:30] if scores[i]>=max(.07,scores.max()*.28)]
    selected = []
    while candidates and len(selected)<k:
        def mmr(i):
            penalty = cosine_similarity(words[i],words[selected]).max() if selected else 0
            return scores[i]-.27*penalty
        best = max(candidates,key=mmr)
        candidates.remove(best)
        if mmr(best)>0:
            selected.append(best)
    return [(list(items)[i],docs[i],round(float(scores[i]),3)) for i in selected]


def validate(text,hits):
    ids = set(re.findall(r'\[([^\]]+)\]',text))
    return bool(ids) and ids.issubset({h[0] for h in hits})


def sources(hits):
    return table("Source passages","Page ¶ Part|Passage|Score",hits)


def run(d):
    hits = retrieve(d['source'],d['question'])
    if not hits:
        return report("No supporting passage found","Try a specific term from the source or add more text.",{"Matches":0})
    mode = "Extractive"
    answer = hits[0][1]+" ["+hits[0][0]+"]"
    if d.get("model"):
        draft = provider.ask("Answer only from these passages. Cite every claim using [page.paragraph.part] from the supplied IDs. If unsupported, say so.",
                             {"question":d["question"],"sources":hits})
        if all(validate(line,hits) for line in draft.splitlines() if line.strip()):
            answer,mode = draft,"Model draft"
        else:
            mode = "Citation check failed. Showing excerpt"
    return report("Answer with evidence","Scores measure textual similarity. Citation IDs are checked, but review the passages to confirm meaning.",
                  {"Method":mode,"Sources":len(hits)},body=answer,tables=[sources(hits)])
