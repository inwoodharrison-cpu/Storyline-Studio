"""Local evidence-led reference research and original experiments.

No scraping, account automation, third-party prompt execution, or audience XP.
Manual recordings and official YouTube metadata are deliberately separate.
YouTube API data is displayed as raw dated facts, not scored or combined into
custom metrics; official non-owner results are ephemeral (24-hour cache, no SQLite retention).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import statistics
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

UTC = dt.timezone.utc
WINDOWS = ((24, 2), (72, 6), (168, 12), (720, 24))
MIN_BASELINE = 5
MAX_BASELINE = 12
RAW_TTL = dt.timedelta(hours=24)
_RAW_CACHE: dict[str, dict[str, dict]] = {}
_RAW_LOCK = threading.Lock()
PUBLIC_API = "https://www.googleapis.com/youtube/v3/"
PLATFORMS = {"youtube_shorts", "youtube", "instagram_reels", "tiktok", "facebook_reels"}
METRICS = {"public_views", "plays", "views", "engaged_views"}
FORMATS = {"short_form", "long_form", "unknown"}
ALIASES = {"instagram": "instagram_reels", "facebook": "facebook_reels",
           "youtube shorts": "youtube_shorts", "instagram reels": "instagram_reels",
           "facebook reels": "facebook_reels"}

# Authored independently, not extrapolated from unavailable audience metrics.
# Each experiment changes one creative variable and stays tied to an explicit
# evidence or exploratory rationale. These are shot briefs, not copied stories.
EXPERIMENTS = (
    {"id": "opening-visual", "title": "Reveal the absurd problem in frame one",
     "variable": "opening visual", "constant": "voice, length band, shot count, publication window",
     "variants": ["Open on a man checking a clothes iron in with airport luggage.",
                  "Open on the airport clerk stamping its boarding pass."],
     "measurement": "Record comparable early retention from the authorised platform if available; otherwise age-matched manual views.",
     "rationale": "The Ootto and OpusJake references describe first-beat surprise and readable hooks. Test, do not assume a win."},
    {"id": "reaction-staging", "title": "Compare one held reaction with a quick cut",
     "variable": "reaction duration", "constant": "premise, hook, narration, duration band and ending",
     "variants": ["A delivery clerk hands a parcel a tiny visitor badge; hold the clerk's straight-faced reaction.",
                  "Use a quick cut to the parcel wearing the visitor badge."],
     "measurement": "Review the actual render and capture equal-age manual views; do not equate views with retention.",
     "rationale": "Animation production sources stress staging, timing and clear visual beats."},
    {"id": "payoff", "title": "Keep a single readable escalation for the punchline",
     "variable": "visual payoff", "constant": "setting, cast, narration style and opening structure",
     "variants": ["A doorbell asks a doorstep to show proof of address; the doorstep presents a miniature map.",
                  "A doorbell asks a doorstep to show proof of address; the doorstep hands over its own tiny front door."],
     "measurement": "Approve premise and visuals, then compare end retention if available and equal-age manual views.",
     "rationale": "Deadpan contrast and escalating visual consequences are promising format cues, not proven reach."},
)


def _now():
    return dt.datetime.now(UTC)


def _stamp(value=None, now=None):
    """Canonical UTC ISO timestamp with timezone required except generated now."""
    if value is None:
        d = now or _now()
    elif isinstance(value, dt.datetime):
        d = value
    elif isinstance(value, str):
        try:
            d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Use an ISO timestamp with a timezone.") from None
    else:
        raise ValueError("Use an ISO timestamp with a timezone.")
    if d.tzinfo is None or d.utcoffset() is None:
        raise ValueError("Use an ISO timestamp with a timezone.")
    return d.astimezone(UTC).isoformat(timespec="seconds")


def _date(v):
    return dt.datetime.fromisoformat(v.replace("Z", "+00:00"))


def _str(value, limit, label, required=True):
    if not isinstance(value, str):
        if value is None and not required:
            return ""
        raise ValueError(f"{label} must be text.")
    value = value.strip()
    if len(value) > limit or (required and not value):
        raise ValueError(f"Enter {label} (up to {limit} characters).")
    return value


def _enum(value, allowed, label):
    if not isinstance(value, str) or value not in allowed:
        raise ValueError("Choose a valid " + label + ".")
    return value


def _view_count(value):
    if type(value) is not int or not 0 <= value <= 10**12:
        raise ValueError("Views must be a non-negative whole number.")
    return value


def _platform(value):
    if not isinstance(value, str):
        raise ValueError("Choose a platform.")
    value = value.strip().lower()
    return _enum(ALIASES.get(value, value), PLATFORMS, "platform")


def _window(hours):
    return next((nominal for nominal, tolerance in WINDOWS
                 if abs(hours - nominal) <= tolerance), None)


def init(store):
    with store.connect(True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS studio_growth_manual (
            id INTEGER PRIMARY KEY, platform TEXT NOT NULL, account TEXT NOT NULL,
            external_post_id TEXT NOT NULL, published_at TEXT NOT NULL,
            observed_at TEXT NOT NULL, metric TEXT NOT NULL, format TEXT NOT NULL,
            views INTEGER NOT NULL, role TEXT NOT NULL,
            source_id INTEGER REFERENCES sources(id), notes TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(platform,external_post_id,metric,observed_at))""")
        c.execute("""CREATE INDEX IF NOT EXISTS studio_growth_manual_account
                  ON studio_growth_manual(platform,account,format,metric,published_at)""")


