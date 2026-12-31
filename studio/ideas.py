"""How the writer comes up with a video: fixed comedy rules, not "be creative".

An idea is an everyday moment people have really lived, plus one daft rule that is
then followed completely seriously. Plain code rejects the generic AI habits, the
local model scores what is left, and nothing weak gets made. Runs on the PC
against Ollama; standard library only.
"""
import json
import random
import re

from studio import igtools
from studio.gags import GUESTS, STAGINGS, VIEWS, choose, keep
from studio.profiles import for_storyboard
from studio.things import WORDS, mentioned, stage

def note(message):
    """Say what the writers' room is doing. The PC worker replaces this to keep a log."""


# One ordinary thing doing one impossible thing. That single picture is the whole idea.
STARS = ("fridge", "bus", "alarm clock", "toaster", "sandwich", "parcel", "vending machine", "phone", "umbrella", "wheelie bin", "mug of tea",
         "front door", "shopping trolley", "self-checkout", "loaf of bread", "onion", "banana", "warning cone", "storm cloud", "car", "milk carton", "house keys")
TWISTS = (
    ("is asleep in your bed", "bedroom"),
    ("has grown legs and left the house", "street"),
    ("has grown to the size of your house overnight", "street"),
    ("has turned into two hundred of them while you slept", "bedroom"),
    ("follows you to work and will not go home", "station"),
    ("has been made your new manager", "station"),
    ("has moved in and wants to pay rent", "kitchen"),
    ("insists on being carried everywhere", "street"),
    ("is being claimed by somebody who says it is theirs", "shop"),
    ("has a queue of people outside waiting to meet it", "street"),
    ("is on your doorstep again after you threw it away", "street"),
    ("has eaten your dinner and is asking about pudding", "kitchen"),
)
# How the calm voice deals with it.
ENGINES = (
    "give advice as if the council printed a leaflet about it",
    "worry about manners and what the neighbours think, never about the impossible part",
    "treat it like a tricky house guest",
    "treat it like a problem at work with forms and shifts",
    "treat it like a pet everybody else already knows how to look after",
)
LOCATIONS = ("shop", "street", "parking", "kitchen", "portrait", "station", "bedroom", "field", "laundry")
ACTIONS = ("point", "react", "sulk", "scan", "weigh", "label", "conveyor")
PROPS = tuple(WORDS)
# Phrases that mark a script as machine filler.
BANNED = ("ever wondered", "have you ever wondered", "in a world", "meet ", "little did", "chaos ensues", "hilarious",
          "journey", "buckle up", "picture this", "imagine a world", "whimsical", "quirky", "mayhem", "shenanigans",
          "adventure", "magical", "suddenly everything", "you won't believe", "stay tuned", "like and subscribe")
# How a person actually talks and thinks, given to the writer before it writes anything.
HUMAN = (
    "Talk like a calm mate giving terrible advice, not like a writer or an advert.\n"
    "Speak to the viewer as 'you', present tense. Contractions (you're, it's, don't). Short sentences. Plain words. "
    "British (mate, quid, the till, fair enough).\n"
    "Completely deadpan: the dafter it gets, the more reasonable you sound.\n"
    "People think about money, time, who's watching, and looking stupid. Use those.\n"
    "Never: however, moreover, therefore, indeed, suddenly, decided to embark, much to my surprise.\n"
    "Robot: 'It is advisable to confront the machine regarding its error.'\n"
    "Person: 'What to do if the till accuses you. Argue. There's a queue. You're losing.'\n"
)
STIFF = ("however", "moreover", "furthermore", "therefore", "indeed", "thus", "upon", "whilst", "regarding",
         "embark", "to my surprise", "to my dismay", "proceeded to", "in order to", "nevertheless", "additionally",
         "delve", "truly", "literally")
SPOKEN_AS = ("i am", "do not", "does not", "did not", "it is", "cannot", "will not", "i have been", "they are", "you are")


def stiffness(text):
    """Things people write but never say out loud."""
    low = " " + re.sub(r"[^a-z' ]+", " ", str(text).lower()) + " "
    problems = [f"nobody says '{w}' out loud" for w in STIFF if f" {w} " in low]
    problems += [f"say it the spoken way, not '{w}'" for w in SPOKEN_AS if f" {w} " in low]
    if any(len(_words(x)) > 20 for x in re.split(r"[.?!]+", str(text))):
        problems.append("break long sentences up, 20 words at most")
    return problems


