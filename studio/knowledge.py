"""What Jarvis knows. Two kinds of answer, and never a guess:

- live: read from the studio's own records at the moment you ask (videos, scripts, ideas, agents, results).
- handbook: how the studio works, written once here and kept next to the code it describes.

If neither covers a question, the PC's model may answer from these same facts, or Jarvis says he does not know.
"""
import json
import re
from datetime import datetime, timezone

from studio import kit, missions, notes, production

STOP = set("a an and are about any all as at be been but by can could did do does doing done for from get give go going got had has have he her his how i if in is it its just "
           "know let like me more my no not of on or our please say she so some tell than that the their them then there these they this to up us want was we were what whats when where "
           "which who why will with would you your jarvis video videos thing things much many".split())

# Every entry: words that point at it, then the answer in plain speech.
HANDBOOK = (
    ("overview project storyline studio app site purpose point idea whole explain", "Storyline is your video studio. A team of agents finds ideas, writes scripts, plans the shots and films short 3D clay videos on your PC. You approve them, then you post them yourself. Nothing is ever posted without you."),
    ("agents team staff people robots crew who roles jobs works", "There are eight on the team. Robin researches, Wren writes, Sketch plans the shots and Quinn checks quality. The render agent films, and the scheduler, publisher and analytics agent look after dates, posting and results. The robots on the factory floor are the machines; the agents are upstairs."),
    ("robin researcher", "Robin is the researcher. He watches what is popular on YouTube Shorts, thinks up everyday mistakes with daft results, and keeps the idea bank full. He also hunts for your opening line."),
    ("wren writer", "Wren is the writer. She turns an idea into six lines, tries a few versions of each, and keeps going until the reviewer gives it seven out of ten."),
    ("sketch storyboard artist planner", "Sketch is the storyboard artist. Sketch decides what happens on screen for each line, who else is in the shot, and writes the messages on any phones."),
    ("quinn reviewer quality checks marks marking", "Quinn is the reviewer. Quinn marks every idea, opening line and script out of ten, checks a stranger could follow the story, and sends weak ones back."),
    ("process steps line stages journey start finish pipeline production made making work", "An idea goes down the line like this: research, script, storyboard, quality check, your OK, filming, your approval, publishing, results. Each stop on the factory floor is one of those steps."),
    ("research robin ideas bank find finds youtube search trends popular", "Robin searches YouTube Shorts for what is popular, thinks of everyday mistakes that lead to something daft, and Quinn marks each out of ten. The good ones go in the idea bank for Wren."),
    ("script writes writing six lines structure blueprint", "Every script is six lines. One: a small mistake and an impossible result. Two: don't do the obvious. Three: instead, do this. Four: somebody ordinary says something. Five: by a named day it has got out of hand, with a number. Six: a flat bit of advice. A script needs seven out of ten from the reviewer or it is thrown away."),
    ("pc computer strain slow hot loud fan pause stop gentle graphics card busy effort", "In Settings you choose how hard your PC works: only when you are not using it, gently any time, flat out, or stopped. When you are not using it is the normal one: filming stops within seconds of you touching the PC and carries on from the same frame once it has been left for five minutes."),
    ("edit editing style cut cuts transitions camera shots joins", "Films open on one unbroken flight down to the character. After that it is plain cuts every one to two seconds, always on the edge of a word, and every cut shows exactly what is being said at that moment, acted out over the top: say it follows you home and it hops along behind him. There are about 50 of these actions, each with its own sounds at the right moment, and they happen wherever the words say: dig up the garden is filmed in a garden. The thing itself has arms, shoes, a mouth and eyes that blink, and everything jumps when there is a bang. The writer may only write what can be seen; a line with nothing to look at goes back. Before filming, every shot is checked at its start, middle and end to be sure the action is in the picture. The camera is always slowly pushing in. No flashes, wipes or blur."),
    ("captions caption words yellow text subtitles", "Captions show one or two words at a time in the same spot, white, with the word that matters in yellow. They are real 3D letters."),
    ("phone phones tablet laptop screen messages texts", "Phones, tablets and laptops have real screens. The storyboard artist writes the messages to fit the story, and you can change them by telling me in the editor."),
    ("voice voices voiced narrator speaks talking sound accent storyteller", "The narrator is an invented British voice made on your PC for free. It is not a copy of anyone real."),
    ("opening line hook start starts first words catchphrase signature", "Every video starts with the same few words, so people know it is yours. Robin and Wren come up with them, Quinn marks them, and you choose on the Scripts page."),
    ("swear swearing rude language tone polite clean cheeky", "You set how they talk on the Scripts page: clean, cheeky or sweary. Even on sweary it is one or two proper swear words a script, and never in the first line, because that is also the title."),
    ("approve approval ok film filming before permission", "Two yeses are yours. First you read the script and press Film this one. Then you watch the finished video and approve it, send notes back, or bin it. You can switch off the first one on the Scripts page."),
    ("notes change fix editor frame edit feedback", "Open a video, pause on the frame, tap what you do not like and tell me what to change. Only the lines you changed are filmed again."),
    ("filming works pc computer worker window on off offline connected blender render graphics card", "Filming, writing and the voice all happen on your PC, for free, in the window called Start-Render-Worker. If that is closed or the PC is asleep, the site still works but nothing new gets written or filmed."),
    ("cost price money free pay paid subscription bill", "The writing, voice and filming run free on your own PC. The site is hosted on Railway, which is the only thing that can cost anything. Nobody here can spend money or sign up to anything without you."),
    ("post posting publish tiktok instagram youtube upload schedule calendar", "Posting is off. When you approve a video you get the captions to copy, you post it yourself, then add the link and the views. The Calendar is for planning which day."),
    ("results views analytics performance learn", "You add the views after you post. The openings that did best are shown to Wren so the next scripts learn from them. Nothing on that page is made up."),
    ("xp level levels points missions awards trophies", "You and the agents earn XP for real work. A yes is worth 10 XP and a binned idea costs 5. Missions count real things, like videos approved today, and awards unlock from them."),
    ("tower building rooms cinema gallery deck hall inside", "The Tower has four rooms: the Welcome hall with your trophies, the Screening room to watch films, the Cast gallery to approve characters, and the Sky deck with the whole studio on screens."),
    ("cast characters sets places approve gallery", "Videos only use characters and places you have approved, in Cast and sets or in the Tower's gallery."),
    ("factory floor belt outside view move around controls keys drag", "Tap a station or use the arrow keys to move along the line. In the outside view, drag to look round and scroll or pinch to come closer. The lift on the right goes between floors and the Tower."),
    ("rules never copyright copy real people privacy safe", "The rules: never copy anyone's character, jokes or lines, no real people's faces or voices, no made-up numbers, and nothing is posted or paid for without your yes."),
    ("jarvis you yourself help do", "I can tell you what is happening, answer anything about the studio, take you to any page or room, and change a video when you tell me what is wrong with it."),
)


