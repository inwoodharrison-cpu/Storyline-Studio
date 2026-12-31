"""Story plans. One small mistake, one visible result, then dealing with it as if it were something normal.

Studied from the owner's reference: every line there is a physical thing you can see, held together by one
clear cause. A plan fixes what happens and what is on screen for all six lines; the writer finds the words.
"""
import hashlib
import random
import re

from studio.steps import PLACE

# How people say each thing.
THINGS = {"fridge": "fridge", "toaster": "toaster", "phone": "phone", "bin": "wheelie bin", "alarm_clock": "alarm clock", "parcel": "parcel", "milk": "milk carton",
          "mug": "mug of tea", "bread": "loaf of bread", "sandwich": "sandwich", "vending_machine": "vending machine", "door": "front door", "bus": "bus",
          "car": "car", "umbrella": "umbrella", "shopping_bag": "bag of shopping"}
# The mistake has to be the reason for what happens next. That is what makes it a story and not a list.
MISTAKES = {
    "a baby": {"fridge": "slam the fridge door", "toaster": "shout at the toaster", "phone": "sit on your phone", "alarm_clock": "throw your alarm clock across the room",
               "vending_machine": "kick a vending machine", "sandwich": "sit on your sandwich", "door": "slam the front door", "car": "slam the car door", "milk": "put the milk carton back empty",
               "bin": "forget the wheelie bin's birthday", "parcel": "drop a parcel on its head"},
    "a poorly relative": {"fridge": "leave the fridge door open all night", "toaster": "leave the toaster by an open window", "bin": "leave the wheelie bin out in the snow",
                          "mug": "let your mug of tea go cold", "door": "leave the front door open all night", "phone": "leave your phone out in the rain",
                          "alarm_clock": "leave your alarm clock by an open window", "umbrella": "put your umbrella away wet", "car": "leave the car out in the snow", "bread": "leave a loaf of bread on the windowsill"},
    "a plant": {"phone": "drop your phone in the flowerbed", "alarm_clock": "leave your alarm clock in the garden", "sandwich": "drop your sandwich in the garden", "milk": "leave a milk carton in the garden",
                "bread": "drop a loaf of bread in the garden", "mug": "put your mug of tea down on the lawn", "umbrella": "leave your umbrella stuck in the lawn",
                "shopping_bag": "put a bag of shopping down on the lawn", "parcel": "leave a parcel in the flowerbed", "toaster": "water the toaster by mistake"},
    "a stray dog": {"bin": "say hello to a wheelie bin", "bus": "wave at the wrong bus", "vending_machine": "share your crisps with a vending machine", "parcel": "give a parcel a little pat",
                    "umbrella": "pick up somebody else's umbrella and stroke it", "car": "whistle at somebody else's car", "fridge": "give a fridge a bit of your sandwich",
                    "shopping_bag": "let a bag of shopping smell your hand"},
    "a house guest": {"parcel": "take in next door's parcel", "fridge": "tell a fridge to make itself at home", "bin": "tell the wheelie bin it can stay as long as it likes",
                      "vending_machine": "hold the door open for a vending machine", "umbrella": "give your umbrella a spare key", "bus": "tell a bus to pop round any time",
                      "bread": "ask a loaf of bread in out of the rain", "car": "tell your car there's a spare room"},
    "your new boss": {"sandwich": "leave your sandwich at work overnight", "mug": "leave your mug of tea at work overnight", "umbrella": "leave your umbrella at work overnight",
                      "alarm_clock": "bring your alarm clock to work", "phone": "leave your phone in a meeting", "toaster": "leave the toaster on its own in the office",
                      "bread": "leave a loaf of bread on your desk", "milk": "leave a milk carton on your desk", "parcel": "leave a parcel on your chair"},
    "the washing": {"phone": "leave your phone in your trousers on wash day", "bread": "drop a loaf of bread in a puddle", "sandwich": "leave a sandwich in your trousers on wash day",
                    "toaster": "leave the toaster out in the rain", "parcel": "leave a parcel out in the rain", "alarm_clock": "drop your alarm clock in the bath", "shopping_bag": "drop a bag of shopping in a puddle"},
    "a parked car": {"bin": "leave the wheelie bin on a double yellow line", "fridge": "put your fridge down on a double yellow line", "vending_machine": "leave a vending machine outside the bank",
                     "mug": "leave your mug of tea on the pavement for five minutes", "shopping_bag": "leave a bag of shopping on a double yellow line", "parcel": "leave a parcel on the pavement for five minutes",
                     "toaster": "stop for five minutes with a toaster"},
}
# Each world: what the thing starts doing, the sign it wears, then lines 2 to 6 as (staging, what happens, words that prove it).
WORLDS = {
    "a baby": {"sign": "cry", "starts": "it starts crying", "proof": "cry", "who": "dame",
               "steps": (("help", "the wrong thing to do: shouting back, or leaving it to cry. Why that backfires", "cry|crying|cries|quiet|noise|shout|ignore|leave|pick"),
                         ("pram", "PRAM, round the block, till it sleeps", "pram"),
                         ("counter", "CHEMIST counter. Somebody asks what people always ask about babies, and you answer about the thing", "chemist"),
                         ("crowd", "DAY, then HOW MANY other parents you know now, with theirs", "parents|people|mums|dads|strangers"),
                         ("bed", "home, BED, tucked up. {again}", "bed|asleep|sleep|tuck"))},
    "a poorly relative": {"sign": "ill", "starts": "it catches a cold", "proof": "cold", "who": "beanpole",
                          "steps": (("carry", "taking it BACK to the shop, and what they would say to you", "take|back|shop|return"),
                                    ("sick", "BED, hot water bottle, looking after it properly", "bed"),
                                    ("counter", "DOCTOR'S. What a doctor's receptionist really says when you want an appointment", "doctor|receptionist|surgery"),
                                    ("crowd", "DAY, then HOW MANY visitors with grapes, and one thing they do", "visitors|grapes|people|neighbours"),
                                    ("dinner", "SOUP. {again}", "soup"))},
    "a plant": {"sign": "sprout", "starts": "it starts growing leaves", "proof": "leaves", "who": "grump",
                "steps": (("help", "PULLING it up, and what would happen", "pull|dig|pick"),
                          ("pot", "big POT, watering, when and how much", "pot"),
                          ("counter", "GARDEN CENTRE. What a man at a garden centre tells you about any plant", "garden centre"),
                          ("giant", "DAY, TALLER than the HOUSE, and which neighbour minds", "house|roof|tall|taller|chimney"),
                          ("swarm", "HOW MANY little ones come up, and you give them to the NEIGHBOURS", "neighbours|little|more of them|dozen|twenty|thirty|forty|fifty"))},
    "a stray dog": {"sign": "collar", "starts": "it follows you home", "proof": "follow", "who": "dame",
                    "steps": (("carry", "CARRYING it BACK, and why there is no point", "back|carry|feed|name"),
                              ("lead", "LEAD, WALKS, how often", "lead|walk"),
                              ("counter", "VET. What a vet always says about any dog", "vet"),
                              ("legs", "DAY, CHASING the postman, a cyclist or a jogger", "chase|chasing|chased|postman|cyclist|jogger"),
                              ("bed", "it SLEEPS on your BED, where that leaves you. {again}", "bed|sleep|sleeps"))},
    "a house guest": {"sign": "case", "starts": "it moves in with a suitcase", "proof": "suitcase", "who": "showman",
                      "steps": (("help", "ASKING how long it's STAYING, and why you can't", "ask|staying|argue|long"),
                                ("dinner", "DINNER at the TABLE, and one bit of manners", "dinner|tea|table"),
                                ("bath", "it's in your BATH using the HOT WATER. The polite thing it calls through the door", "bath|hot water|towel"),
                                ("crowd", "DAY, then HOW MANY FRIENDS it has INVITED round, and what they finish off", "friends|mates|invited|party"),
                                ("bed", "it has your BED, where you sleep, and what you say when it asks if you mind", "bed"))},
    "your new boss": {"sign": "tie", "starts": "it's sat in your chair the next morning", "proof": "chair", "who": "beanpole",
                      "steps": (("crowd", "LAUGHING in front of the TEAM, and what they think", "laugh|team|everyone|everybody"),
                                ("desk", "KNOCK, its OFFICE, how you talk to it now", "knock|office|desk|meeting"),
                                ("counter", "RECEPTION. What a receptionist says about any new manager", "reception|receptionist"),
                                ("swarm", "DAY, then HOW MANY more it has HIRED, all the same as it", "hired|staff|more of them|department"),
                                ("carry", "you still CARRY it HOME every night, and what neither of you mentions", "carry|home|lift"))},
    "the washing": {"sign": "wet", "starts": "it's soaked through", "proof": "soaked", "who": "dame",
                    "steps": (("help", "WRINGING it out, and what that does to it", "wring|squeeze|shake"),
                              ("line", "PEGS, washing LINE, waiting for the right weather", "peg|line"),
                              ("counter", "DRY CLEANER'S. What they look at, and the day they tell you", "dry cleaner"),
                              ("giant", "DAY it comes back, HOW MANY SIZES TOO BIG", "too big|bigger|too long|too tall|too wide|stretched"),
                              ("hold", "the LABEL. {again}", "label"))},
    "a parked car": {"sign": "ticket", "starts": "it gets a parking ticket", "proof": "ticket", "who": "beanpole",
                     "steps": (("carry", "grabbing it and RUNNING, they have seen you", "run|pick|move|hide"),
                               ("parked", "stand by it with the traffic WARDEN, what you tell him, he keeps writing", "warden"),
                               ("counter", "COUNCIL office. What they say about every ticket", "council"),
                               ("crowd", "DAY, then HOW MANY PEOPLE in the QUEUE, all with theirs", "queue|people"),
                               ("hold", "PAY it. {again}", "pay|paid"))},
}
# Other ways the same kind of story can go. Which one a video gets depends on its opening, so two videos of one kind do not tell the same story twice.
MORE = {
    "a baby": (
        (("crowd", "SHUSHING it on the BUS, everybody has turned round", "shush|shushing|bus|staring|stare"),
         ("bath", "a warm BATH, and the one thing it likes in there", "bath"),
         ("dinner", "TEA with your NAN. She says who it looks like", "nan|tea|table"),
         ("swarm", "DAY, it has set HOW MANY OTHERS off, all crying at once", "others|all crying|set off|set them|started"),
         ("carry", "CARRYING it up and down the STAIRS at three in the morning. {again}", "carry|carrying|stairs|landing")),
        (("carry", "PASSING it to somebody else, and how fast it comes back", "pass|hand|hold|somebody"),
         ("dinner", "FEEDING it, a spoon at a time, what ends up on the wall", "feed|spoon|spoonful"),
         ("crowd", "at NURSERY. What they tell you at the gate about its day", "nursery"),
         ("legs", "DAY, it is up and WALKING, what it gets hold of first", "walking|walks|crawling|steps"),
         ("hold", "one PHOTO where it is smiling. {again}", "photo|picture"))),
    "a poorly relative": (
        (("help", "GIVING it your MEDICINE, and what the packet says", "medicine|tablets|packet"),
         ("bath", "a hot BATH, something in it for the chest", "bath"),
         ("bed", "RINGING its WORK to say it is not coming in. What they say", "ring|phone|work"),
         ("swarm", "DAY, HOW MANY others in the house have CAUGHT it", "caught|catch|sneezing"),
         ("carry", "out for some fresh AIR, wrapped up. {again}", "air|wrapped|outside")),
        (("crowd", "taking it on the BUS, who moves SEAT", "bus|seat|seats"),
         ("dinner", "something hot at the TABLE, a towel over its head", "table|towel"),
         ("sick", "the NEIGHBOUR leans in with the advice neighbours always give about a cold", "neighbour|next door"),
         ("legs", "DAY, it is up and about, and how many TISSUES it has got through", "tissue|tissues"),
         ("line", "HANKIES on the washing LINE. {again}", "hankies|hanky|line"))),
    "a plant": (
        (("carry", "BRINGING it INDOORS, and what that does to the carpet", "indoors|inside|carpet"),
         ("bath", "standing it in the BATH while you are away", "bath"),
         ("help", "NEXT DOOR over the fence. What a neighbour says about anybody's garden", "next door|neighbour|fence"),
         ("swarm", "DAY, it has SPREAD, HOW MANY across the lawn", "spread|lawn"),
         ("hold", "PICK one and give it to your MUM. {again}", "pick|mum")),
        (("help", "TALKING to it where people can see", "talk|talking|chat"),
         ("pot", "a CANE and a bit of string, so it stands up straight", "cane|string"),
         ("counter", "the VILLAGE SHOW. What the JUDGE says", "judge|show"),
         ("crowd", "DAY, HOW MANY PEOPLE have come to look at it", "people|visitors|queue"),
         ("dinner", "middle of the TABLE, where everybody admires it. {again}", "table"))),
    "a stray dog": (
        (("help", "telling it to SIT in front of people, what it does instead", "sit|stay"),
         ("bath", "BATH first, you do not know where it has been", "bath"),
         ("lead", "the PARK. What another OWNER says while the two of them sniff about", "park|owner"),
         ("swarm", "DAY, HOW MANY of its MATES are waiting outside", "mates|outside|others"),
         ("dinner", "it sits by your PLATE at tea and stares. {again}", "plate|tea|stares|stare")),
        (("crowd", "asking round if it is ANYBODY'S, nobody puts a hand up", "anybody|anyone|theirs|poster|posters"),
         ("carry", "CARRYING it over every PUDDLE, it will not get its feet wet", "carry|puddle"),
         ("counter", "the KENNELS, because you have a holiday booked. What they ask", "kennels|holiday"),
         ("legs", "DAY, it GETS OUT, where they find it", "gets out|got out|gate|found|find"),
         ("hold", "it waits by the DOOR for you every night at six. {again}", "door|waits|waiting"))),
    "a house guest": (
        (("carry", "putting its SUITCASE on the step as a hint, what it thinks you mean", "suitcase|case|step|hint"),
         ("bath", "clean TOWELS, and showing it how your shower works", "towel|towels|shower"),
         ("line", "it has done its own WASHING. What it says about your machine", "washing|line"),
         ("swarm", "DAY, HOW MANY of its FAMILY have come to stay too", "family|cousins|relatives"),
         ("desk", "it sits you down to talk about the BILLS. {again}", "bills|rent")),
        (("help", "fighting it for the REMOTE, and what it likes watching", "remote|telly|channel"),
         ("bed", "the SPARE ROOM, clean sheets, two pillows", "spare|sheets|pillow|pillows"),
         ("dinner", "it COOKS for once. What it says about your kitchen", "cook|cooks|cooked|kitchen"),
         ("crowd", "DAY, HOW MANY people in your STREET know it better than you", "street|neighbours|people"),
         ("hold", "waving it GOODBYE, and what it has left behind. {again}", "goodbye|wave|left"))),
    "your new boss": (
        (("help", "asking for your CHAIR back, and who gets told", "chair"),
         ("crowd", "the Monday MEETING, sit near the back and write things down", "meeting"),
         ("desk", "your yearly REVIEW. What somebody from UPSTAIRS says about you", "review|upstairs"),
         ("giant", "DAY, how BIG it has got here, which floor is all its own", "floor|building|big|bigger"),
         ("dinner", "the Christmas DO, sat next to it at DINNER. {again}", "do|dinner|christmas")),
        (("carry", "slipping off HOME EARLY, it always sees", "early|home"),
         ("parked", "it has your PARKING SPACE now, where you leave yours", "parking|space"),
         ("counter", "the CANTEEN. What the dinner lady says about it", "canteen|dinner lady"),
         ("crowd", "DAY, HOW MANY PEOPLE now laugh at its jokes", "people|laugh|staff"),
         ("hold", "everybody signs a CARD for it. {again}", "card"))),
    "the washing": (
        (("carry", "drying it on the RADIATOR, and what the house smells of", "radiator|smell|smells"),
         ("bath", "washing it by HAND, warm, not hot", "hand|warm"),
         ("counter", "the LAUNDERETTE. What the woman in there tells everybody", "launderette|laundrette"),
         ("swarm", "DAY, HOW MANY ODD ones you have, and none of them match", "odd|match|pair|pairs"),
         ("bed", "FOLD it on the BED and put it away. {again}", "fold|folded")),
        (("help", "the TUMBLE DRIER, and the noise it makes going round", "drier|dryer|tumble"),
         ("line", "RAIN again, running out to bring it in off the LINE", "rain|line"),
         ("crowd", "somebody on the BUS has noticed it is still damp. What they say", "bus|damp"),
         ("pile", "DAY, HOW MANY other things have come out PINK", "pink"),
         ("dinner", "over the back of a CHAIR overnight, like everybody does. {again}", "chair"))),
    "a parked car": (
        (("help", "saying it has BROKEN DOWN, and what they ask you next", "broken|breakdown"),
         ("parked", "leaving a NOTE on it, back in five minutes, and nobody has ever believed one", "note"),
         ("crowd", "a BLOKE walking past. What blokes always tell you about a ticket", "bloke|man"),
         ("legs", "DAY, it has been CLAMPED, and it tries to leave anyway", "clamp|clamped"),
         ("counter", "the POUND, fetching it back. {again}", "pound")),
        (("crowd", "HIDING the ticket before anybody at home sees", "hide|hiding|nobody"),
         ("carry", "LOADING. Keep picking it up and putting it down, and you are only loading", "loading|unloading"),
         ("parked", "the WARDEN has brought his boss to look at it. What the boss says", "warden|boss"),
         ("swarm", "DAY, HOW MANY TICKETS it has now", "tickets|fines"),
         ("hold", "get it a PERMIT. {again}", "permit"))),
}


