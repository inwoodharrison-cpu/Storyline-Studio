"""Rule-story format: immutable typed shot plans, owner approval, real writer receipts.
No external posting, paid models, or untrusted code execution.
"""
from __future__ import annotations
import hashlib, json, math, re, secrets, time
from studio.engine import WorkflowError

CAST={"ears":"big-ears","ginger":"ginger-man","wide":"wide-head","pine":"pineapple-man","grandad":"tiny-grandad"}
KINDS=set("living kitchen classroom bedroom hallway hospital shop office cafeteria hall dark suburb street square park hill forest school beach space sky".split())
CAMS=set("aerial close face medium two group ots low top wide insert sign".split())
ACTS=set("idle talk wave point cheer shrug facepalm cry laugh jump walk run think scared clap dance nod no fall sit hold give hug stomp flex bow knock look peek scream sleep carry type eat throw grab shiver float holdside lie climb pull shout squeeze catch hips crossed rub fistpump headhold openarms pointup handsup fists droop chin wring".split())
FACES=set("neutral smile happy grin laugh smirk sad cry angry mad shock scared worried love cool sleep dead evil determined bored cute tongue proud nervous confused yell thrilled shook".split())
THINGS=set("card sign note phone cake balloon money moneypile coin burger pizza book key gift box clock trophy glove crown bag tissues ball flower heart star umbrella bucket cup machine door car letter bell hammer apple icecream egg potion mirror bottle candle tv computer camera rocket bed chair dog cat bird fish tree house bus hand eye water food rope watertower mailbox cookies earth plate phones doorway fridge".split())
TRAITS={"size":(.3,4),"float":(0,8)}
OPENER="Right, get this."
KEY=re.compile(r"^[a-z][a-z0-9_]{0,23}$")
COLOR=re.compile(r"^#[0-9a-fA-F]{6}$")
ROUGH_WORDS=re.compile(r"\b(fuck\w*|shit\w*|cunt\w*|bitch\w*|wank\w*|piss\w*)\b",re.I)

def fail(msg): raise WorkflowError("World Story: "+msg)
def txt(value,limit=200):
    if not isinstance(value,str) or not value.strip() or len(value)>limit: fail("invalid text")
    return " ".join(value.split())
def number(value,low,high):
    if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high:fail("number out of range")
    return value
def words(s):return re.findall(r"[a-z0-9']+",s.lower())
def color(v):
    if not isinstance(v,str) or not COLOR.fullmatch(v):fail("invalid colour")
    return v
def name(v, choices, field):
    if not isinstance(v,str) or v not in choices:fail("unsupported "+field)
    return v
def point(v):
    if not isinstance(v,list) or len(v)!=2:fail("position must have two coordinates")
    return [number(x,-9,9) for x in v]
def thing(v, *, position=False):
    if isinstance(v,str): return name(v,THINGS,"prop")
    if not isinstance(v,dict):fail("prop must be a name or object")
    out={"thing":name(v.get("thing"),THINGS,"prop")}
    for k in ("text","ink","color","bg","scale","at","y","ry","fall","spin"):
        if k not in v:continue
        x=v[k]
        if k=="text":out[k]=txt(x,80)
        elif k in ("color","ink","bg"):out[k]=color(x)
        elif k=="at" and position:out[k]=point(x)
        elif k in ("fall","spin") and isinstance(x,bool):out[k]=x
        elif k=="scale":out[k]=number(x,.25,4)
        elif k=="y":out[k]=number(x,0,9)
        elif k=="ry":out[k]=number(x,-180,180)
    return out

