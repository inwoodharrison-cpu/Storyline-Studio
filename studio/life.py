"""What makes a thing feel alive: gloved arms, shoes, a mouth, blinking, and a whole-body jolt on every sound.

Everything here sits on top of the picture that gags/steps/acts set up, so every picture gets it. The rule is
simple: if you can hear it, you can see it. A bang squashes the thing flat, makes the host jump, kicks up dust
and knocks the camera; a shout throws its arms up.
"""
import math

HARD = {"thud", "slam", "break", "splash", "door", "stamp"}
LOUD = {"bark", "cry", "sneeze", "gasp", "bell", "laugh", "phone", "swarm", "crowd"}
OPEN = {"bark", "cry", "sneeze", "gasp", "laugh", "crunch", "kettle", "boing"}  # its mouth opens for these
STILL = {"bed", "sick", "pram"}  # tucked up, so no arms and shoes poking through the covers
NOLEGS = STILL | {"legs", "hold", "carry", "help", "crowd", "pile", "bath", "pot", "line", "ride", "swarm", "says"}
# How the host's whole body takes it, when the picture does not say. Hands that are busy stay busy.
HOST = {"bark": "scared", "drop": "surprised", "dig": "panic", "wants": "shrug", "counter": "explain", "says": "listen", "knock": "surprised", "grow": "back_away", "shrink": "inspect",
        "multiply": "panic", "boom": "surprised", "sit": "angry", "rain": "facepalm", "hold": "explain", "feed": "pat", "flood": "panic", "sneeze": "shiver", "queue": "check_watch", "pay": "panic",
        "day": "surprised", "crowd": "shake_head", "swarm": "panic", "giant": "scared", "boil": "panic", "dance": "dance", "stare": "think", "note": "read", "laugh": "angry", "smell": "back_away",
        "hearts": "sigh", "number": "surprised", "leave": "wave", "fix": "hammer", "wait": "check_watch", "show": "present", "spill": "panic", "wear": "clap", "ride": "panic"}


def pulse(dt, speed=7., beat=3.1):
    """A knock that rings for half a second."""
    return 0. if dt < 0 or dt > .7 else math.exp(-speed * dt) * math.cos(beat * math.tau * dt)


def swell(dt, long=.45):
    """Up and back down again, once."""
    return math.sin(math.pi * dt / long) if 0 <= dt <= long else 0.


