"""Legacy studio/floor progress view restored for the V0.8–0.9 archive chain.

All displayed progress is computed from the local Store response. No mutation
of the database, fabricated metrics, or new XP awards take place here.
"""
from datetime import datetime, timezone
from urllib.parse import urlparse
import re


def _rows(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _points(value):
    return value if type(value) is int and value >= 0 else 0


def _objective(ident, label, progress, target, section):
    return {"id": ident, "label": label, "progress": progress, "target": target,
            "complete": progress >= target, "section": section}


def _full_artifact(episode):
    artifact = _mapping(episode.get("render"))
    probe = _mapping(artifact.get("video_probe"))
    digest = artifact.get("sha256")
    return (_mapping(artifact.get("metadata")).get("quality") == "full"
            and isinstance(digest, str) and bool(re.fullmatch(r"[0-9a-f]{64}", digest))
            and _points(artifact.get("bytes")) > 0
            and probe.get("width") == 1080 and probe.get("height") == 1920)


def _provider_key(job):
    platform = job.get("platform")
    remote_id = job.get("remote_id")
    if platform in ("youtube_shorts", "instagram_reels", "tiktok") and isinstance(remote_id, str) and remote_id.strip():
        return platform, remote_id
    return None


def _published(job):
    key = _provider_key(job)
    if not key or job.get("status") != "published":
        return False
    try:
        url = urlparse(job.get("external_url") or "")
    except (ValueError, TypeError):
        return False
    hosts = {
        "youtube_shorts": {"youtube.com", "www.youtube.com", "youtu.be"},
        "instagram_reels": {"instagram.com", "www.instagram.com"},
        "tiktok": {"tiktok.com", "www.tiktok.com"},
    }
    return bool(url.scheme == "https" and url.hostname in hosts[key[0]]
                and not url.username and not url.password and url.path.strip("/"))


def _date(value):
    if not isinstance(value, str):
        return None
    try:
        ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return ts.astimezone(timezone.utc).date() if ts.tzinfo is not None else None
    except ValueError:
        return None


def state_for_game(state, *, now=None):
    """Return the established HUD schema, annotating only the response's workers.

    UTC is consistent with timestamps recorded by the Store. Recorded workflow
    XP is authoritative. A schedule is confirmed only by a provider receipt,
    not by a local dry-run or an outbound request.
    """
    state = _mapping(state)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Use timezone-aware now")
    today = now.astimezone(timezone.utc).date()
    xp = _points(_mapping(state.get("xp")).get("total"))
    workers = _rows(state.get("agents"))
    for worker in workers:
        points = _points(worker.get("xp"))
        worker["level"] = points // 100 + 1
        worker["level_xp"] = points % 100
    episodes = _rows(state.get("episodes"))
    jobs = _rows(state.get("social_jobs"))
    references = len({row["url"] for row in _rows(state.get("sources"))
                      if isinstance(row.get("url"), str) and row["url"].strip()})
    storyboarded = sum(bool(_mapping(row.get("storyboard")).get("scenes")) for row in episodes)
    rendered = sum(_full_artifact(row) for row in episodes)
    reviewed = sum(_full_artifact(row) and _mapping(row.get("approval")).get("decision") == "approved"
                   for row in episodes)
    scheduled = {_provider_key(row) for row in jobs
                 if _provider_key(row) and (row.get("status") == "scheduled" or _published(row))}
    published = {_provider_key(row) for row in jobs if _published(row)}
    campaign = [
        _objective("reference_room", "Fill the reference library", references, 10, "research"),
        _objective("story_room", "Finish one original storyboard", storyboarded, 1, "production"),
        _objective("first_cut", "Render one full-quality episode", rendered, 1, "production"),
        _objective("first_review", "Approve the finished cut", reviewed, 1, "review"),
        _objective("first_schedule", "Confirm a provider schedule", len(scheduled), 1, "publishing"),
        _objective("first_publish", "Confirm the first public upload", len(published), 1, "publishing"),
    ]
    written_today = {r["episode_id"] for r in _rows(state.get("events"))
                     if r.get("agent") == "writer" and r.get("action") == "script"
                     and r.get("status") == "complete" and type(r.get("episode_id")) is int
                     and _date(r.get("created_at")) == today}
    reviewed_today = sum(_full_artifact(row) and _mapping(row.get("approval")).get("decision") == "approved"
                         and _date(_mapping(row.get("approval")).get("at")) == today for row in episodes)
    published_today = {_provider_key(row) for row in jobs
                       if _published(row) and _date(row.get("updated_at")) == today}
    daily = [
        _objective("daily_script", "Write an original episode", len(written_today), 1, "production"),
        _objective("daily_review", "Review a finished cut", reviewed_today, 1, "review"),
        _objective("daily_publish", "Confirm a public post today", len(published_today), 1, "publishing"),
    ]
    return {"studio_level": xp // 100 + 1, "xp": xp, "next_level_xp": 100 - xp % 100,
            "active_workers": sum(row.get("is_working") is True for row in workers),
            "total_workers": len(workers),
            "audience_milestones": "Pending genuine eligible authenticated metrics; no fabricated audience awards.",
            "campaign": campaign, "daily": daily,
            "next_objective": next((row for row in campaign if not row["complete"]), None)}
