"""How the writer comes up with a video: fixed comedy rules, not "be creative".

An idea is an everyday moment people have really lived, plus one daft rule that is
then followed completely seriously. Plain code rejects the generic AI habits, the
local model scores what is left, and nothing weak gets made. Runs on the PC
against Ollama; standard library only.
"""
import json
import random
import re

from studio import chains, igtools
from studio.moves import ACTING, MOVES
from studio.gags import GUESTS, STAGINGS, VIEWS
from studio.profiles import for_storyboard
from studio.things import mentioned

def note(message):
    """Say what the writers' room is doing. The PC worker replaces this to keep a log."""


# Phrases that mark a script as machine filler.
BANNED = ("ever wondered", "have you ever wondered", "in a world", "meet ", "little did", "chaos ensues", "hilarious",
          "journey", "buckle up", "picture this", "imagine a world", "whimsical", "quirky", "mayhem", "shenanigans",
          "adventure", "magical", "suddenly everything", "you won't believe", "stay tuned", "like and subscribe")
# How a person actually talks and thinks, given to the writer before it writes anything.
HUMAN = (
    "Talk like a calm mate giving terrible advice, never like a writer, a teacher or an advert. Not polite, not professional.\n"
    "Speak to the viewer as 'you', present tense. Contractions (you're, it's, don't). Short sentences. Plain words. "
    "British (mate, quid, the till, fair enough).\n"
    "Completely deadpan: the dafter it gets, the more reasonable you sound.\n"
    "People think about money, time, who's watching, and looking stupid. Use those.\n"
    "Never: however, moreover, therefore, indeed, suddenly, decided to embark, much to my surprise.\n"
    "Robot: 'It is advisable to confront the machine regarding its error.'\n"
    "Person: 'What to do if the till accuses you. Argue. There's a queue. You're losing.'\n"
)
MILD = ("bloody", "sod", "sodding", "arse", "crap", "bugger", "bollocks", "piss", "pissed", "git", "prat", "knob", "damn", "hell")
STRONG = ("shit", "shite", "bullshit", "fuck", "fucks", "fucked", "fucking", "bastard", "bastards", "wanker", "wankers", "dickhead", "twat", "arsehole", "arseholes", "tosser", "bellend")
LEVELS = ("clean", "cheeky", "sweary")
STYLE = {"language": "sweary", "opener": ""}  # the owner's choice, sent from the site
TONE = {
    "clean": "No swearing.\n",
    "cheeky": "Talk like you would to a mate in the pub, not like a professional. Loose, blunt, a bit rude. Mild British swearing is welcome where it gets a bigger laugh "
              "(bloody, arse, sod it, crap, bollocks): once or twice in a whole script, never in line 1.\n",
    "sweary": "Talk like you would to a mate in the pub, not like a professional. Loose, blunt, a bit rude. Swear where a real person would, on the word that gets the laugh: "
              "one or two proper swear words in a whole script, the milder ones (bloody, arse, bollocks) when they fit. Never in line 1. "
              "If a line is just as funny without it, leave it out. Swear at the situation, never at a kind of person.\n",
}


def tone():
    return TONE.get(STYLE.get("language"), TONE["cheeky"])


def swearing(lines):
    """{line number: what is wrong}. Rude is fine when it is chosen; careless is not."""
    out, found = {}, []
    for n, line in enumerate(lines):
        words = [w for w in re.findall(r"[a-z]+", str(line).lower())]
        strong, mild = [w for w in words if w in STRONG], [w for w in words if w in MILD]
        level = STYLE.get("language")
        if n == 0 and (strong or mild):
            out[n] = "keep line 1 clean, it is also the title: remove " + ", ".join(strong + mild)
        elif strong and level != "sweary" or mild and level == "clean":
            out[n] = "leave out " + ", ".join(strong + (mild if level == "clean" else []))
        else:
            found += [(n, w) for w in strong]
            if len(found) > 2:
                out[n] = f"that is too much swearing to be funny, leave out {found[-1][1]}"
                found = [f for f in found if f[0] != n]
    return out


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


STOP = set("the a an and or but to of in on at is it its you your i my me he she they them his her that this with for as "
           "be was are now so then just not no if when until have has had get got one all".split())


def _words(text):
    return [w for w in re.findall(r"[a-z0-9']+", str(text).lower())]


def _content(text):
    # "bell's" and "bells" are the same thing as "bell".
    words = (re.sub(r"'(s|re|ve|ll|d|m)?$", "", w) for w in _words(str(text).replace("’", "'")))
    return {w.rstrip("s") for w in words if w not in STOP and len(w) > 2}


def _banned(text):
    low = " " + str(text).lower() + " "
    return [b.strip() for b in BANNED if b in low]


def _opening(text):
    """The mistake itself. How it ends ("and it catches a cold") is shared by many ideas, so it says nothing about sameness."""
    first = re.split(r"[.?!:]\s", str(text))[0]
    first = re.sub(r"^\s*what to do (?:if|when)\s+", "", first, flags=re.I)
    cut = re.split(r"\s+and it(?:'s|\u2019s)?\s+", first, flags=re.I)[0]
    return cut if len(_content(cut)) >= 2 else first


VERBS = {"leave", "left", "put", "drop", "give", "tell", "let", "forget", "take", "throw", "bring", "use", "next", "out", "down"}


SHORT = {"bin": r"bins?", "alarm_clock": r"(?:alarm )?clock", "milk": r"milk", "mug": r"mug|cup of tea|mug of tea", "bread": r"loaf|bread", "door": r"door",
         "shopping_bag": r"(?:bag of )?shopping|shopping bag|carrier bag", "vending_machine": r"vending machine"}