def validate(plan, *, min_words=105, min_shots=20):
    if not isinstance(plan,dict):fail("plan must be an object")
    if len(json.dumps(plan,ensure_ascii=False))>100_000:fail("plan is too large")
    title=txt(plan.get("title"),140)
    places=plan.get("places")
    if not isinstance(places,dict) or not 2<=len(places)<=4:fail("use two to four story locations")
    clean_places={}
    for key,p in places.items():
        if not isinstance(key,str) or not KEY.fullmatch(key) or not isinstance(p,dict):fail("invalid place")
        q={"kind":name(p.get("kind"),KINDS,"place kind"),"extras":number(p.get("extras",0),0,5)}
        if type(q["extras"]) is not int:fail("extras must be a whole number")
        if "time" in p:q["time"]=name(p["time"],{"day","night","dusk","fog"},"time")
        for k in ("name","banner","board"):
            if k in p:q[k]=txt(p[k],80)
        if "shops" in p:
            if not isinstance(p["shops"],list) or len(p["shops"])>6:fail("too many shops")
            q["shops"]=[txt(z,30) for z in p["shops"]]
        clean_places[key]=q
    raw=plan.get("lines")
    if not isinstance(raw,list) or not 10<=len(raw)<=20:fail("write 10–20 short spoken lines")
    out=[]; used=set(); count=0; shot_n=0; close_n=0; insert_n=0
    for row in raw:
        if not isinstance(row,dict):fail("invalid line")
        say=txt(row.get("say"),220)
        if ROUGH_WORDS.search(say):fail("keep the new format clean for now")
        ws=words(say); count+=len(say.split())
        shots=row.get("shots")
        if not isinstance(shots,list) or not 1<=len(shots)<=4:fail("each line needs 1–4 concrete visual shots")
        resolved=[]; cursor=-1
        for idx,sh in enumerate(shots):
            if not isinstance(sh,dict):fail("invalid shot")
            who=sh.get("who")
            if isinstance(who,str):who=[who]
            if not isinstance(who,list) or not 1<=len(who)<=3 or any(not isinstance(w,str) for w in who) or len(set(who))!=len(who):fail("one to three cast members per shot")
            q={"who":[name(w,CAST,"character") for w in who],"cam":name(sh.get("cam"),CAMS,"camera"),"place":name(sh.get("place"),clean_places,"place")}
            used.add(q["place"]); shot_n+=1
            close_n+=q["cam"] in ("close","face","low"); insert_n+=q["cam"] in ("insert","sign")
            if "on" in sh:
                a=sh["on"]
                # exact narration word index is the portable frame-cut contract.
                if type(a) is int:
                    if not 0<=a<len(say.split()):fail("shot word index outside the line")
                    offset=a
                elif isinstance(a,str):
                    cleaned=lambda z:re.sub(r"[^a-z0-9$%']","",z.casefold())
                    hay=[cleaned(w) for w in say.split()]
                    try: offset=next(i for i,w in enumerate(hay) if i>cursor and w==cleaned(a))
                    except StopIteration:fail("shot cut word is not present after the prior shot")
                else:fail("invalid cut word")
                if offset<=cursor:fail("shot cuts must move forward")
                q["on"]=offset;cursor=offset
            elif idx:fail("every subsequent shot needs a word cut")
            else:cursor=0
            # First shot starts on the line, not later in it.
            if idx==0 and q.get("on",0)!=0:fail("first shot must start on first word")
            q["do"]=name(sh.get("do","idle"),ACTS,"action")
            q["face"]=name(sh.get("face","neutral"),FACES,"expression")
            if "acts" in sh:
                if not isinstance(sh["acts"],dict):fail("invalid actor actions")
                q["acts"]={name(k,who,"actor"):name(v,ACTS,"action") for k,v in sh["acts"].items()}
            if "thing" in sh:q["thing"]=thing(sh["thing"])
            if "hold" in sh:q["hold"]=thing(sh["hold"])
            if "has" in sh:
                if not isinstance(sh["has"],list) or len(sh["has"])>4:fail("at most four nearby props per shot")
                q["has"]=[thing(v,position=True) for v in sh["has"]]
            if q["cam"]=="insert" and "thing" not in q:fail("insert needs its actual object")
            if q["cam"]=="sign":q["sign"]=txt(sh.get("sign"),70)
            if "label" in sh:q["label"]=txt(sh["label"],28)
            if "labelColor" in sh:q["labelColor"]=color(sh["labelColor"])
            if "set" in sh:
                if not isinstance(sh["set"],dict):fail("invalid trait change")
                q["set"]={}
                for k,ds in sh["set"].items():
                    name(k,CAST,"character")
                    if not isinstance(ds,dict) or not ds or any(t not in TRAITS for t in ds):fail("unsupported trait change")
                    q["set"][k]={t:number(v,*TRAITS[t]) for t,v in ds.items()}
            for key,lo,hi in (("frame",.65,1.65),("orbit",-45,45),("over",.15,3)):
                if key in sh:q[key]=number(sh[key],lo,hi)
            if "turn" in sh:
                if not isinstance(sh["turn"],dict):fail("invalid turn")
                q["turn"]={name(k,who,"actor"):number(v,-80,80) for k,v in sh["turn"].items()}
            if "pos" in sh:
                if not isinstance(sh["pos"],dict):fail("invalid positions")
                q["pos"]={name(k,who,"actor"):point(v) for k,v in sh["pos"].items()}
            if "fx" in sh:q["fx"]=name(sh["fx"],{"poof","confetti","hearts","wind","rain","zoom"},"effect")
            if "sfx" in sh:
                if q["cam"] in ("insert","sign") or q["do"] in ("idle","talk","think","look","sleep"):fail("sound effects require an actual physical action, not a cut or caption")
                q["sfx"]=name(sh["sfx"],{"shake"},"sound")
            if "sfx" in q:q["sfxAt"]=number(sh.get("sfxAt",.3),.15,1.5)
            # Never accept code, URLs, filenames, hidden instructions, arbitrary model paths or music.
            resolved.append(q)
        out.append({"say":say,"pause":number(row.get("pause",.12),.06,.3),"shots":resolved})
    if not min_words<=count<=180:fail(f"narration must contain {min_words}–180 words")
    if not out[0]["say"].casefold().startswith(OPENER.casefold()):fail("use our own opening line: "+OPENER)
    if shot_n<min_shots or shot_n>60 or len(used)<2:fail("need varied word-timed shots across at least two locations")
    if close_n<shot_n*.25 or insert_n<shot_n*.10:fail("include reaction close-ups and visible object inserts")
    keys=plan.get("keys",[])
    if not isinstance(keys,list) or len(keys)>35:fail("invalid highlighted words")
    keys=[txt(k,24) for k in keys]
    return {"title":title,"narrator":"narrator","music":"none","captionWords":1,"keys":keys,
            "voice":{"provider":"free","free":"en-GB-RyanNeural","rate":"-3%"},
            "cast":{k:{"existing":v,"kind":("tall" if k=="ginger" else "kid" if k in ("wide","grandad") else "adult")} for k,v in CAST.items()},
            "places":clean_places,"lines":out}

