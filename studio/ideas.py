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
from studio.things import WORDS, mentioned, stage

def note(message):
    """Say what the writers' room is doing. The PC worker replaces this to keep a log."""


# Moments people recognise at once, each with a place and props the renderer can build.
MOMENTS = (
    ("a parcel is marked delivered and it is nowhere", "street", ("parcel", "door")),
    ("the delivery card arrives while you are at home", "street", ("door", "receipt")),
    ("you are asked to tap your card and add a tip", "shop", ("receipt", "checkout")),
    ("the parking ticket machine is broken", "parking", ("warning_cone", "receipt")),
    ("someone holds a door for you from too far away", "street", ("door",)),
    ("you say 'you too' when the waiter says enjoy your meal", "station", ("receipt", "bell")),
    ("the printer refuses to print in black because cyan is low", "station", ("clipboard",)),
    ("the vending machine keeps your crisps hanging", "station", ("vending_machine",)),
    ("you open the fridge again hoping for new food", "kitchen", ("lemon", "onion")),
    ("the alarm is snoozed for the fifth time", "kitchen", ("clock",)),
    ("a free trial asks for your card", "station", ("receipt", "clipboard")),
    ("you cut one onion and cannot stop crying", "kitchen", ("onion",)),
    ("it rains only on the walk to your car", "parking", ("storm_cloud", "umbrella")),
    ("the group chat decides who pays the bill", "station", ("receipt", "bell")),
)
# One rule each, applied without blinking.
ENGINES = (
    "you take what it says completely literally",
    "you are too polite to stop, however long it takes",
    "your obvious fix makes the same problem bigger",
    "you try to win the argument and go far too far",
    "you treat it as seriously as a police matter",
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
    if not lines[3].lower().startswith("instead"):
        problems.append("line 4 must start with 'Instead,'")
    for flag in igtools.hook_score(lines[0])[1]:
        problems.append(flag)
    if _banned(" ".join(lines)):
        problems.append("remove the stock phrase " + ", ".join(_banned(" ".join(lines))))
    if not _content(lines[0]) & _content(" ".join(lines[-1:])):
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


# Worked examples of the shape; they pass the same checks as everything else.
EXAMPLES = (
    ("What to do if the self-checkout says there's an unexpected item.",
     "You take the banana off, put it back, and smile at the camera.",
     "Now it wants to know what you've done with the banana.",
     "Instead, climb onto the scales yourself, so the weight finally makes sense.",
     "There's a queue behind you now, and they're all watching you get weighed.",
     "You come up as eighty nine pence a kilo. Nothing unexpected about that item."),
    ("What to do if you wave back at someone who wasn't waving at you.",
     "You turn the wave into fixing your hair, like that was always the plan.",
     "They saw your hair. They saw the wave. Now they feel sorry for you.",
     "Instead, keep waving until somebody, anybody, finally waves back at you.",
     "It's Thursday now. You've missed eleven buses and your arm's gone numb.",
     "A bus driver waves. You were right all along, someone was waving."),
)
RULES = (
    BRIEF +
    "You write very short deadpan comedy videos for a British audience. Rules:\n"
    "1. Every video is 'What to do if' plus a moment the viewer has personally lived.\n"
    "2. Add ONE daft rule and follow it with total seriousness. No second rule, no magic, no dreams.\n"
    "3. Every turn is caused by the previous one and costs the person something concrete.\n"
    "4. Specific beats general: real numbers, times, prices and objects.\n"
    "5. The last line is short, flat and calls back to the first line. Never explain the joke.\n"
    "Weak (never write like this): 'Meet Bob, whose toaster comes alive and chaos ensues!'\n"
    "6. It must make sense heard once: the same person, the same problem, start to end. Each line happens BECAUSE of the last.\n"
    "7. Every line is a full spoken sentence or two, 9 to 16 words.\n"
    "A good one:\n" + " / ".join(EXAMPLES[0]) + "\nAnother good one:\n" + " / ".join(EXAMPLES[1])
    + "\nThese show the shape. Never reuse their subject or their lines.\n")


# The writer may only lean on things the studio can actually put on screen.
SHOW = ("We can only film the host and these things, so build the story on them and name them: "
        + ", ".join(sorted(k.replace("_", " ") for k in WORDS)) + ". No animals or other people doing things on screen; they can only be spoken about.")


def research(generate, trends=()):
    """The researcher turns what people are watching into fresh everyday moments to film."""
    seen = "\n".join(f"- {t['title']} ({t['views']:,} views)" for t in list(trends)[:12])
    reply = generate(f"{BRIEF}\nYou are the researcher. "
                     + (f"These short videos are getting watched:\n{seen}\nWork out what everyday feelings they tap into. Never copy their jokes or titles.\n" if seen else "")
                     + "List 4 new everyday moments British people have really lived, each a plain small problem.\n"
                     f"For each pick a place from {list(LOCATIONS)} and 1 or 2 props from {list(PROPS)}.\n"
                     'Reply with JSON only: {"moments": [{"moment": str, "location": str, "props": [str]}]}')
    out = []
    rows = reply.get("moments") if isinstance(reply.get("moments"), list) else []
    for r in rows[:4]:
        if isinstance(r, dict) and 4 <= len(_words(r.get("moment", ""))) <= 30 and r.get("location") in LOCATIONS:
            props = tuple(p for p in r.get("props") or [] if p in PROPS)[:2]
            if props:
                out.append((" ".join(str(r["moment"]).split()), r["location"], props))
    return out


def shots(generate, lines):
    """The storyboard artist chooses what is on screen for each line."""
    reply = generate(f"{BRIEF}\nYou are the storyboard artist. For each line choose what the viewer sees so the joke reads with the sound off.\n"
                     + "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
                     + f"\nPlace from {list(LOCATIONS)}, up to 2 props from {list(PROPS)}, action from {list(ACTIONS)}. "
                       "Show the thing each line names. Change place only when the story moves.\n"
                       'Reply with JSON only: {"shots": [{"location": str, "props": [str], "action": str}]}')
    rows = reply.get("shots")
    return rows if isinstance(rows, list) and len(rows) == len(lines) and all(isinstance(r, dict) for r in rows) else []


def propose(generate, used=(), count=6, rng=None, learned="", trends=()):
    """Candidate ideas from different moments and comic rules, filtered by check_premise."""
    rng = rng or random.Random()
    out = []
    fresh = research(generate, trends)
    unused = [m for m in MOMENTS if not any(_same_subject(m[0], old) for old in used)]
    for moment, place, props in fresh + rng.sample(unused, min(count - len(fresh) // 2, len(unused))):
        engine = rng.choice(ENGINES)
        reply = generate(f"{RULES}\n{HUMAN}{learned}\nEveryday moment: {moment}\nComic rule: {engine}\n{SHOW}\n"
                         'Reply with JSON only: {"idea": "the whole story in 40 to 80 words, told as what happens to you, each thing caused by the last, with a proper ending"}')
        idea = " ".join(str(reply.get("idea", "")).split())[:600]
        problems = check_premise(idea, used) if idea else ["nothing written"]
        note(f"Idea: {idea}" + (f" [dropped: {'; '.join(problems)}]" if problems else ""))
        if not problems:
            out.append({"idea": idea, "location": place, "props": list(props)})
    return out


# How a video is built, taken from the owner's reference. Format only: every joke must be our own.
BLUEPRINT = """BLUEPRINT
- Open mid-problem, to 'you', with a picture nobody has seen. No greeting, no setup.
- Every line is one thing you could photograph. Move somewhere new only when the story takes you there, and say why.
- Treat the impossible as normal admin: the calm, practical tone never changes.
- Line 2 is what most people would do, with an everyday object used completely wrongly.
- Use exact, odd numbers and named British things (a traffic warden, a boiled egg, Thursday).
- Each line makes the last one worse, about the SAME problem. A person in the story may answer back once.
- Finish on a flat instruction that sounds sensible and is not. Never explain the joke.
- The same host stars in every video and reacts with a straight face.
- Each line gives the host one clear thing to hold or deal with; only use size jokes if the story causes them.
- 30 to 40 seconds spoken."""


def _sensible(reply):
    """A reader must be able to follow it; anything marked under 7 is thrown out."""
    try:
        return float(reply.get("makes_sense", 10)) >= 7
    except (TypeError, ValueError):
        return False


def follows(generate, lines):
    """A second, stricter read of the finished script. Returns what is wrong, or ""."""
    reply = generate(BRIEF + "\nYou are the reviewer. Read this script as someone hearing it once who knows nothing about it.\n"
                     + "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
                     + "\nDoes every line clearly happen because of the one before, about the same problem? "
                       "Could you explain the story to a friend? Be harsh. "
                       'Reply with JSON only: {"makes_sense": n from 1 to 10, "confusing": "the line that loses you and why"}')
    if _sensible(reply):
        return ""
    return "the story does not make sense: " + str(reply.get("confusing") or "lines do not follow each other")[:200]


def judge(generate, idea):
    """The local model marks it as a tired viewer would. Lowest score counts most."""
    reply = generate(BRIEF + "\nYou are the reviewer. You are scrolling your phone, bored and hard to impress. Score this video idea from 1 to 10.\n"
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
        reply = generate(BRIEF + "\nYou are the reviewer. Only one of these gets filmed. Which is funniest, easiest to follow and has the best last line?\n"
                         + "\n".join(f"{i}. {x}" for i, x in enumerate(top, 1)) + '\nReply with JSON only: {"best": number, "why": "one short sentence"}')
        pick = str(reply.get("best", 1))
        chosen = top[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(top) else top[0]
        note(f"Reviewer picked: {chosen[:90]} because {str(reply.get('why', ''))[:160]}")
        return chosen
    if top:
        return top[0]
    note(f"No idea reached {minimum}; the writer will try again.")
    return ""


CONTRACT = {"i am": "I'm", "do not": "don't", "does not": "doesn't", "did not": "didn't", "it is": "it's", "cannot": "can't",
            "will not": "won't", "i have been": "I've been", "they are": "they're", "you are": "you're"}


def spoken(line):
    """Say it the way people talk, instead of sending a good line back over "cannot"."""
    for stiff, said in CONTRACT.items():
        line = re.sub(rf"\b{stiff}\b(?=\s+\w)", lambda m: said[0].upper() + said[1:] if m[0][0].isupper() else said, line, flags=re.I)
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
    return lines, rows


def write(generate, premise, tries=4, learned=""):
    """A six-beat script for the premise that passes every check, with camera and prop choices."""
    # Think it through as the person first; the script is then written from those thoughts.
    thoughts = generate(f"{BRIEF}\n{HUMAN}\nThis is happening to you: {premise}\nWhat actually goes through your head, moment by moment? "
                        'Reply with JSON only: {"thoughts": [str, str, str, str, str, str]}').get("thoughts")
    thoughts = " / ".join(str(t) for t in thoughts[:8])[:900] if isinstance(thoughts, list) else ""
    feedback = ""
    for _ in range(tries):
        reply = generate(
            f"{RULES}\n{HUMAN}\n{BLUEPRINT}{learned}\n{SHOW}\nTurn this story into the spoken script. Keep its events and its ending, only tighten them: {premise}\n"
            f"Your honest thoughts while it happens, use them: {thoughts}\n"
            "Six lines in order, 9 to 16 words each: 1 starts 'What to do if' and names the problem (under 14 words), 2 the obvious move everyone tries, "
            "3 why that backfires, 4 starts 'Instead,' with the daft solution, 5 it goes much too far, 6 flat payoff calling back to line 1.\n"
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
                               "props": props})
            scenes = stage(scenes)  # the set and the object on screen follow what is said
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