def steps(world, opening=""):
    """The five steps this video follows, always the same ones for the same opening."""
    ways = (WORLDS[world]["steps"], *MORE[world])
    return ways[int(hashlib.md5(" ".join(re.findall(r"[a-z]+", str(opening).lower())).encode()).hexdigest(), 16) % len(ways)]


WHERE = {"hold": "kitchen", "help": "kitchen", "carry": "street", "crowd": "station", "giant": "street", "legs": "street", "swarm": "street", "bed": "bedroom", "pile": "street", **PLACE}
ACTS = ("shrug", "stop", "explain", "think", "facepalm", "nod")  # what the host does on each line unless the storyboard artist picks better
KINDS = (("Hook", "intro", "point"), ("The obvious move", "object", "react"), ("What to do instead", "inspection", "scan"),
         ("Somebody helps", "reaction", "point"), ("Too far", "escalation", "react"), ("Payoff", "resolution", "sulk"))
COUNTER = {"a baby": "shop", "a poorly relative": "station", "a plant": "shop", "a stray dog": "station", "a house guest": "station",
           "your new boss": "station", "the washing": "laundry", "a parked car": "station"}
FIRST = {"a baby": "kitchen", "a poorly relative": "kitchen", "a plant": "field", "a stray dog": "street", "a house guest": "kitchen", "your new boss": "station",
         "the washing": "laundry", "a parked car": "street"}  # where lines 1 and 2 happen
