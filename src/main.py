"""Build the city, animate the walking camera and render frames with Cycles.

python src/main.py frames=1-390 res=2560x1440 spp=72
"""

import os as _os

ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
BUILD = _os.path.join(ROOT, "build")
_os.makedirs(BUILD, exist_ok=True)
import sys, time, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
T0 = time.time()
from util import *

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
sc.render.fps = 30
sc.frame_start = 1
sc.frame_end = 390
import city
from city import SUN, EL, AZ

SUNE = float(A.get("sun", "8."))
SKY = float(A.get("sky", ".13"))
CLS = float(A.get("cls", "9.5"))
MIST = 900.0


def world():
    w = bpy.data.worlds.new("W")
    sc.world = w
    s = Sh("", world=w)
    sk = s.n(
        "TexSky",
        dict(
            sky_type="MULTIPLE_SCATTERING",
            sun_disc=False,
            sun_elevation=math.radians(EL),
            sun_rotation=math.radians(AZ),
            altitude=200.0,
            air_density=1.0,
            aerosol_density=0.9,
            ozone_density=1.5,
        ),
    )
    col = s.V("SCALE", sk, sc=SKY)
    d = s.n("TexCoord", None, 0)
    if os.path.exists(BUILD + "/cl_lo.exr") and A.get("clouds", "1") == "1":
        a, b = bpy.data.images.load(BUILD + "/cl_lo.exr"), bpy.data.images.load(
            BUILD + "/cl_hi.exr"
        )
        for im in (a, b):
            im.colorspace_settings.name = "Non-Color"
        tx = s.n("TexEnvironment", {"image": a}, 0, Vector=d)
        q = s.xyz(s.V("NORMALIZE", d))
        cu = s.mr(s.M("ARCTAN2", q[0], q[1]), -math.radians(60), math.radians(60))
        cv = s.mr(s.M("ARCSINE", q[2]), 0.0, math.radians(48.0))
        hi = s.n(
            "TexImage",
            {"image": b, "interpolation": "Cubic", "extension": "EXTEND"},
            0,
            Vector=s.n("CombineXYZ", None, 0, _0=cu, _1=cv),
        )
        ins = s.M(
            "MULTIPLY",
            s.M("MULTIPLY", s.mr(cu, 0.0, 0.02), s.mr(cu, 1.0, 0.98)),
            s.mr(cv, 1.0, 0.96),
        )
        c = s.n("SeparateColor", None, None, Color=s.mix(ins, tx, hi))
        lit = s.V(
            "ADD",
            s.V("SCALE", tuple(x * CLS for x in (1.0, 0.80, 0.56)), sc=c.outputs[0]),
            s.V(
                "SCALE",
                tuple(x * SKY * float(A.get("cla", "7.")) for x in (0.62, 0.70, 0.86)),
                sc=c.outputs[1],
            ),
        )
        col = s.V("ADD", s.V("SCALE", col, sc=s.M("SUBTRACT", 1.0, c.outputs[2])), lit)
    s.done(s.n("Background", None, 0, Color=col, Strength=1.0))
    w.cycles.sampling_method = "MANUAL"
    w.cycles.sample_map_resolution = 1024
    w.mist_settings.start = 0
    w.mist_settings.depth = MIST
    w.mist_settings.falloff = "LINEAR"
    L = bpy.data.lights.new("Sun", "SUN")
    L.energy = SUNE
    L.color = (1.0, 0.79, 0.55)
    L.angle = math.radians(0.53)
    o = bpy.data.objects.new("Sun", L)
    sc.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = SUN.to_track_quat("Z", "Y")


FS = 1.86
V = 1.38
LOOK = [
    (0, 2.0, 5.0),
    (2.2, 5.0, 5.5),
    (4.5, 3.0, 7.0),
    (6.5, -2.0, 6.5),
    (8.5, -4.0, 8.0),
    (10.5, -7.0, 8.0),
    (13.5, -8.5, 8.3),
]


def spl(t, k):
    X = np.array([l[0] for l in LOOK])
    Y = np.array([l[k] for l in LOOK])
    i = np.clip(np.searchsorted(X, t) - 1, 0, len(X) - 2)
    m = np.gradient(Y, X)
    h = X[i + 1] - X[i]
    u = (t - X[i]) / h
    return (
        (2 * u**3 - 3 * u**2 + 1) * Y[i]
        + (u**3 - 2 * u**2 + u) * h * m[i]
        + (-2 * u**3 + 3 * u**2) * Y[i + 1]
        + (u**3 - u**2) * h * m[i + 1]
    )