def words(text):
    return [w for w in re.findall(r"[a-z0-9']+", str(text).lower().replace("’", "'")) if w not in STOP]


def _stem(w):
    return re.sub(r"(?:'s|ing|ed|es|s)$", "", w) if len(w) > 4 else w


def _short(title):
    t = re.sub(r"^what to do if\s+(?:you\s+)?", "", str(title), flags=re.I)
    return t[:1].upper() + t[1:]


def _many(n, one, more=None):
    return f"{n} {one if n == 1 else more or one + 's'}"


def _ago(stamp):
    try:
        s = (datetime.now(timezone.utc) - datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).astimezone(timezone.utc)).total_seconds()
    except ValueError:
        return ""
    return "just now" if s < 90 else f"{round(s / 60)} minutes ago" if s < 5400 else f"{round(s / 3600)} hours ago" if s < 129600 else f"{round(s / 86400)} days ago"


class Facts:
    """Everything true right now, read once per question."""

    def __init__(self, store, desk=None, bank=(), style=None, online=False, needs_ok=lambda e: False, unwritten=lambda e: False, jobs=None):
        kit.init(store)
        self.store, self.desk, self.bank, self.style, self.online, self.jobs = store, desk or {}, list(bank), style or {}, online, jobs or {}
        self.episodes = [e for e in store.state()["episodes"] if not production.parked(e)]
        self.needs_ok, self.unwritten = needs_ok, unwritten

    def live(self):
        return [e for e in self.episodes if not e.get("approval")]

    def watch(self):
        return [e for e in self.live() if e.get("render")]

    def read(self):
        return [e for e in self.live() if e.get("storyboard") and not e.get("render") and not self.unwritten(e) and self.needs_ok(e)]

    def filming(self):
        return [(e, self.jobs.get(str(e["id"]))) for e in self.live() if (self.jobs.get(str(e["id"])) or {}).get("status") == "running"]

    def state_of(self, e):
        decision = (e.get("approval") or {}).get("decision")
        job = self.jobs.get(str(e["id"])) or {}
        if decision:
            return "approved" if decision == "approved" else "binned"
        if e.get("render"):
            return "filmed and waiting for you to watch"
        if job.get("status") == "running":
            total = job.get("frames_total")
            return f"being filmed, {round(100 * (job.get('frames_rendered') or 0) / total)}% done" if total else "about to be filmed"
        if job.get("status") == "failed":
            return "stuck: filming stopped. " + str(job.get("error") or "")[:120]
        if self.unwritten(e):
            return "still being written"
        if e.get("storyboard") and self.needs_ok(e):
            return "written and waiting for your OK to film"
        return "next to be filmed" if e.get("storyboard") else "just an idea so far"