def _named(text):
    """The object a mistake is about: the first one named, or None."""
    low = str(text).lower()
    found = [(m.start(), t) for t, name in chains.THINGS.items() if (m := re.search(rf"\b(?:{SHORT.get(t, name)})\b", low))]
    return min(found)[1] if found else None


def _same_subject(one, two):
    """Two openings about the same moment, however the rest differs.

    Saying what the object is, and that you "left" it, does not make two ideas the same: what matters is what you did with it."""
    one, two = _opening(one), _opening(two)
    a, b, x, y = _content(one), _content(two), _named(one), _named(two)
    if not (a and b):
        return False
    if x and y:
        extra = _content(chains.THINGS[x] + " " + chains.THINGS[y]) | {x, y} | VERBS
        p, q = a - extra, b - extra
        if x != y:  # the same accident with something else is still the same joke
            return bool(p and q) and p == q
        return p == q or bool(p and q) and len(p & q) / min(len(p), len(q)) > .5
    return len(a & b) / min(len(a), len(b)) >= .6


# What every model-driven agent is told before it works.
BRIEF = """THE PROJECT
You work for Storyline, a small studio where a team of agents makes short vertical videos for TikTok, Instagram and YouTube.
The goal: 5 to 10 good videos a day that real people in Britain watch to the end and send to a friend. Quality beats quantity.
Each video is 30 to 40 seconds of deadpan 'What to do if' advice, filmed as a 3D clay-toy world with one of the studio's own characters as the host.
Your words are all the viewer gets: they are spoken aloud, shown as one or two words at a time in 3D and acted out on screen.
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
    ("a poorly relative", ("If you leave your toaster by an open window and it catches a cold, that's your week gone.",
     "Don't take it back to the shop. They'll only say it was fine when it left.",
     "Instead, put it to bed with a hot water bottle and take its temperature every hour.",
     "Then ring the doctor's. The receptionist will say, 'Is this the toaster again?' and offer you a week on Thursday.",
     "By Wednesday there'll be twelve visitors round the bed with grapes, and nobody's had any toast.",
     "Give it some soup, start it on plain white bread, and shut that window.")),
    ("a baby", ("If you slam the fridge door and it starts crying, you've only got yourself to blame.",
     "Don't turn its light off and leave it to cry. That's how you got here.",
     "Instead, put it in a pram and push it round the block until it nods off.",
     "Somebody in the chemist will lean over and ask, 'Aww, how old?' Say nine, and out of warranty.",
     "By Sunday you'll have met eleven other parents, all pushing fridges, and you'll go for coffee.",
     "Get it home, tuck it up in bed, and close the door quietly this time.")),
    ("a stray dog", ("If you say hello to a wheelie bin and it follows you home, that's on you.",
     "Don't carry it back. It knows the way to your house now, and it'll be there before you.",
     "Instead, put it on a lead and walk it twice a day, three times if it's had fish.",
     "Take it to the vet. She'll lift the lid, have a look and say, 'What have you been feeding him?'",
     "By Thursday it'll be chasing the postman down the road, and he'll want a word with you.",
     "It sleeps on your bed now, so have the edge, and next time just nod.")),
    ("a plant", ("If you put your mug of tea down on the lawn and it starts growing leaves, leave it a minute.",
     "Don't pull it up by the handle. You'll snap it, and then you've got two.",
     "Instead, move it into a big pot and water it every evening, milk first.",
     "Ask at the garden centre. A man in shorts will look at it and say, 'It wants more light, that.'",
     "By Friday it'll be taller than the house, and next door will mention their patio.",
     "You'll get about thirty little ones come up, so do the neighbours, and use a coaster next time.")),
    ("a house guest", ("If you take in next door's parcel and it moves in with a suitcase, you should've left a card.",
     "Don't ask how long it's staying. It'll only want to know if you need the room.",
     "Instead, lay it a place at the table, and let it have the good chair.",
     "You'll hear the bath running at seven. It'll call through the door, 'Shan't be long,' and use all the hot water.",
     "By Saturday it'll have six friends round, and they'll have finished the biscuits.",
     "It's got your bed now, so take the sofa, and next time let it go back to the depot.")),
    ("your new boss", ("If you leave your sandwich at work overnight and it's sat in your chair the next morning, just say good morning.",
     "Don't laugh in front of the team. Two of them have already made it a coffee.",
     "Instead, knock on the office door, take a notepad, and ask how it likes things done.",
     "Reception will be no help. She'll say, 'Well, he's better than the last one.'",
     "By Thursday it'll have hired nine more, all cheese, and you'll be on lates.",
     "You'll still have to carry it home every night, so get it a nice box and don't mention lunch.")),
    ("the washing", ("If you leave the toaster out in the rain and it's soaked through, don't plug it in, obviously.",
     "Don't wring it out either. That's how you end up with a long thin one.",
     "Instead, peg it on the line by both corners and wait for a bit of a breeze.",
     "If that doesn't work, try the dry cleaner's. He'll hold it up to the light and say, 'Thursday. No promises.'",
     "By Thursday it'll come back four sizes too big, and it'll only do whole loaves.",
     "Read the label before you start, and bring it in when it looks like rain.")),
    ("a parked car", ("If you put your fridge down on a double yellow line and it gets a parking ticket, that's sixty quid.",
     "Don't grab it and run. They've seen you, and you won't get far with a fridge.",
     "Instead, stand next to it and tell the warden you were only five minutes. He'll nod and keep writing.",
     "Ring the council. A woman will say, 'Is it a large fridge or a small fridge?' and put you on hold.",
     "By Monday there'll be fourteen people in the queue with theirs, and one of them's brought a tent.",
     "Pay it within two weeks, it's half price, and next time use the car park.")),
)
RULES = (
    "You write very short deadpan advice videos for a British audience. How they work:\n"
    "1. You make one small, ordinary mistake with one thing. Because of it, that thing starts behaving like something else.\n"
    "2. From then on you simply treat it like that something else. Every line is the next sensible step. That is the whole joke.\n"
    "3. Every line is something you could film: somebody doing something with their hands, in a place, with the thing in the picture.\n"
    "4. Nobody is surprised. You sound like a calm person who has done this before. Never explain the joke or say it is strange.\n"
    "5. The funny part is the ordinary detail: what a receptionist says, which day, how many, what the neighbours do, warranty, the right change.\n"
    "6. One thing, one problem, start to finish. No new objects with their own jokes, no puns, no morals, no feelings about life.\n"
    "7. A stranger must be able to retell it in one sentence.\n"
    "Weak, never do this: 'Your phone is your manager. It wants a bonus in quid. Pretend it's a broken clock. It'll ask for directions.' Four different jokes, nothing follows, nothing to film.\n")


SEE = (
    "WE SEE EVERY WORD. While the voice says it, the film shows exactly that, a new picture every few words. So every few words must be one thing being done to one real object.\n"
    "  No: 'you don't know where it's been.' There is nothing to look at. Yes: 'a sock comes out of the plughole.'\n"
    "  No: 'it gets a bit much.' Yes: 'it digs up the garden and steals your cake.'\n"
    "  Things we film brilliantly: it follows you, chases somebody, barks at something, digs up the garden, steals something and legs it, drives your car, rides a bike, sits in your chair, sleeps in your bed while you take the floor, "
    "boils over, floods the kitchen, sneezes, stinks, laughs at you, stares at you, dances, leaves you a note, packs a suitcase, knocks at the door, grows, shrinks, blows up, floats off, loads of something pour out of it, a queue of them, "
    "an exact number of them turn up; you push it, throw it, whack it, hammer it, shout at it, hide from it, hug it, bath it, put a hat or a crown on it, walk it on a lead, shut the door on it, pay for it, ring somebody about it.\n"
    "  Objects we have: bone, ball, cake, biscuits, sock, hat, crown, balloon, flowers, brush, rubber duck, armchair, pillow, telly, carrot, spade, trophy, guitar, scarf, soup, bike, pizza, kettle, crisps, mug of tea, car, umbrella, cash, letter, parcel, sandwich.\n")


def unseen(thing, line):
    """Words in this line that would leave the screen with nothing to show."""
    from studio import beats
    blank = beats.unseen(line, thing)
    if len(blank) == 1 and len(blank[0].split()) <= 7:
        return []  # one dry aside a line is part of the joke, and he acts it out
    return [f"there is nothing to see in '{bit}'; say something being done to a real object" for bit in blank]


def at(agent, doing):
    """Tells the factory floor who is doing what right now. The worker replaces this."""


def tidy(mistake):
    """Just the mistake: no "if you" in front, and nothing after it, because what happens next is added by the plan."""
    said = " ".join(str(mistake).split()).strip(" .")
    said = re.sub(r"^(?:what to do )?(?:if\s+)?(?:you\s+)+", "", said, flags=re.I)
    said = re.split(r",?\s+(?:and|so|then|but)\s+(?=it|the|your|you|its|he|she|they|a)\b", said, flags=re.I)[0].strip(" ,.")
    return said[:1].lower() + said[1:]


def _outcome(said):
    """Which world a reply means: its number, its name, or what happens in it, in the model's own words."""
    names = list(chains.WORLDS)
    low = str(said).strip(" .\"'").lower()
    if m := re.match(r"(?:no\.? ?|#)?(\d+)\b", low):
        return names[int(m[1]) - 1] if 1 <= int(m[1]) <= len(names) else None
    for w in names:
        if low and (w in low or w.split(" ", 1)[1] in low or chains.WORLDS[w]["starts"] in low):
            return w
    words = _content(low)
    best = max(names, key=lambda w: len(words & _content(w + " " + chains.WORLDS[w]["starts"])))
    return best if words & _content(best + " " + chains.WORLDS[best]["starts"]) else None