CROWD = {"a baby": "street", "a poorly relative": "bedroom", "a house guest": "kitchen", "your new boss": "station", "a parked car": "station"}


def openings():
    """Every mistake with what it leads to: (thing, mistake, world)."""
    return [(thing, mistake, world) for world, rows in MISTAKES.items() for thing, mistake in rows.items()]


def premise(mistake, world):
    return f"What to do if you {mistake} and {WORLDS[world]['starts']}. Treat it like {world}."


def plan(text):
    """The world and thing an idea is about, or None when it is not one of ours."""
    from studio.things import mentioned
    low = str(text).lower().replace("’", "'")
    world = next((w for w in WORLDS if f"treat it like {w}" in low), None) or next((w for w, v in WORLDS.items() if v["starts"] in low), None)
    named = re.split(r" and it\b", low)[0]
    thing = next((t for t, name in THINGS.items() if name in named), None) or next(iter(mentioned(named) or mentioned(low)), None)
    return (world, thing) if world and thing else None


def hook(text):
    """'What to do if you X and it Y. Treat it…' -> 'you X and it Y'."""
    first = re.split(r"[.?!](?:\s|$)", str(text).strip())[0]
    return re.sub(r"^\s*(?:what to do )?if\s+", "", first, flags=re.I).rstrip(" ,")


