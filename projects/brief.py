"""A bounded plan, gather, draft and review workflow."""
import re
from .common import require, table, report
from .library import retrieve, validate, sources
from . import provider


def plan(goal,model):
    if model:
        text = provider.ask("Write up to three short search questions for the objective. One per line, without commentary.",goal)
        return [s[:300] for s in text.splitlines() if len(s.strip())>=3][:3]
    return [s.strip() for s in re.split(r'[?;\n]',goal) if len(s.strip())>=3][:3] or [goal]


def research(queries,text):
    hits,misses = {},[]
    for q in queries:
        found = retrieve(text,q,2)
        if not found:
            misses.append(q)
        hits.update({h[0]:h for h in found})
    return list(hits.values()),misses


def write(goal,hits,model,feedback=""):
    if model:
        return provider.ask("Write a short evidence brief. Each nonempty line must include an exact source ID in brackets, e.g. [1.2.1]. No headings. Use only supplied facts.",
                            dict(goal=goal,sources=hits,feedback=feedback))
    return '\n'.join(f"{text} [{key}]" for key,text,_ in hits)


def review(draft,hits):
    if not draft or not all(validate(s,hits) for s in draft.splitlines() if s.strip()):
        return "Use only supplied citation IDs and cite every line."
    facts = ' '.join(h[1] for h in hits)
    def numbers(s):
        return set(re.findall(r'\d+(?:\.\d+)?%?',s))
    if numbers(re.sub(r'\[[^\]]+\]','',draft))-numbers(facts):
        return "Remove unsupported numbers."
    return ""


def run(d):
    goal = d['goal']
    require(3<=len(goal.strip())<=600,"Write a goal in 3 to 600 characters.")
    model = bool(d.get('model'))
    tasks = plan(goal,model) or [goal]
    hits,missing = research(tasks,d["source"])
    trace = [["Planner"," • ".join(tasks)],["Researcher",f"{len(hits)} passages from supplied material"]]
    if not hits:
        return report("Evidence needed","No matching source material. Add relevant notes or change the goal.",
                      {"Matched":0},tables=[table("Activity","Role|Output",trace)])
    feedback = ""
    for attempt in range(2):
        draft = write(goal,hits,model,feedback)
        feedback = review(draft,hits)
        trace.extend([["Writer",f"Draft {attempt+1}"],["Reviewer",feedback or "Source IDs and number checks passed"]])
        if not feedback:
            break
    if feedback:
        draft = write(goal,hits,False)
        trace.append(["Writer","Returned source excerpts after review failed."])
    return report("Research brief","Review checks citation IDs and numbers, not the truth of every claim. Search covers only the supplied sources.",
        {"Passages":len(hits),"Unmatched queries":len(missing),"Mode":"Model" if model and not feedback else "Extractive"},
        body=draft+("\n\nNeeds evidence\n"+"\n".join(missing) if missing else ""),
        tables=[table("Activity","Role|Output",trace),sources(hits)])