def _manual(row):
    post = dict(row)
    age = (_date(post["observed_at"]) - _date(post["published_at"])).total_seconds() / 3600
    post["age_hours"] = round(age, 2)
    post["window_hours"] = _window(age)
    post["provenance"] = "owner_recorded_unverified"
    post["verified"] = False
    post["eligible_for_audience_xp"] = False
    return post


def record_observation(store, payload, *, now=None):
    """Persist independently owner-recorded benchmark views, not trusted API data.

    Re-recording a timestamp updates that receipt; it cannot create duplicate
    baseline posts. Identity (account, publish time, format) cannot change
    between observations of a post.
    """
    if not isinstance(payload, dict):
        raise ValueError("Observation must be an object.")
    if payload.get("source", "manual") != "manual":
        raise ValueError("Only independently owner-recorded, manual benchmark observations go here.")
    now = now or _now()
    p = _platform(payload.get("platform"))
    account = _str(payload.get("account"), 150, "account identifier").casefold().lstrip("@")
    if not account:
        raise ValueError("Enter an account identifier.")
    post_id = _str(payload.get("external_post_id"), 300, "post identifier")
    published = _stamp(payload.get("published_at")) if payload.get("published_at") is not None else None
    if published is None:
        raise ValueError("Enter the actual publication timestamp.")
    observed = _stamp(payload.get("observed_at"), now=now)
    if _date(published) > _date(observed) or _date(observed) > now:
        raise ValueError("The observation must come after publication and cannot be in the future.")
    metric = _enum(payload.get("metric", "public_views"), METRICS, "reported metric")
    fmt = _enum(payload.get("format", "unknown"), FORMATS, "content format")
    role = _enum(payload.get("role", "candidate"), {"candidate", "baseline"}, "reference role")
    views = _view_count(payload.get("views"))
    notes = _str(payload.get("notes"), 3000, "observation notes", required=False)
    source_id = payload.get("source_id")
    if source_id is not None and (type(source_id) is not int or source_id < 1):
        raise ValueError("Choose a real source receipt.")
    init(store)
    with store.connect(True) as c:
        if source_id is not None and not c.execute("SELECT 1 FROM sources WHERE id=?", (source_id,)).fetchone():
            raise ValueError("Unknown source receipt.")
        prior = c.execute("""SELECT account,published_at,format FROM studio_growth_manual
                             WHERE platform=? AND external_post_id=? LIMIT 1""", (p,post_id)).fetchone()
        if prior and tuple(prior) != (account,published,fmt):
            raise ValueError("This post is already linked to a different account, publish timestamp or format.")
        c.execute("""INSERT INTO studio_growth_manual(platform,account,external_post_id,published_at,
            observed_at,metric,format,views,role,source_id,notes,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(platform,external_post_id,metric,observed_at) DO UPDATE SET
            views=excluded.views,role=excluded.role,source_id=excluded.source_id,notes=excluded.notes""",
            (p,account,post_id,published,observed,metric,fmt,views,role,source_id,notes,_stamp(now)))
        return _manual(c.execute("""SELECT * FROM studio_growth_manual
                    WHERE platform=? AND external_post_id=? AND metric=? AND observed_at=?""",
                    (p,post_id,metric,observed)).fetchone())


