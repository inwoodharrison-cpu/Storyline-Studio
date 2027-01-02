"""Rule-story format: immutable typed shot plans, owner approval, real writer receipts.
No external posting, paid models, or untrusted code execution.
"""
from __future__ import annotations
import hashlib, json, math, re, secrets, time
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from studio.engine import WorkflowError

CAST={"ears":"big-ears","ginger":"ginger-man","wide":"wide-head","pine":"pineapple-man","grandad":"tiny-grandad"}
OUTFITS={
    "ears":("Crochet classic","Snowy day crochet","Strawberry crochet","Bumblebee crochet"),
    "ginger":("Pink suit","White tuxedo","Emerald silk","Velvet showman"),
    "wide":("Rugby stripes","Away kit","Keeper kit","Champions"),
    "pine":("Blue puffer","Solid gold puffer","Tropical puffer","Midnight puffer"),
    "grandad":("Frog onesie","Blueberry frog","Grape frog","Strawberry frog"),
}
def cast_plan(raw):
    # Preserve the canonical shape of historical originals, including their approval digest.
    out={k:{"existing":v,"kind":("tall" if k=="ginger" else "kid" if k in ("wide","grandad") else "adult")} for k,v in CAST.items()}
    if isinstance(raw,dict):
        for k,info in raw.items():
            if k not in out or not isinstance(info,dict) or "outfit" not in info:continue
            idx=info["outfit"]
            if type(idx) is not int or not 0<=idx<len(OUTFITS[k]):fail("unsupported wardrobe selection")
            if idx:out[k]["outfit"]=idx
    return out
def needs_wardrobe(plan):
    return any(isinstance(v,dict) and v.get("outfit",0)>0 for v in (plan.get("cast") or {}).values())
def shared_set(plan):
    return any(p.get("kind")=="studio_hq" for p in (plan.get("places") or {}).values() if isinstance(p,dict))
def needs_current_renderer(plan):
    return needs_wardrobe(plan) or shared_set(plan)
KINDS=set("living kitchen classroom bedroom hallway hospital shop office cafeteria hall dark suburb street square park hill forest school beach space sky studio_hq".split())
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
            "cast":cast_plan(plan.get("cast")),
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
Wardrobe: choose an episode-wide outfit index 0 (original) through 3 for each cast member. Pick only an outfit that fits the setting; retain the same clothing throughout. These are the exact palette choices: {json.dumps(OUTFITS)}. Example top-level "cast": {{"ears":{{"outfit":1}},"ginger":{{"outfit":0}}}}. Never use apparel assets or filenames from outside this cast.
The optional studio_hq location is the real walkable Storyline HQ model. Use it when it naturally fits a behind-the-scenes or studio story; ordinary stories still use authored locations.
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

def generate(ask,recent,review_ask=None,history=None):
    last=None
    for _ in range(3):
        response=ask(prompt(recent)+(" Previous response failed validation: "+str(last) if last else ""))
        candidate={"title":str(response.get("title") or "Untitled candidate")[:140] if isinstance(response,dict) else "Invalid candidate","scores":None}
        try:
            p=validate(response);scenes(p)
            if p["title"].casefold() in {str(r.get("title","")).casefold() for r in recent}:fail("duplicate title")
            if review_ask:
                p["writer_review"]=creative_review(review_ask,p)
                candidate["scores"]={k:p["writer_review"][k] for k in ("coherence","visual_coverage","payoff")}
                if not p["writer_review"]["passed"]:fail("creative reviewer: "+p["writer_review"]["reason"])
                candidate["reason"]=p["writer_review"]["reason"]
            candidate.update(status="accepted",reason=candidate.get("reason","Structural check passed"))
            if history is not None:history.append(candidate)
            return p
        except WorkflowError as e:
            last=e;candidate.update(status="rejected",reason=str(e)[:240])
            if history is not None:history.append(candidate)
    raise last or WorkflowError("World Story writer did not generate a valid plan.")

def locate_shot(plan,idx):
    if type(idx) is not int or idx<0:fail("choose a real shot")
    cursor=0
    for li,line in enumerate(plan["lines"]):
        if cursor<=idx<cursor+len(line["shots"]):return li,idx-cursor
        cursor+=len(line["shots"])
    fail("shot index outside the storyboard")