def research(generate, trends=(), used=(), popular=()):
    """The researcher adds fresh mistakes to the planner's own, each tied to what it leads to."""
    at("research", "Hunting for new ideas")
    seen = "\n".join(f"- {t['title']} ({t['views']:,} views)" for t in list(trends)[:8])
    worlds = "\n".join(f"{i}. {v['starts']}, like {w}. For example: {', '.join(list(chains.MISTAKES[w].values())[:3])}" for i, (w, v) in enumerate(chains.WORLDS.items(), 1))
    reply = generate(f"{brief('research')}\nYou are the researcher. "
                     + (f"These short videos are getting watched:\n{seen}\nNotice which everyday things people laugh at. Never copy them.\n" if seen else "")
                     + (f"Words in the titles that do best: {', '.join(popular)}.\n" if popular else "")
                     + "Find small mistakes people really make at home, at the shops or at work. Each one must be the obvious REASON for what happens to the thing.\n"
                     f"What can happen, and good mistakes for each:\n{worlds}\n"
                     f"The thing must be one of: {', '.join(chains.THINGS.values())}. Write 5 new ones, 4 to 9 words each, starting with a verb and naming the thing. "
                     'Reply with JSON only: {"mistakes": [{"mistake": "leave ...", "number": 3}]}, where number is the one from the list above that the mistake leads to.')
    out, turned = [], []
    offered = reply.get("mistakes") if isinstance(reply.get("mistakes"), list) else []
    for r in offered[:5]:
        r = r if isinstance(r, dict) else {}
        meant = next((r[k] for k in ("number", "world", "outcome", "happens") if r.get(k) not in (None, "")), "")
        world = _outcome(meant)
        mistake = tidy(r.get("mistake", ""))
        thing = _named(mistake)
        idea = chains.premise(mistake, world) if world else ""
        why = (f"no such outcome ({str(meant)[:40]})" if not world else "no object we have" if not thing else "too long or short" if not 3 <= len(_words(mistake)) <= 12
               else "done before" if any(_same_subject(idea, u) for u in [*used, *(chains.premise(m, w) for _, m, w in out)]) else "")
        if why:
            turned.append(f"'{mistake[:50]}' {why}")
        else:
            out.append((thing, mistake, world))
    if turned or not offered:
        note("Research turned down: " + ("; ".join(turned) or "the model gave no list"))
    return out


