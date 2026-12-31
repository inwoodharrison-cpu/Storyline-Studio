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


def ask(prompt, temperature=0.9):
    out = _generate(prompt, temperature=temperature)
    return out if isinstance(out, dict) else {}


def brainstorm(used, learned=None):
    """A new idea that passed the writing rules, or "" when nothing was good enough."""
    from studio.ideas import best_idea
    from studio.trends import look
    return best_idea(ask, used, learned=_taste(learned), trends=look())


def _taste(learned):
    from studio.ideas import taste
    return taste(**(learned or {}))


def write(premise, scenes, learned=None):
    """Script an idea from scratch, keeping the technical fields the renderer needs."""
    from studio.ideas import write as script
    title, new = script(ask, premise, learned=_taste(learned))
    return title, [{**scenes[min(i, len(scenes) - 1)], **s} for i, s in enumerate(new)]
