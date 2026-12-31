"""Camera shots. Each beat of a scene gets a different angle, so no two cuts look alike."""
import math

from mathutils import Vector

# angle round the subject (degrees), distance, camera height above the target, lens, tilt, aperture
SHOTS = {
    "wide": (0, 5.4, .55, 34, 0, 6.3),
    "face": (8, 2.0, .05, 70, 0, 4.5),
    "low": (-16, 3.3, -.95, 32, 0, 4.0),
    "prop": (22, 1.9, .35, 65, 0, 4.5),
    "top": (0, 3.3, 2.5, 36, 0, 5.6),
    "left": (-38, 3.7, .25, 50, 0, 3.2),
    "tilt": (14, 3.1, -.1, 45, 12, 3.5),
    "right": (36, 3.4, .5, 46, -5, 3.2),
}
ORDER = ("wide", "face", "low", "prop", "top", "left", "tilt", "right")
BEAT = 1.6  # seconds before the next cut


def choose(scene_number, seconds, has_prop):
    name = ORDER[(scene_number * 3 + int(seconds / BEAT)) % len(ORDER)]
    return "face" if name == "prop" and not has_prop else name


def frame(shot, seconds, ease, forced=None):
    """Return camera location, target, lens, roll and aperture for this moment."""
    actor, props = shot["actor"], shot["props"]
    ending = shot["spec"].get("last") and seconds > shot["spec"]["frames"] / max(1, shot["scene"].render.fps) - 1.1
    name = forced if forced in SHOTS else "wide" if ending else choose(int(shot["spec"].get("shot", 0)), seconds, bool(props))
    angle, distance, rise, lens, tilt, aperture = SHOTS[name]
    x, y = actor["base_location"][0], actor["base_location"][1]
    head = 1.55 if actor.get("production_character_id") != "merv" else 1.3
    both = (x + .3) if props else x
    if name == "face":
        target = Vector((x, y - .05, head))
    elif name == "prop":
        base = Vector(props[0][1]["base_location"])
        big = bool(props[0][1].get("large"))
        target = Vector((base.x, base.y, 1.05 if big else base.z + .2))
        distance *= 1.75 if big else 1.15
    elif name == "wide":
        target = Vector((both, y, 1.05))
    else:
        target = Vector((both - .1 if props else x, y, 1.15))
    distance *= 1 - .09 * ease  # a slow push in keeps still moments alive
    turn = math.radians(angle + 4 * (ease - .5))
    location = target + Vector((distance * math.sin(turn), -distance * math.cos(turn), rise))
    location.z = max(.2, location.z)
    return location, target, lens, math.radians(tilt), aperture
