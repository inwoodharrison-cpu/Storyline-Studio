"""The researcher's look at what is getting watched: free public YouTube Shorts search.

Runs on the PC with yt-dlp. No sign-in, no keys, nothing downloaded. Titles and
view counts are exactly what the search returned; if it fails there are none.
"""
import json
import re
import time
from pathlib import Path

CACHE = Path(__file__).resolve().parents[1] / "data" / "worker" / "trends.json"
SEARCHES = ("what to do if funny shorts", "british everyday problems comedy shorts",
            "relatable awkward moments animation shorts", "3d animation comedy shorts")


DULL = set("shorts short funny comedy video videos viral trending what when that this with your from have they will just like youtube shortsfeed ytshorts animation meme memes every people most best part full subscribe reels foryou".split())


def _search(query):
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}) as tool:
        return tool.extract_info(f"ytsearch40:{query}", download=False).get("entries") or []


DUTY = ("funny household fails shorts", "british humour shorts", "deadpan advice comedy shorts", "claymation comedy shorts", "everyday problems skit shorts",
        "weird life hacks comedy shorts", "awkward neighbour comedy shorts", "supermarket comedy skit shorts", "office comedy animation shorts", "pet comedy animation shorts")


def browse(turn, search=_search, cache=CACHE):
    """One fresh search for the round-the-clock researcher, added to what is already known."""
    query = DUTY[turn % len(DUTY)]
    try:
        rows = {r["title"]: r for r in json.loads(cache.read_text(encoding="utf8"))["rows"]}
    except (OSError, ValueError, KeyError):
        rows = {}
    found = []
    for x in search(query):
        title = " ".join(str(x.get("title") or "").split())[:120]
        if title and x.get("view_count") and (x.get("duration") or 999) <= 90:
            found.append({"title": title, "views": int(x["view_count"]), "url": str(x.get("url") or "")[:200]})
    if found:
        rows.update({r["title"]: r for r in found})
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"at": time.time(), "rows": sorted(rows.values(), key=lambda r: -r["views"])[:80]}), encoding="utf8")
    return query, sorted(found, key=lambda r: -r["views"])


def popular(rows, most=8):
    """Everyday words whose videos get watched most: the middle view count of the titles that use each word."""
    by_word = {}
    for r in rows:
        for w in set(re.findall(r"[a-z]{4,}", r["title"].lower())) - DULL:
            by_word.setdefault(w, []).append(r["views"])
    scored = sorted(((sorted(v)[len(v) // 2], w) for w, v in by_word.items() if len(v) >= 2), reverse=True)
    return [w for _, w in scored[:most]]


def look(search=_search, cache=CACHE, hours=6):
    """The most watched short videos found, [{title, views, url}]; [] if nothing could be read."""
    try:
        saved = json.loads(cache.read_text(encoding="utf8"))
        if len(saved["rows"]) >= 5 and time.time() - saved["at"] < hours * 3600:
            return saved["rows"][:12]
    except (OSError, ValueError, KeyError):
        pass
    found = {}
    for query in SEARCHES:
        try:
            for x in search(query):
                title = " ".join(str(x.get("title") or "").split())[:120]
                if title and x.get("view_count") and (x.get("duration") or 999) <= 90:
                    found[title] = {"title": title, "views": int(x["view_count"]), "url": str(x.get("url") or "")[:200]}
        except Exception as exc:
            print(f"Research search failed: {exc}", flush=True)
    rows = sorted(found.values(), key=lambda r: -r["views"])[:12]
    if rows:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"at": time.time(), "rows": rows}), encoding="utf8")
    return rows