def taste(liked=(), binned=(), best=()):
    """What the owner has approved and thrown away, so the writer learns their ear."""
    out = ""
    if best:
        out += "These openings got the most views when posted. Learn what they share, do not copy them:\n" + "\n".join(f"- {x}" for x in best) + "\n"
    if liked:
        out += "The owner approved lines like these, match how they sound:\n" + "\n".join(f"- {x}" for x in liked[-6:]) + "\n"
    if binned:
        out += "The owner threw these away and you lost 5 XP for each. Never write that subject or that kind of story again:\n" + "\n".join(f"- {x}" for x in binned[-6:]) + "\n"
    return out


BEATS = (("Hook", "intro", "point"), ("The obvious move", "object", "point"), ("The mistake", "reaction", "react"),
         ("What to do instead", "inspection", "scan"), ("Too far", "escalation", "react"), ("Payoff", "resolution", "sulk"))
STOP = set("the a an and or but to of in on at is it its you your i my me he she they them his her that this with for as "
           "be was are now so then just not no if when until have has had get got one all".split())


CARRY = {"it", "it's", "they", "they're", "them", "he", "he's", "she", "she's", "him", "her"}


def _words(text):
    return [w for w in re.findall(r"[a-z0-9']+", str(text).lower())]


def _content(text):
    # "bell's" and "bells" are the same thing as "bell".
    words = (re.sub(r"'(s|re|ve|ll|d|m)?$", "", w) for w in _words(str(text).replace("’", "'")))
    return {w.rstrip("s") for w in words if w not in STOP and len(w) > 2}


def _banned(text):
    low = " " + str(text).lower() + " "
    return [b.strip() for b in BANNED if b in low]


def _same_subject(one, two):
    """Two openings about the same moment, however the rest differs."""
    a, b = (_content(re.split(r"[.?!:]\s", str(x))[0]) for x in (one, two))
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= .6


def check_premise(premise, used=()):
    """Reasons an idea is not good enough; empty means it may be judged."""
    problems = []
    words = _words(premise)
    if not 12 <= len(words) <= 100:
        problems.append("tell it in 12 to 100 words")
    if _banned(premise):
        problems.append("remove the stock phrase " + ", ".join(_banned(premise)))
    mine = _content(premise)
    for old in used:
        other = _content(old)
        if mine and other and (len(mine & other) / len(mine | other) > .34 or _same_subject(premise, old)):
            problems.append("too close to an earlier video")
            break
    return problems


def check_script(lines, premise=""):
    """The shape of a script that holds attention, checked line by line."""
    problems = []
    if not isinstance(lines, list) or len(lines) != len(BEATS) or not all(isinstance(x, str) and x.strip() for x in lines):
        return [f"give exactly {len(BEATS)} non-empty lines"]
    counts = [len(_words(x)) for x in lines]
    if counts[0] > 14:
        problems.append("line 1 is the hook: 14 words at most")
    if max(counts) > 28:
        problems.append("keep every line under 28 words")
    if not 50 <= sum(counts) <= 125:
        short = [str(i) for i, n in enumerate(counts, 1) if n < 9]
        problems.append(f"the script is {sum(counts)} words and must be 50 to 125"
                        + (f"; say more in lines {', '.join(short)}, 10 to 16 words each" if sum(counts) < 50 and short else ""))
    # The series format: the viewer knows the shape before the first joke lands.
    if not lines[0].lower().startswith("what to do if"):
        problems.append("line 1 must start with 'What to do if'")
    if not lines[1].lower().startswith(("don't", "don’t", "do not", "never")):
        problems.append("line 2 must start with 'Don't' and warn against the obvious move")
    if not lines[3].lower().startswith("instead"):
        problems.append("line 4 must start with 'Instead,'")
    for flag in igtools.hook_score(lines[0])[1]:
        problems.append(flag)
    if _banned(" ".join(lines)):
        problems.append("remove the stock phrase " + ", ".join(_banned(" ".join(lines))))
    if not (_content(lines[0]) & _content(lines[-1]) or CARRY & set(_words(lines[-1].replace("’", "'")))):  # "it" is a callback too
        problems.append("the last line must call back to something named in line 1")
    # Naming the same thing again or saying it/they/them both carry the story on.
    linked = sum(bool(_content(lines[i]) & _content(" ".join(lines[:i])) or CARRY & set(_words(lines[i].replace("’", "'"))))
                 for i in range(1, len(lines)))
    if linked < 3:
        problems.append("each turn must follow from the one before, not start a new joke")
    problems += list(dict.fromkeys(stiffness(". ".join(lines))))
    if sum(bool(mentioned(x)) for x in lines) < 2:
        problems.append("name things we can film in at least two lines, such as phone, fridge, door, receipt, bus or keys")
    if len({x.strip().lower() for x in lines}) != len(lines):
        problems.append("do not repeat a line")
    return problems