def benchmark(rows):
    """Return *separate cohorts* of manual observations, never cross-platform scores.

    Select the snapshot nearest the predetermined publication-age window, then
    compare against up to 12 unique earlier posts from the preceding 90 days
    that were observed before the candidate. Exclude the candidate and unknown
    format, enforce >=5 actual prior posts. No guessed median or lifetime views.
    """
    enriched = [_manual(row) for row in rows]
    usable = [r for r in enriched if r["window_hours"] is not None and r["format"] != "unknown"]
    candidates = {}
    for r in usable:
        if r["role"] != "candidate":
            continue
        k=(r["platform"],r["external_post_id"],r["metric"],r["window_hours"])
        # Most comparable timing; later observed receipt breaks ties.
        score=(abs(r["age_hours"]-r["window_hours"]), -_date(r["observed_at"]).timestamp(), -r["id"])
        if k not in candidates or score<candidates[k][0]:
            candidates[k]=(score,r)
    ranked = defaultdict(list)
    pending = []
    for _, r in candidates.values():
        eligible = defaultdict(list)
        for b in usable:
            if (b["platform"],b["account"],b["format"],b["metric"],b["window_hours"]) != (
                    r["platform"],r["account"],r["format"],r["metric"],r["window_hours"]):
                continue
            if b["external_post_id"] == r["external_post_id"]:
                continue
            days = (_date(r["published_at"])-_date(b["published_at"])).total_seconds()/86400
            if not 0<days<=90 or b["observed_at"]>r["observed_at"]:
                continue
            eligible[b["external_post_id"]].append(b)
        baseline = [min(group,key=lambda b:(abs(b["age_hours"]-b["window_hours"]),
                                            -_date(b["observed_at"]).timestamp(),-b["id"]))
                    for group in eligible.values()]
        baseline.sort(key=lambda b:b["published_at"],reverse=True)
        baseline=baseline[:MAX_BASELINE]
        result = {**r, "baseline_n":len(baseline), "baseline_post_ids":[b["external_post_id"] for b in baseline],
                  "comparison_scope":"local manual same-account benchmark; not a platform statistic"}
        if len(baseline)<MIN_BASELINE:
            pending.append({**result,"reason":"At least five distinct earlier comparable posts required.", "multiple":None})
            continue
        med=statistics.median(b["views"] for b in baseline)
        if med<=0:
            pending.append({**result,"reason":"Baseline median is zero; ratio undefined.", "multiple":None})
            continue
        # This is a descriptive ratio of independently user-recorded data only.
        result.update({"median":med, "multiple":round(r["views"]/med,3),
                       "comparison_quality":"exploratory" if len(baseline)<10 else "descriptive",
                       "range":[min(b["views"] for b in baseline),max(b["views"] for b in baseline)]})
        key=(r["platform"],r["account"],r["metric"],r["format"],r["window_hours"])
        ranked[key].append(result)
    for r in enriched:
        if r["role"] == "candidate" and (r["window_hours"] is None or r["format"] == "unknown"):
            pending.append({**r,"reason":"Record at a standard age window and identify the content format.","multiple":None})
    cohorts=[]
    for k, items in sorted(ranked.items()):
        items.sort(key=lambda r:(-r["multiple"],r["external_post_id"]))
        cohorts.append({"platform":k[0],"account":k[1],"metric":k[2],"format":k[3],
                        "window_hours":k[4],"ranked":items})
    return {"cohorts":cohorts,"pending":pending,
            "scope":"Owner-recorded observations only; never combined with API data. Descriptive comparisons within a cohort, not future reach predictions, live rankings, or audience XP.",
            "windows":[{"hours":h,"tolerance_hours":t} for h,t in WINDOWS]}


def source_status(row):
    """Conservative source-access/evidence label. Never pretend to watch video."""
    note = str(row.get("notes") or "").casefold()
    kind = row.get("kind")
    if kind == "youtube_metadata":
        return "official_metadata_only"
    if kind == "local_file_analysis":
        return "authorized_local_analysis"
    if any(s in note for s in ("age-restricted", "requires sign-in", "sign-in wall",
                               "player buffered", "playback not", "requires login")):
        return "restricted_or_playback_unverified"
    if any(s in note for s in ("visually reviewed", "visually watched", "reel viewed in browser")):
        return "recorded_visual_review"
    if any(s in note for s in ("public caption viewed", "profile listings reviewed",
                               "metadata only", "metadata loaded")):
        return "recorded_text_or_metadata"
    if "official" in note and any(s in note for s in ("repository","documentation","training",
                                                     "tutorial","source reviewed","resource","engine",
                                                     "production guide","connector","instructor article")):
        return "documented_method"
    return "owner_notes_only"