def outline(world, opening="you did it"):
    """The five steps as notes, for the writer. Words in capitals have to be in the line."""
    again = "Then one short tip for next time, so that " + re.split(r' and it\b', opening)[0] + " does not happen"
    return "\n".join(f"Line {i}: {what}." for i, (_, what, _) in enumerate(steps(world, opening), 2)).replace("{again}", again)


def copied(line, notes, run=7):
    """A stretch of the planning notes left in the script."""
    words, notes = re.findall(r"[a-z0-9']+", line.lower()), " " + " ".join(re.findall(r"[a-z0-9']+", notes.lower())) + " "
    return next((" ".join(words[i:i + run]) for i in range(len(words) - run + 1) if " " + " ".join(words[i:i + run]) + " " in notes), "")


def scenes(world, thing, lines, opening=""):
    """What is on screen for every line. Decided by the plan, so words and picture always agree."""
    w, out = WORLDS[world], []
    stagings = ["hold", *(s for s, _, _ in steps(world, opening))]
    stagings[0] = next(s for s in ("hold", "carry", "help", "legs") if s not in stagings[1:])
    views = ("front", "front", "front", "front", "low" if stagings[4] in ("giant", "legs") else "front", "front")
    for i, ((title, kind, action), staging, line) in enumerate(zip(KINDS, stagings, lines)):
        place = COUNTER[world] if staging == "counter" else CROWD.get(world, "station") if staging == "crowd" else FIRST[world] if i == 0 or staging == "help" else WHERE[staging]
        words = len(re.findall(r"[a-z0-9']+", line.lower()))
        out.append({"title": title, "narration": line, "visual": f"{title}: {line}"[:800], "scene_type": kind, "seconds": max(3, min(12, round(words / 2.6) + 1)),
                    "location": place, "action": action, "props": [thing], "staging": staging, "view": views[i], "sign": w["sign"], "who": w["who"], "move": ACTS[i]})
    short = 22 - sum(s["seconds"] for s in out)
    for s in out:
        if short > 0:
            s["seconds"], short = s["seconds"] + min(short, 2), short - min(short, 2)
    return out


