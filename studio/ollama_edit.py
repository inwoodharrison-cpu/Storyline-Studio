"""Runs on the PC: rewrite a storyboard with a free local Ollama model."""
import json, os, re, urllib.request

HOST = "http://127.0.0.1:11434"
WRITER = "qwen3:14b"


def _call(path, body=None, timeout=600):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(HOST + path, data=data, headers={"Content-Type": "application/json"}), timeout=timeout) as r:
        return json.load(r)


def model():
    """Largest installed model that runs locally (cloud-hosted entries are skipped)."""
    rows = [m for m in _call("/api/tags", timeout=10)["models"] if "cloud" not in m["name"] and "embed" not in m["name"]]
    if not rows:
        raise RuntimeError("Ollama has no local model installed.")
    names = [m["name"] for m in rows]
    if WRITER in names:
        return WRITER
    return max(rows, key=lambda m: m.get("size", 0))["name"]


def _generate(prompt, think=False, light=False, **options):
    """One JSON reply. Thinking first is slower and much better, so it is used for writing and judging stories.
    light uses only the processor, for desk work while the graphics card is filming."""
    name = model()
    if light:
        options.update(num_gpu=0, num_thread=max(2, (os.cpu_count() or 4) // 3), num_ctx=4096, num_predict=700)
        think = False
    body = {"model": name, "prompt": prompt, "stream": False, "format": "json", "options": {"num_ctx": 8192, **options}}
    if name.startswith("qwen3"):
        body["think"] = bool(think)
    if think and name.startswith("qwen3"):
        body.pop("format")  # forcing JSON from the first word would stop it thinking
        body["options"].update(num_ctx=12288, num_predict=6000)
        said = str(_call("/api/generate", body).get("response") or "")
        found = _json_in(said)
        if found is not None:
            return found
        body.update(think=False, format="json")
        body["options"].pop("num_predict")
    return json.loads(_call("/api/generate", body)["response"])


def _json_in(said):
    """The last complete JSON object in a reply that may have words round it."""
    said = said.split("</think>")[-1]
    for start in (m.start() for m in re.finditer(r"\{", said)):
        try:
            found, _ = json.JSONDecoder().raw_decode(said[start:])
        except ValueError:
            continue
        if isinstance(found, dict):
            return found
    return None


def rest():
    """Give the graphics card's memory back before a video is filmed."""
    try:
        _call("/api/generate", {"model": model(), "keep_alive": 0}, timeout=30)
    except Exception:
        pass


def rewrite(title, scenes, request):
    from studio.ideas import BRIEF, HUMAN
    prompt = (BRIEF + HUMAN + "You edit a storyboard for a short vertical comedy video. Apply the owner's change and keep everything else.\n"
              'Reply with JSON only: {"title": str, "scenes": [scene, ...]} using the same keys for each scene.\n'
              f"Owner's change: {request}\nTitle: {title}\nScenes: {json.dumps(scenes)}")
    out = _generate(prompt)
    new = out.get("scenes")
    if not isinstance(new, list) or not 1 <= len(new) <= 12:
        raise RuntimeError("The model did not return a usable storyboard.")
    # Keep each scene's technical fields when the model leaves them out.
    merged = [{**scenes[min(i, len(scenes) - 1)], **s} for i, s in enumerate(new) if isinstance(s, dict)]
    return str(out.get("title") or title)[:180], merged


WORDS_NOTE = re.compile(r"\b(funn\w*|joke\w*|word\w*|wording|line|says?|saying|said|script|shorter|longer|punch\w*|rewrite|reword|phrase|sentence|sounds?|sense|boring|swear\w*)\b", re.I)


def reword(title, scenes, number, asks):
    """New words for one line. Asks for several and takes the first usable one that is really different."""
    from studio.ideas import HUMAN, RULES, brief, spoken, tone
    old = scenes[number]["narration"]
    start = {0: "It must start with 'If you'.", 1: "It must start with 'Don't'."}.get(number, "")
    story = "\n".join(f"{i}. {s['narration']}" for i, s in enumerate(scenes, 1))
    for heat in (.8, 1.0, 1.1):
        reply = _generate(brief("writer") + RULES + HUMAN + tone() + f"\nThe owner wants line {number + 1} of this finished script rewritten.\n{story}\n"
                          f"Line {number + 1} now: {old}\nThe owner's notes on it: {json.dumps(asks)}\n"
                          f"Write three different new versions of line {number + 1} only, each doing what the notes ask. {start} "
                          "Same story, 8 to 18 words, and it must lead into the next line. Do not repeat the old wording.\n"
                          'Reply with JSON only: {"options": [str, str, str]}', temperature=heat)
        for line in reply.get("options") if isinstance(reply.get("options"), list) else []:
            line = spoken(" ".join(str(line).split()))
            begins = {0: ("if ", "what to do if"), 1: ("don't", "never")}.get(number)
            if 4 <= len(line.split()) <= 26 and line.lower().strip(".") != old.lower().strip(".") and (not begins or line.lower().startswith(begins)):
                return line
    return None


def revise(title, scenes, notes):
    """Change only the lines the owner left notes on. One line at a time, so nothing else can drift."""
    from studio.gags import GUESTS, STAGINGS, VIEWS
    from studio import devices
    from studio.ideas import HUMAN, brief, spoken, tone
    from studio.things import NEAR, WORDS
    out = [dict(s) for s in scenes]
    story = "\n".join(f"{i}. {s['narration']}" for i, s in enumerate(scenes, 1))
    for number in sorted({n["scene"] for n in notes}):
        scene, asks = out[number], [n["text"] for n in notes if n["scene"] == number]
        now = {"narration": scene["narration"], "staging": scene.get("staging"), "view": scene.get("view") or "front", "who": scene.get("who"),
               "location": scene.get("location"), "thing": next(iter(scene.get("props") or []), None)}
        screen = any(p in devices.DEVICES for p in scene.get("props") or [])
        if screen:
            now["screen"] = scene.get("screen") or devices.guess(scene["narration"])
        reply = _generate(brief("writer") + HUMAN + tone() + f"The owner watched this video and wants line {number + 1} changed.\nTitle: {title}\nThe whole script:\n{story}\n"
                          f"Line {number + 1} now: {json.dumps(now)}\nThe owner's notes on it: {json.dumps(asks)}\n"
                          "Do exactly what the notes ask and leave everything else as it is. If they are about the picture, keep the narration word for word. "
                          "If they are about the words, keep the picture. A new narration must still follow the line before it.\n"
                          f"staging is how it is shown: {json.dumps(STAGINGS)}\nview is where the camera stands: {json.dumps(VIEWS)}\n"
                          f"who is the second person, only seen when staging is help, crowd or pile: {json.dumps({k: v[1] for k, v in GUESTS.items()})}\n"
                          f"location is one of {sorted(NEAR)}. thing is one of {sorted(WORDS)}.\n"
                          'Reply with JSON only: {"narration": str, "staging": str, "view": str, "who": str or null, "location": str, "thing": str, "about_words": true or false}'
                          + (' and "screen": {"app": "chat, call, alert or page", "name": str, "messages": [{"from": "me or a name", "text": "2 to 8 words"}]}, which is what is on the screen. Keep it unless the notes ask about the screen or its messages.' if screen else ""), temperature=.4)
        line = " ".join(str(reply.get("narration") or "").split())
        said = [a for a in asks if WORDS_NOTE.search(a)]
        if line and line != scene["narration"] and reply.get("about_words") is True and 3 <= len(line.split()) <= 30:
            scene["narration"] = spoken(line)
        elif said or reply.get("about_words") is True:
            scene["narration"] = reword(title, out, number, said or asks) or scene["narration"]
        for key, options in (("staging", STAGINGS), ("view", VIEWS), ("who", GUESTS), ("location", NEAR)):
            if isinstance(reply.get(key), str) and reply[key] in options and (key != "view" or reply[key] != now["view"]):
                scene[key] = reply[key]
        if isinstance(reply.get("thing"), str) and reply["thing"] in WORDS:
            scene["props"] = [reply["thing"]]
        if screen and (wrote := devices.clean(reply.get("screen"))):
            scene["screen"] = wrote
    return title, out


def ask(prompt, temperature=0.9, think=False):
    out = _generate(prompt, think=think, temperature=temperature)
    return out if isinstance(out, dict) else {}


def brainstorm(used, learned=None, bank=()):
    """A new idea that passed the writing rules, or "" when nothing was good enough."""
    from studio.ideas import best_idea
    from studio.trends import look
    return best_idea(ask, used, learned=_taste(learned), trends=look(), bank=bank)


def quick(prompt, temperature=.8, think=False):
    """Desk work that leaves the graphics card alone."""
    return _generate(prompt, light=True, temperature=temperature)


def _taste(learned):
    """What the owner likes, and their standing instructions for each agent."""
    from studio import ideas
    learned = dict(learned or {})
    ideas.RECENT[:] = [r for r in learned.pop("recent", None) or [] if isinstance(r, list)]
    ideas.ORDERS = learned.pop("orders", None) or {}
    ideas.STYLE.update({k: v for k, v in (learned.pop("style", None) or {}).items() if k in ideas.STYLE})
    return ideas.taste(**learned)


def write(premise, scenes, learned=None):
    """Script an idea from scratch, keeping the technical fields the renderer needs."""
    from studio.ideas import write as script
    title, new = script(ask, premise, learned=_taste(learned))
    # The new scenes are complete. Nothing is taken from the placeholder they replace: its old cast member got good scripts refused.
    return title, [{"character": "auto", **s} for s in new]