class Life:
    def __init__(self, col, prop, host, size, mid, parts, spec, kind, seconds, readable):
        import people
        self.col, self.prop, self.host, self.parts, self.kind, self.people = col, prop, host, parts, kind, people
        (self.w, self.d, self.h), self.mid = size, mid
        start = float(spec.get("start_seconds") or 0)
        cues = spec.get("sounds")
        if cues is None:
            import acts
            cues = [(f * seconds, n) for n, f in acts.SOUNDS.get(kind, [])]
            start = 0
        self.cues = [(float(t) - start, str(n)) for t, n in cues]
        self.amount = .35 if readable else 1.
        self.rest = tuple(host["base_location"]) if "base_location" in host else tuple(host.location)
        self.s = min(self.w, self.h, .9)
        self.movers, self.arms, self.shoes, self.face = [], [], [], []
        self.alive = bool(spec.get("sign"))
        from gags import _tree
        eyes = [o for o in _tree(prop) if o.name.startswith(("thing eye", "thing glint", "thing brow"))]
        self.face = [(o, tuple(o.scale), tuple(o.location), o.name.split(".")[0]) for o in eyes]
        self.movers += eyes
        self.mouth = None
        if self.alive and eyes:
            self._body(eyes, readable)
        self.dust = [self._ball("dust", "efe6d8", .07) for _ in range(9)] if any(n in HARD for _, n in self.cues) else []
        self.lines = [self._dash() for _ in range(5)] if any(n in LOUD for _, n in self.cues) else []
        self.movers += self.dust + self.lines

    def _ball(self, name, colour, size):
        return self.people._ball(name, self.col, None, (0, 0, -9), (size,) * 3, colour, .9, 16)

    def _dash(self):
        return self.people._sculpt("loud line", self.col, None, (0, 0, -9), [((0, 0, 0), (0, 0, .17), .012, .026)], "ffd21f", .6, voxel=.006)

    def _body(self, eyes, readable):
        p, s, prop = self.people, self.s, self.prop
        on = [o for o in eyes if o.name.startswith("thing eye")]
        x, y, z = (sum(o.location[k] for o in on) / len(on) for k in range(3))
        if not readable:
            self.mouth = p._ball("thing mouth", self.col, prop, (x, y - s * .004, z - s * .15), (s * .17, s * .05, s * .1), "3a0f14", .35, 24)
            self.movers.append(self.mouth)
        if self.kind in STILL:
            return
        for side in (-1, 1):  # arms: two soft tubes and a white glove
            upper = p._sculpt("thing arm", self.col, prop, (self.mid[0] + side * (self.w / 2 - s * .01), self.mid[1] - self.d * .22, self.mid[2] - self.h * .02), [((0, 0, 0), (0, 0, -s * .24), s * .035, s * .032)], "2b2330", .5, voxel=max(.004, s * .012))
            lower = p._sculpt("thing forearm", self.col, upper, (0, 0, -s * .24), [((0, 0, 0), (0, 0, -s * .2), s * .032, s * .03)], "2b2330", .5, voxel=max(.004, s * .012))
            p._sculpt("thing glove", self.col, lower, (0, 0, -s * .24), [((0, 0, 0), (0, 0, -s * .05), s * .07, s * .062), ((-side * s * .05, -s * .01, .01 * s), (-side * s * .09, -s * .02, -s * .03), s * .026, s * .022)], "fffdf6", .55, voxel=max(.004, s * .011))
            self.arms.append((upper, lower, side))
            self.movers += [upper, lower]
        if self.kind not in NOLEGS:
            for side in (-1, 1):
                at = (self.mid[0] + side * min(self.w * .26, s * .3), self.mid[1] - self.d * .38, self.mid[2] - self.h / 2 + s * .035)
                shoe = p._sculpt("thing shoe", self.col, prop, at, [((0, s * .03, 0), (0, -s * .13, -s * .004), s * .062, s * .072)], "e2433a", .4, voxel=max(.004, s * .011), squash=(1, 1, .62))
                self.shoes.append((shoe, at, side))
                self.movers.append(shoe)

    def since(self, sec, names=None):
        return [(sec - t, n) for t, n in self.cues if sec >= t and (names is None or n in names)]

    def knock(self, sec):
        """How hard everything is being shaken just now."""
        return sum(pulse(dt) * (1. if n in HARD else .55) for dt, n in self.since(sec))

    def shake(self, sec):
        """The camera feels the bangs."""
        x = z = 0.
        for dt, _ in self.since(sec, HARD):
            if dt < .5:
                x += .035 * math.exp(-8 * dt) * math.sin(dt * 71)
                z += .045 * math.exp(-8 * dt) * math.cos(dt * 83)
        return x, z

    def frame(self, sec, t):
        """Called straight after the picture has put everything in its place."""
        from mathutils import Vector
        prop, knock = self.prop, self.knock(sec)
        # Squash and stretch about its feet.
        give = (.15 * knock + .022 * math.sin(sec * 7.2)) * self.amount
        tall, wide = max(.55, 1 - give), 1 + give * .55
        was = Vector(prop.scale)
        foot = Vector((self.mid[0], self.mid[1], self.mid[2] - self.h / 2))
        now = Vector((was.x * wide, was.y * wide, was.z * tall))
        prop.location += prop.rotation_euler.to_matrix() @ (Vector(a * b for a, b in zip(foot, was)) - Vector(a * b for a, b in zip(foot, now)))
        prop.scale = now
        self._face(sec)
        self._arms(sec, t, knock)
        for shoe, at, side in self.shoes:
            lift = max(0, math.sin(sec * 9 + (0 if side > 0 else math.pi))) * .05 * self.s
            shoe.location = (at[0], at[1], at[2] + lift)
            shoe.rotation_euler = (-.5 * lift / max(.001, .05 * self.s), 0, side * .22)
        self._marks(sec)

    def _face(self, sec):
        blink = max(0., 1 - abs((sec % 2.3) - 1.5) / .07)
        alarm = max([swell(dt) for dt, _ in self.since(sec, HARD | LOUD)] or [0.])
        for o, scale, at, name in self.face:
            if name == "thing brow":
                o.location.z = at[2] + self.s * (.05 * alarm + .012 * math.sin(sec * 2.1))
            else:
                o.scale = (scale[0] * (1 + .28 * alarm), scale[1], scale[2] * max(.08, (1 + .28 * alarm) * (1 - .92 * blink)))
        if self.mouth:
            wide = max([swell(dt, .32) for dt, _ in self.since(sec, OPEN)] or [0.])
            talk = .5 + .5 * math.sin(sec * 17) if self.kind in ("bark", "wants", "laugh", "shout") else 0
            size = max(.22, wide, .75 * talk)
            self.mouth.scale = (1 - .25 * size, 1, size)

    def _arms(self, sec, t, knock):
        """(out from the body, forward, elbow) in degrees for each arm, by what it is doing."""
        k, wave = self.kind, math.sin
        for upper, lower, side in self.arms:
            off = 0 if side > 0 else math.pi
            out, fwd, elbow = 16 + 5 * wave(sec * 3 + off), 14 * wave(sec * 3.4 + off), 22
            if k in ("bark", "shout", "laugh", "boil"):
                out, fwd, elbow = 62 + 26 * wave(sec * 15 + off), 25, 70
            elif k in ("chase", "follow", "run", "leave", "steal", "lead"):
                out, fwd, elbow = 18, 46 * wave(sec * 11 + off), 65
            elif k in ("dig", "fix"):
                out, fwd, elbow = 20, 70 + 48 * wave(sec * 14 + off), 30
            elif k in ("flood", "sneeze", "says"):
                out, fwd, elbow = 24, 105, 115 + 10 * wave(sec * 9)
            elif k in ("wants", "hug", "knock", "feed", "stare"):
                out, fwd, elbow = 20, 82 + 14 * wave(sec * 6 + off * .3), 18
            elif k in ("grow", "multiply", "drop", "fly", "throw", "spill", "boom"):
                out, fwd, elbow = 128 + 22 * wave(sec * 12 + off), 0, 14
            elif k in ("dance", "wear", "hearts"):
                out, fwd, elbow = 95 + 45 * wave(sec * 7.5 + off), 10, 40
            elif k in ("hide", "stairs"):
                out, fwd, elbow = 30, 110 + 6 * wave(sec * 4), 30
            elif k in ("act", "wait"):
                out, fwd, elbow = 42 + 12 * wave(sec * 5 + off), 10, 95
            out += 55 * max(0, knock) * (.4 if out > 80 else 1)
            upper.rotation_euler = (-math.radians(fwd), -side * math.radians(out), 0)
            lower.rotation_euler = (-math.radians(elbow), 0, 0)

    def _marks(self, sec):
        """Dust where it lands, and loud lines over whatever is making the noise."""
        from mathutils import Vector
        prop = self.prop
        k = max(prop.scale)
        base = prop.matrix_basis @ Vector((self.mid[0], self.mid[1] - self.d / 2, self.mid[2] - self.h / 2))
        top = prop.matrix_basis @ Vector((self.mid[0], self.mid[1] - self.d / 2, self.mid[2] + self.h / 2))
        hit = [dt for dt, _ in self.since(sec, HARD) if dt < .6]
        for n, o in enumerate(self.dust):
            if not hit or base.z > .5:
                o.location = (0, 0, -9)
                continue
            p = min(hit) / .6
            far, a = (1 - (1 - p) ** 3) * (.45 + .35 * (n % 3) / 2) + self.w * k * .42, n / len(self.dust) * math.tau
            o.location = (base.x + math.cos(a) * far, base.y + .2 + math.sin(a) * far * .5, .05 + .16 * p * (1 + n % 2))
            o.scale = (max(.001, 1.5 * math.sin(math.pi * min(1, p * 1.02)) * (.7 + .2 * (n % 3))),) * 3
        cry = [dt for dt, _ in self.since(sec, LOUD) if dt < .34]
        for n, o in enumerate(self.lines):
            if not cry:
                o.location = (0, 0, -9)
                continue
            p, a = min(cry) / .34, (n - 2) * .42
            reach = .1 + .22 * (1 - (1 - p) ** 2)
            o.location = (top.x + math.sin(a) * (reach + self.w * k * .35), top.y, top.z + math.cos(a) * reach)
            o.rotation_euler = (0, a, 0)
            o.scale = (1, 1, max(.02, math.sin(math.pi * min(1, p + .12))))

    def hop(self, sec):
        """How far off the ground the fright puts him."""
        return sum(.085 * swell(dt - .04, .3) for dt, n in self.since(sec, HARD | {"bark", "gasp", "sneeze"}) if dt > .04)