def ensure_edit_scope(old,new,targets):
    if not targets:return
    touched={t["line"] for t in targets}
    if len(old["lines"])!=len(new["lines"]) or any(a!=b for i,(a,b) in enumerate(zip(old["lines"],new["lines"])) if i not in touched):
        fail("targeted revision changed unmarked lines")
    if all(t.get("visual_only") for t in targets):
        if any(old.get(k)!=new.get(k) for k in ("title","places","keys","cast","music","voice")):
            fail("single-shot visual edit changed global production settings")
    for i in touched:
        selected=[t for t in targets if t["line"]==i]
        if not all(t.get("visual_only") for t in selected):continue
        a,b=old["lines"][i],new["lines"][i]
        allowed={t["shot_index"] for t in selected}
        if a["say"]!=b["say"] or a["pause"]!=b["pause"] or len(a["shots"])!=len(b["shots"]):
            fail("visual-only revision changed narration or shot count")
        if any(x!=y for j,(x,y) in enumerate(zip(a["shots"],b["shots"])) if j not in allowed):
            fail("visual-only revision changed another shot")
def generate_revision(ask,revision,review_ask=None):
    original=revision["plan"];targets=revision.get("targets",[])
    touched={t["line"] for t in targets}
    last=None
    for _ in range(3):
        request = ("Revise the existing World Story. Keep the original premise, cast, each original wardrobe index, and ending except as requested. "
                   "For marked frames edit ONLY the indicated zero-based lines, keeping all others unchanged. If visual_only is true change ONLY the marked shot_index in that line, preserve all spoken words, pauses, shot count, cut words and global settings. Return the entire JSON. "
                   "Owner request: "+revision["instruction"]+" Exact shot targets: "+json.dumps(targets)+
                   " Original plan: "+json.dumps(original,ensure_ascii=False))
        result=ask(prompt([])+request+(f" Fix validation: {last}" if last else ""))
        try:
            plan=validate(result);scenes(plan)
            ensure_edit_scope(original,plan,targets)
            if digest(plan)==digest(original):fail("no real change returned")
            if review_ask:
                plan["writer_review"]=creative_review(review_ask,plan)
                if not plan["writer_review"]["passed"]:fail("creative reviewer: "+plan["writer_review"]["reason"])
            return plan
        except WorkflowError as exc:last=exc
    raise last

def eligible(store,style,*,wardrobe_ready=True):
    if any(j.get("status")=="running" for j in store.render_job_state().values()):return None
    with store.connect() as c:
        failed=dict(c.execute("SELECT episode_id,COUNT(*) FROM render_job_attempts WHERE status='failed' GROUP BY episode_id"))
    candidates=[e["id"] for e in store.state()["episodes"] if plan_for(e) and (wardrobe_ready or not needs_current_renderer(plan_for(e))) and e.get("render_handoff") and (not e.get("render") or (e["render"].get("metadata") or {}).get("quality")=="preview") and not e.get("approval") and not style.needs_ok(e) and failed.get(e["id"],0)<2]
    return min(candidates,default=None)