def reason(generate, options, think=True):
    """The reviewer keeps the openings where the mistake really explains what happens."""
    at("reviewer", f"Marking {len(options)} ideas")
    reply = generate(brief("reviewer") + "\nYou are the reviewer. These are openings for deadpan advice videos. Give each a mark from 1 to 10 for: "
                     "would a stranger see at once why the mistake led to that, and want to know what you do next?\n"
                     + "\n".join(f"{i}. If you {m} and {chains.WORLDS[w]['starts']}" for i, (_, m, w) in enumerate(options, 1))
                     + '\nUse the whole range. Reply with JSON only: {"marks": [n, n, ...]}', think=think)
    marks = reply.get("marks") if isinstance(reply.get("marks"), list) else []
    marks = [float(m) if isinstance(m, (int, float)) else 0.0 for m in marks][:len(options)]
    return marks + [5.0] * (len(options) - len(marks))


# How a video is built, taken from the owner's reference. Format only: every joke must be our own.
BLUEPRINT = """BLUEPRINT, from the videos the owner chose as the reference
- Line 1 is an accident anybody could have, and one impossible result you can see.
- Every line is a physical action on that same thing. If you cannot film it, do not write it.
- Somebody ordinary reacts and says something short and normal.
- It gets out of hand with an exact number and a named day.
- The last line is a flat, practical reminder that goes back to the mistake.
- The daftness is all in the situation. The sentences themselves are plain and clear."""


def best_idea(generate, used=(), minimum=6.0, rng=None, learned="", trends=(), bank=()):
    """The opening worth writing next, or "" if nothing fresh is left."""
    rng = rng or random.Random()
    saved = [(b["thing"], b["mistake"], b["world"]) for b in bank][:5]  # the best Robin has put by
    options = saved + chains.pick(rng, [*used, *(b["idea"] for b in bank)], 8 - len(saved)) if len(saved) >= 3 else saved + research(generate, trends, used)[:3] + chains.pick(rng, used, 5)
    if not options:
        note("No fresh openings left; the researcher will try again.")
        return ""
    ranked = sorted(zip(reason(generate, options), range(len(options))), reverse=True)
    for mark, i in ranked:
        note(f"Opening {mark:.0f}/10: {chains.premise(*options[i][1:])}")
    mark, best = ranked[0]
    return chains.premise(*options[best][1:]) if mark >= minimum else ""


CONTRACT = {"yard": "garden", "trash": "rubbish", "sidewalk": "pavement", "i am": "I'm", "do not": "don't", "does not": "doesn't", "did not": "didn't", "it is": "it's", "cannot": "can't",
            "will not": "won't", "i have been": "I've been", "they are": "they're", "you are": "you're"}


def spoken(line):
    """Say it the way people talk, instead of sending a good line back over "cannot"."""
    for stiff, said in CONTRACT.items():
        line = re.sub(rf"\b{stiff}\b" + (r"(?=\s+\w)" if "'" in said else ""), lambda m: said[0].upper() + said[1:] if m[0][0].isupper() else said, line, flags=re.I)
    return line


def plan_for(generate, premise):
    """Which plan an idea belongs to. The owner's own ideas are matched by the writer."""
    found = chains.plan(premise)
    if found:
        return found, chains.hook(premise)
    reply = generate(f"{brief('writer')}\nThe owner's idea: {premise}\nTurn it into one opening. Keep the owner's subject.\n"
                     f"thing is one of {json.dumps(chains.THINGS)}\nworld is what it then behaves like, one of:\n"
                     + "\n".join(f"- {w}: {v['starts']}" for w, v in chains.WORLDS.items())
                     + '\nReply with JSON only: {"thing": "the short name", "world": str, "mistake": "4 to 10 words starting with a verb and naming the thing, the reason it happens"}')
    world = reply.get("world") if reply.get("world") in chains.WORLDS else "a house guest"
    thing = reply.get("thing") if reply.get("thing") in chains.THINGS else next(iter(mentioned(premise)), "parcel")
    mistake = tidy(reply.get("mistake", ""))
    if not 3 <= len(_words(mistake)) <= 13:
        mistake = f"turn your back on the {chains.THINGS.get(thing, thing.replace('_', ' '))}"
    return (world, thing), f"you {mistake} and {chains.WORLDS[world]['starts']}"


def retell(generate, lines):
    """The clarity test: a stranger hears it once. Returns (mark out of 10, what lost them)."""
    at("reviewer", "Reading the new script")
    reply = generate(brief("reviewer") + "\nYou are the reviewer. You hear this advice once, on your phone, knowing nothing about it.\n"
                     + "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
                     + "\nAn impossible thing happening is fine; that is the show. Judge only the telling. Retell it in one sentence. Then mark, 1 to 10: "
                       "clear (does each line follow from the one before, about the same thing?), filmable (could you film every line?), funny (would you send it to a friend?). Be harsh.\n"
                       'Reply with JSON only: {"retell": str, "clear": n, "filmable": n, "funny": n, "weakest": "the number of the weakest line and what is wrong with it"}', think=True)
    try:
        clear, filmable, funny = (max(1.0, min(10.0, float(reply[k]))) for k in ("clear", "filmable", "funny"))
    except (KeyError, TypeError, ValueError):
        return 0.0, "the reviewer could not follow it"
    return min(clear, filmable) * .6 + funny * .4, str(reply.get("weakest") or "")[:200]


