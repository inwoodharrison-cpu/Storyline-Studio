"""The researcher's look at what is getting watched: free public YouTube Shorts search.

Runs on the PC with yt-dlp. No sign-in, no keys, nothing downloaded. Titles and
view counts are exactly what the search returned; if it fails there are none.
"""
import json
import time
from pathlib import Path

CACHE = Path(__file__).resolve().parents[1] / "data" / "worker" / "trends.json"
SEARCHES = ("what to do if funny shorts", "british everyday problems comedy shorts",
            "relatable awkward moments animation shorts", "3d animation comedy shorts")


def _search(query):
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}) as tool:
        return tool.extract_info(f"ytsearch40:{query}", download=False).get("entries") or []


def look(search=_search, cache=CACHE, hours=6):
    """The most watched short videos found, [{title, views, url}]; [] if nothing could be read."""
    try:
        saved = json.loads(cache.read_text(encoding="utf8"))
        if len(saved["rows"]) >= 5 and time.time() - saved["at"] < hours * 3600:
            return saved["rows"]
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