def campose(t):
    ph = 2 * pi * FS * t
    n = (
        lambda s, f: sum(
            math.sin(2 * pi * f * k * t + s * (k * 1.7 + 1)) / k for k in (1, 1.618, 2.4)
        )
        / 2
    )
    x = 0.45 - 0.45 * (t / 13) + 0.10 * math.sin(t * 0.45) + 0.015 * math.sin(ph / 2)
    y = 0.0 + V * t + 0.012 * math.sin(ph + 0.8)
    z = 1.66 - 0.017 * math.cos(ph - 0.5) - 0.005 * math.cos(2 * ph)
    yaw = spl(t, 1) + 0.32 * math.sin(ph / 2 + 0.6) + 0.55 * n(2, 0.23)
    pit = spl(t, 2) + 0.24 * math.sin(ph + 0.9) + 0.10 * math.sin(2 * ph + 0.3) + 0.35 * n(5, 0.27)
    rol = 0.34 * math.sin(ph / 2 + 0.1) + 0.22 * n(9, 0.31)
    z += float(city.roadz(np.array([x]), np.array([y]))[0]) * 0.5
    r = math.radians
    return (
        Matrix.Translation((x, y, z))
        @ Matrix.Rotation(-r(yaw), 4, "Z")
        @ Matrix.Rotation(r(90 + pit), 4, "X")
        @ Matrix.Rotation(r(rol), 4, "Z")
    )


pi = math.pi
LENS = float(A.get("lens", "25"))


def camera():
    c = bpy.data.cameras.new("C")
    c.lens = LENS
    c.sensor_width = 36
    c.clip_start = 0.05
    c.clip_end = 20000
    o = bpy.data.objects.new("C", c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.rotation_mode = "QUATERNION"
    pq = None
    for f in range(-1, 394):
        M = campose((f - 1) / 30)
        o.location = M.translation
        q = M.to_quaternion()
        if pq and pq.dot(q) < 0:
            q.negate()
        pq = q
        o.rotation_quaternion = q
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)


def cfg(w, h, spp):
    r = sc.render
    r.engine = "CYCLES"
    c = sc.cycles
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "OPTIX"
        p.get_devices()
        for d in p.devices:
            d.use = d.type == "OPTIX"
        c.device = "GPU"
    except Exception as e:
        print("CPU", e)
    r.resolution_x = w
    r.resolution_y = h
    r.resolution_percentage = 100
    c.samples = spp
    c.use_adaptive_sampling = True
    c.adaptive_threshold = float(A.get("thr", ".015"))
    c.adaptive_min_samples = 24
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "ACCURATE"
    c.max_bounces = 7
    c.diffuse_bounces = 3
    c.glossy_bounces = 3
    c.transmission_bounces = 4
    c.transparent_max_bounces = 12
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 5.0
    c.blur_glossy = 0.6
    c.use_light_tree = True
    c.volume_bounces = 1
    c.volume_biased = True
    c.volume_step_rate = 1.5
    c.volume_max_steps = 128
    r.use_persistent_data = True
    c.filter_width = 1.5
    c.use_animated_seed = True
    r.use_motion_blur = A.get("mb", "1") == "1"
    r.motion_blur_shutter = 0.38
    vl = bpy.context.view_layer
    vl.use_pass_mist = True
    s = r.image_settings
    try:
        s.media_type = "MULTI_LAYER_IMAGE"
    except Exception as e:
        print("mt", e)
    s.file_format = "OPEN_EXR_MULTILAYER"
    s.color_depth = "16"
    s.exr_codec = "DWAA"


city.build()
print("T city", time.time() - T0)
world()
camera()
w, h = [int(x) for x in A.get("res", "1280x720").split("x")]
cfg(w, h, int(A.get("spp", "64")))
out = A.get("out", BUILD + "/frames")
os.makedirs(out, exist_ok=True)
if A.get("spin"):
    bpy.ops.wm.save_as_mainfile(filepath=A["spin"])
fr = []
for p in A.get("frames", "1").split(","):
    if "-" in p:
        a, b = p.split("-")
        st = 1
        b, st = (b.split(":") + ["1"])[:2]
        fr += list(range(int(a), int(b) + 1, int(st)))
    else:
        fr.append(int(p))
for f in fr:
    fn = "%s/f%04d%s" % (out, f, A.get("tag", ""))
    if os.path.exists(fn + ".exr") and A.get("skip"):
        continue
    t = time.time()
    sc.frame_set(f)
    t2 = time.time()
    co = sc.camera
    if "pos" in A:
        v = [float(x) for x in A["pos"].split(",")]
        co.animation_data_clear()
        co.location = v[:3]
        co.rotation_quaternion = (
            Matrix.Rotation(-math.radians(v[3]), 4, "Z")
            @ Matrix.Rotation(math.radians(90 + v[4]), 4, "X")
        ).to_quaternion()
        co.data.lens = v[5] if len(v) > 5 else LENS
    bpy.context.view_layer.update()
    R = co.matrix_world.to_3x3()
    json.dump(
        dict(
            cam=[list(R.col[0]), list(R.col[1]), list(-R.col[2])],
            fx=co.data.lens / 36.0,
            sun=list(SUN),
            mist=MIST,
        ),
        open(fn + ".json", "w"),
    )
    sc.render.filepath = fn + ".tmp.exr"
    bpy.ops.render.render(write_still=True)
    os.rename(fn + ".tmp.exr", fn + ".exr")
    print("FRAME", f, "set %.2f render %.2f" % (t2 - t, time.time() - t2), flush=True)