def cameras(generate, lines, scenes):
    """The storyboard artist chooses where the camera stands and who else is in it. What happens is already planned."""
    at("storyboard", "Planning the shots")
    reply = generate(f"{brief('storyboard')}\nYou are the storyboard artist. Choose where the camera stands for each line so it is easy to follow with the sound off.\n"
                     + for_storyboard()
                     + "\n".join(f"{i}. {x} [on screen: {STAGINGS[s['staging']]}]" for i, (x, s) in enumerate(zip(lines, scenes), 1))
                     + f"\nview is one of {json.dumps(VIEWS)}. Use front when two people or a whole action must be seen. Use another only when it helps, twice at most.\n"
                     f"who is the other person in the picture, one of {list(GUESTS)}, whoever suits what is said. Keep the same person all the way through.\n"
                     f"moves is what the host's body does on each line, each one of {json.dumps({k: MOVES[k][0] for k in ACTING})}. Pick what fits the words, and never the same one twice.\n"
                     'Reply with JSON only: {"views": [str, str, str, str, str, str], "moves": [str, str, str, str, str, str], "who": str}')
    acts = reply.get("moves") if isinstance(reply.get("moves"), list) else []
    if len(acts) == len(scenes):
        for scene, act in zip(scenes, acts):
            if isinstance(act, str) and act in ACTING:
                scene["move"] = act
    views = reply.get("views") if isinstance(reply.get("views"), list) else []
    if len(views) == len(scenes) and all(isinstance(v, str) and v in VIEWS for v in views) and sum(v != "front" for v in views) <= 3:
        for scene, v in zip(scenes, views):
            scene["view"] = v
    if isinstance(reply.get("who"), str) and reply["who"] in GUESTS:
        for scene in scenes:
            scene["who"] = reply["who"]
    return scenes


JOB = ("Finish this sentence calmly, in a few words that make you want to hear the rest. Keep the first part exactly.",
       "Start with Don't. Warn against the obvious move and give a short reason that sounds sensible.",
       "Start with Instead. One sensible job, with one small detail that belongs to this thing.",
       "Somebody ordinary says one short, normal sentence in 'single quotation marks', as if this comes up every week.",
       "Start with By and a day. It has got out of hand, with an exact number, and somebody ordinary minds a bit.",
       "The flat ending: where that leaves you, then a short bit of advice that goes back to how it started.")


def next_line(generate, world, thing, lines, opening, learned="", after=(), why=""):
    """Five attempts at one line, checked, then the reviewer keeps the best one. after holds the lines that already follow it."""
    n, name = len(lines), chains.THINGS.get(thing, thing.replace("_", " "))
    at("writer", f"Rewriting line {n + 1}")
    model = next(e for w, e in EXAMPLES if w == world)
    others = random.sample([e for w, e in EXAMPLES if w != world], 3)
    if chains.steps(world, opening) is not chains.WORLDS[world]["steps"]:
        model = others[0]  # its example tells a different version of this story
    note_for = chains.outline(world, opening).split("\n")[n - 1].split(": ", 1)[1] if n else f"If {opening}, ..."
    story = "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1)) or "(nothing yet)"
    ahead = "\nWhat comes after it, already written:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(after, n + 2)) if after else ""
    good, fair, faults = [], [], [why] if why else []
    for heat in (.9, 1.0, 1.1, 1.2):
        reply = generate(f"{brief('writer')}{RULES}{SEE}\n{HUMAN}{tone()}{learned}\n"
                         f"You are writing about a {name}. It is treated like {world}; nobody finds that odd and nobody says so.\nThe script so far:\n{story}{ahead}\n\n"
                         f"Now line {n + 1}. {JOB[n]}\nWhat happens in it (notes, capitals must appear in ordinary letters): {note_for}\n"
                         f"How that line went in other videos, for the tone only:\n" + "\n".join(f"- {e[n]}" for e in [*others, model])
                         + f"\n\nWrite five different versions for the {name}. Think what is particular to a {name}: its parts, its noises, what people do with it, what they say about it. "
                           "Follow straight on from the line before. 12 to 20 words, one or two plain sentences, easy to say aloud. Do not reuse the sentences above.\n"
                         + (f"The last ones were turned down: {'; '.join(dict.fromkeys(faults))[:400]}.\n" if faults else "")
                         + 'Reply with JSON only: {"options": [str, str, str, str, str]}', temperature=heat)
        faults = []
        for row in (reply.get("options") if isinstance(reply.get("options"), list) else [])[:6]:
            line = spoken(igtools.clean(" ".join(str(row).split())))
            wrong = chains.check_line(world, thing, n, line, opening)
            wrong += [f"nobody says it like that: {p}" for p in stiffness(line) if n or "20 words" not in p] + [f"remove '{b}'" for b in _banned(line)]
            same = next((c for e in [*others, model] if n and (c := chains.copied(line, e[n], 10))), "")
            wrong += [f"'{same}' is from another video"] if same else []
            wrong += [f"another video already says '{before[:90]}'"] if (before := told(n, line)) else []
            if line in good:
                continue
            if not wrong and (blank := unseen(thing, line)):
                fair.append((len(blank), line))  # sound, but part of it has no picture
                faults += blank
                continue
            if wrong:
                faults += wrong
            else:
                good.append(line)
        if len(good) >= 3 or (good and heat > .95):
            break
    if not good and fair:
        good = [min(fair)[1]]
    if not good:
        raise RuntimeError(f"line {n + 1} would not come right: " + "; ".join(dict.fromkeys(faults))[:300])
    if len(good) == 1:
        return good[0]
    pick = generate(f"{brief('reviewer')}\nYou are the reviewer. The script so far:\n{story}\nWhich of these is the best line {n + 1}? It must follow on, be clear the first time you hear it, "
                    "and make you smile because the detail is so ordinary. Prefer the plainest wording.\n" + "\n".join(f"{i}) {x}" for i, x in enumerate(good, 1))
                    + '\nReply with JSON only: {"best": number}').get("best")
    return good[int(pick) - 1] if isinstance(pick, (int, float)) and 1 <= int(pick) <= len(good) else good[0]


