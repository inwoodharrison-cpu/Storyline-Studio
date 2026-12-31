"""Runs on the PC: rewrite a storyboard with a free local Ollama model."""
import json, urllib.request

HOST = "http://127.0.0.1:11434"


def _call(path, body=None, timeout=600):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(HOST + path, data=data, headers={"Content-Type": "application/json"}), timeout=timeout) as r:
        return json.load(r)


def model():
    """Largest installed model that runs locally (cloud-hosted entries are skipped)."""
    rows = [m for m in _call("/api/tags", timeout=10)["models"] if "cloud" not in m["name"] and "embed" not in m["name"]]
    if not rows:
        raise RuntimeError("Ollama has no local model installed.")
    return max(rows, key=lambda m: m.get("size", 0))["name"]


def rewrite(title, scenes, request):
    prompt = ("You edit a storyboard for a short vertical comedy video. Apply the owner's change and keep everything else.\n"
              'Reply with JSON only: {"title": str, "scenes": [scene, ...]} using the same keys for each scene.\n'
              f"Owner's change: {request}\nTitle: {title}\nScenes: {json.dumps(scenes)}")
    reply = _call("/api/generate", {"model": model(), "prompt": prompt, "stream": False, "format": "json"})
    out = json.loads(reply["response"])
    new = out.get("scenes")
    if not isinstance(new, list) or not 1 <= len(new) <= 12:
        raise RuntimeError("The model did not return a usable storyboard.")
    # Keep each scene's technical fields when the model leaves them out.
    merged = [{**scenes[min(i, len(scenes) - 1)], **s} for i, s in enumerate(new) if isinstance(s, dict)]
    return str(out.get("title") or title)[:180], merged


def brainstorm(used):
    """One new idea when the built-in idea bank has run out."""
    prompt = ('Invent one original absurd comedy idea for a short vertical animated video. Reply with JSON only: {"idea": "two short sentences"}. '
              f"Do not repeat any of these: {json.dumps(used)}")
    reply = _call("/api/generate", {"model": model(), "prompt": prompt, "stream": False, "format": "json"})
    return str(json.loads(reply["response"]).get("idea", ""))[:600]