NUMBER = r"\b(?:\d+|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|hundred|hundreds|dozen)\b"
WHEN = r"\b(?:by|on|come|before|within)\s+(?:the\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|midnight|teatime|lunchtime|morning|weekend|tomorrow|next|christmas|end)\b"


DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
ODD = (r"\b(?:not|isn't|only|just|still) (?:really )?an? (?:dog|pet|baby|person|human|plant|guest|car|child|machine|boss|animal|object|appliance|thing)\b"
       r"|\bit's an? (?:machine|phone|fridge|toaster|bin)\b")
PLANNING = r"\b(?:line \d|the mistake|named day|exact number|out loud|the person there|of its own kind)\b"


def check_line(world, thing, n, line, opening):
    """What is wrong with one line (n counts from 0); empty means it can be used."""
    if not isinstance(line, str) or not line.strip():
        return ["it is empty"]
    low, out = line.lower().replace("’", "'"), []
    count, plot = len(re.findall(r"[a-z0-9']+", low)), steps(world, opening)
    if n == 0:
        if not low.startswith("if you"):
            out.append("start with 'If you'")
        if WORLDS[world]["proof"] not in low:
            out.append(f"say that {WORLDS[world]['starts']}")
    if n == 1 and not re.match(r"(don't|never|do not)\b", low):
        out.append("start with Don't")
    if n == 2 and not low.startswith("instead"):
        out.append("start with Instead")
    if n:
        staging, what, proof = plot[n - 1]
        # Two people disagreeing suits any warning, so that picture needs no special word.
        if not (n == 1 and staging in ("help", "crowd")) and not re.search(rf"\b(?:{proof})", low):
            out.append(f"it must be about {what.replace(' {again}', '')}")
        if left := copied(line, what):
            out.append(f"'{left}' is copied from the notes")
    if n == 3 and not re.search(r"['\"“‘]\S.*[.?!,]['\"”’]", line):
        out.append("somebody must say something short, in 'quotation marks'")
    if n == 4:
        if not re.search(WHEN, low):
            out.append("start with a day, such as By Thursday")
        if plot[3][0] not in ("giant", "legs") and not re.search(NUMBER, low):
            out.append("give an exact number")
    if not (8 if n == 0 else 6) <= count <= (32 if n == 0 else 30):
        out.append(f"it is {count} words, aim for 12 to 20")
    if re.search(PLANNING, low):
        out.append("sound like a person talking, not like the notes")
    if re.search(ODD, low):
        out.append("nobody finds this odd, so never say what it is or is not")
    other = [name for t, name in THINGS.items() if t != thing and re.search(rf"\b{name}s?\b(?! park)", low) and name not in opening.lower() and not (n and re.search(rf"\b{name}\b", plot[n - 1][1].lower()))]
    if other:
        out.append(f"leave out the {', '.join(other)}")
    return out