def draft(generate, world, thing, opening, learned=""):
    """The whole story in one go, thought through first."""
    name = chains.THINGS.get(thing, thing.replace("_", " "))
    at("writer", f"Writing about a {name}")
    model, other = random.sample([e for w, e in EXAMPLES if w != world], 2)  # its own world's example gets copied, so it is never shown
    reply = generate(f"{brief('writer')}{RULES}{SEE}\n{HUMAN}{tone()}\n{BLUEPRINT}{learned}\n"
                     "A finished script, for the voice:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(other, 1))
                     + "\n\nAnother, from a different video:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(model, 1))
                     + f"\n\nWrite a new one about a {name}, at least as good. Before you write, think about: what is particular to a {name} (its parts, noises, what people do and say about it); "
                       "what would really happen at each step if this were an ordinary week; and which small detail makes each line funny while staying completely clear. "
                       "Try several versions of each line in your head and keep the plainest one that still makes you smile. Do not reuse the jokes above.\n"
                       f"You treat it like {world}, and never say so. Nobody finds it odd, so never say what it is or is not.\n"
                       f"Line 1: starts 'If {opening},' and finishes calmly.\n{chains.outline(world, opening)}\n"
                       "Those are notes; words in capitals must appear, in ordinary letters. Line 2 starts with Don't. Line 3 starts with Instead. "
                       "In line 4 somebody says one short normal sentence in 'single quotation marks'. Line 5 starts with By and a day. "
                       f"12 to 20 words a line, one or two plain sentences. Say {name} or it.\n"
                       'When you are done thinking, reply with JSON only: {"lines": [str, str, str, str, str, str]}', temperature=.8, think=True)
    rows = reply.get("lines") if isinstance(reply.get("lines"), list) else []
    return [spoken(igtools.clean(" ".join(str(r).split()))) for r in rows][:6]


RECENT = []  # the lines of the other scripts waiting or filmed lately, sent from the site
COMMON = set("""it it's it'll its the a an you you'll you've your and to of in on at for with by be will that that's this they they'll then so if don't instead say says said
there there'll he he'll she she'll him her them one just only not no is are was have has had get got next time what up out down off back over after before from as but do""".split())


def told(n, line):
    """The line of another recent script that already says this, or ''. Two videos may share a kind of story, never the same line."""
    mine = {_stemmed(w) for w in re.findall(r"[a-z']+", line.lower()) if w not in COMMON}
    for lines in RECENT:
        if n and n < len(lines) and len(mine) >= 3:
            his = {_stemmed(w) for w in re.findall(r"[a-z']+", str(lines[n]).lower()) if w not in COMMON}
            if len(mine & his) >= max(3, .5 * min(len(mine), len(his))):
                return str(lines[n])
    return ""


def _stemmed(word):
    return re.sub(r"(?:ing|ed|es|s)$", "", word) if len(word) > 4 else word


def faults(world, thing, lines, opening):
    """{line number: what is wrong with it}"""
    out = {}
    for n, line in enumerate(lines):
        wrong = chains.check_line(world, thing, n, line, opening) + [f"nobody says it like that: {p}" for p in stiffness(line) if n or "20 words" not in p] + [f"remove '{b}'" for b in _banned(line)]
        same = next((c for _, e in EXAMPLES if n and (c := chains.copied(line, e[n], 10))), "")
        if same:
            wrong.append(f"'{same}' is from another video")
        wrong += unseen(thing, line)
        if before := told(n, line):
            wrong.append(f"another video already says '{before[:90]}', so find a different detail")
        if wrong:
            out[n] = "; ".join(wrong)
    for n, why in swearing(lines).items():
        out[n] = "; ".join([x for x in (out.get(n), why) if x])
    return out


PASS = 7.0  # out of 10, from the reviewer who hears the script once


def screens(generate, lines, scenes, thing):
    """The storyboard artist writes what is really on the phone, tablet or laptop in every shot that shows one."""
    from studio import devices
    shown = [i for i, s in enumerate(scenes) if any(p in devices.DEVICES for p in s.get("props") or [])]
    if not shown:
        return scenes
    at("storyboard", "Writing the messages on the screen")
    story = "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
    reply = generate(f"{brief('storyboard')}{HUMAN}{tone()}\nYou are the storyboard artist. This film shows a {thing.replace('_', ' ')} and people will pause to read its screen.\n{story}\n"
                     f"For lines {', '.join(str(i + 1) for i in shown)}, decide what is on the screen while that line is said. It has to belong to this exact story and carry on from one line to the next, "
                     "like a real conversation. Very short, the way people really text: 2 to 8 words a message. Never repeat the line itself. The joke is how normal it all is.\n"
                     "app is one of: chat (2 to 4 messages, 'from' is me or a first name or who is texting), call (name is who is ringing, one message is the small print under the name), "
                     "alert (1 or 2 notifications on the lock screen), page (a website or form: first message is the big heading, then one short line, plus a button).\n"
                     'Reply with JSON only: {"screens": [{"line": 1, "app": "chat", "name": "who or what it is", "time": "08:12", "messages": [{"from": "me", "text": "..."}], "button": "..."}]}')
    out = [dict(s) for s in scenes]
    for row in reply.get("screens") if isinstance(reply.get("screens"), list) else []:
        n = row.get("line") if isinstance(row, dict) else None
        screen = devices.clean(row) if isinstance(n, int) and n - 1 in shown else None
        words = " ".join(m["text"] for m in screen["messages"]).lower() if screen else ""
        if screen and not _banned(words) and not (STYLE.get("language") != "sweary" and set(re.findall(r"[a-z]+", words)) & set(STRONG)):
            out[n - 1]["screen"] = screen
    for i in shown:
        if "screen" not in out[i] and (made := devices.guess(lines[i])):
            out[i]["screen"] = made
        note(f"Screen in line {i + 1}: " + " / ".join(m["text"] for m in out[i].get("screen", {}).get("messages", [])))
    return out