# What every model-driven agent is told before it works.
BRIEF = """THE PROJECT
You work for Storyline, a small studio where a team of agents makes short vertical videos for TikTok, Instagram and YouTube.
The goal: 5 to 10 good videos a day that real people in Britain watch to the end and send to a friend. Quality beats quantity.
Each video is 30 to 40 seconds of deadpan 'What to do if' comedy, filmed as a 3D clay-toy world with the same host every time.
Your words are all the viewer gets: they are spoken aloud, shown as big 3D captions and acted out on screen.
So every line must be clear, make sense heard once, and be something that can be shown.
The owner reviews every video before anything is posted. Learn from what they approve and what they bin.
"""


ORDERS = {}  # the owner's standing instructions, by agent, sent from the site


def brief(agent):
    """The project, plus anything the owner has told this agent to always do."""
    told = ORDERS.get(agent) or []
    return BRIEF + ("The owner's standing instructions to you. Always follow them:\n" + "\n".join(f"- {x}" for x in told) + "\n" if told else "")


# Worked examples of the shape; they pass the same checks as everything else.
EXAMPLES = (
    ("What to do if you wake up with a bus parked in your bedroom.",
     "Don't get on it. That's exactly how they get you to work.",
     "And don't ring the bell, or everyone on board gets off in your bed.",
     "Instead, stand by the wardrobe and ask them all for the right change.",
     "By Sunday you'll have forty regulars and a complaint about the toilet.",
     "The bus is running on time now. The only one running late is you."),
    ("What to do if your fridge has grown legs and left the house.",
     "Don't chase it. A fridge can smell panic, and it's got all your cheese.",
     "Don't put up posters either. Strangers will bring you three different fridges.",
     "Instead, leave the back door open and put one magnet on the step.",
     "It'll be home by midnight, with two smaller fridges it won't discuss.",
     "Buy more milk, and never ask the fridge who the father is."),
)
RULES = (
    "You write very short deadpan comedy videos for a British audience. How they work:\n"
    "1. ONE ordinary thing is doing ONE impossible thing, right now, in the viewer's own life. You can see it at a glance.\n"
    "2. Nobody is surprised. You give calm, practical advice as if this happens to everybody. The impossible part is never explained.\n"
    "3. Line 2 starts with 'Don't' and warns against the obvious move, for a reason that is daft but follows perfectly.\n"
    "4. Line 3 warns against the next obvious move, or says what that would cost you. Same thing, same problem.\n"
    "5. Line 4 starts with 'Instead,' and gives one small, specific, sensible-sounding job to do.\n"
    "6. Line 5 is what that leads to: it works far too well, with an exact number or a day of the week.\n"
    "7. Line 6 is a flat last instruction or fact about the same thing. It turns the start on its head. Never explain the joke.\n"
    "Every line follows from the last and is something you could photograph. Full spoken sentences, 9 to 16 words.\n"
    "Weak (never write like this): 'The till beeps. You pay. It beeps again. You are still paying.' Nothing impossible, nothing to look at.\n"
    "Strong:\n" + " / ".join(EXAMPLES[0]) + "\nStrong:\n" + " / ".join(EXAMPLES[1])
    + "\nLearn the shape and the voice. Never reuse their subject, their lines or their jokes, and do not end on \"you're not this now, you're that\".\n")


# The writer may only lean on things the studio can actually put on screen.
SHOW = ("We can only film the host and these things, so build the story on them and name them: "
        + ", ".join(sorted(k.replace("_", " ") for k in WORDS)) + ". Other people can appear as a crowd, a queue or one person arguing over the thing. No animals.")


