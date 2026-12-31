"""Hard-surface detail, code-built buildings, traffic, wet ground, moving lights,
breaking pieces and fire for the low-poly stages. Everything moves from the frame
number alone, so any frame can be rendered again and match.
"""
import math
import random

import bpy

FPS_FOR_BLUR = 8


def _mat(name, colour, rough=.5, metal=0., emit=0.):
    m = bpy.data.materials.get("Action." + name)
    if m:
        return m
    rgb = [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in colour]
    m = bpy.data.materials.new("Action." + name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = (*rgb, 1)
        p.inputs["Emission Strength"].default_value = emit
    return m


def _box(api, col, name, parent, loc, dims, mat, bevel=.02):
    o = api.box(name, col, parent, loc, dims, "steel", bevel)
    o.data.materials[0] = mat
    return o


def hard_surface(api, col):
    """Bevel sharp furniture and bolt its front face."""
    bolt = _mat("bolt", (.55, .58, .62), .25, .9)
    targets = [o for o in col.objects if o.type == "MESH" and not o.name.startswith(("casing", "Type")) and any(k in o.name for k in ("counter", "cabinet", "crate", "checkout base", "shelf", "frame", "bench", "doors"))]
    bolts = 0
    for o in targets:
        if not any(m.type == "BEVEL" for m in o.modifiers):
            mod = o.modifiers.new("edge", "BEVEL")
            mod.width, mod.segments = .012, 2
        xs, ys, zs = zip(*[v.co for v in o.data.vertices])
        if max(xs) - min(xs) < .3 or max(zs) - min(zs) < .12 or bolts > 90:
            continue
        for x in (min(xs) + .05, max(xs) - .05):
            for z in (min(zs) + .05, max(zs) - .05):
                b = api.ico("bolt", col, o.parent, (o.location.x + x, o.location.y + min(ys) - .006, o.location.z + z), (.016, .01, .016), "steel")
                b.data.materials[0] = bolt
                bolts += 1
    return f"{len(targets)} bevelled parts, {bolts} bolts"


def _building(api, col, rng, x, y, base, width, height, depth):
    body = _mat(f"tower{rng.randrange(4)}", rng.choice(((.16, .18, .3), (.3, .2, .28), (.14, .26, .32), (.34, .24, .2))), .7)
    _box(api, col, "tower", None, (x, y, base + height / 2), (width, depth, height), body)
    lit, dark = _mat("window lit", (1, .82, .5), .4, 0, 2.2), _mat("window dark", (.08, .1, .18), .15, .4)
    step = max(.09, width / 5)
    z = base + step
    while z < base + height - step / 2:
        u = x - width / 2 + step * .8
        while u < x + width / 2 - step / 2:
            _box(api, col, "pane", None, (u, y - depth / 2 - .004, z), (step * .5, .01, step * .55), lit if rng.random() < .4 else dark, 0)
            u += step
        z += step
    if rng.random() < .5:
        neon = _mat(f"neon{rng.randrange(2)}", rng.choice(((1, .2, .6), (.2, .85, 1))), .3, 0, 5)
        _box(api, col, "neon sign", None, (x + width * .3, y - depth / 2 - .02, base + height * .55), (width * .14, .02, height * .34), neon, 0)


def architecture(api, col, outdoor, seed):
    rng = random.Random(seed)
    if outdoor:
        x = -7.0
        while x < 7:
            w = rng.uniform(.9, 1.7)
            _building(api, col, rng, x + w / 2, 4.9, 0, w, rng.uniform(3.6, 6.4), .5)
            x += w + .12
        return "Code-built street of towers", (0, 1.2, .02, 1.0)
    # Indoors the city shows through a window high on the back wall.
    y, cx, cz = 2.62, 1.35, 2.55
    _box(api, col, "window sky", None, (cx, y + .05, cz), (1.5, .04, .9), _mat("sky", (.16, .2, .46), 1, 0, .8), 0)
    x = cx - .72
    while x < cx + .55:
        w = rng.uniform(.14, .26)
        _building(api, col, rng, x + w / 2, y, cz - .43, w, rng.uniform(.3, .72), .02)
        x += w + .02
    frame = _mat("frame", (.9, .9, .88), .4)
    for dx, dz, w, h in ((0, .47, 1.6, .07), (0, -.47, 1.6, .07), (-.77, 0, .07, 1.0), (.77, 0, .07, 1.0), (0, 0, .035, .9)):
        _box(api, col, "window frame", None, (cx + dx, y - .05, cz + dz), (w, .06, h), frame)
    return "Code-built skyline in the window", (cx, y - .09, cz - .4, .2)


def _car(api, col, rng, scale):
    root = api.empty("car", col, None, (0, 0, 0))
    paint = _mat(f"paint{rng.randrange(5)}", rng.choice(((.85, .15, .12), (.1, .45, .8), (.95, .68, .1), (.12, .6, .4), (.9, .9, .92))), .18, .6)
    _box(api, col, "car body", root, (0, 0, .2), (.95, .42, .22), paint, .07)
    _box(api, col, "car cab", root, (-.06, 0, .39), (.5, .39, .19), _mat("car glass", (.1, .16, .24), .05, .7), .08)
    for x in (-.3, .3):
        for y in (-.21, .21):
            api.cylinder("wheel", col, root, (x, y, .11), .11, .07, "dark", 14, (math.pi / 2, 0, 0))
    for y in (-.13, .13):
        _box(api, col, "headlamp", root, (.48, y, .22), (.02, .09, .06), _mat("head", (1, .95, .8), .3, 0, 8), 0)
        _box(api, col, "tail lamp", root, (-.48, y, .22), (.02, .09, .05), _mat("tail", (1, .05, .03), .3, 0, 5), 0)
    root.scale = (scale,) * 3
    return root


def traffic(api, col, lane, seed):
    """Cars keep their gap: each one slows as it closes on the car ahead."""
    cx, y, z, scale = lane
    rng = random.Random(seed + 5)
    span = 9.0 if scale > .5 else 1.25
    cars = []
    for i in range(3 if scale > .5 else 2):
        cars.append({"o": _car(api, col, rng, scale), "x": span * i / 3 + rng.uniform(0, span / 8), "v": rng.uniform(.55, 1.25) * (1 if scale > .5 else .22)})

    def position(sec):
        state = [dict(c) for c in cars]
        step = 1 / 24
        for _ in range(int(sec / step)):
            for k, c in enumerate(state):
                ahead = state[(k + 1) % len(state)]
                gap = (ahead["x"] - c["x"]) % span
                c["x"] += step * c["v"] * min(1.0, max(0.0, gap / (span * .22) - .35))
        return [(cx - span / 2 + c["x"] % span, c["o"]) for c in state]

    def update(sec):
        for x, o in position(sec):
            o.location = (x, y, z)
            # Indoor cars stay inside the window pane.
            hidden = scale <= .5 and abs(x - cx) > .62
            for child in o.children:
                child.hide_render = child.hide_viewport = hidden
    update(0)
    return update, [c["o"] for c in cars]


def wet_ground(outdoor):
    for key in (("asphalt", "concrete") if outdoor else ("tile", "concrete")):
        m = bpy.data.materials.get("PolySet." + key)
        if m and m.use_nodes:
            p = m.node_tree.nodes.get("Principled BSDF")
            if p:
                for link in list(p.inputs["Roughness"].links):
                    m.node_tree.links.remove(link)
                p.inputs["Roughness"].default_value = .06 if outdoor else .16
                p.inputs["Coat Weight"].default_value = .7 if outdoor else .3
                p.inputs["Coat Roughness"].default_value = .03
    return "Glossy wet-look ground"


def moving_lights(api, col, outdoor, cars, alarm):
    lights = []

    def lamp(name, colour, energy, loc, parent=None):
        d = bpy.data.lights.new(name, "POINT")
        d.color, d.energy, d.shadow_soft_size = colour, energy, .12
        o = api.obj(name, d, col, parent, loc)
        return o
    if outdoor:
        for o in cars:
            lights.append(("steady", lamp("headlight glow", (1, .9, .7), 30, (.75, 0, .25), o)))
    beacons = [lamp("beacon red", (1, .08, .05), 0, (-1.9, .9, 2.3)), lamp("beacon blue", (.1, .3, 1), 0, (1.9, .9, 2.3))]
    sweep = lamp("sweeping colour", (1, .25, .65), 16, (0, .2, 2.6))

    def update(sec):
        sweep.location.x = 1.9 * math.sin(sec * 1.7)
        sweep.data.color = (1, .25, .65) if int(sec * 1.3) % 2 == 0 else (.2, .75, 1)
        for i, o in enumerate(beacons):
            o.data.energy = (110 if int(sec * 5) % 2 == i else 4) if alarm else 0
    update(0)
    return update


def breakage(api, col, seed, hero):
    """The thing being talked about cracks: pieces in its own colours fly, bounce and settle."""
    rng = random.Random(seed + 9)

    def tree(o):
        yield o
        for child in o.children:
            yield from tree(child)
    colours = [m for o in tree(hero) if o.type == "MESH" for m in o.data.materials if m] or [_mat("jar", (.95, .45, .15), .12, .2)]
    at = hero["base_location"] if "base_location" in hero.keys() else hero.location
    x, y, z = at[0], at[1] - .12, max(.6, at[2] + .35)
    shards = []
    for _ in range(34):
        s = [rng.uniform(.035, .1) for _ in range(3)]
        o = api.mesh("shard", col, None, [(-s[0], 0, -s[1]), (s[0], 0, -s[1] * .4), (0, s[2] * .5, s[1]), (0, -s[2] * .3, 0)],
                     [(0, 1, 2), (0, 3, 1), (1, 3, 2), (0, 2, 3)], "gold")
        o.data.materials[0] = rng.choice(colours)
        start = (x + rng.uniform(-.1, .1), y + rng.uniform(-.1, .1), z - .08 + rng.uniform(-.14, .14))
        velocity = (rng.uniform(-1.3, 1.0), rng.uniform(-1.3, .5), rng.uniform(.8, 2.8))
        spin = tuple(rng.uniform(-9, 9) for _ in range(3))
        shards.append((o, start, velocity, spin))

    def height(z0, vz, t):
        """Ballistic height with damped bounces on the floor."""
        floor, g = .03, 9.8
        first = (vz + math.sqrt(vz * vz + 2 * g * (z0 - floor))) / g
        if t <= first:
            return z0 + vz * t - g * t * t / 2, t
        t -= first
        up = math.sqrt(vz * vz + 2 * g * (z0 - floor)) * .35
        rest = first
        for _ in range(3):
            hop = 2 * up / g
            if t <= hop:
                return floor + up * t - g * t * t / 2, rest + t
            t, rest, up = t - hop, rest + hop, up * .35
        return floor, rest

    def update(since):
        broken = since >= 0
        if broken:  # it stays, but it is clearly not well
            hero.rotation_euler.y += .3 * min(1, since * 6)
            hero.rotation_euler.x -= .1 * min(1, since * 6)
        for o, start, velocity, spin in shards:
            o.hide_render = o.hide_viewport = not broken
            if broken:
                height_now, moving = height(start[2], velocity[2], since)
                o.location = (start[0] + velocity[0] * moving * .8, start[1] + velocity[1] * moving * .8, height_now)
                o.rotation_euler = tuple(a * moving for a in spin)
    update(-1)
    return update, [o for o, *_ in shards]


def fire(api, col, at=(.82, -.55, .92), bulk=1.25):
    """A rising ball of volumetric flame with its own flickering light."""
    holder = api.empty("fire", col, None, at)
    flame = api.ico("flame volume", col, holder, (0, 0, 0), (.45, .45, .6), "gold")
    m = bpy.data.materials.new("Action.flame")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    coords = nodes.new("ShaderNodeTexCoord")
    moved = nodes.new("ShaderNodeMapping")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 4
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .45, .7
    ramp.color_ramp.elements[0].color = (.45, .012, 0, 1)
    ramp.color_ramp.elements[1].color = (1, .36, .02, 1)
    edge = nodes.new("ShaderNodeMath")
    edge.operation = "GREATER_THAN"
    edge.inputs[1].default_value = .47
    strength = nodes.new("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    emission = nodes.new("ShaderNodeEmission")
    links.new(coords.outputs["Object"], moved.inputs["Vector"])
    links.new(moved.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(noise.outputs["Fac"], edge.inputs[0])
    links.new(edge.outputs[0], strength.inputs[0])
    links.new(ramp.outputs["Color"], emission.inputs["Color"])
    links.new(strength.outputs[0], emission.inputs["Strength"])
    links.new(emission.outputs[0], nodes["Material Output"].inputs["Volume"])
    flame.data.materials[0] = m
    d = bpy.data.lights.new("fire glow", "POINT")
    d.color, d.energy = (1, .45, .1), 0
    glow = api.obj("fire glow", d, col, holder, (0, -.3, .1))

    def update(since):
        on = 0 <= since < 1.6
        flame.hide_render = flame.hide_viewport = not on
        glow.data.energy = 0
        if on:
            size = min(1.0, since * 4) * (1 - max(0, since - .8) / .8)
            holder.location = (at[0], at[1], at[2] + since * .55)
            holder.scale = (max(.05, size) * bulk,) * 3
            moved.inputs["Location"].default_value = (0, 0, -since * 2.2)
            strength.inputs[1].default_value = 5.5 * size
            glow.data.energy = 55 * size * (.8 + .2 * math.sin(since * 38))
    update(-1)
    return update


def swarm(shot, col, seed, count=28):
    """The toy gag: the thing in question keeps arriving until it is a heap."""
    props = shot.get("props") or []
    if not props:
        return None, []
    original = props[0][1]
    if original.get("large"):
        return None, []

    def copy(o, parent):
        n = o.copy()
        col.objects.link(n)
        n.parent = parent
        for child in o.children:
            copy(child, n)
        return n

    def show(o, on):
        o.hide_render = o.hide_viewport = not on
        for child in o.children:
            show(child, on)

    rng = random.Random(seed + 9)
    drops = []
    for k in range(count):
        o = copy(original, None)
        o.scale = tuple(v * rng.uniform(.4, .65) for v in original.scale)
        # Heaped to either side and behind, so the character's face stays clear.
        side = -1 if k % 2 else 1
        o.location = (side * rng.uniform(.38, 1.0), rng.uniform(-.55, .45), 3.0)
        o.rotation_euler = (rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(-3.1, 3.1))
        drops.append((o, k * .045, .05 + .17 * (k // 9) + rng.uniform(0, .08)))

    def update(sec):
        for o, delay, rest in drops:
            t = sec - delay
            show(o, t > 0)
            z = 3.0 - 4.9 * max(0, t) ** 2
            if z <= rest:
                z = rest + abs(math.sin(min(math.pi * 2, (t - ((3.0 - rest) / 4.9) ** .5) * 14))) * .06
            o.location.z = z
    update(-1)
    return update, [o for o, _, _ in drops]


def apply(shot, api):
    """Add the upgrades to one staged scene and hook their animation up."""
    s, col, spec = shot["scene"], shot["collection"], shot["spec"]
    outdoor = spec["location"] in ("street", "parking")
    index = int(spec.get("shot", 0))
    seed = index * 31 + len(spec.get("narration", ""))
    fps = max(1, s.render.fps)
    done = {"hard_surface": hard_surface(api, col)}
    if shot.get("world"):  # the full sets bring their own buildings
        done["architecture"], lane = "Procedural set built for this place", (0, 1.25, .02, .85)
    else:
        done["architecture"], lane = architecture(api, col, outdoor, seed)
    if outdoor:
        lane = (0, 1.25, .02, .85)
    if shot.get("world") and not outdoor:
        drive, cars = (lambda sec: None), []
    else:
        drive, cars = traffic(api, col, lane, seed)
        done["traffic"] = f"{len(cars)} cars keeping their distance"
    done["wet_ground"] = wet_ground(outdoor)
    # One big moment per video: the escalation scene, or the second scene if there is none.
    hero = shot["props"][0][1] if shot.get("props") else None
    wants = set(spec.get("fx") or []) if spec.get("climax") else set()
    if shot.get("gag"):  # the staging already does the crowding
        wants.discard("swarm")
    climax = bool(wants)
    lights = moving_lights(api, col, outdoor, cars, climax or spec.get("action") == "react")
    done["dynamic_lights"] = "Moving lights"
    smash, burn, shards, rain, heap = None, None, [], None, []
    # Each effect only happens when the line says so.
    if "break" in wants and hero:
        smash, shards = breakage(api, col, seed, hero)
        done["fracture"] = f"{len(shards)} pieces"
    if "fire" in wants:
        spot = hero["base_location"] if hero and "base_location" in hero.keys() else (.6, 0, .9)
        burn = fire(api, col, at=(spot[0] + (.32 if shot.get("world") else 0), spot[1] - .1, max(.95, spot[2] + .3)), bulk=.55 if shot.get("world") else 1.25)
        done["fire"] = "Volumetric flame burst"
    if "swarm" in wants:
        rain, heap = swarm(shot, col, seed)
        if rain:
            done["swarm"] = f"{len(heap)} copies piling up"
    moment = spec["frames"] * .4 / fps
    previous = shot.get("graphics_update")

    def update(i):
        if previous:
            previous(i)
        sec = i / fps
        drive(sec)
        lights(sec)
        if smash:
            smash(sec - moment)
        if burn:
            burn(sec - moment)
        if rain:
            rain(sec - moment - .5)
    shot["graphics_update"] = update
    if not outdoor:
        s.view_settings.exposure -= .22
    shot["moving"] = cars + shards + heap
    update(0)
    return done


def motion_blur(scene, fps):
    """Real shutter blur; needs the movement recorded as keyframes first."""
    if fps < FPS_FOR_BLUR:
        return False
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = min(.5, .5 * fps / 24)
    return True