class Pipeline:
    """Durable writer lease. A retry cannot duplicate an episode; no owner data deleted."""
    def __init__(self,store,style):
        self.store,self.style=store,style
        with store.connect(True) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS world_writer_jobs(token TEXT PRIMARY KEY, issued REAL NOT NULL, state TEXT NOT NULL, episode_id INTEGER, error TEXT)""")
            columns={r["name"] for r in c.execute("PRAGMA table_info(world_writer_jobs)")}
            for key,kind in (("source_id","INTEGER"),("instruction","TEXT"),("targets","TEXT"),("note_ids","TEXT"),("lease_id","TEXT"),("claimed_at","REAL")):
                if key not in columns:c.execute(f"ALTER TABLE world_writer_jobs ADD COLUMN {key} {kind}")
            c.execute("""CREATE TABLE IF NOT EXISTS world_worker(id INTEGER PRIMARY KEY CHECK(id=1), seen REAL NOT NULL, writer INTEGER NOT NULL, renderer INTEGER NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS world_writer_attempts(token TEXT NOT NULL, seq INTEGER NOT NULL,
                       title TEXT NOT NULL,status TEXT NOT NULL,scores TEXT,reason TEXT NOT NULL,at TEXT NOT NULL,
                       PRIMARY KEY(token,seq))""")
            c.execute("""CREATE TABLE IF NOT EXISTS world_batch_days(day TEXT PRIMARY KEY,target INTEGER NOT NULL,approved INTEGER NOT NULL)""")
    def heartbeat(self,writer,renderer):
        with self.store.connect(True) as c:
            c.execute("INSERT INTO world_worker VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET seen=excluded.seen,writer=excluded.writer,renderer=excluded.renderer",(time.time(),int(writer is True),int(renderer is True)))
    def _render_present(self,r):
        try:
            p=(self.store.render_root/r["path"]).resolve()
            return p.is_relative_to(self.store.render_root) and p.is_file() and p.stat().st_size==r["bytes"]
        except (OSError,TypeError,KeyError,ValueError):return False
    @staticmethod
    def _london_day(stamp):
        try:return datetime.fromisoformat(str(stamp).replace("Z","+00:00")).astimezone(ZoneInfo("Europe/London")).date().isoformat()
        except (ValueError,TypeError,OverflowError):return None
    def daily(self,episodes=None,now=None):
        episodes=episodes if episodes is not None else [e for e in self.store.state()["episodes"] if plan_for(e)]
        date=(now or datetime.now(timezone.utc)).astimezone(ZoneInfo("Europe/London")).date().isoformat()
        target=self.style.read()["world_daily_target"]
        scripted=filmed=approved=rejected=previews=0;video_seconds=0.;render_seconds=0.;unknown_render_time=False
        ids={e["id"] for e in episodes}
        for e in episodes:
            scripted+=self._london_day(e.get("created_at"))==date
            r=e.get("render") or {};a=e.get("approval") or {}
            if r and self._london_day(r.get("registered_at"))==date and self._render_present(r) and (r.get("metadata") or {}).get("quality")=="preview":previews+=1
            if r and self._london_day(r.get("registered_at"))==date and self._render_present(r) and (r.get("metadata") or {}).get("quality")=="full":
                filmed+=1;video_seconds+=float((r.get("video_probe") or {}).get("duration_seconds") or 0)
                elapsed=(r.get("metadata") or {}).get("renderer",{}).get("render_elapsed_seconds")
                if type(elapsed) in (int,float) and math.isfinite(elapsed) and elapsed>=0:render_seconds+=elapsed
                else:unknown_render_time=True
            if a and self._london_day(a.get("at"))==date:
                approved+=a.get("decision")=="approved" and bool(r) and (r.get("metadata") or {}).get("quality")=="full" and self._render_present(r)
                rejected+=a.get("decision")=="rejected" and not str(a.get("notes","")).startswith("Replaced by episode")
        return {"date":date,"scripted":scripted,"filmed":filmed,"previews":previews,"approved":approved,"rejected":rejected,"target":target,"remaining":max(0,target-approved),"goal_met":approved>=target,"render_seconds":None if unknown_render_time else round(render_seconds),"video_seconds":round(video_seconds,1)}
    def history(self):
        with self.store.connect() as c:
            rows=c.execute("SELECT title,status,scores,reason,at FROM world_writer_attempts ORDER BY at DESC,seq DESC LIMIT 25").fetchall()
        return [{**dict(r),"scores":json.loads(r["scores"]) if r["scores"] else None} for r in rows]
    def record_attempts(self,token,history):
        if not isinstance(history,list) or len(history)>3:return
        rows=[]
        for idx,c in enumerate(history):
            if not isinstance(c,dict) or c.get("status") not in ("accepted","rejected"):continue
            try:
                title=txt(c.get("title"),140);reason=txt(c.get("reason"),240)
                scores=c.get("scores")
                if scores is not None:
                    if not isinstance(scores,dict):continue
                    scores={k:number(scores.get(k),0,10) for k in ("coherence","visual_coverage","payoff")}
                rows.append((token,idx,title,c["status"],json.dumps(scores) if scores is not None else None,reason,datetime.now(timezone.utc).isoformat()))
            except WorkflowError:continue
        with self.store.connect(True) as c:
            c.executemany("INSERT OR IGNORE INTO world_writer_attempts VALUES(?,?,?,?,?,?,?)",rows)
    def goal_receipt(self):
        daily=self.daily()
        if not daily["goal_met"]:return
        with self.store.connect(True) as c:
            before=c.execute("SELECT 1 FROM world_batch_days WHERE day=?",(daily["date"],)).fetchone()
            if before:return
            c.execute("INSERT INTO world_batch_days VALUES(?,?,?)",(daily["date"],daily["target"],daily["approved"]))
            self.store._event(c,"scheduler","world_batch_goal","complete",f"World Story daily goal reached: {daily['approved']} finished videos approved. New drafts pause until the next UK day.",details=daily)

    def alerts(self):
        # Stable event ids; a restored studio or another device may safely read
        # the same event without creating a duplicate event or posting externally.
        with self.store.connect() as c:
            rows=c.execute("""SELECT ev.id,ev.episode_id,ev.action,ev.details,ev.created_at,e.title,e.render
                             FROM events ev LEFT JOIN episodes e ON e.id=ev.episode_id
                             WHERE ev.status='complete' AND (ev.action='world_batch_goal' OR
                             (ev.action IN ('render_recorded','preview_upgraded') AND e.approval IS NULL
                             AND json_type(e.storyboard,'$.world_plan')='object'
                             AND json_extract(e.render,'$.metadata.quality')='full'))
                             ORDER BY ev.id DESC LIMIT 40""").fetchall()
        out=[];seen=set()
        for event in rows:
            if event["action"]=="world_batch_goal":
                try:
                    d=json.loads(event["details"] or "{}");n=d["approved"];day=d["date"]
                    if type(n) is not int or n<5 or not isinstance(day,str):continue
                    out.append({"id":event["id"],"kind":"batch","title":"Daily production goal met","body":f"{n} final videos approved on {day}.","at":event["created_at"]})
                except (KeyError,ValueError,TypeError):continue
            else:
                ident=event["episode_id"]
                if not ident or ident in seen:continue
                seen.add(ident)
                try:r=json.loads(event["render"] or "{}")
                except (TypeError,ValueError):continue
                if not self._render_present(r):continue
                # The original preview event must not announce a later full upload.
                if r.get("registered_at","")>event["created_at"]:continue
                out.append({"id":event["id"],"kind":"review","title":"Full video ready for review","body":str(event["title"])[:140],"episode_id":ident,"at":event["created_at"]})
            if len(out)>=20:break
        return out

    def status(self,live_jobs=None,wardrobe_ready=True):
        live_jobs=live_jobs or {}
        with self.store.connect() as c:
            w=c.execute("SELECT * FROM world_worker WHERE id=1").fetchone()
            now=time.time()
            writer_claimed=bool(c.execute("SELECT 1 FROM world_writer_jobs WHERE state='claimed' AND issued>? AND claimed_at>? AND lease_id IS NOT NULL LIMIT 1",(now-1200,now-3600)).fetchone())
        online=bool(w and time.time()-w["seen"]<180);writer=bool(online and w["writer"]);renderer=bool(online and w["renderer"])
        episodes=[x for x in self.store.state()["episodes"] if plan_for(x)]
        jobs=self.store.render_job_state();recent=[];queued=waiting=running=done=missing=previews=review=paused=failed=wardrobe_wait=0
        for ep in episodes:
            p=plan_for(ep);ident=ep["id"];approved=not self.style.needs_ok(ep);job=jobs.get(str(ident),{});runtime=live_jobs.get(ident,live_jobs.get(str(ident),{}));r=ep.get("render")
            available=bool(r and self._render_present(r));quality=(r.get("metadata") or {}).get("quality") if available else None
            stage=runtime.get("stage") if runtime.get("status")=="running" and type(runtime.get("progress_at")) in (int,float) and now-runtime["progress_at"]<90 else None
            if ep.get("approval",{}) and ep["approval"].get("decision")=="rejected":
                status="rejected"
            elif r and not available:
                status="missing_video";missing+=1
            elif job.get("status")=="running":
                if not renderer:status="waiting_worker";queued+=1
                elif stage and str(stage).lower().startswith("paused"):status="paused";paused+=1
                elif stage:status="rendering";running+=1
                else:status="queued_pc";queued+=1
            elif available and quality=="full":
                status="completed";done+=1
                if not ep.get("approval"):review+=1
            elif job.get("status")=="failed":
                status="failed";failed+=1
            elif not approved:status="awaiting_approval";waiting+=1
            elif not wardrobe_ready and needs_current_renderer(p):status="worker_update";queued+=1;wardrobe_wait+=1
            elif available and quality=="preview":status="preview_ready";queued+=1;previews+=1
            elif available:status="unverified_quality"
            else:status="queued";queued+=1
            recent.append({"episode_id":ident,"title":ep["title"],"status":status,"shots":sum(len(l["shots"]) for l in p["lines"]),"words":sum(len(l["say"].split()) for l in p["lines"]),"render_available":available,"script_approved":approved,"render_quality":quality})
        enabled=self.style.read().get("world_story_enabled",False)
        blockers=[]
        if not enabled:blockers.append("World Story generation is paused; clay videos remain available.")
        if not online:blockers.append("Start the updated PC worker; no worker is currently reporting.")
        elif not writer:blockers.append("Install or start a local Ollama writing model.")
        if online and not renderer:blockers.append("Set up the free browser renderer and voice dependencies on the PC.")
        if wardrobe_wait:blockers.append("Update the PC worker to film selected wardrobes or the shared studio set.")
        if missing:blockers.append(f"{missing} registered video file(s) are missing or changed. Check the backup manifest.")
        daily=self.daily(episodes)
        return {"daily":daily,"writer_history":self.history(),"batch":{"running":bool((writer and writer_claimed) or running>0),"requested":daily["scripted"],"target":daily["target"],"remaining":daily["remaining"]},"enabled":enabled,"format":"world" if enabled else "clay","ready":bool(enabled and writer and renderer),"worker":{"online":online,"writer":writer,"renderer":renderer,"wardrobe":bool(renderer and wardrobe_ready)},"queued_scripts":queued,"awaiting_approval":waiting,"in_render":running,"completed":done,"paused":paused,"failed":failed,"awaiting_video_review":review,"missing_artifacts":missing,"preview_ready":previews,"blockers":blockers,"target":{"min":5,"max":10},"recent":list(reversed(recent))[:15]}
    def request_revision(self,episode_id,instruction,*,moments=None,note_ids=None,shot_idx=None,visual_only=False):
        ep=self.store.get_episode(episode_id);plan=plan_for(ep)
        if not plan:fail("not a World Story episode")
        if (ep.get("approval") or {}).get("decision")=="approved":fail("approved versions are immutable")
        instruction=txt(instruction,1200)
        timings=((ep.get("render") or {}).get("metadata") or {}).get("renderer",{}).get("shot_timing",[])
        targets=[]
        if shot_idx is not None:
            li,si=locate_shot(plan,shot_idx)
            targets.append({"line":li,"shot":shot_idx,"shot_index":si,"visual_only":visual_only is True})
        for moment in moments or []:
            number(moment,0,180)
            # The renderer receipt records line indices as one-based. A note can identify the exact shot.
            shot=next((x for x in timings if float(x["start"])<=moment<float(x["end"])),None)
            if not shot:fail("this frame has no verified shot timing; ask for a whole-script revision instead")
            line=int(shot["line"])-1;idx=int(shot.get("source",shot.get("idx",0)));li,si=locate_shot(plan,idx)
            if line!=li:fail("shot receipt does not match the script")
            targets.append({"line":line,"shot":idx,"shot_index":si,"at":round(moment,3),"visual_only":False})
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
            c.execute("UPDATE world_writer_jobs SET state='requested',lease_id=NULL,claimed_at=NULL WHERE state='claimed' AND source_id IS NOT NULL AND (issued<? OR claimed_at<? OR lease_id IS NULL)",(now-1200,now-3600))
            active=c.execute("SELECT 1 FROM world_writer_jobs WHERE state='claimed' AND issued>=? AND claimed_at>=? AND lease_id IS NOT NULL LIMIT 1",(now-1200,now-3600)).fetchone()
            revision=None if active else c.execute("SELECT * FROM world_writer_jobs WHERE state='requested' ORDER BY issued LIMIT 1").fetchone()
            if revision:
                lease=secrets.token_hex(16);c.execute("UPDATE world_writer_jobs SET state='claimed',issued=?,claimed_at=?,lease_id=? WHERE token=?",(now,now,lease,revision["token"]))
        if active:return None
        if revision:
            source=self.store.get_episode(revision["source_id"])
            return {"token":revision["token"],"lease_id":lease,"revision":{"plan":plan_for(source),"instruction":revision["instruction"],"targets":json.loads(revision["targets"] or "[]")}}
        if not self.style.read().get("world_story_enabled"):return None
        if self.daily()["goal_met"]:return None
        episodes=self.store.state()["episodes"]; existing=[e for e in episodes if plan_for(e)]
        with self.store.connect() as c:
            failed=dict(c.execute("SELECT episode_id,COUNT(*) FROM render_job_attempts WHERE status='failed' GROUP BY episode_id"))
        # Terminal failures remain visible but cannot permanently consume the actionable backlog.
        if sum(not e.get("render") and not e.get("approval") and bool(e.get("render_handoff")) and failed.get(e["id"],0)<2 for e in existing)>=10:return None
        if sum(bool(e.get("render")) and not e.get("approval") for e in existing)>=10:return None
        now=time.time()
        with self.store.connect(True) as c:
            c.execute("UPDATE world_writer_jobs SET state='expired',lease_id=NULL WHERE state='claimed' AND (issued<? OR claimed_at<? OR lease_id IS NULL)",(now-1200,now-3600))
            if c.execute("SELECT 1 FROM world_writer_jobs WHERE state='claimed' OR (state='failed' AND issued>?) LIMIT 1",(now-90,)).fetchone():return None
            token=secrets.token_hex(16);lease=secrets.token_hex(16);c.execute("INSERT INTO world_writer_jobs(token,issued,state,lease_id,claimed_at) VALUES(?,?,'claimed',?,?)",(token,now,lease,now))
        return {"token":token,"lease_id":lease,"recent":[{"title":e["title"],"premise":e["premise"]} for e in episodes][-20:]}
    def renew(self,token,lease_id):
        if not isinstance(token,str) or not isinstance(lease_id,str):return False
        now=time.time()
        with self.store.connect(True) as c:
            result=c.execute("UPDATE world_writer_jobs SET issued=? WHERE token=? AND lease_id=? AND state='claimed' AND issued>=? AND claimed_at>=?",(now,token,lease_id,now-1200,now-3600))
            return result.rowcount==1
    def submit(self,token,payload):
        if not isinstance(token,str) or not re.fullmatch(r"[a-f0-9]{32}",token):fail("invalid writer receipt")
        with self.store.connect() as c:job=c.execute("SELECT * FROM world_writer_jobs WHERE token=?",(token,)).fetchone()
        if not job:fail("unknown writer receipt")
        if not job["lease_id"] or payload.get("lease_id")!=job["lease_id"]:fail("stale or missing writer lease")
        if job["state"]=="complete":return {"episode_id":job["episode_id"],"status":"complete"}
        if job["state"]!="claimed" or time.time()-job["issued"]>1200 or not job["claimed_at"] or time.time()-job["claimed_at"]>3600:fail("writer lease expired")
        if not job["source_id"] and not self.style.read().get("world_story_enabled"):fail("World Story generation is paused")
        self.record_attempts(token,payload.get("history",[]))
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
                ensure_edit_scope(old,plan,targets)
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
        if not payload.get("history"):
            self.record_attempts(token,[{"title":plan["title"],"status":"accepted","scores":{k:review[k] for k in ("coherence","visual_coverage","payoff")},"reason":review["reason"]}])
        self.store.log("reviewer","world_story_review","complete","Local creative assessment: "+review["reason"],ep["id"],details=review)
        self.store.log("writer","world_story","complete","Local writer produced an original rule-story script and word-timed shot plan; waiting for owner.",ep["id"],details={"format":"world_story","shots":sum(len(l["shots"]) for l in plan["lines"])})
        return {"episode_id":ep["id"],"status":"complete"}