def _purge_api(now):
    cutoff=_stamp(now-RAW_TTL)
    for key, rows in list(_RAW_CACHE.items()):
        _RAW_CACHE[key] = {k:v for k,v in rows.items() if v["received_at"]>cutoff}
        if not _RAW_CACHE[key]:
            del _RAW_CACHE[key]


def _cached_api(store, now):
    # Call only with _RAW_LOCK held.
    _purge_api(now)
    key=str(store.path.resolve())
    return _RAW_CACHE.get(key, {})


def dashboard(store, *, now=None):
    """Return local dashboard data. No network requests or fabricated metrics."""
    now=now or _now()
    init(store)
    with store.connect() as c:
        manual=[dict(r) for r in c.execute("""SELECT * FROM studio_growth_manual ORDER BY observed_at DESC,id DESC LIMIT 2000""")]
        sources=[dict(r) for r in c.execute("SELECT * FROM sources ORDER BY id DESC LIMIT 500")]
    with _RAW_LOCK:
        youtube=[dict(row) for row in sorted(_cached_api(store,now).values(),
                       key=lambda row:row["received_at"],reverse=True)[:150]]
    src=[{**s,"evidence_status":source_status(s),"source_metrics_verified":False} for s in sources]
    return {"sources":src,"source_total":len(src),"manual_observations":[_manual(r) for r in manual],
            "benchmarks":benchmark(manual),"youtube_raw":youtube,"next_experiments":list(EXPERIMENTS),
            "connectors":{"youtube_public_metadata":"configured" if os.getenv("YOUTUBE_API_KEY","").strip() else "not_configured",
                          "instagram_reels":"user_recorded_or_authorized_local_reference_only",
                          "tiktok":"user_recorded_or_authorized_local_reference_only"},
            "measurement_plan":{"minimum_prior_posts":MIN_BASELINE,"recommended_prior_posts":10,
                "steps":["Approve the original premise and final rendered clip.",
                         "After publication, record its exact platform post ID and time.",
                         "Collect observations at 24h, 72h, 7d and 30d. Don't rank calendar-age mismatches.",
                         "Separate platforms, accounts, formats and measurement definitions.",
                         "Change one creative variable; repeat across a small batch before drawing conclusions."],
                "note":"These experiments are creative hypotheses. No performance forecast or audience XP. Official YouTube metrics stay separate."}}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _api_get(endpoint, params, key):
    if endpoint not in ("videos","channels","playlistItems"):
        raise ValueError("Unsupported official API endpoint.")
    url=PUBLIC_API+endpoint+"?"+urllib.parse.urlencode({**params,"key":key})
    try:
        req=urllib.request.Request(url, headers={"Accept":"application/json"})
        opener=urllib.request.build_opener(_NoRedirect())
        with opener.open(req,timeout=12) as resp:
            raw=resp.read(800001)
        if len(raw)>800000:
            raise ValueError()
        out=json.loads(raw)
        if not isinstance(out.get("items"), list):
            raise ValueError()
        return out["items"]
    except (OSError,ValueError,TypeError,KeyError,AttributeError,urllib.error.URLError):
        # Never include request URLs (they may contain an API key).
        raise ValueError("Official YouTube metadata request failed. No replacement data invented.") from None


def _api_video_id(value):
    if not isinstance(value,str):
        raise ValueError("Enter a YouTube video ID or direct video link.")
    value=value.strip()
    if re.fullmatch(r"[\w-]{11}",value,flags=re.ASCII):
        return value
    url=urllib.parse.urlsplit(value)
    if url.scheme!="https" or url.username or url.password:
        raise ValueError("Enter a valid HTTPS YouTube video link.")
    host=url.hostname
    if host in ("www.youtube.com","youtube.com","m.youtube.com"):
        if url.path in ("/watch","/watch/"):
            value=urllib.parse.parse_qs(url.query).get("v",[""])[0]
        elif url.path.startswith("/shorts/"):
            value=url.path[len("/shorts/"):].strip("/")
        else:
            value=""
    elif host=="youtu.be":
        value=url.path.strip("/")
    else:
        value=""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}",value):
        raise ValueError("Enter a direct YouTube video link or valid ID.")
    return value