def plan_for(episode):
    for field in ("storyboard","creator_storyboard"):
        board=episode.get(field) or {}
        if isinstance(board,str):
            try:board=json.loads(board)
            except (ValueError,TypeError):board={}
        if isinstance(board,dict) and isinstance(board.get("world_plan"),dict):return board["world_plan"]
    return None

def digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def scenes(plan):
    """Map the new renderer's detailed lines into the existing six readable script sections."""
    lines=plan["lines"]; groups=6; labels=("Rule","First proof","Second proof","Exception","Escalation","Payoff")
    kinds=("intro","object","reaction","inspection","escalation","resolution")
    out=[]
    for i in range(groups):
        cohort=lines[i*len(lines)//groups:(i+1)*len(lines)//groups]
        narr=" ".join(r["say"] for r in cohort)
        seconds=max(2,math.ceil(len(narr.split())/3))
        if seconds>18:fail("one story section is too long")
        visual="; ".join(f"{s['who'][0]} · {s['place']} · {s['cam']} · {s['do']}" for r in cohort for s in r["shots"])[:790]
        out.append({"title":labels[i],"narration":narr,"visual":visual,"seconds":seconds,"scene_type":kinds[i],
                    "location":"station","character":"auto","action":"idle","props":[]})
    if sum(s["seconds"] for s in out)>60:fail("planned narration exceeds 60 seconds at target pace")
    return out

def prompt(recent):
    return f"""You are Storyline's writer, director and storyboard artist, producing a wholly original funny vertical 45–60 second short.
Start the FIRST line exactly: {OPENER} Then state one weird visual rule; show a number and real consequence. Show three distinct examples with named recurring cast, narrator as exception, a meaningful disruption, escalation, a one-line twist/callback. Talk naturally like a British mate, clean for now. NEVER copy people, jokes, openers, dialogue or copyrighted characters. Use exact cast keys: {json.dumps(CAST)}. No narrator on screen needed.
Write 12–18 lines, 125–170 words total; no line >220 characters. Each line 1–3 specific shots, at least 22 shots total, roughly 45% close/face, 25% insert/sign, 20% people together, 10% wide. Shot on = integer zero-based word index in that line, first starts at 0, others strictly increasing. Opening shows the actual rule happening. Each named object and action on the spoken word. Use 2–4 authored places. Use visible body trait changes where meaningful, no unsupported props.
Allowed place kinds: {', '.join(sorted(KINDS))}.
Allowed cameras: {', '.join(sorted(CAMS))}; actions: {', '.join(sorted(ACTS))}; expressions: {', '.join(sorted(FACES))}.
Allowed props: {', '.join(sorted(THINGS))}. Prop is a string or {{ "thing":"card", "text":"...", "scale":1 }}. For insert use thing; for holding use hold; for nearby use has:[{{"thing":"chair","at":[1,0]}}]. Character traits set on shot: {{ "ears":{{"size":2,"float":2}} }}. A sign shot needs sign. Literal visual change during shot, not just labels. No guns, graphic or unsafe content, no copied jokes. No background music, no effects on cuts or captions. Soft bonk only if actually appropriate.
Do not repeat these recent stories: {json.dumps(recent[-15:],ensure_ascii=False)}
Return ONLY JSON: {{"title":"...","keys":["word"],"places":{{"home":{{"kind":"kitchen"}},"street":{{"kind":"street"}}}},"lines":[{{"say":"Right, get this. ...","shots":[{{"on":0,"who":["ears"],"cam":"medium","place":"home","do":"point","face":"shock"}},{{"on":5,"who":["ears"],"cam":"insert","place":"home","thing":"cup"}}]}}]}}. No code."""

def creative_review(ask,plan):
    reply=ask("You are Quinn, separate Storyline script reviewer. Judge the actual JSON silently. Reject unclear rules, unmotivated escalation, unsupported visual claims, copied jokes, missing consequences or a weak callback. Scores are internal creative assessments, never audience metrics. Return JSON with coherence, visual_coverage and payoff (integers 0-10), and reason (short plain words). Story: "+json.dumps(plan,ensure_ascii=False))
    return review_receipt(reply)

def review_receipt(reply):
    if not isinstance(reply,dict):fail("creative reviewer returned no score")
    scores={k:number(reply.get(k),0,10) for k in ("coherence","visual_coverage","payoff")}
    return {**scores,"reason":txt(reply.get("reason"),240),"passed":min(scores.values())>=7}

def generate(ask,recent,review_ask=None):
    last=None
    for _ in range(3):
        response=ask(prompt(recent)+("\nPrevious response failed validation: "+str(last) if last else ""))
        try:
            p=validate(response);scenes(p)
            if p["title"].casefold() in {str(r.get("title","")).casefold() for r in recent}:fail("duplicate title")
            if review_ask:
                p["writer_review"]=creative_review(review_ask,p)
                if not p["writer_review"]["passed"]:fail("creative reviewer: "+p["writer_review"]["reason"])
            return p
        except WorkflowError as e:last=e
    raise last or WorkflowError("World Story writer did not generate a valid plan.")

def generate_revision(ask,revision,review_ask=None):
    original=revision["plan"];targets=revision.get("targets",[])
    touched={t["line"] for t in targets}
    last=None
    for _ in range(3):
        request = ("Revise the existing World Story. Keep the original premise, cast and ending except as requested. "
                   "For marked frames edit ONLY the indicated zero-based lines, keeping all others unchanged. Return the entire JSON. "
                   "Owner request: "+revision["instruction"]+" Exact shot targets: "+json.dumps(targets)+
                   " Original plan: "+json.dumps(original,ensure_ascii=False))
        result=ask(prompt([])+request+(f" Fix validation: {last}" if last else ""))
        try:
            plan=validate(result);scenes(plan)
            if touched and (len(plan["lines"])!=len(original["lines"]) or any(a!=b for i,(a,b) in enumerate(zip(original["lines"],plan["lines"])) if i not in touched)):fail("untouched lines changed")
            if digest(plan)==digest(original):fail("no real change returned")
            if review_ask:
                plan["writer_review"]=creative_review(review_ask,plan)
                if not plan["writer_review"]["passed"]:fail("creative reviewer: "+plan["writer_review"]["reason"])
            return plan
        except WorkflowError as exc:last=exc
    raise last

def eligible(store,style):
    if any(j.get("status")=="running" for j in store.render_job_state().values()):return None
    with store.connect() as c:
        failed=dict(c.execute("SELECT episode_id,COUNT(*) FROM render_job_attempts WHERE status='failed' GROUP BY episode_id"))
    candidates=[e["id"] for e in store.state()["episodes"] if plan_for(e) and e.get("render_handoff") and not e.get("render") and not e.get("approval") and not style.needs_ok(e) and failed.get(e["id"],0)<2]
    return min(candidates,default=None)

class Pipeline:
    """Durable writer lease. A retry cannot duplicate an episode; no owner data deleted."""
    def __init__(self,store,style):
        self.store,self.style=store,style
        with store.connect(True) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS world_writer_jobs(token TEXT PRIMARY KEY, issued REAL NOT NULL, state TEXT NOT NULL, episode_id INTEGER, error TEXT)""")
            columns={r["name"] for r in c.execute("PRAGMA table_info(world_writer_jobs)")}
            for key,kind in (("source_id","INTEGER"),("instruction","TEXT"),("targets","TEXT"),("note_ids","TEXT")):
                if key not in columns:c.execute(f"ALTER TABLE world_writer_jobs ADD COLUMN {key} {kind}")
            c.execute("""CREATE TABLE IF NOT EXISTS world_worker(id INTEGER PRIMARY KEY CHECK(id=1), seen REAL NOT NULL, writer INTEGER NOT NULL, renderer INTEGER NOT NULL)""")
    def heartbeat(self,writer,renderer):
        with self.store.connect(True) as c:
            c.execute("INSERT INTO world_worker VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET seen=excluded.seen,writer=excluded.writer,renderer=excluded.renderer",(time.time(),int(writer is True),int(renderer is True)))
    def _render_present(self,r):
        try:
            p=(self.store.render_root/r["path"]).resolve()
            return p.is_relative_to(self.store.render_root) and p.is_file() and p.stat().st_size==r["bytes"]
        except (OSError,TypeError,KeyError,ValueError):return False
    def status(self):
        with self.store.connect() as c:
            w=c.execute("SELECT * FROM world_worker WHERE id=1").fetchone()
        online=bool(w and time.time()-w["seen"]<180); writer=bool(online and w["writer"]); renderer=bool(online and w["renderer"])
        e=[x for x in self.store.state()["episodes"] if plan_for(x)]
        jobs=self.store.render_job_state(); recent=[]; queued=waiting=running=done=0
        for ep in e:
            p=plan_for(ep); approved=not self.style.needs_ok(ep); job=jobs.get(str(ep["id"]),{}); r=ep.get("render")
            if r: status="complete";done+=1
            elif job.get("status")=="running":status="rendering";running+=1
            elif job.get("status")=="failed":status="failed"
            elif not approved:status="awaiting_approval";waiting+=1
            else:status="queued";queued+=1
            recent.append({"episode_id":ep["id"],"title":ep["title"],"status":status,"shots":sum(len(l["shots"]) for l in p["lines"]),"words":sum(len(l["say"].split()) for l in p["lines"]),"render_available":bool(r and self._render_present(r)),"script_approved":approved})
        enabled=self.style.read().get("world_story_enabled",False)
        blockers=[]
        if not enabled:blockers.append("World Story generation is paused; clay videos remain available.")
        if not online:blockers.append("Start the updated PC worker; no worker is currently reporting.")
        elif not writer:blockers.append("Install or start a local Ollama writing model.")
        if online and not renderer:blockers.append("Set up the free browser renderer and voice dependencies on the PC.")
        return {"enabled":enabled,"format":"world" if enabled else "clay","ready":bool(enabled and writer and renderer),"worker":{"online":online,"writer":writer,"renderer":renderer},"queued_scripts":queued,"awaiting_approval":waiting,"in_render":running,"completed":done,"blockers":blockers,"target":{"min":5,"max":10},"recent":list(reversed(recent))[:15]}
    def request_revision(self,episode_id,instruction,*,moments=None,note_ids=None):
        ep=self.store.get_episode(episode_id);plan=plan_for(ep)
        if not plan:fail("not a World Story episode")
        if (ep.get("approval") or {}).get("decision")=="approved":fail("approved versions are immutable")
        instruction=txt(instruction,1200)
        timings=((ep.get("render") or {}).get("metadata") or {}).get("renderer",{}).get("shot_timing",[])
        targets=[]
        for moment in moments or []:
            number(moment,0,180)
            # The renderer receipt records line indices as one-based. A note can identify the exact shot.
            shot=next((x for x in timings if float(x["start"])<=moment<float(x["end"])),None)
            if not shot:fail("this frame has no verified shot timing; ask for a whole-script revision instead")
            line=int(shot["line"])-1
            if not 0<=line<len(plan["lines"]):fail("shot receipt does not match the script")
            targets.append({"line":line,"shot":int(shot.get("idx",0)),"at":round(moment,3)})
        with self.store.connect(True) as c:
            if c.execute("SELECT 1 FROM world_writer_jobs WHERE source_id=? AND state IN ('requested','claimed')",(episode_id,)).fetchone():
                fail("a revision is already queued for this version")
            token=secrets.token_hex(16)
            c.execute("INSERT INTO world_writer_jobs(token,issued,state,source_id,instruction,targets,note_ids) VALUES(?,?,'requested',?,?,?,?)",
                      (token,time.time(),episode_id,instruction,json.dumps(targets),json.dumps(note_ids or [])))
        self.store.log("owner","world_story_edit","complete",instruction[:250],episode_id)
        return token
    def claim(self,writer,renderer):
        self.heartbeat(writer,renderer)
        if not (writer is True and renderer is True):return None
        now=time.time()
        with self.store.connect(True) as c:
            # A lost worker can reclaim the same revision rather than lose owner changes.
            c.execute("UPDATE world_writer_jobs SET state='requested' WHERE state='claimed' AND source_id IS NOT NULL AND issued<?",(now-1200,))
            active=c.execute("SELECT 1 FROM world_writer_jobs WHERE state='claimed' AND issued>=? LIMIT 1",(now-1200,)).fetchone()
            revision=None if active else c.execute("SELECT * FROM world_writer_jobs WHERE state='requested' ORDER BY issued LIMIT 1").fetchone()
            if revision:c.execute("UPDATE world_writer_jobs SET state='claimed',issued=? WHERE token=?",(now,revision["token"]))
        if active:return None
        if revision:
            source=self.store.get_episode(revision["source_id"])
            return {"token":revision["token"],"revision":{"plan":plan_for(source),"instruction":revision["instruction"],"targets":json.loads(revision["targets"] or "[]")}}
        if not self.style.read().get("world_story_enabled"):return None
        episodes=self.store.state()["episodes"]; existing=[e for e in episodes if plan_for(e)]
        if sum(not e.get("render") and not e.get("approval") for e in existing)>=10:return None
        if sum(bool(e.get("render")) and not e.get("approval") for e in existing)>=10:return None
        now=time.time()
        with self.store.connect(True) as c:
            c.execute("UPDATE world_writer_jobs SET state='expired' WHERE state='claimed' AND issued<?",(now-1200,))
            if c.execute("SELECT 1 FROM world_writer_jobs WHERE state='claimed' OR (state='failed' AND issued>?) LIMIT 1",(now-90,)).fetchone():return None
            token=secrets.token_hex(16);c.execute("INSERT INTO world_writer_jobs(token,issued,state) VALUES(?,?,'claimed')",(token,now))
        return {"token":token,"recent":[{"title":e["title"],"premise":e["premise"]} for e in episodes][-20:]}
    def submit(self,token,payload):
        if not isinstance(token,str) or not re.fullmatch(r"[a-f0-9]{32}",token):fail("invalid writer receipt")
        with self.store.connect() as c:job=c.execute("SELECT * FROM world_writer_jobs WHERE token=?",(token,)).fetchone()
        if not job:fail("unknown writer receipt")
        if job["state"]=="complete":return {"episode_id":job["episode_id"],"status":"complete"}
        if job["state"]!="claimed" or time.time()-job["issued"]>1200:fail("writer lease expired")
        if not job["source_id"] and not self.style.read().get("world_story_enabled"):fail("World Story generation is paused")
        if payload.get("error"):
            error=str(payload["error"])[:250]
            with self.store.connect(True) as c:c.execute("UPDATE world_writer_jobs SET state='failed',error=? WHERE token=?",(error,token))
            if json.loads(job["note_ids"] or "[]"):
                from studio import notes
                notes.failed(self.store,json.loads(job["note_ids"]),error)
            self.store.log("writer","world_story","blocked",error,job["source_id"])
            return {"status":"failed"}
        try:
            raw=payload.get("plan");plan=validate(raw);sc=scenes(plan)
            review=review_receipt(raw.get("writer_review"))
            if not review["passed"]:fail("creative reviewer did not pass the script")
            source=self.store.get_episode(job["source_id"]) if job["source_id"] else None
            if source:
                old=plan_for(source);targets=json.loads(job["targets"] or "[]")
                if targets:
                    touched={x["line"] for x in targets}
                    if len(old["lines"])!=len(plan["lines"]) or any(a!=b for i,(a,b) in enumerate(zip(old["lines"],plan["lines"])) if i not in touched):
                        fail("targeted revision changed unmarked lines")
                if digest(old)==digest(plan):fail("no real change returned")
            elif any(e["title"].casefold()==plan["title"].casefold() and e.get("idempotency_key")!="world-story-"+token for e in self.store.state()["episodes"]):
                fail("duplicate story title")
        except WorkflowError as exc:
            with self.store.connect(True) as c:c.execute("UPDATE world_writer_jobs SET state='failed',error=? WHERE token=?",(str(exc)[:240],token))
            if json.loads(job["note_ids"] or "[]"):
                from studio import notes
                notes.failed(self.store,json.loads(job["note_ids"]),str(exc))
            self.store.log("writer","world_story","blocked",str(exc)[:250],job["source_id"])
            return {"status":"failed","error":str(exc)}
        key=f"auto-edit-{source['id']}-world-{token}" if source else "world-story-"+token
        ep=self.store.create_episode({"title":plan["title"],"premise":source["premise"] if source else plan["lines"][0]["say"],"idempotency_key":key,"script":{"scenes":sc},"storyboard":{"scenes":sc,"world_plan":plan}})
        for stage in ("research","script","storyboard","review","render_handoff"):
            ep=self.store.advance(ep["id"],stage)
            if stage=="review" and not ep["review"]["passed"]:fail("structural review failed")
        with self.store.connect(True) as c:c.execute("UPDATE world_writer_jobs SET state='complete',episode_id=? WHERE token=?",(ep["id"],token))
        if json.loads(job["note_ids"] or "[]"):
            from studio import notes
            notes.finish(self.store,json.loads(job["note_ids"]),ep["id"])
        self.store.log("reviewer","world_story_review","complete","Local creative assessment: "+review["reason"],ep["id"],details=review)
        self.store.log("writer","world_story","complete","Local writer produced an original rule-story script and word-timed shot plan; waiting for owner.",ep["id"],details={"format":"world_story","shots":sum(len(l["shots"]) for l in plan["lines"])})
        return {"episode_id":ep["id"],"status":"complete"}
