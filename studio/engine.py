"""Durable, local-first Python agents for Storyline Studio.

No live posting, video watching, purchased providers or synthetic analytics.
Only actual persisted actions accrue XP. The optional text model is loopback-only.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import math
import time
import threading
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

UTC=dt.timezone.utc
MAX_TEXT=8000
PLATFORMS={"youtube_shorts","tiktok","instagram_reels","facebook_reels","youtube","instagram","facebook"}
ALIASES={"youtube shorts":"youtube_shorts","instagram reels":"instagram_reels","facebook reels":"facebook_reels"}
MILESTONES={10000:100,50000:250,100000:500,1000000:1500}
AGENTS={
    "character_designer":("Character Designer","Validates native reference packages and pins approved character versions"),
    "research":("Researcher","Reference receipts, observed evidence and optional YouTube metadata"),
    "writer":("Writer","Original local templates / optional loopback Ollama"),
    "storyboard":("Storyboard artist","Scene planning; no visual generation claim"),
    "reviewer":("Reviewer","OpusJake text checks and structural review; owner approval required"),
    "renderer":("Render agent","Handoff and actual local artifact registration"),
    "scheduler":("Scheduler","Durable publishing timetable"),
    "publisher":("Publisher","Authorized official publishing, separate from dry-run"),
    "analytics":("Analytics agent","Manual metric receipts; no connected platform"),
}
STAGES={
    "research":("research","research","researched",20),
    "script":("writer","script","scripted",30),
    "storyboard":("storyboard","storyboard","storyboarded",20),
    "review":("reviewer","review","reviewed",15),
    "render_handoff":("renderer","render_handoff","render_handoff",5),
    "publish_dry_run":("publisher","publication","dry_run_complete",5),
}
JSON_FIELDS=("source_ids","creator_script","creator_storyboard","research","script","storyboard","review","render_handoff","render","approval","schedule","publication")
SCENE_TYPES=("intro","object","reaction","inspection","escalation","resolution")
from studio.things import NEW as EVERYDAY
PROPS=("vending_machine","cloud","storm_cloud","clipboard","umbrella","receipt","warning_cone","clock","parcel","bell","door","airliner","suitcase","captain_case","ticket_booth","checkout","banana","basket","price_tag","onion")
LOCATIONS=("station","aircraft_cabin","cockpit","runway","terminal","baggage_claim","kitchen","street","shop","portrait","bedroom","field","laundry")
CHARACTERS=("auto","pip","milo","captain","clerk","barry","dex","none")
ACTIONS=("idle","clap","pilot","takeoff","queue","conveyor","luggage_pilot","point","walk","react","scan","weigh","label","sulk")

# Original, self-contained safe absurd-comedy ideas. They do not recreate
# third-party clips or claim current audience popularity.
IDEA_BANK=(
 ("Why do self checkouts hate you?","Barry tries to show a self checkout what an unexpected item really is, and it decides he's a bag of potatoes.",
  "Ever put one banana in the bagging area and the machine acts like you've committed a crime?",
  ("Barry removes the banana. The machine asks for it back. So Barry stands on the scales.", "It prints a price label for loose potatoes. A customer scans Barry and gets a discount.", "He ends up in the customer's kitchen, next to the onions."),
  "He's still waiting for assistance."),
 ("Never shout encore on a plane","An overeager passenger claps on landing and accidentally turns an ordinary flight into a repeat performance.",
  "If you clap when a plane lands, never shout one more.",
  ("A man in row twelve did it and the pilot immediately pulled back onto the runway.",
   "By the sixth landing, the airport was selling tickets to watch the plane do it again.",
   "When he finally got off, his suitcase had collected so many air miles that it got promoted."),
  "It's now the captain of his flight home."),
 ("What to do when your delivery driver misses you","A frustrated customer meets a courier who marks the delivery missed while standing right in front of the customer.",
  "If a delivery driver says they missed you while looking directly at you, remain calm.",
  ("Follow the van to the depot and take your own front door with you.",
   "The driver presses the doorbell, hands you a missed-delivery card and drives away.",
   "The depot manager arrives with a stamp saying proof of address accepted."),
  "They delivered your front door. Your parcel is still out for delivery."),
 ("Never ask for a table for one at a buffet","A restaurant interprets a lonely diner's request literally and supplies a one-person table made from something absurd.",
  "If you ask for a table for one and the waiter brings a single chair with a dinner plate balanced on your head, don't tip.",
  ("Walk across the room to complain while your soup sloshes down your shirt.",
   "The chef places a bread roll on your head and calls it a full table setting.",
   "A family arrives and the waiter starts arranging chairs around you."),
  "You're no longer a guest. You've become the buffet."),
 ("How to put a vending machine on a budget","A vending machine receives a strict weekly snack allowance.",
  "If your vending machine spends all its money on crisps, introduce a household budget.",
  ("Put a clipboard beside it and ask for every snack receipt.",
   "Give it three labeled envelopes: crisps, emergencies and emotional chocolate.",
   "Install a tiny warning cone whenever it exceeds the daily snack allowance."),
  "It has saved fifteen pounds, but refuses to dispense anything until payday."),
 ("How to file a complaint against a cloud","An ordinary cloud receives a formal weather complaint.",
  "If a cloud keeps raining on your lunch, submit the problem in writing.",
  ("Give it a numbered complaint form and draw a precise map of the wet sandwich.",
   "Hold a clipboard inspection of its rainfall and invite an umbrella as a witness.",
   "Issue a warning cone and demand a receipt for the weather it used."),
  "Your complaint has been accepted; the storm cloud will respond within three to five showers."),
 ("How to send your umbrella to a gym","An umbrella begins a strict indoor fitness programme.",
  "If your umbrella gets tired during light drizzle, start a sensible training programme.",
  ("Stand it upright and record three opening exercises on a clipboard.",
   "Set a tiny clock for a rest break and give it a water allowance from the cloud.",
   "Place a warning cone beside it and introduce advanced emergency deployment drills."),
  "It has become significantly fitter and now insists on wearing trainers in the rain."),
 ("How to interview a parcel before opening it","A cardboard parcel must pass a formal job interview.",
  "Before opening a parcel, confirm that it is professionally qualified to arrive.",
  ("Give the parcel a numbered ticket and a seat beside your clipboard.",
   "Ask for proof of previous deliveries and ring a bell if its references check out.",
   "Show it the correct door and issue a miniature employment contract."),
  "It got the job, but the receipt says it was sent to the wrong department."),
 ("How to train a warning cone to work reception","A warning cone accepts a receptionist role at a tiny office.",
  "If your warning cone is standing around doing nothing, offer it a reception job.",
  ("Place a clipboard and a bell in front of it to establish visitor procedures.",
   "Give it a tiny clock and a numbered ticket system for incoming guests.",
   "Ask it to guard the door and formally warn visitors against tripping."),
  "It has been promoted to head of health and safety; nobody is allowed in."),
 ("How to help a receipt apply for a passport","A paper receipt applies for a passport to leave the drawer.",
  "If a receipt has been sitting in the drawer for years, it may be eligible for travel.",
  ("Place the receipt beside a miniature application clipboard.",
   "Ask it for a photograph, a parcel address and an appointment time on the clock.",
   "Ring the service bell and issue a stamped ticket marked approved."),
  "It has been rejected because its date of birth faded in the sun."),
 ("How to give your kettle a performance review","A kettle attends its annual performance review.",
  "If your kettle keeps missing its targets, a performance review may be overdue.",
  ("Place a tiny clipboard beside its handle and record the number of successful boils.",
   "Ask it for three areas of improvement. Its silence counts as leadership potential.",
   "Offer a promotion, but only after it completes a mandatory tea-break workshop."),
  "It has now become head of hot beverages, and you're still on the waiting list."),
 ("How to teach a sock to do taxes","A single sock attempts to file a tax return.",
  "If your sock is missing its partner, it may need to file separately.",
  ("Organise its receipts by colour, including the receipt for the missing sock.",
   "Give it a tiny calculator and deduct one drawer as office space.",
   "Place it in an envelope marked urgent; charge the washing machine an accounting fee."),
  "The tax office has confirmed it owes exactly one matching sock."),
 ("How to rent your fridge to a penguin","A fridge is advertised as a tiny apartment for a penguin.",
  "If your fridge has an empty shelf, consider becoming a penguin landlord.",
  ("Measure the shelf and describe it as an open-plan ice studio.",
   "Install a miniature welcome mat and a handwritten no-sardines-after-midnight rule.",
   "Offer a viewing to a paper penguin and insist on references from another fridge."),
  "It signed the lease, but the vegetables are now subletting the freezer."),
 ("How to put your alarm clock on probation","An alarm clock is placed on workplace probation.",
  "If your alarm clock keeps upsetting staff, it's time for a disciplinary meeting.",
  ("Give it an official warning for shouting before breakfast.",
   "Test its communication skills by asking it to whisper at seven.",
   "Issue a final warning and provide a tiny desk labelled quiet working area."),
  "It resigned immediately and has been replaced by a very aggressive calendar."),
 ("How to organise a queue for one banana","A banana needs an elaborate queue management system.",
  "A single banana can create serious crowd-control problems if left unattended.",
  ("Make three miniature queue barriers from folded paper.",
   "Issue numbered tickets to yourself, the banana and one confused teaspoon.",
   "Open a second counter for express peeling, with a separate complaints desk."),
  "After a forty-minute wait, the banana has closed for lunch."),
 ("How to interview a houseplant for a job","A houseplant interviews for a receptionist job.",
  "If your houseplant has been doing nothing for months, it's ready for office work.",
  ("Print a tiny CV listing photosynthesis and strong communication with windows.",
   "Ask it to demonstrate teamwork by sitting beside another plant.",
   "Give it a headset, name badge and a strict two-spray lunch allowance."),
  "It got the job, and every visitor is now being asked to water reception."),
 ("How to teach a spoon to negotiate","A teaspoon demands better working conditions.",
  "If a spoon refuses to stir your tea, start collective bargaining.",
  ("Place a tiny table between the spoon and the mug.",
   "Write its demands: fewer sugar lumps and a paid rinse break.",
   "Call in a fork as an impartial mediator, despite obvious conflicts of cutlery."),
  "The spoon won a four-day week. The fork has requested a solicitor."),
 ("How to train a remote control to find itself","A remote control takes a course in self-location.",
  "If your remote keeps disappearing, teach it basic accountability.",
  ("Attach a paper badge with its full name and last known sofa location.",
   "Set up a tiny map of the cushions and make it sit through orientation.",
   "Ask it to file a missing-person report for its own batteries."),
  "It has passed the exam, but the television is now hiding."),
 ("How to hold a wedding for two biscuits","Two biscuits have a small, extremely formal wedding.",
  "Before joining two biscuits with cream, make sure the ceremony is properly organised.",
  ("Arrange crumbs into tiny guest seating and give the teabag an usher badge.",
   "Prepare matching icing invitations and ask a teaspoon to officiate.",
   "Place both biscuits on a saucer for an official wedding portrait."),
  "They are happily married. Reception is unfortunately being held in my mouth."),
 ("How to teach a doorstop about boundaries","A doorstop attends a boundaries seminar.",
  "If your doorstop keeps letting people walk over it, a boundaries seminar may help.",
  ("Place a tiny sign beside it reading personal space begins here.",
   "Invite it to practise saying no to a polite piece of cardboard.",
   "Issue a certificate and give the door a formal written warning."),
  "It now works in human resources and refuses to hold doors without notice."),
 ("How to help a pencil retire","An exhausted pencil plans a glamorous retirement.",
  "When a pencil becomes too short to work, it deserves a sensible retirement plan.",
  ("Measure its remaining graphite and create a miniature pension statement.",
   "Arrange a tiny deck chair made from folded card.",
   "Organise a farewell meeting with its colleagues from the stationery drawer."),
  "It has retired to the sharpener, where property prices are apparently lower."),
 ("How to quietly evict a dust bunny","A dust bunny receives an elaborate eviction procedure.",
  "If a dust bunny has lived under your sofa for more than a week, follow proper paperwork.",
  ("Photograph its imaginary lease and place a tiny notice beside it.",
   "Offer alternative accommodation in a clearly labelled paper box.",
   "Invite a cardboard witness and record the handover with a miniature checklist."),
  "It has moved out, but three new tenants have arrived under the fridge."),
)

class WorkflowError(ValueError):
    """Action was not performed; input or workflow prerequisite needs attention."""

def utc_now():
    return dt.datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00","Z")

def timestamp(value):
    if not isinstance(value,str) or len(value)>60:raise WorkflowError("Use an ISO timestamp with timezone.")
    try:
        stamp=dt.datetime.fromisoformat(value.replace("Z","+00:00"))
        if stamp.tzinfo is None:raise ValueError()
        return stamp.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00","Z")
    except (ValueError,OverflowError):raise WorkflowError("Use an ISO timestamp with timezone.") from None

def text(value,name,maxlen=MAX_TEXT,required=True):
    if not isinstance(value,str):raise WorkflowError(f"{name} must be text.")
    v=value.strip()
    if (required and not v) or len(v)>maxlen or any(ord(c)<32 and c not in "\n\t" for c in v):raise WorkflowError(f"Invalid {name} (limit {maxlen} characters).")
    return v

def j(value):return json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def parse(v):return json.loads(v) if v is not None else None

def positive_id(v,name="ID"):
    if type(v) is not int or v<=0:raise WorkflowError(f"Invalid {name}.")
    return v

def platform(v):
    p=text(v,"platform",40).lower()
    p=ALIASES.get(p,p)
    if p not in PLATFORMS:raise WorkflowError("Unsupported platform.")
    return p

def safe_url(value):
    value=text(value,"source URL",2048)
    try:
        u=urllib.parse.urlsplit(value)
        if u.scheme not in ("https","http") or not u.hostname or u.username or u.password or u.hostname.lower() in ("localhost","127.0.0.1","::1"):
            raise ValueError()
    except ValueError:raise WorkflowError("Enter a public HTTP(S) source URL.") from None
    return value

def counts(payload):
    result={}
    for k in ("views","likes","comments","shares"):
        v=payload.get(k)
        if v is None and k!="views":result[k]=None;continue
        if type(v) is not int or not 0<=v<=10**12:raise WorkflowError(f"{k} must be a nonnegative integer or unknown.")
        result[k]=v
    return result


class Store:
    def __init__(self,db_path):
        self._active_lock=threading.Lock()
        self._active={}
        self.path=Path(db_path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.render_root=Path(os.getenv("STUDIO_RENDER_ROOT",str(self.path.parent/"renders"))).resolve()
        self.init()

    def init(self):
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS sources(
              id INTEGER PRIMARY KEY,url TEXT NOT NULL,title TEXT NOT NULL,notes TEXT NOT NULL,
              observed_at TEXT NOT NULL,kind TEXT NOT NULL,created_at TEXT NOT NULL,
              UNIQUE(url,title,notes,kind));
            CREATE TABLE IF NOT EXISTS episodes(
              id INTEGER PRIMARY KEY,title TEXT NOT NULL,premise TEXT NOT NULL,source_ids TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'draft',research TEXT,script TEXT,storyboard TEXT,review TEXT,
              render_handoff TEXT,render TEXT,approval TEXT,schedule TEXT,publication TEXT,
              revision INTEGER NOT NULL DEFAULT 0,idempotency_key TEXT UNIQUE,
              created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY,episode_id INTEGER REFERENCES episodes(id),agent TEXT NOT NULL,
              action TEXT NOT NULL,status TEXT NOT NULL,message TEXT NOT NULL,details TEXT,
              xp INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS metric_posts(
              platform TEXT NOT NULL,external_post_id TEXT NOT NULL,episode_id INTEGER REFERENCES episodes(id),
              PRIMARY KEY(platform,external_post_id));
            CREATE TABLE IF NOT EXISTS metrics(
              id INTEGER PRIMARY KEY,platform TEXT NOT NULL,external_post_id TEXT NOT NULL,
              episode_id INTEGER REFERENCES episodes(id),observed_at TEXT NOT NULL,views INTEGER NOT NULL,
              likes INTEGER,comments INTEGER,shares INTEGER,source TEXT NOT NULL,fingerprint TEXT NOT NULL UNIQUE,
              created_at TEXT NOT NULL,
              FOREIGN KEY(platform,external_post_id) REFERENCES metric_posts(platform,external_post_id));
            CREATE TABLE IF NOT EXISTS milestones(
              platform TEXT NOT NULL,external_post_id TEXT NOT NULL,threshold INTEGER NOT NULL,
              points INTEGER NOT NULL,first_receipt_id INTEGER NOT NULL REFERENCES metrics(id),
              supporting_receipt_id INTEGER REFERENCES metrics(id),active INTEGER NOT NULL,
              awarded_at TEXT NOT NULL,
              PRIMARY KEY(platform,external_post_id,threshold),
              FOREIGN KEY(platform,external_post_id) REFERENCES metric_posts(platform,external_post_id));
            CREATE TABLE IF NOT EXISTS render_job_attempts(
              id INTEGER PRIMARY KEY,episode_id INTEGER NOT NULL REFERENCES episodes(id),
              quality TEXT NOT NULL CHECK(quality IN ('preview','full')),
              voice_provider TEXT NOT NULL,status TEXT NOT NULL
                CHECK(status IN ('running','complete','failed','interrupted')),
              started_at TEXT NOT NULL,updated_at TEXT NOT NULL,error TEXT);
            CREATE INDEX IF NOT EXISTS render_attempt_episode ON render_job_attempts(episode_id,id);
            CREATE INDEX IF NOT EXISTS events_episode ON events(episode_id,id);
            CREATE INDEX IF NOT EXISTS metrics_post ON metrics(platform,external_post_id,observed_at,id);
            """)
            existing={r[1] for r in c.execute("PRAGMA table_info(episodes)")}
            for column in ("creator_script","creator_storyboard"):
                if column not in existing:c.execute(f"ALTER TABLE episodes ADD COLUMN {column} TEXT")

    @contextmanager
    def connect(self,write=False):
        c=sqlite3.connect(str(self.path),timeout=10,isolation_level=None)
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON");c.execute("PRAGMA busy_timeout=10000")
        try:
            if write:c.execute("BEGIN IMMEDIATE")
            yield c
            if write:c.commit()
        except BaseException:
            if write:c.rollback()
            raise
        finally:c.close()

    def _event(self,c,agent,action,status,message,episode_id=None,details=None,xp=0):
        if xp and episode_id is not None and c.execute("SELECT 1 FROM events WHERE episode_id=? AND agent=? AND action=? AND xp>0",(episode_id,agent,action)).fetchone():
            xp=0
        return c.execute("INSERT INTO events(episode_id,agent,action,status,message,details,xp,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (episode_id,agent,action,status,message,j(details) if details is not None else None,xp,utc_now())).lastrowid

    def log(self,agent,action,status,message,episode_id=None,details=None):
        """External diagnostic notes never mint XP."""
        with self.connect(True) as c:
            if episode_id is not None:self._episode(c,positive_id(episode_id))
            event_id=self._event(c,text(agent,"agent",50),text(action,"action",60),text(status,"status",30),text(message,"message",500),
                episode_id,details)
            return self._event_row(c.execute("SELECT * FROM events WHERE id=?",(event_id,)).fetchone())

    @contextmanager
    def track_external_job(self, agent, action, episode_id=None):
        """Project actual scoped work into the live worker roster.

        This context only tracks execution; the owning operation is responsible
        for its durable success/error receipts. It cannot grant XP, claim
        publication success, or leave a worker busy after an exception.
        """
        if agent not in AGENTS:
            raise WorkflowError("Unknown worker.")
        action = text(action, "action", 60)
        if episode_id is not None:
            episode_id = positive_id(episode_id)
            with self.connect() as c:
                self._episode(c, episode_id)
        key = object()
        with self._active_lock:
            self._active[key] = {"agent": agent, "episode_id": episode_id,
                                 "action": action, "started_at": utc_now()}
        try:
            yield
        finally:
            with self._active_lock:
                self._active.pop(key, None)

    def start_render_job(self, episode_id, quality, voice_provider):
        """Claim a local single-render slot durably, across Store instances."""
        episode_id = positive_id(episode_id)
        if quality not in ("preview", "full") or voice_provider not in ("local", "pocket", "kokoro", "elevenlabs", "world_edge"):
            raise WorkflowError("Unrecognised render job configuration.")
        with self.connect(True) as c:
            episode=self._episode(c, episode_id)
            from studio.world_story import plan_for
            if bool(plan_for(episode))!=(voice_provider=="world_edge"):
                raise WorkflowError("World Stories and clay renders must use their own renderer.")
            if c.execute("SELECT 1 FROM render_job_attempts WHERE status='running' LIMIT 1").fetchone():
                raise WorkflowError("A rendering job is already running.")
            timestamp = utc_now()
            return c.execute("""INSERT INTO render_job_attempts
                (episode_id,quality,voice_provider,status,started_at,updated_at)
                VALUES(?,?,?,'running',?,?)""",
                (episode_id, quality, voice_provider, timestamp, timestamp)).lastrowid

    def finish_render_job(self, attempt_id, status):
        """Finalize only the claimed attempt. Completion needs a registered artifact."""
        if status not in ("complete", "failed", "interrupted"):
            raise WorkflowError("Invalid render completion state.")
        with self.connect(True) as c:
            row = c.execute("SELECT * FROM render_job_attempts WHERE id=?", (positive_id(attempt_id),)).fetchone()
            if not row or row["status"] != "running":
                return False
            if status == "complete":
                episode = self._episode(c, row["episode_id"])
                artifact = episode.get("render") or {}
                if (artifact.get("metadata", {}).get("quality") != row["quality"]
                    or not artifact.get("sha256")
                    or artifact.get("registered_at", "") < row["started_at"]):
                    raise WorkflowError("Render job has no matching registered artifact.")
            message = {"failed": "Local renderer failed; inspect the studio audit log.",
                       "interrupted": "Render interrupted; retry to reuse valid frame checkpoints."}.get(status)
            c.execute("UPDATE render_job_attempts SET status=?,updated_at=?,error=? WHERE id=?",
                      (status, utc_now(), message, attempt_id))
            return True

    def recover_render_jobs(self):
        """Called on single-host startup; orphaned work is never silently resumed.

        If an interruption occurred after the new render was safely registered,
        this can recover its real completion receipt. Otherwise the owner may
        retry; renderer recipe hashes protect retained checkpoints.
        """
        with self.connect() as c:
            attempt_ids = [r[0] for r in c.execute("SELECT id FROM render_job_attempts WHERE status='running'")]
        for attempt_id in attempt_ids:
            try:
                self.finish_render_job(attempt_id, "complete")
            except WorkflowError:
                self.finish_render_job(attempt_id, "interrupted")
        return len(attempt_ids)

    def render_job_state(self):
        """Return latest durable attempt per episode. No file paths or provider secrets."""
        with self.connect() as c:
            rows = c.execute("""SELECT episode_id, quality, voice_provider, status, started_at, updated_at, error
                FROM render_job_attempts WHERE id IN
                  (SELECT MAX(id) FROM render_job_attempts GROUP BY episode_id)""").fetchall()
        return {str(row["episode_id"]): {k: row[k] for k in row.keys() if k != "episode_id" and row[k] is not None}
                for row in rows}

    @staticmethod
    def _event_row(r):
        result=dict(r);result["details"]=parse(result["details"]);return result

    def _episode(self,c,episode_id):
        row=c.execute("SELECT * FROM episodes WHERE id=?",(positive_id(episode_id),)).fetchone()
        if not row:raise WorkflowError("Episode not found.")
        p=dict(row)
        for k in JSON_FIELDS:p[k]=parse(p[k])
        return p

    def get_episode(self,episode_id):
        with self.connect() as c:return self._episode(c,episode_id)

    def _update(self,c,episode,column,value,status):
        if column not in JSON_FIELDS:raise RuntimeError("Invalid stage column")
        result=c.execute(f"UPDATE episodes SET {column}=?,status=?,revision=revision+1,updated_at=? WHERE id=? AND revision=?",
            (j(value),status,utc_now(),episode["id"],episode["revision"]))
        if result.rowcount!=1:raise WorkflowError("Episode changed while agent was working; retry.")
        return self._episode(c,episode["id"])

    def _source(self,c,payload,kind="manual_observation"):
        url=safe_url(payload.get("url"))
        title=text(payload.get("title") or url,"source title",300)
        notes=text(payload.get("notes"),"observed notes",4000)
        observed=timestamp(payload["observed_at"]) if payload.get("observed_at") else utc_now()
        row=c.execute("SELECT * FROM sources WHERE url=? AND title=? AND notes=? AND kind=?",(url,title,notes,kind)).fetchone()
        if row:return dict(row)
        sid=c.execute("INSERT INTO sources(url,title,notes,observed_at,kind,created_at) VALUES(?,?,?,?,?,?)",
            (url,title,notes,observed,kind,utc_now())).lastrowid
        self._event(c,"research","source_recorded","complete","Stored source receipt; no video watched by software.",
            details={"source_id":sid,"kind":kind},xp=5)
        return dict(c.execute("SELECT * FROM sources WHERE id=?",(sid,)).fetchone())

    def add_source(self,payload):
        if not isinstance(payload,dict):raise WorkflowError("Source must be an object.")
        with self.connect(True) as c:return self._source(c,payload)

    def add_local_observation(self,digest,title,notes):
        """Store a factual receipt for an authorised local file without inventing an HTTP URL."""
        if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):raise WorkflowError("Invalid reference digest.")
        title=text(title,"source title",300);notes=text(notes,"observed notes",4000)
        key="local-reference:"+digest
        with self.connect(True) as c:
            old=c.execute("SELECT * FROM sources WHERE url=? AND title=? AND notes=? AND kind='local_file_analysis'",(key,title,notes)).fetchone()
            if old:return dict(old)
            stamp=utc_now()
            ident=c.execute("INSERT INTO sources(url,title,notes,observed_at,kind,created_at) VALUES(?,?,?,?,?,?)",
                (key,title,notes,stamp,"local_file_analysis",stamp)).lastrowid
            self._event(c,"research","local_video_analysis","complete","Stored technical/optional sampled-frame observation of an authorised file.",details={"source_id":ident,"kind":"local_file_analysis"},xp=5)
            return dict(c.execute("SELECT * FROM sources WHERE id=?",(ident,)).fetchone())

    def discover_youtube(self,query,limit=5):
        """Official metadata only, with explicitly configured key; no video download."""
        query=text(query,"search query",150)
        if type(limit) is not int or not 1<=limit<=10:raise WorkflowError("Choose 1–10 results.")
        key=os.getenv("YOUTUBE_API_KEY","").strip()
        if not key:
            self.log("research","youtube_search","blocked","No YouTube API key configured; add a manual observation.")
            raise WorkflowError("YouTube search is not configured. Add a public source or configure the official API.")
        params={"part":"snippet","type":"video","q":query,"maxResults":limit,"key":key}
        url="https://www.googleapis.com/youtube/v3/search?"+urllib.parse.urlencode(params)
        try:
            req=urllib.request.Request(url,headers={"Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=12) as res:
                raw=res.read(512001)
            if len(raw)>512000:raise ValueError()
            data=json.loads(raw)
            results=[]
            for item in data.get("items",[])[:limit]:
                vid=item.get("id",{}).get("videoId")
                snippet=item.get("snippet",{})
                if not isinstance(vid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}",vid):continue
                desc=str(snippet.get("description") or "")[:3000]
                title=str(snippet.get("title") or vid)[:300]
                results.append({"url":"https://www.youtube.com/watch?v="+vid,"title":title,
                     "notes":"Official search metadata, not watched content. Description: "+desc,"observed_at":utc_now()})
        except (OSError,ValueError,TypeError,KeyError,AttributeError,urllib.error.URLError):
            self.log("research","youtube_search","error","Official metadata query failed; no invented sources.")
            raise WorkflowError("Official YouTube metadata query failed.") from None
        with self.connect(True) as c:
            sources=[self._source(c,p,kind="youtube_metadata") for p in results]
            self._event(c,"research","youtube_search","complete",f"Official metadata search returned {len(sources)} source receipts.",details={"count":len(sources)})
        return sources

    def create_episode(self,payload):
        if not isinstance(payload,dict):raise WorkflowError("Episode must be an object.")
        title=text(payload.get("title"),"title",180)
        premise=text(payload.get("premise"),"original premise",3000)
        ids=payload.get("source_ids",[])
        if not isinstance(ids,list) or len(ids)>30:raise WorkflowError("Choose up to 30 source receipts.")
        ids=list(dict.fromkeys(positive_id(i,"source ID") for i in ids))
        key=payload.get("idempotency_key")
        if key is not None:key=text(key,"idempotency key",180)
        custom,board=self._creator_content(payload)
        with self.connect(True) as c:
            if key:
                prior=c.execute("SELECT id,title,premise,source_ids,creator_script,creator_storyboard FROM episodes WHERE idempotency_key=?",(key,)).fetchone()
                if prior:
                    if (prior["title"],prior["premise"],parse(prior["source_ids"]),parse(prior["creator_script"]),parse(prior["creator_storyboard"]))!=(title,premise,ids,custom,board):raise WorkflowError("Idempotency key already used for a different episode.")
                    return self._episode(c,prior["id"])
            for sid in ids:
                if not c.execute("SELECT 1 FROM sources WHERE id=?",(sid,)).fetchone():raise WorkflowError(f"Source {sid} does not exist.")
            now=utc_now()
            ident=c.execute("INSERT INTO episodes(title,premise,source_ids,creator_script,creator_storyboard,idempotency_key,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (title,premise,j(ids),j(custom) if custom else None,j(board) if board else None,key,now,now)).lastrowid
            self._event(c,"owner","episode_created","complete","Original episode draft created.",ident)
            return self._episode(c,ident)

    def _creator_content(self,payload,existing=None):
        """Optional literal creator narration or structured scene plan."""
        existing=existing or {}
        def pick(key,alternate):
            if key in payload:return payload[key],True
            if alternate in payload:return payload[alternate],True
            return existing.get("creator_"+key),False
        value,changed=pick("script","custom_script")
        board,board_changed=pick("storyboard","custom_storyboard")
        if changed and value is not None:
            if isinstance(value,str):
                words=text(value,"creator narration",1200).split()
                if not 12<=len(words)<=110:raise WorkflowError("Creator narration must be 12–110 words for short format.")
                kinds=("intro","object","inspection","escalation","resolution")
                n=len(words);scenes=[]
                for i,kind in enumerate(kinds):
                    line=" ".join(words[i*n//5:(i+1)*n//5])
                    scenes.append({"title":kind.title(),"narration":line,"visual":"Illustrate creator narration with original visuals and practical props.",
                                   "seconds":max(6,min(9,math.ceil(len(line.split())/2.8))),"scene_type":kind})
            else:
                scenes=value.get("scenes") if isinstance(value,dict) else value
            scenes=self._validate_scenes(scenes)
            value={"generation_mode":"creator_supplied","narration":" ".join(s["narration"] for s in scenes),"scenes":scenes}
        if board_changed and board is not None:
            scenes=self._validate_scenes(board.get("scenes") if isinstance(board,dict) else board)
            board={"scenes":scenes,"duration_seconds":sum(s["seconds"] for s in scenes),"format":"9:16","generation_mode":"creator_supplied"}
            if isinstance(payload.get("storyboard"),dict) and "world_plan" in payload["storyboard"]:
                from studio import world_story
                plan=world_story.validate(payload["storyboard"]["world_plan"])
                expected=world_story.scenes(plan)
                if " ".join(x["narration"] for x in expected)!=" ".join(x["narration"] for x in scenes):
                    raise WorkflowError("World Story shot plan must match the approved narration.")
                board["world_plan"]=plan
                board["generation_mode"]="world_story"
            elif (existing.get("creator_storyboard") or {}).get("world_plan"):
                prior=existing["creator_storyboard"]; prior_scenes=prior["scenes"]
                if scenes!=prior_scenes:
                    raise WorkflowError("World Story revisions require an updated word-timed shot plan. Original saved.")
                board=prior
        if value and board and " ".join(value["narration"].split())!=" ".join(" ".join(s["narration"] for s in board["scenes"]).split()):
            raise WorkflowError("Creator storyboard narration must match the creator script.")
        return value,board

    def revise_episode(self,episode_id,payload):
        if not isinstance(payload,dict):raise WorkflowError("Revision must be an object.")
        with self.connect(True) as c:
            e=self._episode(c,episode_id)
            if e["render"] or e["approval"] or e["publication"]:raise WorkflowError("Create a revised episode after registering a render or approval.")
            title=text(payload.get("title",e["title"]),"title",180)
            premise=text(payload.get("premise",e["premise"]),"original premise",3000)
            ids=payload.get("source_ids",e["source_ids"])
            if not isinstance(ids,list) or len(ids)>30:raise WorkflowError("Choose up to 30 source receipts.")
            ids=list(dict.fromkeys(positive_id(i,"source ID") for i in ids))
            for ident in ids:
                if not c.execute("SELECT 1 FROM sources WHERE id=?",(ident,)).fetchone():raise WorkflowError(f"Source {ident} does not exist.")
            custom,board=self._creator_content(payload,e)
            if (title,premise,ids,custom,board)==(e["title"],e["premise"],e["source_ids"],e["creator_script"],e["creator_storyboard"]):return e
            c.execute("""UPDATE episodes SET title=?,premise=?,source_ids=?,creator_script=?,creator_storyboard=?,
                research=NULL,script=NULL,storyboard=NULL,review=NULL,render_handoff=NULL,status='draft',revision=revision+1,updated_at=? WHERE id=?""",
                (title,premise,j(ids),j(custom) if custom else None,j(board) if board else None,utc_now(),episode_id))
            self._event(c,"owner","episode_revised","complete","Revised draft; prior research and scene artifacts invalidated.",episode_id)
            return self._episode(c,episode_id)

    def _source_receipts(self,c,episode):
        return [dict(c.execute("SELECT * FROM sources WHERE id=?",(sid,)).fetchone()) for sid in episode["source_ids"]]

    @staticmethod
    def _cues(receipts):
        words={"deadpan":("deadpan","serious","straight face","dry humour","dry humor"),
               "escalation":("escalat","three steps","step by step","twist"),
               "quick hook":("hook","first second","opening","fast"),
               "everyday objects":("object","household","ordinary","everyday"),
               "punchline":("punchline","payoff","reveal","unexpected")}
        return {label:[r["id"] for r in receipts if any(k in r["notes"].lower() for k in keys)]
                for label,keys in words.items() if any(any(k in r["notes"].lower() for k in keys) for r in receipts)}

    def generate_ideas(self,source_ids=None,limit=5):
        """Return distinct original absurd-comedy prompts, not current trends."""
        if source_ids is None:source_ids=[]
        if not isinstance(source_ids,list) or len(source_ids)>30 or type(limit) is not int or not 1<=limit<=10:
            raise WorkflowError("Choose up to 30 sources and 1–10 ideas.")
        ids=list(dict.fromkeys(positive_id(i,"source ID") for i in source_ids))
        with self.connect(True) as c:
            receipts=[]
            for ident in ids:
                r=c.execute("SELECT * FROM sources WHERE id=?",(ident,)).fetchone()
                if not r:raise WorkflowError(f"Source {ident} does not exist.")
                receipts.append(dict(r))
            norm=lambda s:" ".join(re.findall(r"[a-z0-9]+",s.lower()))
            used={norm(x[k]) for x in c.execute("SELECT title,premise FROM episodes") for k in ("title","premise")}
            used.update(norm(r["title"]) for r in receipts)
            from studio.story_room import list_ideas
            ideas=list_ideas(source_ids=ids,used=used,limit=limit)
            self._event(c,"research","ideas_generated","complete",f"Prepared {len(ideas)} distinct authored Story Room ideas; no external viewing.",
                        details={"count":len(ideas),"source_ids":ids,"observed_cues":self._cues(receipts)})
            return {"ideas":ideas,"generation_mode":"deterministic_original_bank",
                    "observed_cues":self._cues(receipts),"source_receipts":receipts,
                    "scope":"Creator's source notes supply format cues only. New independently curated Story Room premises; no claims about trending videos or performance."}

    def _research(self,e,receipts):
        return {"method":"retained_source_receipts" if receipts else "original_premise_only",
            "source_receipts":receipts,"claim":"The research stage uses retained receipts, not new remote viewing. Manual visual observations, official metadata and authorised local file analysis remain separately attributed.",
            "observed_cues":self._cues(receipts),
            "ideas":[{"title":e["title"],"original_premise":e["premise"],
                      "approach":"Deadpan mock practical advice: state the impossible everyday problem, three escalating tangible steps, original absurd punchline."},
                     {"title":"Alternative contrast","original_premise":e["premise"],
                      "approach":"Treat the absurd object like a serious office procedure; reveal its unexpected bureaucratic consequence."}]}

    def _template_script(self,e,reason=None):
        bank=next((x for x in IDEA_BANK if x[0].casefold()==e["title"].casefold() or x[1].casefold()==e["premise"].casefold()),None)
        if bank:
            _,premise,hook,steps,punchline=bank
        else:
            premise=e["premise"]
            topic=" ".join(premise.strip().rstrip(".!?").split()[:15])
            # Concrete props and bureaucratic escalation, rather than a
            # generic motivational script or a reconstruction of a clip.
            hook=f"Today's entirely unnecessary practical problem: {topic}."
            steps=("Give the main subject a tiny clipboard, a numbered ticket and an official name badge.",
                   "Measure absolutely everything with a ruler, write the result on a sticky note, then ask a teaspoon to inspect it.",
                   "Set up a miniature complaints desk and demand that all future questions arrive in triplicate.")
            punchline="The paperwork has been approved. Unfortunately, the main subject is now in charge of the entire house."
        if e["title"].casefold()=="why do self checkouts hate you?":
            scenes=[
              dict(title="The banana",narration="Ever put one banana in the bagging area and the machine acts like you've committed a crime?",visual="Barry puts a banana on the supermarket scales, then looks deeply offended.",seconds=7,scene_type="intro",location="shop",action="scan",character="barry",props=["checkout","banana"]),
              dict(title="Prove a point",narration="Barry takes it off. The machine asks for it back. So he stands on the scales to show it what an actual unexpected item looks like.",visual="Barry climbs onto the checkout scale, arms in defiant pose.",seconds=10,scene_type="reaction",location="shop",action="weigh",character="barry",props=["checkout"]),
              dict(title="Loose potatoes",narration="It prints a label. Loose potatoes. Two pounds seventy nine. The assistant sticks it on his forehead.",visual="Barry stares at camera with a small price label attached to his chest; receipt machine blinks.",seconds=7,scene_type="object",location="shop",action="label",character="barry",props=["checkout","price_tag"]),
              dict(title="Bargain",narration="A bloke scans Barry with his loyalty card. Suddenly he's half price.",visual="Barry holds a shopping basket while the checkout screen shows a discount.",seconds=5,scene_type="escalation",location="shop",action="scan",character="barry",props=["checkout","basket"]),
              dict(title="Produce section",narration="Barry's wife tries to take him home. The manager says he's already been purchased.",visual="Barry shuffles out of the supermarket with a price label and basket.",seconds=6,scene_type="inspection",location="street",action="walk",character="barry",props=["price_tag","basket"]),
              dict(title="Still waiting",narration="He's now sitting in a bloke's kitchen next to the onions. And somehow he's still waiting for assistance.",visual="Barry looking completely miserable beside onions on the kitchen worktop, price tag still on him.",seconds=7,scene_type="resolution",location="kitchen",action="sulk",character="barry",props=["price_tag","onion"])
            ]
            return {"generation_mode":"original_directed_story","fallback_reason":reason,"narration":" ".join(x["narration"] for x in scenes),"scenes":scenes,"note":"Original escalating mundane comedy; owner review required."}
        if e["title"].casefold()=="never shout encore on a plane":
            scenes=[
              dict(title="The mistake",narration="If you clap when a plane lands, never shout one more.",visual="Passenger in row twelve claps, nearby passengers stare.",seconds=4,scene_type="intro",location="aircraft_cabin",action="clap",character="milo",props=[]),
              dict(title="A dangerous misunderstanding",narration="A man did this in row twelve. The pilot thought he wanted another landing.",visual="Pilot reacts to the applause and moves the throttle.",seconds=5,scene_type="reaction",location="cockpit",action="pilot",character="captain",props=[]),
              dict(title="Again",narration="So they took off, landed, and took off again.",visual="A little jet banks and climbs from an airport runway.",seconds=4,scene_type="escalation",location="runway",action="takeoff",character="none",props=["airliner"]),
              dict(title="Airport side hustle",narration="By the sixth landing, the airport was selling tickets to watch him do it again.",visual="Airport terminal has a queue and an ENCORE ticket booth.",seconds=5,scene_type="inspection",location="terminal",action="queue",character="clerk",props=["ticket_booth"]),
              dict(title="The promotion",narration="When he finally got out, his suitcase had collected so many air miles it got promoted.",visual="Baggage conveyor delivers a suitcase wearing a captain's hat.",seconds=6,scene_type="object",location="baggage_claim",action="conveyor",character="milo",props=["captain_case"]),
              dict(title="Homeward bound",narration="It's now the captain of his flight home.",visual="A suitcase in captain's hat sits at the controls, eyes glowing. Cut to absurd reveal.",seconds=4,scene_type="resolution",location="cockpit",action="luggage_pilot",character="none",props=["captain_case"])
            ]
            return {"generation_mode":"original_directed_story","fallback_reason":reason,"narration":" ".join(x["narration"] for x in scenes),"scenes":scenes,"note":"Original cause-and-effect comedy with visual punchline; owner review required."}
        main_props=self._props(e["title"]+" "+premise,["clipboard"])
        scenes=[{"title":"Deadpan problem","narration":hook,"visual":premise[:550]+" Show an original everyday tabletop scene, mock-instruction framing.","seconds":7,"scene_type":"intro","character":"dex","props":main_props}]
        for i,(line,kind) in enumerate(zip(steps,("object","inspection","escalation")),1):
            scenes.append({"title":f"Step {i}","narration":f"Step {i}. {line}","visual":"Illustrate the literal absurd instruction with original objects and practical props: "+line,"seconds":9,"scene_type":kind,"character":"dex","props":self._props(line,main_props+["clipboard","receipt"])})
        scenes.append({"title":"Absurd payoff","narration":punchline,"visual":"Deadpan reaction; reveal the final ridiculous consequence: "+punchline,"seconds":7,"scene_type":"resolution","character":"dex","props":self._props(punchline,main_props+["bell","receipt"])})
        return {"generation_mode":"deterministic_original_template","fallback_reason":reason,
                "narration":" ".join(s["narration"] for s in scenes),"scenes":scenes,
                "note":"Original absurd-comedy template based on creator premise; human review still required."}

    def _local_script(self,e):
        from studio.story_room import script_for
        curated=script_for(e["title"],e["premise"])
        if curated:
            curated["scenes"]=self._validate_scenes(curated["scenes"])
            return curated,None
        root=os.getenv("STUDIO_OLLAMA_URL","").strip()
        model=os.getenv("STUDIO_OLLAMA_MODEL","").strip()
        if not root or not model:return self._template_script(e,"No local text model configured."),None
        try:
            u=urllib.parse.urlsplit(root)
            if u.scheme!="http" or u.hostname not in ("localhost","127.0.0.1","::1") or u.username or u.password or u.query or u.fragment:raise ValueError()
            prompt=("Write an ORIGINAL 30–45 second deadpan absurd-comedy mock practical tutorial using ONLY the creator premise below. "
                "Do not recreate a named video, lyrics, or existing script. Return JSON object with scenes: "
                "[{title,narration,visual,seconds,scene_type}], 4–7 scenes: intro, object, reaction, inspection, escalation, resolution only. "
                "An almost-believable opening that goes absurdly wrong, escalating cause and effect, and a visual punchline that pays off the original problem. Avoid repeated bureaucratic clipboard gags. Give each shot a distinct purposeful location or camera action. Keep the new professional native cast consistent: choose dex for the lead in new stories and none for object-only shots. Legacy auto, pip, milo, captain, clerk, barry remain available when explicitly requested. Use none for shots without people. No generic inspirational narration. "
                "Keep visuals original, no real people or copyrighted assets unless supplied and authorized. "
                "Premise:\n"+e["premise"])
            request={"model":model,"prompt":prompt,"stream":False,"format":"json","options":{"temperature":0.7}}
            req=urllib.request.Request(root.rstrip("/")+"/api/generate",data=j(request).encode(),headers={"Content-Type":"application/json"})
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(req,timeout=25) as res:raw=res.read(500001)
            if len(raw)>500000:raise ValueError()
            result=json.loads(json.loads(raw)["response"]);scenes=self._validate_scenes(result.get("scenes"))
            return {"generation_mode":"local_ollama","model":model,"narration":" ".join(s["narration"] for s in scenes),"scenes":scenes},None
        except (OSError,ValueError,TypeError,KeyError,WorkflowError,urllib.error.URLError):
            return self._template_script(e,"Configured local model unavailable or invalid output."),"Local generation failed; deterministic original template used."

    @staticmethod
    def _props(brief,defaults=()):
        pattern={"vending_machine":("vending machine","kiosk"),"storm_cloud":("storm cloud","thundercloud","rain cloud"),
                 "cloud":("cloud",),"clipboard":("clipboard","checklist"),"umbrella":("umbrella",),"receipt":("receipt","ticket"),
                 "warning_cone":("warning cone","cone"),"clock":("clock","alarm"),"parcel":("parcel","package","cardboard box"),
                 "bell":("bell",),"door":("door","doorway")}
        found=[k for k,terms in pattern.items() if any(re.search(r"\b"+re.escape(t)+r"\b",brief.lower()) for t in terms)]
        if "storm_cloud" in found and "cloud" in found:found.remove("cloud")
        return list(dict.fromkeys(found+list(defaults)))[:3]

    @staticmethod
    def _validate_scenes(scenes):
        if not isinstance(scenes,list) or not 4<=len(scenes)<=7:raise WorkflowError("A storyboard needs 4–7 scenes.")
        out=[]
        for row in scenes:
            if not isinstance(row,dict) or type(row.get("seconds")) is not int or not 2<=row["seconds"]<=18:raise WorkflowError("Invalid scene duration.")
            kind=text(row.get("scene_type"),"scene type",40)
            if kind not in SCENE_TYPES:raise WorkflowError("Unsupported scene type.")
            clean={"title":text(row.get("title"),"scene title",120),"narration":text(row.get("narration"),"narration",600),
                        "visual":text(row.get("visual"),"visual brief",800),"seconds":row["seconds"],"scene_type":kind}
            if "props" in row:
                props=row["props"]
                if not isinstance(props,list) or len(props)>3 or any(not isinstance(p,str) or p not in PROPS+("lemon","trolley")+EVERYDAY for p in props):raise WorkflowError("Unsupported typed render props.")
                clean["props"]=list(dict.fromkeys(props))
            else:clean["props"]=Store._props(clean["visual"]+" "+clean["narration"],["clipboard"] if kind=="inspection" else ["parcel"])
            location=row.get("location","station");action=row.get("action","idle");character=row.get("character","auto")
            if character=="merv" or location=="parking" or any(p in ("lemon","trolley")+EVERYDAY for p in clean["props"]):
                from studio.poly_timing import validate_scene
                try: validate_scene({**clean,"character":character,"location":location,"action":action})
                except ValueError as exc:raise WorkflowError(str(exc)) from None
            else:
                if location not in LOCATIONS or action not in ACTIONS:raise WorkflowError("Unsupported location or action.")
                if character not in CHARACTERS:raise WorkflowError("Unsupported character.")
            clean["location"]=location;clean["action"]=action;clean["character"]=character
            from studio.gags import keep
            clean.update(keep(row))
            out.append(clean)
        if not 20<=sum(r["seconds"] for r in out)<=60:raise WorkflowError("Storyboard should total 20–60 seconds.")
        return out

    def _make_stage(self,e,stage,sources):
        if stage=="research":return self._research(e,sources),None
        if stage=="script":
            if not e["research"]:raise WorkflowError("Complete research first.")
            if e["creator_script"]:return e["creator_script"],None
            if e["creator_storyboard"]:
                scenes=e["creator_storyboard"]["scenes"]
                return {"generation_mode":"creator_supplied","narration":" ".join(s["narration"] for s in scenes),"scenes":scenes},None
            return self._local_script(e)
        if stage=="storyboard":
            if not e["script"]:raise WorkflowError("Generate a script first.")
            if e["creator_storyboard"]:return {**e["creator_storyboard"],"title":e["title"],"narration":e["script"]["narration"]},None
            scenes=self._validate_scenes(e["script"]["scenes"])
            return {"title":e["title"],"narration":e["script"]["narration"],"scenes":scenes,"duration_seconds":sum(s["seconds"] for s in scenes),"format":"9:16","generation_mode":"scene_planning_only","render_note":e["script"].get("render_note"),
                    "renderer_scope":"Typed local props are illustrative; unsupported visual prose may not be rendered literally."},None
        if stage=="review":
            if not e["storyboard"]:raise WorkflowError("Complete the storyboard first.")
            scenes=self._validate_scenes(e["storyboard"]["scenes"]);duration=sum(x["seconds"] for x in scenes)
            checks=[{"name":"Scene count and duration","passed":20<=duration<=60},
                    {"name":"Narration and visual brief present","passed":all(x["narration"] and x["visual"] for x in scenes)},
                    {"name":"Estimated narration pacing","passed":all(len(x["narration"].split())<=x["seconds"]*3+2 for x in scenes)},
                    {"name":"Source scope disclosed","passed":bool(e["research"] and e["research"].get("claim"))}]
            return {"passed":all(x["passed"] for x in checks),"checks":checks,"opusjake_review":__import__("studio.creative_review",fromlist=["review_story"]).review_story(scenes),"creative_review":{"locations":len(set(x["location"] for x in scenes)),"action_types":len(set(x["action"] for x in scenes)),"advisory":"Aim for at least three visibly distinct locations and a concrete visual payoff. Humour must be reviewed by a human."},"note":"Structural review only. No automated copyright, audience performance, or final render quality guarantee. Owner approval required."},None
        if stage=="render_handoff":
            if not (e["review"] and e["review"].get("passed")):raise WorkflowError("A passing structural review is required.")
            return {"status":"handoff_ready","title":e["title"],"narration":e["script"]["narration"],"format":"9:16","duration_seconds":e["storyboard"]["duration_seconds"],
                    "scenes":e["storyboard"]["scenes"],"note":"Plan only. No rendered media exists until a real local artifact is registered."},None
        if stage=="publish_dry_run":
            if not (e["approval"] and e["approval"]["decision"]=="approved"):raise WorkflowError("Owner approval required before publication dry-run.")
            if not e["render"]:raise WorkflowError("Register an actual render before publication dry-run.")
            if not e["schedule"]:raise WorkflowError("Schedule the episode before publication dry-run.")
            if e["schedule"]["when"]>utc_now():raise WorkflowError("Scheduled time has not arrived.")
            render=e["render"];p=(self.render_root/render["path"]).resolve()
            if not p.is_relative_to(self.render_root) or not p.is_file() or p.stat().st_size!=render["bytes"] or self._hash(p)!=render["sha256"]:
                raise WorkflowError("Registered render is missing or changed.")
            return {"mode":"dry_run","status":"dry_run_complete","platforms":e["schedule"]["platforms"],"when":utc_now(),
                    "external_post_id":None,"live_posted":False,"note":"Local publication readiness checked; no network post or audience metrics."},None
        raise WorkflowError("Unknown agent stage.")

    def advance(self,episode_id,stage):
        episode_id=positive_id(episode_id)
        stage=text(stage,"stage",40).lower().replace("-","_")
        aliases={"generate_script":"script","render":"render_handoff","publish":"publish_dry_run","dry_run":"publish_dry_run"}
        stage=aliases.get(stage,stage)
        if stage not in STAGES:raise WorkflowError("Unknown agent stage.")
        agent,column,status,xp=STAGES[stage]
        key=(episode_id,stage)
        claimed=False
        try:
            with self.connect() as c:
                e=self._episode(c,episode_id)
                if e[column] is not None:return e
                if e["approval"] and e["approval"]["decision"]=="rejected":raise WorkflowError("Rejected episode cannot advance; create a revised draft.")
                receipts=self._source_receipts(c,e) if stage=="research" else []
            with self._active_lock:
                if key in self._active:raise WorkflowError("That episode stage is already running.")
                self._active[key]={"agent":agent,"episode_id":episode_id,"action":stage,"started_at":utc_now()}
                claimed=True
            self.log(agent,stage,"running",f"{stage.replace('_',' ').title()} started.",episode_id)
            result,fallback=self._make_stage(e,stage,receipts)
            if stage=="review" and not result["passed"]:status="review_failed";xp=0
            with self.connect(True) as c:
                fresh=self._episode(c,episode_id)
                if fresh[column] is not None:return fresh
                if fresh["revision"]!=e["revision"]:raise WorkflowError("Episode changed; retry the stage.")
                updated=self._update(c,fresh,column,result,status)
                if fallback:self._event(c,agent,stage+"_provider","error",fallback,episode_id)
                self._event(c,agent,stage,"complete" if xp else "blocked",
                            f"{stage.replace('_',' ').title()} completed." if xp else "Review failed.",
                            episode_id,{"mode":result.get("generation_mode") or result.get("mode"),"verified_live_post":False},xp)
                return updated
        except WorkflowError as error:
            # Errors are durable, but never overwrite existing episode stage artifacts.
            with self.connect(True) as c:
                if c.execute("SELECT 1 FROM episodes WHERE id=?",(episode_id,)).fetchone():
                    self._event(c,agent,stage,"blocked",str(error),episode_id)
            raise
        except Exception as error:
            # No provider response, credentials, prompt or private path in logs.
            try:
                with self.connect(True) as c:
                    if c.execute("SELECT 1 FROM episodes WHERE id=?",(episode_id,)).fetchone():
                        self._event(c,agent,stage,"error","Stage failed: "+type(error).__name__,episode_id)
            except Exception:pass
            raise WorkflowError("Agent stage failed; see audit events.") from None
        finally:
            if claimed:
                with self._active_lock:self._active.pop(key,None)

    @staticmethod
    def _hash(p):
        h=hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
        return h.hexdigest()

    def record_render(self,episode_id,path,metadata=None):
        try:return self._record_render(episode_id,path,metadata)
        except WorkflowError as exc:
            try:self.log("renderer","render_recorded","blocked",str(exc),episode_id)
            except WorkflowError:pass
            raise

    def _record_render(self,episode_id,path,metadata=None):
        episode_id=positive_id(episode_id)
        name=text(str(path),"render path",1024)
        p=Path(name)
        p=(self.render_root/p).resolve() if not p.is_absolute() else p.resolve()
        if not p.is_relative_to(self.render_root) or p.suffix.lower() not in (".mp4",".mov",".webm") or not p.is_file():raise WorkflowError("Choose an existing video file within the configured render folder.")
        size=p.stat().st_size
        if not 1<=size<=1024**3:raise WorkflowError("Rendered file must be nonempty and at most 1 GiB.")
        if metadata is not None and (not isinstance(metadata,dict) or len(j(metadata))>16000):raise WorkflowError("Render metadata is invalid.")
        try:
            probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,width,height",
                              "-of","json",str(p)],capture_output=True,timeout=15,check=True)
            data=json.loads(probe.stdout)
            video=next(x for x in data["streams"] if x.get("codec_type")=="video")
            duration=float(data["format"]["duration"])
            if not math.isfinite(duration) or not 0<duration<=600 or not 0<int(video["width"])<=8192 or not 0<int(video["height"])<=8192:raise ValueError()
        except (OSError,ValueError,TypeError,KeyError,StopIteration,subprocess.SubprocessError):
            raise WorkflowError("Could not verify a readable video stream with ffprobe.") from None
        artifact={"path":str(p.relative_to(self.render_root)),"bytes":size,"sha256":self._hash(p),"metadata":metadata or {},
                  "video_probe":{"duration_seconds":round(duration,3),"width":int(video["width"]),"height":int(video["height"])},
                  "registered_at":utc_now(),"scope":"File bytes and readable video stream verified with ffprobe; supplied metadata and creative quality are not independently verified."}
        with self.connect(True) as c:
            e=self._episode(c,episode_id)
            if not e["render_handoff"]:raise WorkflowError("Complete a render handoff first.")
            if e["render"]:
                if e["render"]["sha256"]==artifact["sha256"] and e["render"]["path"]==artifact["path"]:return e
                if (e["render"].get("metadata",{}).get("quality")=="preview"
                    and artifact["metadata"].get("quality")=="full" and int(video["width"])==1080 and int(video["height"])==1920
                    and not e["approval"] and not e["schedule"] and not e["publication"]):
                    old=e["render"]
                    e=self._update(c,e,"render",artifact,"rendered")
                    self._event(c,"renderer","preview_upgraded","complete","Verified full-resolution replacement; review the new render.",episode_id,
                                {"previous_sha256":old["sha256"],"previous_path":old["path"],"new_sha256":artifact["sha256"]},0)
                    return e
                raise WorkflowError("A different render is already registered; create a revised episode.")
            if e["approval"] and e["approval"]["decision"]=="rejected":raise WorkflowError("Rejected episode cannot be rendered.")
            e=self._update(c,e,"render",artifact,"rendered")
            self._event(c,"renderer","render_recorded","complete","Registered and hashed an existing local video artifact.",episode_id,{"bytes":size},40)
            return e

    def approve(self,episode_id,decision,notes=""):
        decision=text(decision,"decision",30).lower()
        decision={"approve":"approved","reject":"rejected"}.get(decision,decision)
        if decision not in ("approved","rejected"):raise WorkflowError("Choose approve or reject.")
        notes=text(notes,"approval notes",2000,False)
        with self.connect(True) as c:
            e=self._episode(c,episode_id)
            if e["approval"]:
                if e["approval"]["decision"]==decision and e["approval"]["notes"]==notes:return e
                raise WorkflowError("Approval decision already recorded; use a revised episode.")
            if not (e["review"] and e["review"]["passed"]):raise WorkflowError("A passing review is required.")
            if decision=="approved" and not e["render"]:raise WorkflowError("Review the actual registered render before approving.")
            from studio.world_story import plan_for
            if decision=="approved" and plan_for(e) and (e["render"].get("metadata") or {}).get("quality")!="full":
                raise WorkflowError("Review the full World Story film before final approval; previews do not count.")
            e=self._update(c,e,"approval",{"decision":decision,"notes":notes,"at":utc_now(),"actor":"owner"},decision)
            self._event(c,"owner","approval","complete",f"Owner decision: {decision}.",e["id"],xp=10 if e["render"] else 0)
            if decision=="approved":
                self._event(c,"writer","idea_approved","complete","You approved this idea: +10 XP.",e["id"],xp=10)
                self._daily_bonus(c)
            elif not notes.startswith("Replaced by episode"):
                self._event(c,"writer","idea_binned","complete","You binned this idea: -5 XP.",e["id"],xp=-5)
            return e

    def reopen(self,episode_id):
        """The owner changed their mind: the video goes back to waiting for a decision, and its XP is undone."""
        from studio import kit,notes,social_queue
        kit.init(self);notes.init(self);social_queue.init(self)
        with self.connect(True) as c:
            e=self._episode(c,episode_id)
            if not e["approval"]:return e
            if str(e["approval"].get("notes") or "").startswith("Replaced by episode"):raise WorkflowError("A newer version replaced this one. Change that one instead.")
            if e["publication"] or c.execute("SELECT 1 FROM posted WHERE episode_id=?",(e["id"],)).fetchone() or c.execute("SELECT 1 FROM social_jobs WHERE episode_id=? AND status NOT IN ('failed','cancelled')",(e["id"],)).fetchone():
                raise WorkflowError("This one has already been posted, so it stays as it is here. Delete the post in the app if you want it gone.")
            was=e["approval"]["decision"]
            c.execute("UPDATE episodes SET approval=NULL,schedule=NULL,status=?,revision=revision+1,updated_at=? WHERE id=?",("rendered" if e["render"] else "reviewed",utc_now(),e["id"]))
            c.execute("DELETE FROM post_plan WHERE episode_id=?",(e["id"],))
            # The decision's XP is taken back, so deciding again counts once.
            c.execute("UPDATE events SET xp=0 WHERE episode_id=? AND action IN ('approval','idea_approved','idea_binned')",(e["id"],))
            self._event(c,"owner","decision_undone","complete",f"You changed your mind; it was {was} before.",e["id"])
            return self._episode(c,e["id"])

    def _daily_bonus(self,c):
        """50 XP once a UK day, when the tenth video is approved."""
        from studio.missions import BONUS_AT,BONUS_XP,approved_today,uk_day_bounds
        if approved_today(c)<BONUS_AT:return
        start,end=uk_day_bounds()
        if c.execute("SELECT 1 FROM events WHERE action='daily_bonus' AND created_at>=? AND created_at<?",(start,end)).fetchone():return
        self._event(c,"scheduler","daily_bonus","complete",f"{BONUS_AT} videos approved today: bonus {BONUS_XP} XP.",xp=BONUS_XP)

    def schedule(self,episode_id,when,platforms):
        when=timestamp(when)
        if not isinstance(platforms,list) or not 1<=len(platforms)<=6:raise WorkflowError("Choose at least one platform.")
        targets=list(dict.fromkeys(platform(x) for x in platforms))
        with self.connect(True) as c:
            e=self._episode(c,episode_id)
            if not e["approval"] or e["approval"]["decision"]!="approved" or not e["render"]:raise WorkflowError("Approve a registered render before scheduling.")
            if e["publication"]:raise WorkflowError("Dry-run already completed for this episode.")
            if e["schedule"] and e["schedule"]["when"]==when and e["schedule"]["platforms"]==targets:return e
            schedule={"when":when,"platforms":targets,"mode":"dry_run_only","scheduled_at":utc_now()}
            prior=bool(e["schedule"]);e=self._update(c,e,"schedule",schedule,"scheduled")
            self._event(c,"scheduler","rescheduled" if prior else "schedule","complete","Saved a local dry-run schedule.",e["id"],xp=0 if prior else 10)
            return e

    def run_due(self,now=None):
        cutoff=timestamp(now) if now else utc_now()
        with self.connect() as c:ids=[r[0] for r in c.execute("SELECT id FROM episodes WHERE status='scheduled' AND publication IS NULL ORDER BY id")]
        result=[]
        for ident in ids:
            e=self.get_episode(ident)
            if e["schedule"]["when"]<=cutoff:
                try:result.append(self.advance(ident,"publish_dry_run"))
                except WorkflowError as exc:result.append({"id":ident,"error":str(exc)})
        return result

    def record_metrics(self,payload):
        if not isinstance(payload,dict):raise WorkflowError("Metric receipt must be an object.")
        p=platform(payload.get("platform"));post=text(payload.get("external_post_id"),"external post ID",300)
        observed=timestamp(payload.get("observed_at") or utc_now())
        if observed>utc_now():raise WorkflowError("Observed timestamp cannot be in the future.")
        source=text(payload.get("source") or "manual","source",60).lower()
        if source!="manual":raise WorkflowError("No authenticated analytics connector configured; only labeled manual receipts accepted.")
        ep=payload.get("episode_id")
        if ep is not None:ep=positive_id(ep,"episode ID")
        values=counts(payload)
        fingerprint=hashlib.sha256(j([p,post,observed,values,source]).encode()).hexdigest()
        with self.connect(True) as c:
            prior=c.execute("SELECT episode_id FROM metric_posts WHERE platform=? AND external_post_id=?",(p,post)).fetchone()
            if ep is not None:self._episode(c,ep)
            if prior and prior["episode_id"] is not None:
                if ep is not None and prior["episode_id"]!=ep:raise WorkflowError("This post is already linked to a different episode.")
                ep=prior["episode_id"]
            if prior:
                if ep is not None:c.execute("UPDATE metric_posts SET episode_id=? WHERE platform=? AND external_post_id=?",(ep,p,post))
            else:c.execute("INSERT INTO metric_posts(platform,external_post_id,episode_id) VALUES(?,?,?)",(p,post,ep))
            existing=c.execute("SELECT * FROM metrics WHERE fingerprint=?",(fingerprint,)).fetchone()
            if existing:return {**dict(existing),"episode_id":ep,"verified":False,"deduplicated":True}
            correction=bool(c.execute("SELECT 1 FROM metrics WHERE platform=? AND external_post_id=? AND observed_at=?",(p,post,observed)).fetchone())
            ident=c.execute("""INSERT INTO metrics(platform,external_post_id,episode_id,observed_at,views,likes,comments,shares,source,fingerprint,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(p,post,ep,observed,values["views"],values["likes"],values["comments"],values["shares"],source,fingerprint,utc_now())).lastrowid
            # Last receipt for each observed timestamp is canonical. If a correction
            # removes the sole crossing, deactivate that award; never award a duplicate.
            canonical=c.execute("""SELECT m.id,m.views,m.source FROM metrics m WHERE m.platform=? AND m.external_post_id=? AND m.id IN
                (SELECT MAX(id) FROM metrics WHERE platform=? AND external_post_id=? GROUP BY observed_at) ORDER BY observed_at,id""",(p,post,p,post)).fetchall()
            for threshold,points in MILESTONES.items():
                crossing=next((x for x in canonical if x["views"]>=threshold),None)
                old=c.execute("SELECT active FROM milestones WHERE platform=? AND external_post_id=? AND threshold=?",(p,post,threshold)).fetchone()
                if crossing and not old:
                    c.execute("INSERT INTO milestones VALUES(?,?,?,?,?,?,?,?)",(p,post,threshold,points,crossing["id"],crossing["id"],1,utc_now()))
                elif old:
                    c.execute("UPDATE milestones SET active=?,supporting_receipt_id=? WHERE platform=? AND external_post_id=? AND threshold=?",
                        (int(crossing is not None),crossing["id"] if crossing else None,p,post,threshold))
            self._event(c,"analytics","metric_correction" if correction else "metric_receipt","complete",
                "Stored manual analytics receipt; not independently verified.",ep,{"metric_id":ident,"source":source})
            row=dict(c.execute("SELECT * FROM metrics WHERE id=?",(ident,)).fetchone())
            return {**row,"verified":False,"deduplicated":False}

    def state(self):
        with self._active_lock:active=[dict(r) for r in self._active.values()]
        with self.connect() as c:
            c.execute("BEGIN")
            sources=[dict(r) for r in c.execute("SELECT * FROM sources ORDER BY id DESC LIMIT 500")]
            episodes=[self._episode(c,r[0]) for r in c.execute("SELECT id FROM episodes ORDER BY id DESC LIMIT 500")]
            events=[self._event_row(r) for r in c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 500")]
            metrics=[{**dict(r),"verified":False} for r in c.execute("""SELECT m.id,m.platform,m.external_post_id,p.episode_id,
                m.observed_at,m.views,m.likes,m.comments,m.shares,m.source,m.created_at FROM metrics m JOIN metric_posts p
                USING(platform,external_post_id) ORDER BY m.id DESC LIMIT 500""")]
            base={r["agent"]:r["xp"] for r in c.execute("SELECT agent,MAX(0,SUM(xp)) AS xp FROM events WHERE xp!=0 GROUP BY agent")}
            bonus={};milestones=[];pending_points=0
            for row in c.execute("""SELECT m.*,p.episode_id,source.source AS provenance FROM milestones m JOIN metric_posts p USING(platform,external_post_id)
                LEFT JOIN metrics source ON source.id=COALESCE(m.supporting_receipt_id,m.first_receipt_id)
                ORDER BY m.awarded_at DESC"""):
                r=dict(row);participants=[]
                if r["episode_id"] is not None:
                    participants=[x[0] for x in c.execute("SELECT DISTINCT agent FROM events WHERE episode_id=? AND status='complete' AND xp>0 ORDER BY agent",(r["episode_id"],)) if x[0] in AGENTS]
                r["participants"]=participants
                # This build only admits manual receipts. They are useful
                # observations, not authenticated platform evidence or earned XP.
                r["verified"]=False;r["status"]="pending_verification" if r["active"] else "corrected_below_threshold"
                if r["active"]:pending_points+=r["points"]
                milestones.append(r)
            agents=[]
            for name,(label,availability) in AGENTS.items():
                last=c.execute("SELECT action,status,created_at FROM events WHERE agent=? ORDER BY id DESC LIMIT 1",(name,)).fetchone()
                agents.append({"name":name,"label":label,"stage":name,"availability":availability,
                    "last_action":last["action"] if last else None,"last_status":last["status"] if last else "idle",
                    "last_at":last["created_at"] if last else None,"active_jobs":[x for x in active if x["agent"]==name],"is_working":any(x["agent"]==name for x in active),"xp":base.get(name,0)+bonus.get(name,0),
                    "workflow_xp":base.get(name,0),"milestone_xp":bonus.get(name,0)})
            leaderboard=sorted([{"name":a["name"],"label":a["label"],"xp":a["xp"],"workflow_xp":a["workflow_xp"],"milestone_xp":a["milestone_xp"]} for a in agents],key=lambda a:(-a["xp"],a["name"]))
            if base.get("owner"):leaderboard.append({"name":"owner","label":"Owner review","xp":base["owner"],"workflow_xp":base["owner"],"milestone_xp":0})
            leaderboard.sort(key=lambda a:(-a["xp"],a["name"]))
            if bonus.get("unattributed"):leaderboard.append({"name":"unattributed","label":"Unlinked manual milestones","xp":bonus["unattributed"],"workflow_xp":0,"milestone_xp":bonus["unattributed"]})
            return {"sources":sources,"episodes":episodes,"events":events,"agents":agents,"metrics":metrics,
                    "milestones":milestones,"leaderboard":leaderboard,"xp":{"workflow":sum(base.values()),"milestones":sum(bonus.values()),"pending_milestone_points":pending_points,"total":sum(base.values())+sum(bonus.values()),
                    "scope":"Workflow XP for actual completed actions. Manual milestone receipts are pending verification and earn no audience XP. No authenticated analytics or real posting."},
                    "connectors":{"youtube_metadata":"configured" if os.getenv("YOUTUBE_API_KEY") else "not_configured",
                    "text_model":"configured" if os.getenv("STUDIO_OLLAMA_URL") and os.getenv("STUDIO_OLLAMA_MODEL") else "template",
                    "publishing":"authorized_queue" if os.getenv("STUDIO_ENABLE_SOCIAL_POSTING")=="1" else "locked","analytics":"manual_only"}}


def init(db_path):
    """Convenience factory for the dashboard and CLI."""
    return Store(db_path)

