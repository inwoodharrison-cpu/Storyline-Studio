"""Runs on the PC: rewrite a storyboard with a free local Ollama model."""
import json, urllib.request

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


def _generate(prompt, **options):
    """One JSON reply, with room for the whole brief and no hidden thinking text."""
    name = model()
    body = {"model": name, "prompt": prompt, "stream": False, "format": "json", "options": {"num_ctx": 8192, **options}}
    if name.startswith("qwen3"):
        body["think"] = False
    return json.loads(_call("/api/generate", body)["response"])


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


def revise(title, scenes, notes):
    """Change only the lines the owner left notes on. One line at a time, so nothing else can drift."""
    from studio.gags import GUESTS, STAGINGS, VIEWS
    from studio.ideas import HUMAN, brief, spoken
    from studio.things import NEAR, WORDS
    out = [dict(s) for s in scenes]
    story = "\n".join(f"{i}. {s['narration']}" for i, s in enumerate(scenes, 1))
    for number in sorted({n["scene"] for n in notes}):
        scene, asks = out[number], [n["text"] for n in notes if n["scene"] == number]
        now = {"narration": scene["narration"], "staging": scene.get("staging"), "view": scene.get("view") or "front", "who": scene.get("who"),
               "location": scene.get("location"), "thing": next(iter(scene.get("props") or []), None)}
        reply = _generate(brief("writer") + HUMAN + f"The owner watched this video and wants line {number + 1} changed.\nTitle: {title}\nThe whole script:\n{story}\n"
                          f"Line {number + 1} now: {json.dumps(now)}\nThe owner's notes on it: {json.dumps(asks)}\n"
                          "Do exactly what the notes ask and leave everything else as it is. If they are about the picture, keep the narration word for word. "
                          "If they are about the words, keep the picture. A new narration must still follow the line before it.\n"
                          f"staging is how it is shown: {json.dumps(STAGINGS)}\nview is where the camera stands: {json.dumps(VIEWS)}\n"
                          f"who is the second person, only seen when staging is help, crowd or pile: {json.dumps({k: v[1] for k, v in GUESTS.items()})}\n"
                          f"location is one of {sorted(NEAR)}. thing is one of {sorted(WORDS)}.\n"
                          'Reply with JSON only: {"narration": str, "staging": str, "view": str, "who": str or null, "location": str, "thing": str, "about_words": true or false}', temperature=.4)
        line = " ".join(str(reply.get("narration") or "").split())
        if line and reply.get("about_words") is True and 3 <= len(line.split()) <= 30:
            scene["narration"] = spoken(line)
        for key, options in (("staging", STAGINGS), ("view", VIEWS), ("who", GUESTS), ("location", NEAR)):
            if isinstance(reply.get(key), str) and reply[key] in options:
                scene[key] = reply[key]
        if isinstance(reply.get("thing"), str) and reply["thing"] in WORDS:
            scene["props"] = [reply["thing"]]
    return title, out


def ask(prompt, temperature=0.9):
    out = _generate(prompt, temperature=temperature)
    return out if isinstance(out, dict) else {}


def brainstorm(used, learned=None):
    """A new idea that passed the writing rules, or "" when nothing was good enough."""
    from studio.ideas import best_idea
    from studio.trends import look
    return best_idea(ask, used, learned=_taste(learned), trends=look())


def _taste(learned):
    """What the owner likes, and their standing instructions for each agent."""
    from studio import ideas
    learned = dict(learned or {})
    ideas.ORDERS = learned.pop("orders", None) or {}
    return ideas.taste(**learned)


def write(premise, scenes, learned=None):
    """Script an idea from scratch, keeping the technical fields the renderer needs."""
    from studio.ideas import write as script
    title, new = script(ask, premise, learned=_taste(learned))
    return title, [{**scenes[min(i, len(scenes) - 1)], **s} for i, s in enumerate(new)]