def research(generate, trends=()):
    """The researcher turns what people are watching into fresh impossible situations to film."""
    seen = "\n".join(f"- {t['title']} ({t['views']:,} views)" for t in list(trends)[:12])
    reply = generate(f"{brief('research')}\nYou are the researcher. "
                     + (f"These short videos are getting watched:\n{seen}\nWork out what feelings they tap into. Never copy their jokes or titles.\n" if seen else "")
                     + "List 4 situations where ONE ordinary thing does ONE impossible thing in somebody's normal British day. "
                     "It must be funny as a single photograph, and simple enough to say in one breath. "
                     "For example: a fridge has grown legs and left, a bus is parked in your bedroom. Think of new ones.\n"
                     f"The thing must be one of {list(STARS)}. For each pick a place from {list(LOCATIONS)}.\n"
                     'Reply with JSON only: {"moments": [{"moment": "your ... has ...", "location": str}]}')
    out = []
    rows = reply.get("moments") if isinstance(reply.get("moments"), list) else []
    for r in rows[:4]:
        if isinstance(r, dict) and 4 <= len(_words(r.get("moment", ""))) <= 24 and r.get("location") in LOCATIONS and mentioned(r["moment"]):
            out.append((" ".join(str(r["moment"]).split()), r["location"], (mentioned(r["moment"])[0],)))
    return out


def situations(rng, used, count):
    """Things and twists put together, skipping anything already filmed."""
    out, stars, twists = [], list(STARS), list(TWISTS)
    rng.shuffle(stars)
    rng.shuffle(twists)
    for i, star in enumerate(stars):
        twist, place = twists[i % len(twists)]
        moment = f"your {star} {twist}"
        if len(out) < count and not any(_same_subject(moment, old) for old in used):
            out.append((moment, place, tuple(mentioned(star)[:1])))
    return out


def shots(generate, lines):
    """The storyboard artist chooses what is on screen for each line."""
    reply = generate(f"{brief('storyboard')}\nYou are the storyboard artist. For each line choose what the viewer sees so the joke reads with the sound off.\n"
                     + for_storyboard()
                     + "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
                     + f"\nPlace from {list(LOCATIONS)}, up to 2 props from {list(PROPS)}, action from {list(ACTIONS)}. "
                       "Show the thing each line names. Change place only when the story moves.\n"
                       "Then choose how it is staged. Use a different one for every line, whichever makes that line funniest:\n"
                     + "\n".join(f"- {k}: {v}" for k, v in STAGINGS.items())
                     + "\nChoose view, where the camera stands, to suit the line; use at least three different ones. " + f"view from {list(VIEWS)}. "
                     + "Low makes a thing look huge, above shows a crowd or a mess, close is for the host's deadpan face.\n"
                     + "When the staging is help, crowd or pile, choose who the other person is: " + f"who from {list(GUESTS)}, matching their profile to the line."
                     + '\nReply with JSON only: {"shots": [{"location": str, "props": [str], "action": str, "staging": str, "view": str, "who": str or null}]}')
    rows = reply.get("shots")
    return rows if isinstance(rows, list) and len(rows) == len(lines) and all(isinstance(r, dict) for r in rows) else []