def _video(f, low):
    m = re.search(r"\b(?:video|episode|script|number|no\.?) ?#?(\d+)\b", low)
    if m:
        return next((e for e in f.episodes if e["id"] == int(m[1])), None), int(m[1])
    asked = {_stem(w) for w in words(low)}
    best = max(f.episodes, key=lambda e: len(asked & {_stem(w) for w in words(e["title"])}), default=None)
    if best and len(asked & {_stem(w) for w in words(best["title"])}) >= 2:
        return best, best["id"]
    # One word is enough when only one video has it, and the question is about a video: "the phone script".
    if re.search(r"\b(video|script|one|film|story)\b", low):
        for w in asked:
            has = [e for e in f.episodes if w in {_stem(x) for x in words(e["title"])}]
            if len(has) == 1:
                return has[0], has[0]["id"]
    return None, None


def _about_video(f, e, low):
    said = f"Number {e['id']}, {_short(e['title'])}, is {f.state_of(e)}."
    scenes = (e.get("storyboard") or {}).get("scenes") or []
    if re.search(r"\b(script|say|says|said|lines?|words|read|story|about|happens)\b", low) and scenes and not f.unwritten(e):
        return said + " It goes: " + " ".join(s["narration"] for s in scenes)
    if re.search(r"\b(why|check|quality|failed|wrong|problem)\b", low):
        bad = [c["name"] for c in (e.get("review") or {}).get("checks", []) if not c.get("passed")]
        said += " Quinn's checks: " + ("problems with " + ", ".join(bad) if bad else "all passed") + "." if e.get("review") else ""
    if re.search(r"\b(note|notes|change|changed|version|versions)\b", low):
        _, ids = notes.family(f.store, e["id"])
        if len(ids) > 1:
            said += f" There are {len(ids)} versions, this is number {ids.index(e['id']) + 1}."
    posted = kit.post_view(f.store, e["id"]).get("posted") if (e.get("approval") or {}).get("decision") == "approved" else None
    if posted:
        said += " Posted: " + ", ".join(f"{p['platform'].replace('_', ' ')} with {p['views']:,} views" if p.get("views") is not None else p["platform"].replace("_", " ") for p in posted) + "."
    return said