def pictures(generate, lines, scenes, thing):
    """The storyboard artist gives every few words their own picture, showing exactly what is being said as it is said."""
    from studio import beats
    from studio.things import NEAR, WORDS
    at("storyboard", "Drawing every few words")
    name, out = chains.THINGS.get(thing, thing.replace("_", " ")), [dict(s) for s in scenes]
    names = [k for k in STAGINGS if k not in ("day", "says")]
    for start in range(0, len(lines), 2):
        spans = {n: beats.pieces(lines[n]) for n in range(start, min(start + 2, len(lines)))}
        ask = "\n".join(f"{n + 1}{chr(97 + k)}. {' '.join(lines[n].split()[a:b])}" for n, rows in spans.items() for k, (a, b) in enumerate(rows))
        reply = generate(f"{brief('storyboard')}\nYou are the storyboard artist. The story is about a {name}:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1))
                         + "\n\nThe film shows exactly what is being said, second by second, as big and over the top as possible. Here are the next pieces of the voice. "
                           f"Give every piece its own picture. The {name} is 'the thing' and he is our host.\n{ask}\n\n"
                           "Pictures you can film:\n" + "\n".join(f"- {k}: {STAGINGS[k]}" for k in names)
                         + "\n- says: somebody leans in and says it, with the words in a bubble (only for words in quotation marks)\n- day: a page is torn off a giant calendar (only when a day is all the piece is about)\n"
                           ""
                           "Take the words literally: if it says follows you home, show follow; if it says barks at the kettle, show bark with a mug. Never the same picture twice in a row.\n"
                           f"with is a second object in the picture, only for {', '.join(beats.acts.PAIRS)}, one of {sorted(WORDS)}, or null.\nplace is one of {sorted(NEAR)}, wherever it would really happen.\n"
                           'Reply with JSON only: {"pictures": [{"piece": "1a", "picture": str, "with": str or null, "place": str}]}')
        rows = {str(r.get("piece")).strip(". ").lower(): r for r in reply.get("pictures") if isinstance(r, dict)} if isinstance(reply.get("pictures"), list) else {}
        for n, pairs in spans.items():
            own = {b["from"]: b for b in beats.plan({**out[n], "first": n == 0})}
            shown = []
            for k, (a, b) in enumerate(pairs):
                r, base = rows.get(f"{n + 1}{chr(97 + k)}", {}), own.get(a, {"from": a, "staging": "act"})
                pick = r.get("picture")
                if base["staging"] not in ("act", "show") or pick in ("hold", "face") or pick not in {*names, "day", "face"} or (pick == "day" and not base.get("quote")):
                    shown.append(base)  # a quote is always seen being said; anything unusable falls back to the words themselves
                    continue
                beat = {"from": a, "staging": pick, **{key: base[key] for key in ("plain", "quote", "location") if key in base}}
                if isinstance(r.get("with"), str) and r["with"] != thing and pick in beats.acts.PAIRS:
                    beat["with"] = r["with"]
                if isinstance(r.get("place"), str):
                    beat["location"] = r["place"]
                shown.append(beat)
            out[n]["beats"] = beats.clean(shown, lines[n])
            note(f"Line {n + 1} shows: " + ", ".join(f"{b['staging']}{' with ' + b['with'] if b.get('with') else ''}" for b in out[n]["beats"]))
    return out


TAKEN = ("in this town", "in this world", "in this hood", "in my town", "in this village", "in this city", "in this house", "what to do", "did you know", "imagine", "welcome", "hello", "hey", "hi ", "once upon",
         "nobody talks", "pov", "story time", "storytime", "listen up", "breaking")


def opener(said):
    """A usable opening few words, ending in a comma and leading into 'if you', or None."""
    said = re.sub(r"[^A-Za-z0-9' ,-]", "", str(said).replace("\u2019", "'")).strip(" ,-")
    said = re.sub(r",?\s+if(?: you)?.*$", "", said, flags=re.I).strip(" ,-")
    low, words = said.lower(), said.split()
    if not 2 <= len(words) <= 5 or len(said) > 30 or any(low.startswith(t.strip()) for t in TAKEN) or re.search(r"\bthis (?:town|world|village|city|street|hood)\b", low):
        return None
    if set(re.findall(r"[a-z]+", low)) & {*MILD, *STRONG}:
        return None
    return said[0].upper() + said[1:] + ","


WHERE = ("round", "on", "in", "at", "down", "up", "back", "over", "where", "by", "near", "outside", "behind", "under", "out", "upstairs", "downstairs")
TOLD = re.compile(r"\b(?:reckons?|says?|said|swears?|taught (?:me|us)|told (?:me|us)|warned (?:me|us)|rules?|law|advice|orders?)$")


