"""Finished scenes kept on the PC, so an edited video only films the scenes that changed."""
import hashlib
import json
import os
import shutil
import tempfile

KEEP = 60  # scenes, about ten videos


def keys(recipe):
    """One fingerprint per scene: everything that decides how it looks, and nothing about its neighbours."""
    shared = {k: v for k, v in recipe.items() if k not in ("scenes", "poly_scene_performance_sha256")}
    acting = recipe.get("poly_scene_performance_sha256") or [None] * len(recipe["scenes"])
    return [hashlib.sha256(json.dumps([shared, scene, act], sort_keys=True).encode()).hexdigest() for scene, act in zip(recipe["scenes"], acting)]


def reuse(store, names, counts, frames):
    """Copy saved scenes into this video's frame folder. Returns how many were reused."""
    start, used = 0, 0
    for name, count in zip(names, counts):
        folder = store / name
        ready = folder.is_dir() and (folder / "graphics.json").is_file() and all((folder / f"{i:05d}.png").is_file() for i in range(count))
        if ready:
            for i in range(count):
                target = frames / f"frame_{start + i:06d}.png"
                if not target.is_file():
                    shutil.copyfile(folder / f"{i:05d}.png", target)
            shutil.copyfile(folder / "graphics.json", frames / f"graphics_{start:06d}.json")
            os.utime(folder)
            used += 1
        start += count
    print(f"Reusing {used} of {len(names)} scenes, filming {len(names) - used}.", flush=True)
    return used


def save(store, names, counts, frames):
    """Move this video's frames into the store, then drop the oldest scenes."""
    store.mkdir(parents=True, exist_ok=True)
    start = 0
    for name, count in zip(names, counts):
        folder = store / name
        report = frames / f"graphics_{start:06d}.json"
        if not folder.is_dir() and report.is_file():
            part = tempfile.mkdtemp(prefix="part-", dir=store)
            for i in range(count):
                shutil.move(str(frames / f"frame_{start + i:06d}.png"), os.path.join(part, f"{i:05d}.png"))
            shutil.copyfile(report, os.path.join(part, "graphics.json"))
            os.replace(part, folder)
        start += count
    old = sorted((p for p in store.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)
    for folder in old[KEEP:]:
        shutil.rmtree(folder, ignore_errors=True)