def propose(generate, used=(), count=6, rng=None, learned="", trends=()):
    """Candidate ideas from different moments and comic rules, filtered by check_premise."""
    rng = rng or random.Random()
    out = []
    fresh = research(generate, trends)
    for moment, place, props in fresh + situations(rng, used, max(2, count - len(fresh) // 2)):
        engine = rng.choice(ENGINES)
        reply = generate(f"{brief('writer')}{RULES}\n{HUMAN}{learned}\nThe impossible situation, use exactly this: {moment}\nHow to handle it: {engine}\n{SHOW}\n"
                         'Reply with JSON only: {"idea": "the whole story in 40 to 80 words, starting with What to do if, as calm advice to you: do not do this because, do not do that either, instead do this, what it leads to, flat ending"}')
        idea = " ".join(str(reply.get("idea", "")).split())[:600]
        problems = check_premise(idea, used) if idea else ["nothing written"]
        note(f"Idea: {idea}" + (f" [dropped: {'; '.join(problems)}]" if problems else ""))
        if not problems:
            out.append({"idea": idea, "location": place, "props": list(props)})
    return out


# How a video is built, taken from the owner's reference. Format only: every joke must be our own.
BLUEPRINT = """BLUEPRINT, from the profile and video the owner chose as the reference
- The first frame already shows the impossible thing. No greeting, no setup.
- The thing is big, physical and in the way. The host grabs it, hugs it, carries it, argues over it. He never just stands beside it.
- Every line is a completely new picture: a different size, a different number of them, different people, a different angle.
- Sizes go wrong on purpose: as big as a house, two hundred of them, a crowd, a heap of people.
- The host's face stays deadpan. Only his eyebrows react.
- The voice is a calm expert. The dafter it gets, the more reasonable it sounds.
- Exact, odd details and ordinary British things: a traffic warden, the right change, Thursday, a complaint form.
- It is always the SAME thing and the SAME problem, getting further out of hand.
- The last line is a flat instruction or fact that sounds sensible and is not.
- 25 to 40 seconds spoken."""


def _sensible(reply):
    """A reader must be able to follow it; anything marked under 7 is thrown out."""
    try:
        return float(reply.get("makes_sense", 10)) >= 7
    except (TypeError, ValueError):
        return False


def follows(generate, lines):
    """A second, stricter read of the finished script. Returns what is wrong, or ""."""
    reply = generate(brief("reviewer") + "\nYou are the reviewer. Read this script as someone hearing it once who knows nothing about it.\n"
                     + "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
                     + "\nDoes every line clearly happen because of the one before, about the same problem? "
                       "Could you explain the story to a friend? Be harsh. "
                       'Reply with JSON only: {"makes_sense": n from 1 to 10, "confusing": "the line that loses you and why"}')
    if _sensible(reply):
        return ""
    return "the story does not make sense: " + str(reply.get("confusing") or "lines do not follow each other")[:200]


def judge(generate, idea):
    """The local model marks it as a tired viewer would. Lowest score counts most."""
    reply = generate(brief("reviewer") + "\nYou are the reviewer. You are scrolling your phone, bored and hard to impress. Score this video idea from 1 to 10.\n"
                     f"Idea: {idea}\nReply with JSON only: "
                     '{"makes_sense": n, "relatable": n, "surprising": n, "easy_to_picture": n, "would_send_to_a_friend": n}'
                     "\nMost ideas are a 5. Give 8 or more only when you laughed, and take marks off for repeating, rambling or an ending that goes nowhere.")
    if not _sensible(reply):
        return 0.0
    try:
        scores = [max(1, min(10, float(reply[k]))) for k in ("relatable", "surprising", "easy_to_picture", "would_send_to_a_friend")]
    except (KeyError, TypeError, ValueError):
        return 0.0
    return sum(scores) / 4 * .6 + min(scores) * .4


def best_idea(generate, used=(), minimum=7.5, rng=None, learned="", trends=()):
    """One idea worth filming, or "" so that nothing weak is made."""
    ranked = []
    for c in propose(generate, used, rng=rng, learned=learned, trends=trends):
        score = judge(generate, c["idea"])
        note(f"Reviewer scored {score:.1f}: {c['idea']}")
        ranked.append((score, c["idea"]))
    ranked.sort(reverse=True)
    top = [idea for score, idea in ranked if score >= minimum][:3]
    if len(top) > 1:
        # Marks bunch together, so the best few are compared side by side.
        reply = generate(brief("reviewer") + "\nYou are the reviewer. Only one of these gets filmed. Which is funniest, easiest to follow and has the best last line?\n"
                         + "\n".join(f"{i}. {x}" for i, x in enumerate(top, 1)) + '\nReply with JSON only: {"best": number, "why": "one short sentence"}')
        pick = str(reply.get("best", 1))
        chosen = top[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(top) else top[0]
        note(f"Reviewer picked: {chosen[:90]} because {str(reply.get('why', ''))[:160]}")
        return chosen
    if top:
        return top[0]
    note(f"No idea reached {minimum}; the writer will try again.")
    return ""


CONTRACT = {"yard": "garden", "trash": "rubbish", "sidewalk": "pavement", "i am": "I'm", "do not": "don't", "does not": "doesn't", "did not": "didn't", "it is": "it's", "cannot": "can't",
            "will not": "won't", "i have been": "I've been", "they are": "they're", "you are": "you're"}


def spoken(line):
    """Say it the way people talk, instead of sending a good line back over "cannot"."""
    for stiff, said in CONTRACT.items():
        line = re.sub(rf"\b{stiff}\b" + (r"(?=\s+\w)" if "'" in said else ""), lambda m: said[0].upper() + said[1:] if m[0][0].isupper() else said, line, flags=re.I)
    return line


def _open_with(premise, lines, rows):
    """Put the story's own opening line back when the writer skipped it."""
    hook = re.split(r"(?<=[.?!])\s", premise.strip())[0]
    if not lines or not hook.lower().startswith("what to do if") or len(_words(hook)) > 14 or lines[0].lower().startswith("what to do if"):
        return lines, rows
    if len(lines) == len(BEATS) - 1:
        return [hook, *lines], [rows[0], *rows]
    if len(lines) == len(BEATS) and lines[3].lower().startswith("instead"):
        # Keep "Instead" on line 4: fold the first two lines together.
        return [hook, lines[0].rstrip() + " " + lines[1], *lines[2:]], rows
    if len(lines) == len(BEATS) and lines[2].lower().startswith("instead"):
        # Everything is one line early, so the last two share the ending.
        return [hook, *lines[:4], lines[4].rstrip() + " " + lines[5]], [rows[0], *rows[:5]]
    return lines, rows


def write(generate, premise, tries=4, learned=""):
    """A six-beat script for the premise that passes every check, with camera and prop choices."""
    # Think it through as the person first; the script is then written from those thoughts.
    thoughts = generate(f"{brief('writer')}\n{HUMAN}\nThis is happening to you: {premise}\nWhat actually goes through your head, moment by moment? "
                        'Reply with JSON only: {"thoughts": [str, str, str, str, str, str]}').get("thoughts")
    thoughts = " / ".join(str(t) for t in thoughts[:8])[:900] if isinstance(thoughts, list) else ""
    feedback = ""
    for _ in range(tries):
        reply = generate(
            f"{brief('writer')}{RULES}\n{HUMAN}\n{BLUEPRINT}{learned}\n{SHOW}\nTurn this story into the spoken script. Keep its events and its ending, only tighten them: {premise}\n"
            f"What a calm person would worry about, use it: {thoughts}\n"
            "Six lines in order, 9 to 16 words each: 1 starts 'What to do if' and names the problem (under 14 words), 2 starts 'Don't' and warns against the obvious move, "
            "3 warns against the next move, 4 starts 'Instead,' with one small odd job, 5 it works far too well, 6 flat ending that names the same thing as line 1.\n"
            f"For each line also pick a place from {list(LOCATIONS)}, up to 2 props from {list(PROPS)}, "
            f"and an action from {list(ACTIONS)}.\n"
            "Also give two other ways of saying line 1.\n"
            'Reply with JSON only: {"title": "under 8 words", "hooks": [str, str], "scenes": [{"narration": str, "location": str, "props": [str], "action": str}]}'
            + (f"\nYour last attempt was sent back: {feedback}.\nIt read: {' / '.join(lines)}\nWrite a different, clearer script that fixes this. Do not reuse those lines." if feedback else ""))
        rows = reply.get("scenes")
        rows = rows if isinstance(rows, list) and all(isinstance(r, dict) for r in rows) else []
        lines = [igtools.clean(" ".join(str(r.get("narration", "")).split())) for r in rows]
        lines, rows = _open_with(premise, lines, rows)
        lines = [spoken(x) for x in lines]
        if len(lines) == len(BEATS):
            # The opening line decides whether anyone stays, so take the strongest wording.
            others = reply.get("hooks") if isinstance(reply.get("hooks"), list) else []
            hooks = [lines[0]] + [igtools.clean(h) for h in others if isinstance(h, str) and h.strip()]
            usable = [h for h in hooks if not check_script([h] + lines[1:])]
            if usable:
                lines[0] = max(usable, key=lambda h: igtools.hook_score(h)[0])
        problems = check_script(lines, premise)
        if not problems:
            confusing = follows(generate, lines)
            problems = [confusing] if confusing else []
        if not problems:
            scenes = []
            chosen = shots(generate, lines)
            if chosen:
                rows = [{**row, **{k: v for k, v in shot.items() if v}} for row, shot in zip(rows, chosen)]
            for (name, kind, action), row, line in zip(BEATS, rows, lines):
                props = [p for p in (row.get("props") if isinstance(row.get("props"), list) else []) if p in PROPS][:2]
                scenes.append({"title": name, "narration": line, "visual": f"{name}: {line}"[:800], "scene_type": kind,
                               "seconds": max(3, min(12, round(len(_words(line)) / 2.6) + 1)),
                               "location": row.get("location") if row.get("location") in LOCATIONS else "station",
                               "action": row.get("action") if row.get("action") in ACTIONS else action,
                               "props": props, **keep(row)})
            scenes = choose(stage(scenes))  # the set and the object on screen follow what is said
            # A script has to last at least twenty seconds to be accepted.
            short = 22 - sum(s["seconds"] for s in scenes)
            for s in scenes:
                if short <= 0:
                    break
                add = min(short, 2)
                s["seconds"] += add
                short -= add
            title = " ".join(str(reply.get("title", "")).split())[:80] or premise[:60]
            note(f"Script passed: {title} | " + " / ".join(lines))
            return title, scenes
        feedback = "; ".join(problems)
        note("Script sent back: " + feedback + " | " + " / ".join(lines))
    raise RuntimeError("No script passed the writing rules: " + feedback)
