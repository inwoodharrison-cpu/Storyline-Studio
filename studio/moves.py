"""The agents' animation library: every body move the studio knows, as key poses.

One list feeds everything. tools/build_characters.py bakes it onto real Blender
skeletons for the factory floor, and studio/people.py uses it to act in the videos.

A key pose is (when from 0 to 1, what is different from standing relaxed):
  R, L   where that hand goes, from its shoulder: (outwards, back+/forward-, up). Arms reach about .38.
  head   nod down+, tilt, turn, in degrees          lean, side, twist   the chest, in degrees
  drop   bend the knees by this much                hop    off the ground by this much
  fR, fL that foot: (back+/forward-, up)            turn   the whole body, in degrees
"""
import math

REST = {"R": (.07, -.03, -.37), "L": (.07, -.03, -.37), "head": (0, 0, 0), "lean": 0, "side": 0, "twist": 0, "drop": 0, "hop": 0, "fR": (0, 0), "fL": (0, 0), "turn": 0}

# Places hands often go.
CHIN, CHEEK, BROW, MOUTH, TOP = (-.15, -.24, .15), (-.10, -.20, .22), (-.13, -.21, .31), (-.17, -.25, .2), (-.03, -.06, .37)
HIP, KEYS, BOX, CHEST, FRONT, UP, SIDE = (.1, .03, -.24), (-.06, -.29, -.13), (-.07, -.28, -.05), (-.14, -.2, -.06), (0, -.36, -.02), (.08, -.05, .36), (.36, -.03, .02)


def _both(p):
    return {"R": p, "L": p}


def _step(size, lift, arms, lean=0, drop=.01, carry=None, bounce=.02):
    """One stride as twelve poses. Half of it that foot is planted and slides back at exactly the speed
    he moves, so it stays where it landed; the other half it swings through. The hips and shoulders turn
    against each other, the head stays level, and the arms trail a beat behind."""
    def foot(u):
        u %= 1
        if u < .5:  # planted: heel lands in front, straight back underneath him
            return -size + 4 * size * u, .012 * max(0, 1 - u * 14)
        k = (u - .5) * 2
        return size - 2 * size * (k * k * (3 - 2 * k)), lift * math.sin(math.pi * k) ** .8

    keys = []
    for k in range(12):
        u = k / 12
        a, late = u * math.tau, (u - .06) * math.tau
        s, c, ls = math.cos(a), math.cos(2 * a), math.cos(late)
        row = {"fR": foot(u), "fL": foot(u + .5), "lean": lean, "drop": drop + bounce * (.5 + .5 * math.cos(2 * (a - .7))), "twist": (3 if carry else 8) * s, "side": 2.2 * math.sin(a), "head": (1.5 * c, -1.5 * math.sin(a), (-2 if carry else -6) * s)}
        row.update(_both(carry) if carry else {"R": (.08, arms * ls - .05, -.355 + .035 * abs(ls)), "L": (.08, -arms * ls - .05, -.355 + .035 * abs(ls))})
        keys.append((u, row))
    return keys


def _shake(n, one, two):
    """Swap between two poses n times in one loop."""
    return [(k / (2 * n), one if k % 2 == 0 else two) for k in range(2 * n)]