def _yt_rows(ids,key):
    out=[]
    items=_api_get("videos",{"part":"snippet,statistics,contentDetails,status","id":",".join(ids),
        "fields":"items(id,snippet(channelId,channelTitle,title,publishedAt),statistics(viewCount,likeCount,commentCount),contentDetails(duration),status(privacyStatus))"},key)
    for item in items:
        if not isinstance(item,dict) or item.get("id") not in ids:
            continue
        if item.get("status",{}).get("privacyStatus")!="public":
            continue
        snippet=item.get("snippet",{})
        stats=item.get("statistics",{})
        if not isinstance(snippet,dict) or not isinstance(stats,dict):
            continue
        channel=snippet.get("channelId")
        if not isinstance(channel,str) or not re.fullmatch(r"UC[A-Za-z0-9_-]{22}",channel):
            continue
        stamp=snippet.get("publishedAt")
        try:
            stamp=_stamp(stamp) if stamp else None
        except ValueError:
            stamp=None
        row={"external_post_id":item["id"],"title":str(snippet.get("title") or "")[:300],
             "channel_id":channel,"channel_title":str(snippet.get("channelTitle") or "")[:150],
             "published_at":stamp, "duration":str(item.get("contentDetails",{}).get("duration") or "")[:60],
             "url":"https://www.youtube.com/watch?v="+item["id"],
             "provenance":"official_youtube_public_api", "platform_reported":True,
             "scope":"Raw public API statistics; no viewing, format inference, comparison score or XP."}
        for field in ("viewCount","likeCount","commentCount"):
            val=stats.get(field)
            row[field]=int(val) if isinstance(val,str) and re.fullmatch(r"[0-9]{1,13}",val) else None
        out.append(row)
    return out


def refresh_youtube(store, video_ids, include_baselines=True, *, now=None):
    """Fetch bounded official raw metadata, optionally discover recent same-channel videos.

    Uses only owner-configured free API quota. Does not claim to watch any
    video, infer if it is a Short, calculate a platform score, or issue XP.
    """
    if not isinstance(video_ids,list) or not 1<=len(video_ids)<=10:
        raise ValueError("Choose 1–10 direct YouTube video links or IDs.")
    if type(include_baselines) is not bool:
        raise ValueError("Select whether to fetch recent same-channel metadata.")
    ids=list(dict.fromkeys(_api_video_id(x) for x in video_ids))
    key=os.getenv("YOUTUBE_API_KEY","").strip()
    if not key:
        return {"status":"not_configured","observations":[],"missing":ids,
                "note":"Configure the official YouTube Data API key. No network request or substitute metrics."}
    now=now or _now()
    base=_yt_rows(ids,key)
    seen={r["external_post_id"] for r in base}
    recent=[]
    if include_baselines and base:
        channels=list(dict.fromkeys(r["channel_id"] for r in base))[:2]
        details=_api_get("channels",{"part":"contentDetails","id":",".join(channels),
            "fields":"items(id,contentDetails(relatedPlaylists(uploads)))"},key)
        for item in details:
            if item.get("id") not in channels:
                continue
            pl=item.get("contentDetails",{}).get("relatedPlaylists",{}).get("uploads")
            if not isinstance(pl,str) or not re.fullmatch(r"[A-Za-z0-9_-]{3,100}",pl):
                continue
            rows=_api_get("playlistItems",{"part":"contentDetails","playlistId":pl,
                          "maxResults":20,"fields":"items(contentDetails(videoId))"},key)
            for row in rows:
                vid=row.get("contentDetails",{}).get("videoId")
                if isinstance(vid,str) and re.fullmatch(r"[A-Za-z0-9_-]{11}",vid) and vid not in seen:
                    seen.add(vid);recent.append(vid)
    current=base+(_yt_rows(recent,key) if recent else [])
    received=_stamp(now)
    with _RAW_LOCK:
        cached=_cached_api(store,now)
        # Explicitly missing requested IDs may have been deleted or made private.
        for missing in set(ids)-{r["external_post_id"] for r in base}:
            cached.pop(missing,None)
        for r in current:
            cached[r["external_post_id"]]={**r,"received_at":received}
        _RAW_CACHE[str(store.path.resolve())]=dict(sorted(cached.items(),
            key=lambda pair:pair[1]["received_at"],reverse=True)[:150])
    return {"status":"official_metadata_received","observations":[{**r,"received_at":received} for r in current],
            "missing":[i for i in ids if not any(r["external_post_id"]==i for r in base)],
            "note":"Official public metadata only. No historical age backfill, no claims of playback, ranking or audience XP."}
