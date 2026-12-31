"""Local creative-review tools derived from the MIT OpusJake skills.
No remote calls, publishing, scraping or predictions of audience growth.
"""
from __future__ import annotations
import json, re
from pathlib import Path
try:
    from studio.vendor.opusjake import hookscore, detect
except ImportError:  # optional third-party text heuristics, not in every copy
    hookscore = detect = None

ROOT=Path(__file__).parent/"vendor"/"opusjake"
UPSTREAM="https://github.com/Jakeschincariol/instagram-agent-skill"
REVISION="d03c56bb598be770c60b201f94237e5d1a4268a6"
def check_hook(hook):
    if hookscore is None:return {"score":None,"verdict":"unavailable","checks":{},"flags":[]}
    checks, score, verdict, flags=hookscore.run(hook)
    return {"score":round(score,1),"verdict":verdict,"checks":{k:{"score":round(v[0],1),"detail":v[1]} for k,v in checks.items()},"flags":flags}
def review_story(scenes):
    if detect is None:return {"source":UPSTREAM,"revision":REVISION,"available":False,"note":"OpusJake text heuristics are not installed; only structural checks ran."}
    hook=scenes[0]["narration"].strip()
    first=re.split(r'(?<=[.!?])\s+',hook,maxsplit=1)[0]
    narration=" ".join(s["narration"] for s in scenes)
    lex=json.loads((ROOT/"slop.json").read_text(encoding="utf-8"))
    checks,score,verdict=detect.run(narration,lex)
    return {"source":UPSTREAM,"revision":REVISION,"hook":check_hook(first),"style":{"score":round(score,1),"verdict":verdict,"checks":{k:{"score":round(v[0],1),"detail":v[1]} for k,v in checks.items()}},
        "note":"Advisory text heuristics, not a virality prediction or a judgement of authorship. Third-person deadpan comedy and visual hooks may appropriately score lower; human approval remains essential."}
def rank_references(rows):
    """Rank only measured, same-platform/account comparison windows supplied by the owner."""
    if not isinstance(rows,list) or len(rows)>100:raise ValueError("Provide up to 100 observation rows.")
    ranked=[]
    for r in rows:
        if not isinstance(r,dict):raise ValueError("Invalid observation.")
        views,median=r.get("views"),r.get("median")
        if type(views) is not int or views<0 or type(median) is not int or median<=0:raise ValueError("Each reference needs observed views and a positive recent account median.")
        account=str(r.get("account") or "").strip()
        if not account:raise ValueError("Each observation needs the account name.")
        ranked.append({"account":account[:100],"views":views,"median":median,"multiple":round(views/median,3),"source":str(r.get("source") or "")[:300]})
    return {"ranked":sorted(ranked,key=lambda x:-x["multiple"]),"note":"User-supplied observed values, not independently verified; compare equivalent publication ages and platforms. Missing metrics cannot be ranked."}