def _doing(f):
    if not f.online:
        return "Your PC isn't connected, so nothing is being written or filmed. Open Start-Render-Worker on it."
    called = {"research": "Robin", "writer": "Wren", "storyboard": "Sketch", "reviewer": "Quinn"}
    now = [f"{called.get(name, name.capitalize())}: {d['doing']}" for name, d in f.desk.items() if d.get("doing")]
    film = f.filming()
    if film:
        e, _ = film[0]
        now.append(f"filming number {e['id']}, {f.state_of(e).replace('being filmed, ', '')}")
    return ("Right now, " + "; ".join(now) + ".") if now else "Your PC is on and between jobs."


def _status(f):
    watch, read = f.watch(), f.read()
    parts = []
    if watch:
        parts.append(f"{_many(len(watch), 'video')} to watch")
    if read:
        parts.append(f"{_many(len(read), 'script')} to read")
    return ("You have " + " and ".join(parts) + ". " if parts else "Nothing is waiting for you. ") + _doing(f)


def live_answer(f, low):
    """The first live question this matches, answered from the records. None when it is not about something live."""
    episode, number = _video(f, low)
    if number and not episode:
        return f"There's no video number {number}."
    if episode and not re.search(r"\bhow (?:do|does|are|is) (?:a |the )?(?:video|script)s?\b", low):
        return _about_video(f, episode, low)
    if re.search(r"\b(status|what'?s happening|whats going on|what'?s going on|where are we|catch me up|update me|fill me in|anything new)\b", low):
        return _status(f)
    if re.search(r"\b(?:waiting|need|needs|next|should i|for me to|my move|to do|todo)\b", low) and re.search(r"\b(me|i|my|do)\b", low):
        rows = [(e, "watch") for e in f.watch()] + [(e, "read") for e in f.read()]
        if not rows:
            return "Nothing needs you right now. " + _doing(f)
        return "Yours next: " + "; ".join(f"{how} number {e['id']}, {_short(e['title'])}" for e, how in rows[:4]) + (f"; and {len(rows) - 4} more" if len(rows) > 4 else "") + "."
    if re.search(r"\b(pc|computer|worker)\b", low) and re.search(r"\b(on|off|online|offline|connected|running|working|awake|open)\b", low):
        return "Yes, your PC is connected. " + _doing(f) if f.online else _doing(f)
    if re.search(r"\b(?:doing|working on|up to|busy|filming)\b", low):
        for key, name in (("research", "robin"), ("writer", "wren"), ("storyboard", "sketch"), ("reviewer", "quinn")):
            if name in low or key in low:
                d = f.desk.get(key)
                return f"{name.capitalize()}: {d['doing']}." if d and d.get("doing") else f"{name.capitalize()} is between jobs. " + _doing(f)
        return _doing(f)
    if re.search(r"\b(ideas?|bank)\b", low) and re.search(r"\b(best|top|good|what|which|how many|list|got|any|left)\b", low) and not re.search(r"\bhow (?:do|does)\b", low):
        if not f.bank:
            return "The idea bank is empty. Robin fills it while your PC is on."
        top = [f"{_short(b['idea'].split('. ')[0])}, {round(b['mark'])} out of 10" if b.get("mark") is not None else _short(b["idea"].split(". ")[0]) for b in f.bank[:3]]
        return f"{_many(len(f.bank), 'idea')} in the bank. The best: " + "; ".join(top) + "."
    if re.search(r"\b(opening line|opener|hook|catchphrase|start with|starts with|first words)\b", low):
        s = f.style
        if not s.get("opener"):
            return "There's no opening line yet. Robin is looking for one that's only yours." if not s.get("options") else "You chose to go without an opening line."
        more = ", ".join(o["text"].rstrip(",") for o in s.get("options", []) if o["text"] != s["opener"])
        return f"Every video starts with “{s['opener'].rstrip(',')}”" + (", which you picked." if s.get("picked") else ", Quinn's favourite until you pick.") + (f" The others: {more}." if more else "")
    if re.search(r"\b(swear|swearing|rude|language)\b", low) and re.search(r"\b(set|setting|level|allowed|on|how|are)\b", low):
        return f"They're set to {f.style.get('language', 'sweary')}. You can change it on the Scripts page."
    if re.search(r"\b(how many|number of|count)\b", low) or re.search(r"\b(approved|binned|rejected|posted)\b", low):
        done = {k: [e for e in f.episodes if (e.get("approval") or {}).get("decision") == k] for k in ("approved", "rejected")}
        real = [e for e in done["rejected"] if not str(e["approval"].get("notes") or "").startswith("Replaced by episode")]
        with f.store.connect(True) as c:
            today = missions.approved_today(c)
        return (f"{_many(len(done['approved']), 'video')} approved, {today} of them today. {len(real)} binned, {len(f.watch())} to watch and {len(f.read())} scripts to read.")
    if re.search(r"\b(views|best video|did best|doing best|most popular|results)\b", low):
        with f.store.connect() as c:
            rows = [dict(r) for r in c.execute("SELECT p.platform,p.views,e.title FROM posted p JOIN episodes e ON e.id=p.episode_id WHERE p.views IS NOT NULL ORDER BY p.views DESC LIMIT 3")]
        return "Best so far: " + "; ".join(f"{_short(r['title'])}, {r['views']:,} on {r['platform'].replace('_', ' ')}" for r in rows) + "." if rows else "No views yet. Add them on the Results page after you post, and Wren learns from them."
    if re.search(r"\b(log|just happened|last thing|recently|lately|today)\b", low):
        with f.store.connect() as c:
            rows = [dict(r) for r in c.execute("SELECT agent,message,created_at FROM events WHERE status='complete' AND message<>'' ORDER BY id DESC LIMIT 3")]
        return "Most recent: " + " Then ".join(f"{r['agent']}, {_ago(r['created_at'])}: {str(r['message'])[:140].rstrip('.')}." for r in rows) if rows else "Nothing in the log yet."
    return None