# name: (what it looks like, seconds for one go, key poses)
MOVES = {
    # Standing about
    "idle": ("stands and breathes", 3.2, [(0, {}), (.5, {"drop": .012, "head": (2, 0, 4)})]),
    "look_around": ("looks left, then right", 4, [(0, {}), (.2, {"head": (0, 0, 42), "twist": 8}), (.4, {"head": (0, 0, 42), "twist": 8}), (.6, {"head": (0, 0, -42), "twist": -8}), (.8, {"head": (0, 0, -42), "twist": -8})]),
    "think": ("strokes his chin", 3.6, [(0, {"R": CHIN, "L": (-.16, -.2, -.14), "head": (-6, 6, 10)}), (.5, {"R": (-.14, -.25, .12), "L": (-.16, -.2, -.14), "head": (-10, -4, -14)})]),
    "scratch_head": ("scratches his head", 1.6, _shake(3, {"R": TOP, "head": (8, 8, 0)}, {"R": (.0, -.03, .33), "head": (8, 10, 4)})),
    "arms_crossed": ("folds his arms and waits", 3, [(0, {"R": (-.2, -.2, -.08), "L": (-.2, -.23, -.12), "side": 2}), (.5, {"R": (-.2, -.2, -.08), "L": (-.2, -.23, -.12), "side": -2, "head": (0, 0, 10)})]),
    "hands_on_hips": ("puts his hands on his hips", 3, [(0, {**_both(HIP), "lean": -3}), (.5, {**_both(HIP), "lean": -5, "head": (4, 0, 8)})]),
    "check_watch": ("looks at his watch", 2.8, [(0, {}), (.25, {"L": (-.14, -.24, -.02), "head": (24, 0, 14)}), (.7, {"L": (-.14, -.24, -.02), "head": (26, 0, 14)}), (.85, {"head": (-10, 0, 0)})]),
    "yawn": ("yawns behind his hand", 3, [(0, {}), (.3, {"R": MOUTH, "L": (.16, -.02, -.1), "head": (-20, 0, 0), "lean": -8}), (.7, {"R": MOUTH, "L": (.18, -.02, .0), "head": (-24, 6, 0), "lean": -9})]),
    "stretch": ("has a big stretch", 3.2, [(0, {}), (.35, {**_both(UP), "lean": -9, "head": (-18, 0, 0), "hop": .0}), (.65, {**_both((.16, -.02, .33)), "lean": -10, "side": 9, "head": (-16, 8, 0)})]),
    "sigh": ("sighs and sags", 3, [(0, {}), (.3, {"R": (.12, -.04, -.33), "L": (.12, -.04, -.33), "lean": -5, "head": (-8, 0, 0)}), (.6, {"lean": 13, "head": (24, 0, 0), "drop": .03})]),
    "tap_foot": ("taps his foot, waiting", 1.2, _shake(3, {**_both(HIP), "head": (0, 6, -10)}, {**_both(HIP), "head": (0, 6, -10), "fR": (-.03, .035)})),
    # Yes, no and talking
    "nod": ("nods", 1.4, _shake(2, {"head": (-4, 0, 0)}, {"head": (18, 0, 0)})),
    "shake_head": ("shakes his head", 1.4, _shake(2, {"head": (3, 0, 26)}, {"head": (3, 0, -26)})),
    "shrug": ("shrugs", 2.2, [(0, {}), (.25, {**_both((.2, -.18, -.1)), "head": (0, 13, 0), "drop": -.01}), (.65, {**_both((.22, -.18, -.07)), "head": (0, 14, 6), "drop": -.012})]),
    "explain": ("explains with both hands", 2.6, [(0, {**_both((-.02, -.3, -.1)), "head": (2, 0, 6)}), (.3, {"R": (.2, -.27, -.02), "L": (-.02, -.3, -.12), "head": (-2, 5, -8), "twist": -6}), (.6, {"R": (-.04, -.3, -.12), "L": (.2, -.27, -.02), "head": (3, -5, 10), "twist": 6})]),
    "point": ("points straight at it", 2, [(0, {"R": (-.08, -.2, -.1)}), (.25, {"R": (-.05, -.38, .03), "lean": 5, "head": (0, 0, 0)}), (.8, {"R": (-.05, -.375, .01), "lean": 5, "head": (3, 0, 0)})]),
    "point_up": ("points up with one finger", 2, [(0, {}), (.25, {"R": (.03, -.13, .33), "head": (-12, 0, -6)}), (.75, {"R": (.03, -.14, .31), "head": (-10, 0, -6)})]),
    "point_down": ("points at the floor", 2, [(0, {}), (.25, {"R": (.05, -.3, -.22), "head": (24, 0, -8), "lean": 9}), (.75, {"R": (.05, -.29, -.25), "head": (26, 0, -8), "lean": 9})]),
    "present": ("shows it off with an open hand", 2.4, [(0, {}), (.3, {"R": (.3, -.2, -.02), "head": (0, 6, -22), "twist": -10}), (.8, {"R": (.32, -.19, .0), "head": (0, 6, -20), "twist": -10})]),
    "whisper": ("whispers behind his hand", 2.6, [(0, {"L": (-.05, -.21, .2), "lean": 9, "side": -7, "head": (4, -10, -14)}), (.5, {"L": (-.05, -.21, .2), "lean": 11, "side": -8, "head": (7, -10, -10)})]),
    "stop": ("holds up a flat hand", 2, [(0, {}), (.2, {"R": (.0, -.34, .14), "lean": -4}), (.8, {"R": (.0, -.35, .13), "lean": -4, "head": (4, 0, 0)})]),
    "count": ("counts on his fingers", 2.4, _shake(3, {"R": (-.13, -.27, -.02), "L": (-.13, -.26, -.06), "head": (18, 0, 6)}, {"R": (-.08, -.25, .05), "L": (-.13, -.26, -.06), "head": (12, 0, 4)})),
    # Work
    "type": ("types fast", .8, _shake(3, {"R": KEYS, "L": (-.06, -.29, -.1), "head": (12, 0, 3), "lean": 5}, {"R": (-.06, -.29, -.1), "L": KEYS, "head": (14, 0, -3), "lean": 5})),
    "write": ("writes something down", 1.4, _shake(4, {"R": (-.13, -.28, -.13), "L": (-.1, -.25, -.15), "head": (24, 4, 8), "lean": 9}, {"R": (-.08, -.29, -.12), "L": (-.1, -.25, -.15), "head": (24, 4, 4), "lean": 9})),
    "read": ("reads a sheet of paper", 3.4, [(0, {**_both((-.09, -.27, .02)), "head": (14, 0, 9)}), (.45, {**_both((-.09, -.27, .02)), "head": (14, 0, -9)}), (.55, {**_both((-.09, -.27, .02)), "head": (18, 0, 9)})]),
    "phone_call": ("talks on the phone", 3, [(0, {"R": (-.05, -.13, .25), "head": (2, 10, -8)}), (.35, {"R": (-.05, -.13, .25), "L": (.16, -.25, -.08), "head": (8, 10, 4)}), (.7, {"R": (-.05, -.13, .25), "L": (-.04, -.24, -.14), "head": (-4, 10, 10)})]),
    "search": ("searches along a shelf", 3, [(0, {"R": (-.02, -.28, .22), "L": (.04, -.26, -.05), "head": (-8, 0, 14)}), (.33, {"R": (.17, -.25, .2), "L": (.0, -.28, .05), "head": (-8, 0, -16), "side": 5}), (.66, {"R": (.05, -.3, .06), "L": (-.02, -.26, .2), "head": (4, 0, 10), "side": -4})]),
    "reach_up": ("reaches up high", 2.2, [(0, {}), (.35, {"R": (.0, -.13, .36), "head": (-24, 0, -4), "drop": -.02, "side": -6}), (.7, {"R": (.02, -.11, .365), "head": (-24, 0, -4), "drop": -.02, "side": -7})]),
    "pick_up": ("bends and picks something up", 2.4, [(0, {}), (.35, {**_both((-.1, -.3, -.22)), "lean": 38, "drop": .15, "head": (16, 0, 0)}), (.75, {**_both(BOX), "lean": -4})]),
    "put_down": ("puts something down", 2.4, [(0, {**_both(BOX), "lean": -4}), (.4, {**_both((-.1, -.3, -.22)), "lean": 38, "drop": .15, "head": (16, 0, 0)}), (.8, {})]),
    "carry": ("holds something in both arms", 2.4, [(0, {**_both(BOX), "lean": -4}), (.5, {**_both((-.07, -.28, -.035)), "lean": -5, "drop": .01})]),
    "hand_over": ("hands something over", 2, [(0, {**_both(BOX)}), (.4, {**_both((-.09, -.36, .0)), "lean": 11, "head": (4, 0, 0)}), (.75, {"lean": 3, "head": (6, 0, 0)})]),
    "receive": ("takes something in both hands", 2, [(0, {}), (.35, {**_both((-.07, -.35, .0)), "lean": 9}), (.75, {**_both(BOX), "lean": -4, "head": (12, 0, 0)})]),
    "push_button": ("presses a big button", 1.6, [(0, {"R": (.03, -.22, .06)}), (.35, {"R": (-.03, -.36, -.08), "lean": 10, "head": (14, 0, 0)}), (.6, {"R": (.03, -.24, .04)})]),
    "pull_lever": ("hauls on a lever", 2, [(0, {**_both((-.08, -.32, .16)), "lean": 9}), (.45, {**_both((-.08, -.21, -.2)), "lean": -7, "drop": .07, "head": (14, 0, 0)}), (.7, {**_both((-.08, -.22, -.18)), "lean": -6, "drop": .06})]),
    "hammer": ("hammers away", .9, [(0, {"R": (.03, -.11, .27), "L": (-.06, -.28, -.14), "head": (14, 0, -4), "lean": 4}), (.45, {"R": (-.04, -.33, -.1), "L": (-.06, -.28, -.14), "head": (20, 0, -4), "lean": 13})]),
    "sweep": ("sweeps the floor", 1.8, [(0, {"R": (-.14, -.25, -.04), "L": (.0, -.25, -.22), "twist": 16, "lean": 9, "head": (22, 0, 8)}), (.5, {"R": (-.02, -.27, -.04), "L": (-.14, -.24, -.22), "twist": -16, "lean": 9, "head": (22, 0, -8)})]),
    "wipe": ("wipes it clean", 1.2, [(0, {"R": (.1, -.33, .06), "head": (4, 0, -8)}), (.25, {"R": (.02, -.35, .12)}), (.5, {"R": (-.08, -.34, .06), "head": (4, 0, 6)}), (.75, {"R": (.02, -.35, .0)})]),
    "stir": ("stirs a pot", 1.4, [(0, {"R": (.02, -.32, -.09), "L": (-.05, -.27, -.17), "head": (20, 0, 0)}), (.25, {"R": (-.05, -.35, -.09), "L": (-.05, -.27, -.17), "head": (22, 0, 4)}), (.5, {"R": (-.12, -.31, -.09), "L": (-.05, -.27, -.17), "head": (20, 0, 4)}), (.75, {"R": (-.05, -.27, -.09), "L": (-.05, -.27, -.17), "head": (22, 0, 0)})]),
    "inspect": ("leans in and inspects it", 3, [(0, {"R": CHIN, "L": HIP, "lean": 17, "head": (6, 0, 10)}), (.5, {"R": CHIN, "L": HIP, "lean": 21, "side": 7, "head": (4, 12, -12)})]),
    "film": ("looks through a camera", 3, [(0, {"R": (-.12, -.27, .24), "L": (-.1, -.28, .2), "head": (2, 6, 5), "lean": 4}), (.5, {"R": (-.12, -.27, .24), "L": (-.1, -.28, .2), "head": (2, 6, -5), "lean": 4, "twist": 7})]),
    "conduct": ("directs with big arm sweeps", 1.8, [(0, {"R": (.18, -.2, .24), "L": (-.05, -.3, -.04), "head": (-4, 0, -8)}), (.5, {"R": (-.05, -.3, -.04), "L": (.18, -.2, .24), "head": (-4, 0, 8)})]),
    # Getting about
    "walk": ("walks", 1.0, _step(.17, .1, .16, 3)),
    "carry_walk": ("walks along carrying something", 1.0, _step(.15, .09, 0, -3, carry=BOX)),
    "jog": ("jogs", .68, _step(.23, .17, .2, 9, .03, bounce=.05)),
    "sneak": ("sneaks along", 1.7, _step(.15, .15, .05, 15, .09, carry=(-.04, -.25, -.02))),
    "march": ("marches", .95, _step(.13, .24, .25, -3)),
    "tiptoe": ("tiptoes", 1.2, _step(.09, .07, .05, 6, -.02, carry=(.1, -.16, -.12))),
    "back_away": ("backs away, hands up", 1.2, sorted((((1 - u) % 1, {**k, **_both((.04, -.29, .05)), "lean": -7}) for u, k in _step(.12, .07, 0, 0)), key=lambda r: r[0])),
    "jump": ("crouches, jumps and lands", 1.3, [(0, {}), (.2, {"drop": .14, **_both((.12, .16, -.26)), "lean": 19, "head": (-10, 0, 0)}), (.36, {"hop": .2, **_both((.1, -.1, .34)), "fR": (.03, .02), "lean": -4}), (.5, {"hop": .27, **_both(UP), "fR": (.07, .09), "fL": (-.03, .06), "lean": -5}),
                                                   (.68, {"drop": .17, **_both((.2, -.18, -.16)), "lean": 17, "head": (10, 0, 0)}), (.84, {"drop": .03, "lean": 2})]),
    "slip": ("slips and flails", 1.3, [(0, {}), (.25, {"lean": -21, "R": (.3, -.1, .17), "L": (.3, .06, .15), "fR": (-.23, .2), "head": (12, 0, 0)}), (.5, {"lean": 15, "R": (.28, .1, .2), "L": (.3, -.12, .06), "fL": (.13, .07), "head": (-10, 0, 0)}), (.75, {"lean": -9, "R": (.3, -.1, .05), "L": (.3, .05, .16)})]),
    # Feelings
    "cheer": ("cheers with both arms up", 1.0, [(0, {**_both((.1, -.2, .12)), "drop": .1, "lean": 7}), (.3, {**_both((.16, -.02, .34)), "hop": .09, "head": (-14, 0, 0), "lean": -5}), (.5, {**_both((.16, -.02, .34)), "hop": .11, "head": (-14, 0, 0)}), (.75, {**_both(UP), "drop": .05, "head": (-6, 0, 0)})]),
    "clap": ("claps", .56, [(0, {**_both((-.17, -.27, .02))}), (.5, {**_both((.03, -.28, .03)), "head": (3, 0, 0)})]),
    "wave": ("waves", 1.1, _shake(2, {"R": (.19, -.09, .31), "head": (0, 6, 0)}, {"R": (.06, -.1, .35), "head": (0, 6, 0)})),
    "laugh": ("creases up laughing", .8, _shake(2, {**_both((-.15, -.21, -.13)), "lean": 14, "head": (-6, 0, 0)}, {**_both((-.15, -.21, -.13)), "lean": 20, "head": (6, 0, 0), "drop": .03})),
    "cry": ("cries into his hands", 1.2, _shake(2, {**_both((-.14, -.21, .2)), "lean": 11, "head": (22, 0, 0)}, {**_both((-.14, -.21, .19)), "lean": 15, "head": (26, 0, 0), "drop": .02})),
    "panic": ("panics, hands on his head", .7, _shake(2, {**_both((-.02, -.08, .35)), "head": (0, 0, 18), "twist": 11, "fR": (0, .06)}, {**_both((-.02, -.08, .35)), "head": (0, 0, -18), "twist": -11, "fL": (0, .06)})),
    "facepalm": ("puts his face in his hand", 2.8, [(0, {}), (.25, {"R": BROW, "head": (20, 0, 0), "lean": 5}), (.8, {"R": BROW, "head": (24, 0, 6), "lean": 7})]),
    "angry": ("stamps and shakes his fists", .9, _shake(2, {**_both((.14, -.22, -.03)), "fR": (0, .13), "lean": 9, "head": (8, 0, 6)}, {**_both((.14, -.24, .05)), "lean": 9, "head": (8, 0, -6), "drop": .03})),
    "surprised": ("jumps back in surprise", 1.8, [(0, {}), (.12, {**_both((.2, -.2, .12)), "lean": -14, "hop": .09, "head": (-8, 0, 0)}), (.35, {**_both((.17, -.22, .08)), "lean": -12, "head": (-5, 0, 0)}), (.8, {**_both((.12, -.22, .0)), "lean": -7})]),
    "scared": ("shakes with fear", .36, [(0, {**_both((-.14, -.22, .13)), "lean": 7, "drop": .06, "side": 1.5, "head": (6, 0, 4)}), (.5, {**_both((-.13, -.22, .13)), "lean": 7, "drop": .06, "side": -1.5, "head": (6, 0, -4)})]),
    "shiver": ("hugs himself, shivering", .4, [(0, {"R": (-.25, -.17, -.02), "L": (-.25, -.19, -.05), "side": 1.5, "drop": .03, "head": (10, 0, 0)}), (.5, {"R": (-.25, -.17, -.02), "L": (-.25, -.19, -.05), "side": -1.5, "drop": .035, "head": (12, 0, 0)})]),
    "sneeze": ("sneezes", 2.2, [(0, {}), (.35, {"R": MOUTH, "head": (-22, 0, 0), "lean": -11}), (.48, {"R": MOUTH, "head": (30, 0, 0), "lean": 27, "drop": .07}), (.7, {"R": MOUTH, "head": (10, 0, 0), "lean": 7})]),
    "beg": ("begs with his hands together", 1.4, _shake(2, {**_both((-.185, -.25, .03)), "drop": .11, "lean": 7, "head": (-12, 6, 0)}, {**_both((-.185, -.25, .07)), "drop": .11, "lean": 9, "head": (-10, 6, 0)})),
    "proud": ("puffs his chest out", 3, [(0, {**_both(HIP), "lean": -9, "head": (-9, 0, 0)}), (.5, {**_both(HIP), "lean": -12, "head": (-10, 0, 14)})]),
    "dance": ("has a little dance", 1.2, [(0, {"R": (.2, -.18, .22), "L": (.1, -.2, -.15), "side": 9, "twist": 12, "fL": (0, .07), "head": (0, 9, 0)}), (.25, {**_both((.12, -.24, .0)), "drop": .06}), (.5, {"R": (.1, -.2, -.15), "L": (.2, -.18, .22), "side": -9, "twist": -12, "fR": (0, .07), "head": (0, -9, 0)}), (.75, {**_both((.12, -.24, .0)), "drop": .06})]),
    "bow": ("takes a bow", 2.6, [(0, {"R": (.1, -.02, -.3)}), (.35, {"R": (-.2, -.2, -.1), "L": (.2, .1, -.25), "lean": 42, "head": (16, 0, 0)}), (.6, {"R": (-.2, -.2, -.1), "L": (.2, .1, -.25), "lean": 42, "head": (16, 0, 0)}), (.85, {"head": (-4, 0, 0)})]),
    "salute": ("salutes", 2.2, [(0, {}), (.2, {"R": (.02, -.17, .3), "lean": -4}), (.7, {"R": (.02, -.17, .3), "lean": -4})]),
    "hug": ("opens his arms for a hug", 2.4, [(0, {**_both((.26, -.2, .03)), "head": (0, 8, 0)}), (.5, {**_both((-.1, -.33, .0)), "lean": 9, "head": (4, 12, 0)}), (.75, {**_both((-.09, -.32, .0)), "lean": 9, "head": (4, 12, 0)})]),
    "pat": ("pats it gently", 1.0, _shake(2, {"R": (-.03, -.33, -.06), "head": (18, 6, 0), "lean": 7}, {"R": (-.03, -.32, .02), "head": (18, 6, 0), "lean": 7})),
    "tug": ("pulls hard on something stuck", 1.1, [(0, {**_both((-.09, -.36, -.06)), "lean": 11}), (.5, {**_both((-.09, -.27, -.08)), "lean": -17, "drop": .09, "head": (6, 0, 0)})]),
    "listen": ("cups his ear to listen", 2.6, [(0, {"R": (.0, -.07, .27), "side": -9, "head": (0, -13, -20)}), (.5, {"R": (.0, -.07, .27), "side": -12, "lean": 5, "head": (0, -15, -16)})]),
    "peek": ("peeps out from behind his hands", 2.6, [(0, {**_both((-.14, -.22, .22)), "head": (8, 0, 0)}), (.4, {**_both((-.14, -.22, .22)), "head": (8, 0, 0)}), (.55, {**_both((.0, -.22, .2)), "head": (-3, 0, 0), "lean": 5}), (.85, {**_both((.0, -.22, .2)), "head": (-3, 0, 8), "lean": 5})]),
}