def check(world, thing, lines, opening):
    """Reasons a whole script does not tell its plan clearly; empty means it does."""
    if not isinstance(lines, list) or len(lines) != 6:
        return ["give exactly 6 non-empty lines"]
    out = [f"line {n + 1}: {p}" for n, x in enumerate(lines) for p in check_line(world, thing, n, x, opening)]
    days = [next((i for i, d in enumerate(DAYS) if d in str(x).lower()), None) for x in lines[3:5]]
    if None not in days and days[1] < days[0] and "week on" not in lines[3].lower():
        out.append(f"line 5: it is {DAYS[days[0]].capitalize()} in line 4, so line 5 must be that day or later in the week")
    total = sum(len(re.findall(r"[a-z0-9']+", str(x).lower())) for x in lines)
    return out if out or 60 <= total <= 145 else [f"the script is {total} words and must be 60 to 145"]


def pick(rng, used, count):
    """Fresh openings: nothing filmed before, no thing or world from the last few videos, all different."""
    from studio.ideas import EXAMPLES, _same_subject
    from studio.things import mentioned
    recent = [t for u in list(used)[-5:] for t in mentioned(u)[:1]]
    last = {p[0] for u in list(used)[-5:] if (p := plan(u))}
    shown = {(world, plan(f"What to do {lines[0]}")[1]) for world, lines in EXAMPLES}  # already told, as the writer's examples
    options = [o for o in openings() if (o[2], o[0]) not in shown and o[0] not in recent and not any(_same_subject(premise(o[1], o[2]), u) for u in used)]
    rng.shuffle(options)
    out, things, worlds = [], set(), set(last)
    for thing, mistake, world in options:
        if len(out) < count and thing not in things and world not in worlds:
            out.append((thing, mistake, world))
            things.add(thing)
            worlds.add(world)
    return out