KEYS = [{_stem(w) for w in keys.split()} for keys, _ in HANDBOOK]


def handbook(low):
    """(answer, how well it fits). A word that belongs to one topic counts for far more than one found everywhere."""
    asked = {_stem(w) for w in words(low)} - {"work", "job", "make", "use"}
    best, score, total = None, 0., 0.
    for w in asked:
        total += 1 / max(1, sum(w in k for k in KEYS))
    for have, (_, answer) in zip(KEYS, HANDBOOK):
        hit = sum(1 / sum(w in k for k in KEYS) for w in asked & have)
        if hit > score:
            best, score = answer, hit
    return best, score / total if total else 0


def answer(f, text):
    """What Jarvis says, or None when he honestly does not know."""
    low = " ".join(str(text).lower().replace("’", "'").split())
    how = re.search(r"\b(?:how (?:do|does|is|are|can) |explain|what (?:does|do)|what is|what's a|who (?:is|are)|why (?:do|does|is|are)|tell me about)\b", low)
    page, fit = handbook(low)
    if how and page and fit >= .34 and not re.search(r"\b\d+\b|\bright now\b|\bat the moment\b|\btoday\b", low):
        return page
    return live_answer(f, low) or (page if page and fit >= .34 else None)


def for_model(f, question):
    """The same facts, for the PC's model to answer a question nothing above covers."""
    rows = [f"Video {e['id']}: {_short(e['title'])}. It is {f.state_of(e)}." for e in f.episodes[:14]]
    return ("You are Jarvis, the owner's assistant in the Storyline video studio. Answer the question in one or two short spoken sentences, plain British English. "
            "Use only the facts below. If they do not answer it, say exactly: I don't know that one.\n\nFACTS\n" + "\n".join(a for _, a in HANDBOOK) + "\n" + _status(f) + "\n" + "\n".join(rows)
            + f"\n\nQUESTION: {question}\nReply with JSON only: " + json.dumps({"say": "..."}))
