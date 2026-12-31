"""One episode render, shared by the server thread and the PC render worker."""
import json
from pathlib import Path

from studio.reference import ffprobe


DEX_ASSET = Path(__file__).resolve().parents[1] / "assets" / "new-cast" / "Dex_character.blend"
STAND_IN_LOCATIONS = {"aircraft_cabin": "portrait", "cockpit": "station", "terminal": "station",
                      "baggage_claim": "station", "runway": "parking"}


def stand_in(scene):
    """Fit a scene to the included low-poly cast when the Dex rig is not installed.

    Unsupported props are left out and unsupported places or actions get the
    nearest authored one, so the video renders but shows less than scripted.
    """
    from studio.poly_timing import ACTIONS, LOCATIONS, PROPS
    out = dict(scene)
    if out.get("character") not in (None, "none", "merv", "auto") and "-v" not in out["character"]:
        out["character"] = "auto"
    if out.get("location", "station") not in LOCATIONS:
        out["location"] = STAND_IN_LOCATIONS.get(out["location"], "station")
    if out.get("action", "idle") not in ACTIONS:
        out["action"] = "react"
    out["props"] = [x for x in dict.fromkeys(out.get("props", [])) if x in PROPS][:3]
    return out


def build_story(episode, cast=None, style_profile="legacy"):
    scenes = episode["storyboard"]["scenes"]
    if style_profile == "low_poly" and not DEX_ASSET.is_file():
        scenes = [stand_in(s) for s in scenes]
        # What you asked for by hand is left alone; everything else is matched to its words.
        if not str(episode.get("idempotency_key") or "").startswith("auto-edit-"):
            from studio.gags import choose
            from studio.things import stage
            scenes = choose(stage(scenes))
    if cast:
        scenes = [dict(s, character=cast["character_id"]) if s.get("character") != "none" else s for s in scenes]
    return {"title": episode["title"], "narration": episode["script"]["narration"], "scenes": scenes}


def render_story(story, path, *, preview, voice_provider, checkpoint_root, style_profile):
    """Render into path; return (video_path, metadata) ready for registration."""
    from studio.render import render_episode
    result = render_episode(story, path, preview=preview, voice_provider=voice_provider,
                            checkpoint_root=checkpoint_root, style_profile=style_profile)
    video = result.get("video_path") or result.get("video") or result.get("mp4") or result.get("path") or str(Path(path) / "episode.mp4")
    video = Path(video)
    if not video.is_absolute():
        video = Path(path) / video
    info = ffprobe(video)
    if abs(info["width"] / info["height"] - 9 / 16) > .02:
        raise ValueError("Rendered video is not vertical 9:16.")
    # Store the evidence summary, not every per-word boundary in the DB.
    # Detailed scene timings remain beside the output in metadata.json.
    renderer_info = {k: v for k, v in result.get("info", {}).items() if k != "scenes"}
    meta = {"media": info, "quality": "preview" if preview else "full", "voice_provider": voice_provider, "renderer": renderer_info}
    # Retain essential caption and QA status even if other fields are large.
    if len(json.dumps(meta)) > 15000:
        essential = {k: renderer_info[k] for k in ("caption_timing", "caption_events", "audio_timing_report", "motion_qa") if k in renderer_info}
        meta["renderer"] = essential
    return video, meta
