"""Keep the studio producing around the clock, without publishing anything.

Each scheduler tick: make sure there is research to work from, keep a small
backlog of drafted episodes, and queue the oldest one for rendering. It stops
at BACKLOG videos waiting for the owner, so the queue cannot grow unbounded.
"""
import json
import os

from studio import kit
from studio.engine import WorkflowError
from studio.reference_catalog import import_catalog
from studio.story_room import STORIES

# The owner wants 5 to 10 good videos a day, so the PC writer may keep that many waiting.
BACKLOG = int(os.getenv("STUDIO_BACKLOG", "10" if os.getenv("STUDIO_REMOTE_RENDER") == "1" else "3"))
MAX_ATTEMPTS = 2
READY = 12  # written scripts kept ahead of the camera, so filming never waits for the writer
STAGES = ("research", "script", "storyboard", "review", "render_handoff")


def enabled():
    return os.getenv("STUDIO_CONTINUOUS", "1" if os.getenv("STUDIO_REMOTE_RENDER") == "1" else "0") == "1"


def agents_write():
    """With a render PC, its writer makes every script; the built-in bank is not used."""
    return os.getenv("STUDIO_REMOTE_RENDER") == "1"


BANK = {" ".join(s["premise"].casefold().split()) for s in STORIES}


def stand_in(episode):
    """Its script is still the built-in placeholder, which is never worth filming. The writer has to write it first."""
    board = episode.get("storyboard") or {}
    scenes = (json.loads(board) if isinstance(board, str) else board).get("scenes") or []
    return agents_write() and bool(scenes) and scenes[0].get("title") == "Deadpan problem" and not episode.get("render")


def parked(episode):
    """An unfilmed idea from the pre-written bank, reworded or not; the agents' own work replaces it."""
    return (agents_write() and not episode.get("render")
            and not str(episode.get("idempotency_key") or "").startswith("auto-edit-")
            and " ".join(str(episode.get("premise")).casefold().split()) in BANK)


def _waiting_on_owner(episode):
    approval = episode.get("approval")
    return not approval and not parked(episode)


def draft(store):
    """Draft at most one new episode. Returns a short plain status."""
    state = store.state()
    if not state["sources"]:
        import_catalog(store)
        state = store.state()
    open_episodes = [e for e in state["episodes"] if _waiting_on_owner(e)]
    unfinished = next((e for e in open_episodes if str(e.get("idempotency_key", "")).startswith("auto-") and not e.get("render_handoff")), None)
    if not unfinished and not agents_write() and len(open_episodes) >= BACKLOG:
        return f"{len(open_episodes)} episodes are waiting for your review."
    if unfinished:
        episode = unfinished
    elif agents_write():
        return "Waiting for the writer on your PC to think of the next video."
    else:
        ids = [s["id"] for s in state["sources"][:10]]
        ideas = store.generate_ideas(ids, 1)["ideas"]
        if not ideas:
            return "The idea bank is used up. Add new ideas to continue."
        episode = store.create_episode({"title": ideas[0]["title"], "premise": ideas[0]["premise"],
                                        "source_ids": ids, "idempotency_key": f"auto-{len(state['episodes']) + 1}"})
    for stage in STAGES:
        episode = store.advance(episode["id"], stage)
        if stage == "review" and not episode["review"]["passed"]:
            return f"Episode {episode['id']} did not pass the structural review."
    return f"Episode {episode['id']} is drafted."


def ahead(episodes, stuck=lambda i: False):
    """How many scripts are written or being written and not filmed yet."""
    return sum(not e.get("render") and _waiting_on_owner(e) and not stuck(e["id"]) for e in episodes)


def unwatched(episodes):
    """Finished videos waiting for the owner."""
    return sum(bool(e.get("render")) and not e.get("approval") for e in episodes)


def next_render(store, holds=None):
    """Oldest drafted episode without a video that has not failed twice."""
    with store.connect() as c:
        failed = dict(c.execute("SELECT episode_id,COUNT(*) FROM render_job_attempts WHERE status='failed' GROUP BY episode_id"))
        if c.execute("SELECT 1 FROM render_job_attempts WHERE status='running' LIMIT 1").fetchone():
            return None
    ready = [e["id"] for e in store.state()["episodes"]
             if e.get("render_handoff") and not e.get("render") and not e.get("approval") and not parked(e) and failed.get(e["id"], 0) < MAX_ATTEMPTS
             and not (holds and holds(e))]
    edited = {e["id"] for e in store.state()["episodes"] if str(e.get("idempotency_key", "")).startswith("auto-edit-")}
    if unwatched(store.state()["episodes"]) >= BACKLOG:
        ready = [i for i in ready if i in edited]  # the owner's own changes are always filmed
    return min(ready, key=lambda i: (i not in edited, i)) if ready else None


def tick(store, providers, start_render, holds=None):
    note = draft(store)
    kit.make_set(store)
    voice = next((p for p in ("kokoro", "pocket") if p in providers), None)
    episode_id = next_render(store, holds)
    if voice and episode_id:
        try:
            start_render(episode_id, {"preview": False, "voice_provider": voice, "style_profile": "low_poly"})
        except (WorkflowError, ValueError) as exc:
            store.log("renderer", "production_queue", "blocked", str(exc)[:400], episode_id)
    return note