# The ones that can be read on a phone, for the storyboard artist to choose from.
ACTING = ("idle", "look_around", "think", "scratch_head", "arms_crossed", "hands_on_hips", "check_watch", "yawn", "sigh", "nod", "shake_head", "shrug", "explain", "point", "point_up",
          "point_down", "present", "whisper", "stop", "count", "read", "phone_call", "inspect", "cheer", "clap", "wave", "laugh", "cry", "panic", "facepalm", "angry", "surprised", "scared",
          "sneeze", "beg", "proud", "dance", "bow", "salute", "pat", "listen", "peek", "slip")


FLOW = ("walk", "carry_walk", "jog", "sneak", "march", "tiptoe", "back_away")


def pace(name, scale=1.):
    """How fast someone must travel for the feet of this walk not to slide."""
    _, length, keys = MOVES[name]
    return 4 * max(abs(k["fR"][0]) for _, k in keys) / length * scale


def at(name, seconds):
    """The body at this moment of a move, looping smoothly."""
    _, length, keys = MOVES[name]
    u = (seconds / length) % 1
    n = len(keys)
    i = max(k for k in range(n) if keys[k][0] <= u) if keys[0][0] <= u else n - 1
    a, b = keys[i], keys[(i + 1) % n]
    end = b[0] if i + 1 < n else 1 + keys[0][0]
    t = (u - a[0]) / max(1e-6, end - a[0])
    if name in FLOW:  # strides flow through every pose instead of settling on it
        before, after = keys[i - 1][1], keys[(i + 2) % n][1]

        def curve(p0, p1, p2, p3):
            return .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
        return {key: tuple(curve(*v) for v in zip(*(row.get(key, rest) for row in (before, a[1], b[1], after)))) if isinstance(rest, tuple) else curve(*(row.get(key, rest) for row in (before, a[1], b[1], after))) for key, rest in REST.items()}
    t = t * t * (3 - 2 * t)
    out = {}
    for key, rest in REST.items():
        x, y = a[1].get(key, rest), b[1].get(key, rest)
        out[key] = tuple(p + (q - p) * t for p, q in zip(x, y)) if isinstance(rest, tuple) else x + (y - x) * t
    return out
