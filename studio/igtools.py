"""The hook scorer, wording cleaner and caption checker from
github.com/Jakeschincariol/instagram-agent-skill (MIT, see vendor/ for the licence).
"""
import importlib.util
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "vendor" / "instagram-agent-skill" / "skills"


@lru_cache(maxsize=None)
def _load(folder, name):
    spec = importlib.util.spec_from_file_location("igskill_" + name, ROOT / folder / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hook_score(line):
    """(0-100, dealbreakers, weakest property) for an opening line."""
    results, overall, _, flags = _load("ig-reel", "hookscore").run(line)
    return overall, flags, min(results, key=lambda k: results[k][0]).lower()


def clean(text):
    """Strip invisible characters and stock machine wording, keeping URLs."""
    tool = _load("ig-human", "humanize")
    out, _ = tool.humanize(text, tool.load_lexicon(str(ROOT / "ig-human" / "slop.json")))
    return out.strip()


def lint_caption(text):
    return _load("ig-caption", "caption").analyse(text)
