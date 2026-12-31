"""Films the same few frames in different ways on this PC's graphics card and writes down how long each takes.
Run by Speed-Test.bat. Outside Blender it finds Blender and starts it; inside, it does the filming. Sends nothing anywhere."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "worker" / "speed"
SAMPLE = {"frames": 60, "shot": 0}


def outside():
    import shutil
    import subprocess
    extra = json.loads((ROOT / "worker-config.json").read_text(encoding="utf-8-sig")).get("path", [])
    os.environ["PATH"] = os.pathsep.join([*extra, os.environ.get("PATH", "")])
    OUT.mkdir(parents=True, exist_ok=True)
    plans = sorted(ROOT.glob("data/worker/job-*/.episode-work-*/render.json"), key=lambda p: p.stat().st_mtime)
    if not plans:
        raise SystemExit("There is no film to test with yet.")
    subprocess.run([shutil.which("blender"), "-b", "--disable-autoexec", "--factory-startup", "--python", str(Path(__file__)), "--", str(plans[-1]), *sys.argv[1:]], check=False)


def inside(plan, only):
    sys.path[:0] = [str(ROOT / "studio"), str(ROOT)]
    import bpy
    import poly_scene as ps
    job = json.loads(Path(plan).read_text(encoding="utf8"))
    spec = job["scenes"][0]
    rows = []

    def memory():
        """What the card's memory is holding, from NVIDIA's own tool."""
        import subprocess
        try:
            used = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader"], capture_output=True, text=True, timeout=10).stdout.strip()
            return used
        except Exception as exc:
            return repr(exc)[:80]

    def note(row):
        rows.append(row)
        print(row, flush=True)
        (OUT / "result.json").write_text(json.dumps(rows, indent=1), encoding="utf8")
    try:
        import gpu
        gpu.init() if hasattr(gpu, "init") else None
        note({"card": gpu.platform.renderer_get(), "backend": gpu.platform.backend_type_get(), "blender": bpy.app.version_string, "cores": os.cpu_count(), "memory before": memory()})
    except Exception as exc:
        note({"card": f"unknown ({exc})", "blender": bpy.app.version_string, "cores": os.cpu_count()})

    def samples(n):
        return lambda s, shot: setattr(s.eevee, "taa_render_samples", n)

    def blur_off(s, shot):
        shot["blur"] = False
        s.render.use_motion_blur = False

    def rays_off(s, shot):
        s.eevee.use_raytracing = False
        s.eevee.use_fast_gi = False

    def rays_small(s, shot):
        s.eevee.ray_tracing_options.resolution_scale = "4"
        s.eevee.fast_gi_resolution = "4"

    def haze_off(s, shot):
        for o in list(bpy.data.objects):
            if "haze" in o.name.lower() or "atmosphere" in o.name.lower():
                o.hide_render = True

    def jitter_off(s, shot):
        for lamp in bpy.data.lights:
            lamp.use_shadow_jitter = False

    def keep(s, shot):
        s.render.use_persistent_data = True

    def graphics_card_finish(s, shot):
        s.render.compositor_device = "GPU"

    def clean(s, shot):
        s.render.compositor_device = "GPU"
        if hasattr(s.render, "compositor_denoise_device"):
            s.render.compositor_denoise_device = "GPU"
        tree = s.compositing_node_group
        layers = next(n for n in tree.nodes if n.bl_idname == "CompositorNodeRLayers")
        node = tree.nodes.new("CompositorNodeDenoise")
        for link in [k for k in tree.links if k.from_node == layers]:
            to = link.to_socket
            tree.links.remove(link)
            tree.links.new(node.outputs[0], to)
        tree.links.new(layers.outputs["Image"], node.inputs["Image"])

    def small(s, shot):
        s.render.resolution_percentage = 67

    def one_ray(s, shot):
        s.eevee.shadow_ray_count = 1

    def fewer_steps(s, shot):
        s.eevee.shadow_step_count = 3

    def lamps(s, shot):
        for o in list(bpy.data.objects):
            if o.type == "LIGHT" and o.data.energy < 1.5 and o.data.type != "SUN":
                o.hide_render = True

    def one_shadow(s, shot):
        """Only the strongest lights throw shadows; the rest just fill."""
        on = sorted((o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type != "SUN"), key=lambda o: -o.data.energy)
        for o in on[2:]:
            o.data.use_shadow = False

    base = [keep, clean, rays_small]
    ways = {"12 passes": [*base, samples(12)], "one ray": [*base, samples(12), one_ray], "one ray 24": [*base, samples(24), one_ray], "one ray, fewer steps": [*base, samples(12), one_ray, fewer_steps],
            "one ray, lamps": [*base, samples(12), one_ray, lamps], "two lights throw shadows": [*base, samples(12), one_ray, lamps, one_shadow],
            "two lights, no haze": [*base, samples(12), one_ray, lamps, one_shadow, haze_off], "two lights, no haze, 20": [*base, samples(20), one_ray, lamps, one_shadow, haze_off],
            "two lights, no haze, no blur": [*base, samples(12), one_ray, lamps, one_shadow, haze_off, blur_off], "two lights 720": [*base, samples(12), one_ray, lamps, one_shadow, small]}
    w, h = job["width"], job["height"]
    if os.getenv("SPEED_SMALL"):
        w, h = 180, 320
    pick = [int(spec["frames"] * p) for p in (.25, .6)]
    for name, changes in ways.items():
        if only and name not in only:
            continue
        try:
            t = time.time()
            shot = ps.setup(spec, w, h, job["threads"], job.get("filmcraft", "0"), job["sample_fps"], job.get("graphics", "0"))
            built = time.time() - t
            t = time.time()
            for i in range(spec["frames"]):
                ps.pose_frame(shot, i, record_keys=True)
            posed = time.time() - t
            scene = shot["scene"]
            for change in changes:
                change(scene, shot)
            took, moving = [], []
            for a in pick:
                for i in range(a, a + 3):
                    t = time.time()
                    ps.pose_frame(shot, i)
                    moving.append(time.time() - t)
                    scene.render.filepath = str(OUT / f"{name.replace(' ', '-').replace(',', '')}-{i}.png")
                    t = time.time()
                    bpy.ops.render.render(write_still=True)
                    took.append(round(time.time() - t, 2))
            note({"way": name, "seconds a frame": round(sum(sorted(took)[:4]) / 4, 2), "each": took, "move": round(sum(moving) / len(moving), 3), "memory": memory(), "build": round(built, 1), "pose all": round(posed, 1)})
        except Exception as exc:
            note({"way": name, "error": repr(exc)[:300]})
    note({"done": True})


if __name__ == "__main__":
    if "bpy" in sys.modules or "--python" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1:]
        inside(rest[0], rest[1:])
    else:
        outside()