def fits(said):
    """Does '[these words], if you slam the fridge door' make sense? Only a place, a person who said it, or a rule can stand there."""
    low = str(said or "").lower().strip(" ,")
    words = low.split()
    if not words or words[0] in ("if", "when", "whenever", "unless", "once", "while", "because", "until", "so", "but", "and", "then") or {"you", "your", "you're"} & set(words):
        return False
    return words[0] in WHERE or bool(TOLD.search(low))


def openers(generate, had=()):
    """The researcher and writer look for the few words that start every video, and the reviewer marks them."""
    at("research", "Hunting for our opening line")
    samples = [f"if you {m} and {chains.WORLDS[w]['starts']}" for _, m, w in random.sample(chains.openings(), 4)]
    reply = generate(f"{brief('research')}{HUMAN}\nEvery video we make will start with the same few words, so people know it is us in the first second. "
                     "Big series do this: the same short start every time, then something new and daft straight after it.\n"
                     f"After our words the video goes straight into the story, for example:\n" + "\n".join(f"- [our words], {x}..." for x in samples) + "\n"
                     "What good ones have in common: 2 to 5 words; they set up a little world or a rule where this sort of thing is normal; they sound like a real British person; "
                     "they fit every story; they make you want the next word; you could shout them at a mate and he would know the videos.\n"
                     "They go straight in front of 'if you', so they can never be an 'if' or 'when' themselves. Only three shapes work. "
                     "A place we made up, with a funny ordinary name: On Gravy Lane. A person who told you, by name: Uncle Barry reckons. A rule somebody has: Nan's kitchen rules. "
                     "Do not use those three, invent your own names.\n"
                     "Do not use or copy: 'in this town', 'in this world', 'welcome to', 'did you know', greetings, or any catchphrase from a real person, show or channel. It has to be ours.\n"
                     + ("Already suggested, so do not repeat: " + "; ".join(list(had)[-30:]) + "\n" if had else "")
                     + 'Think of fifteen: five places, five people, five rules. Reply with JSON only: {"openers": ["...", "..."]}', think=True)
    found = []
    for x in reply.get("openers") if isinstance(reply.get("openers"), list) else []:
        said = opener(x)
        if said and fits(said) and said.lower().strip(',') not in ("on gravy lane", "uncle barry reckons", "nan's kitchen rules") and said.lower() not in {h.lower() for h in [*had, *found]}:
            found.append(said)
    if not found:
        return []
    at("reviewer", "Marking opening lines")
    reply = generate(f"{brief('reviewer')}\nYou are the reviewer. One of these will start every video we ever make. Say each one out loud in front of: '{samples[0]}'.\n"
                     + "\n".join(f"{i}. {x} {samples[0]}" for i, x in enumerate(found, 1))
                     + "\nMark each from 1 to 10: does it flow straight into the sentence, would you know it was us next time, and does it make you want to hear the rest? Use the whole range. "
                       'Reply with JSON only: {"marks": [n, n, ...]}', think=True)
    marks = reply.get("marks") if isinstance(reply.get("marks"), list) else []
    rows = [{"text": x, "mark": float(marks[i]) if i < len(marks) and isinstance(marks[i], (int, float)) else 5.0} for i, x in enumerate(found)]
    rows.sort(key=lambda r: -r["mark"])
    note("Opening lines: " + "; ".join(f"{r['text']} {r['mark']:.0f}" for r in rows))
    return rows[:8]


def write(generate, premise, tries=5, learned=""):
    """Draft the whole story, repair the lines that break a rule, then compare drafts and film the better one."""
    (world, thing), opening = plan_for(generate, premise)
    drafts, trouble = [], ""
    for _ in range(tries):
        lines = draft(generate, world, thing, opening, learned)
        if len(lines) != 6:
            trouble = "the draft did not have six lines"
            continue
        note("Draft: " + " / ".join(lines))
        try:
            for n, why in faults(world, thing, lines, opening).items():
                lines[n] = next_line(generate, world, thing, lines[:n], opening, learned, after=lines[n + 1:], why=why)
                note(f"Line {n + 1} rewritten ({why[:120]}): {lines[n]}")
        except RuntimeError as exc:
            trouble = str(exc)
            note(f"Draft dropped: {trouble}")
            continue
        problems = chains.check(world, thing, lines, opening)
        if len(problems) == 1 and problems[0].startswith("line 5: it is "):
            late = [d for d in chains.DAYS if d in lines[3].lower()][0].capitalize()
            lines[4] = re.sub(r"\b(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\b", late, lines[4], count=1)
            problems = chains.check(world, thing, lines, opening)
        if problems:
            trouble = "; ".join(problems)
            note(f"Draft dropped: {trouble}")
            continue
        mark, weak = retell(generate, lines)
        note(f"Script marked {mark:.1f}: " + " / ".join(lines) + f" | weakest: {weak}")
        drafts.append((mark, lines))
        if mark >= 8 or len(drafts) == 3:
            break
    if not drafts:
        raise RuntimeError("No script passed the writing rules: " + trouble)
    mark, lines = max(drafts, key=lambda d: d[0])
    if mark < PASS:
        raise RuntimeError(f"The best script only got {mark:.1f} out of 10.")
    title = f"What to do if {opening}"[:140]
    note(f"Script passed: {title} | " + " / ".join(lines))
    scenes = screens(generate, lines, cameras(generate, lines, chains.scenes(world, thing, lines, opening)), thing)
    try:
        scenes = pictures(generate, lines, scenes, thing)
    except Exception as exc:  # the words themselves choose the pictures if the artist cannot
        note(f"Pictures left to the words: {exc}")
    return title, scenes
