from util import *

MAT = {}


def fin(name, s, sh):
    m = s.done(sh)
    m.name = name
    MAT[name] = m
    try:
        m.cycles.emission_sampling = "NONE"
    except Exception as e:
        print("es", e)
    return m


def wuv(s):
    g = s.n("NewGeometry", None, None)
    P = g.outputs["Position"]
    p = s.xyz(P)
    n = s.xyz(g.outputs["True Normal"])
    fx = s.M("GREATER_THAN", s.M("ABSOLUTE", n[0]), 0.6)
    fz = s.M("GREATER_THAN", s.M("ABSOLUTE", n[2]), 0.75)
    u = s.mixf(fz, s.mixf(fx, p[0], p[1]), p[0])
    v = s.mixf(fz, p[2], p[1])
    return s.n("CombineXYZ", None, 0, _0=u, _1=v), P, p[2]


def ao(s, d=0.4, n=3):
    return s.n("AmbientOcclusion", {"samples": n}, 1, Distance=d)


def mul(s, c, f, lo, hi, a=0.3, b=0.7):
    return s.mix(1.0, c, s.ramp(f, [(a, lo), (b, hi)]), "MULTIPLY")


def streaks(s, P, big, amt):  # vertical rain/soot streaks
    st = s.noise(s.mapv(P, (2.6, 2.6, 0.13)), 1.0, 5, 0.65)
    return s.M(
        "MULTIPLY", s.M("MULTIPLY", s.mr(st, 0.47, 0.72), s.mr(big, 0.35, 0.62, 0.25, 1.0)), amt
    )


def stone(
    name,
    c1,
    c2,
    bw=0.9,
    bh=0.4,
    mort=0.006,
    dirtc=(0.05, 0.042, 0.034),
    streak=0.6,
    bmp=0.55,
    rough=0.78,
    mc=None,
    low=1.0,
    wob=0.02,
    aod=0.5,
):
    s = Sh(name)
    uv, P, z = wuv(s)
    w = s.V("SCALE", s.V("SUBTRACT", s.noise(P, 2.3, 2, out=1), (0.5, 0.5, 0.5)), sc=wob)
    br = s.n(
        "TexBrick",
        {"offset": 0.5},
        None,
        Vector=s.V("ADD", uv, w),
        Color1=(0, 0, 0),
        Color2=(1, 1, 1),
        Mortar=(0.5, 0.5, 0.5),
        Scale=1.0,
        Mortar_Size=mort,
        Mortar_Smooth=0.25,
        Bias=0.0,
        Brick_Width=bw,
        Row_Height=bh,
    )
    rd = s.n("SeparateColor", None, 0, Color=br.outputs["Color"])
    mo = br.outputs[1]
    big = s.noise(P, 0.3, 5, 0.6)
    med = s.noise(P, 3.6, 6, 0.65)
    fn = s.noise(P, 45, 4, 0.72)
    col = s.mix(s.M("ADD", s.M("MULTIPLY", rd, 0.62), s.M("MULTIPLY", med, 0.38)), c1, c2)
    col = mul(s, col, fn, 0.62, 1.22)
    col = mul(s, col, big, 0.68, 1.18, 0.32, 0.68)
    if mc:
        col = s.mix(mo, col, mc)
    col = s.mix(streaks(s, P, big, streak), col, dirtc)
    a = ao(s, aod)
    d = s.M("MULTIPLY", s.mr(a, 0.92, 0.25), s.mr(med, 0.25, 0.65, 0.45, 1.0))
    col = s.mix(s.M("MULTIPLY", d, 0.82), col, dirtc)
    lo = s.M("MULTIPLY", s.mr(z, 0.0, 1.6, 1.0, 0.0), s.mr(med, 0.3, 0.6, 0.35, 1.0))
    col = s.mix(s.M("MULTIPLY", lo, 0.62 * low), col, (0.038, 0.037, 0.028))
    h = s.M(
        "ADD",
        s.M("MULTIPLY", mo, -1.1),
        s.M(
            "ADD",
            s.M("MULTIPLY", fn, 0.28),
            s.M("ADD", s.M("MULTIPLY", med, 0.55), s.M("MULTIPLY", rd, 0.35)),
        ),
    )
    return fin(
        name, s, s.pbr(col, s.mr(fn, 0.2, 0.8, rough - 0.12, rough + 0.12), s.bump(h, bmp, 0.02))
    )


def paint(name, c, rough=0.36, wear=0.5, under=(0.16, 0.10, 0.06), obj=False, spec=0.5, flake=0.62):
    s = Sh(name)
    P = s.obj() if obj else s.pos()
    g = s.noise(s.mapv(P, (34, 34, 2.2)), 1.0, 4, 0.6)
    n = s.noise(P, 2.2, 5, 0.6)
    f = s.noise(P, 17, 5, 0.7)
    col = mul(
        s,
        (
            s.n("RGB", None, 0)
            if False
            else s.mix(g, tuple(x * 0.82 for x in c), tuple(min(x * 1.12, 1) for x in c))
        ),
        n,
        0.72,
        1.15,
    )
    a = ao(s, 0.12)
    col = s.mix(s.M("MULTIPLY", s.mr(a, 0.85, 0.3), 0.75), col, (0.02, 0.017, 0.013))
    ch = s.M("MULTIPLY", s.mr(f, flake, flake + 0.03), s.mr(n, 0.48, 0.6))
    ch = s.M("MULTIPLY", ch, wear)
    col = s.mix(ch, col, under)
    col = s.mix(
        s.M("MULTIPLY", s.mr(s.noise(P, 0.9, 4), 0.45, 0.75), 0.22), col, (0.25, 0.22, 0.18)
    )
    h = s.M("SUBTRACT", s.M("MULTIPLY", g, 0.35), ch)
    return fin(
        name,
        s,
        s.pbr(
            col,
            s.mixf(ch, s.mr(n, 0.3, 0.7, rough - 0.1, rough + 0.16), 0.8),
            s.bump(h, 0.35, 0.006),
            Specular_IOR_Level=spec,
        ),
    )


def metal(
    name,
    c,
    dark,
    rough=0.26,
    polish=0.45,
    pat=0.0,
    patc=(0.17, 0.37, 0.31),
    obj=True,
    bmp=0.12,
    sc=1.0,
):
    s = Sh(name)
    P = s.obj() if obj else s.pos()
    r = s.rnd()
    P = s.V(
        "ADD",
        P,
        s.n(
            "CombineXYZ", None, 0, _0=s.M("MULTIPLY", r, 17.0), _1=s.M("MULTIPLY", r, -9.0), _2=0.0
        ),
    )
    n1 = s.noise(P, 1.6 * sc, 5, 0.6)
    n2 = s.noise(P, 12 * sc, 6, 0.66)
    n3 = s.noise(P, 130 * sc, 2)
    st = s.noise(s.mapv(P, (9 * sc, 9 * sc, 0.5 * sc)), 1.0, 4, 0.6)
    ca = s.mr(ao(s, 0.14), 0.9, 0.25)
    t = s.M(
        "SUBTRACT",
        s.M(
            "ADD",
            s.M(
                "ADD",
                s.M("MULTIPLY", s.mr(n1, 0.3, 0.7), 0.75),
                s.M("MULTIPLY", s.mr(n2, 0.35, 0.7), 0.45),
            ),
            s.M("MULTIPLY", ca, 1.1),
        ),
        polish,
        clamp=True,
    )
    col = s.mix(t, c, dark)
    pf = s.M(
        "MULTIPLY",
        s.mr(
            s.M(
                "ADD",
                s.M("MULTIPLY", ca, 0.65),
                s.M("ADD", s.M("MULTIPLY", st, 0.55), s.M("MULTIPLY", n2, 0.35)),
            ),
            0.62,
            0.82,
        ),
        pat,
    )
    col = s.mix(pf, col, s.mix(n2, tuple(x * 0.55 for x in patc), tuple(x * 1.25 for x in patc)))
    ro = s.M(
        "ADD",
        s.M("ADD", s.mr(n2, 0.3, 0.7, rough - 0.08, rough + 0.1), s.M("MULTIPLY", t, 0.24)),
        s.M("MULTIPLY", pf, 0.4),
        clamp=True,
    )
    return fin(
        name,
        s,
        s.pbr(
            col,
            ro,
            s.bump(s.M("ADD", n2, s.M("MULTIPLY", n3, 0.25)), bmp, 0.006),
            Metallic=s.M("SUBTRACT", 1.0, pf),
        ),
    )


def glass(name, tint=(0.80, 0.86, 0.84), wav=0.25, add=0.03):
    s = Sh(name)
    P = s.pos()
    b = s.bump(s.noise(P, 1.7, 2), wav, 0.03)
    fr = s.M("ADD", s.n("Fresnel", None, 0, IOR=1.52, Normal=b), add, clamp=True)
    dirt = s.mr(s.noise(P, 3.0, 5, 0.65), 0.45, 0.8, 0.0, 0.16)
    tr = s.mixs(
        dirt,
        s.n("BsdfTransparent", None, 0, Color=(1, 1, 1)),
        s.n("BsdfDiffuse", None, 0, Color=(0.3, 0.28, 0.24)),
    )
    if min(tint) < 0.7:
        tr = s.mixs(0.45, tr, s.n("BsdfTranslucent", None, 0, Color=tint))
    return fin(
        name,
        s,
        s.mixs(fr, tr, s.n("BsdfAnisotropic", None, 0, Color=(1, 1, 1), Roughness=0.015, Normal=b)),
    )


def emit(name, c, st, fres=False):
    s = Sh(name)
    return fin(name, s, s.n("Emission", None, 0, Color=c, Strength=st))


def aether(name, c=(0.10, 0.85, 0.80), st=6.0, flow=None, sc=3.0):
    """luminous fluid in glass : flowing 4D noise"""
    s = Sh(name)
    P = s.obj()
    tm = s.n("Value", None, None)
    dr = tm.outputs[0].driver_add("default_value").driver
    dr.expression = "frame/30"
    t = tm.outputs[0]
    q = P if flow is None else s.V("ADD", P, s.V("SCALE", flow, sc=t))
    n = s.noise(q, sc, 4, 0.6, dist=0.8, w=s.M("MULTIPLY", t, 0.5))
    e = s.mr(n, 0.35, 0.68, 0.15, 1.0)
    lw = s.n("LayerWeight", None, 1, Blend=0.35)
    core = s.M("SUBTRACT", 1.0, lw)
    em = s.n(
        "Emission",
        None,
        0,
        Color=s.mix(s.M("MULTIPLY", e, core), c, tuple(min(1, x * 0.55 + 0.5) for x in c)),
        Strength=s.M("MULTIPLY", s.M("MULTIPLY", e, s.M("ADD", core, 0.15)), st),
    )
    gl = s.n("BsdfAnisotropic", None, 0, Color=(1, 1, 1), Roughness=0.03)
    fr = s.n("Fresnel", None, 0, IOR=1.45)
    return fin(name, s, s.add(em, s.mixs(fr, s.n("BsdfTransparent", None, 0, Color=(1, 1, 1)), gl)))


def crystal(name, c=(0.08, 0.75, 0.85), st=3.0):
    s = Sh(name)
    P = s.obj()
    n = s.noise(P, 2.4, 4, 0.6, dist=1.2)
    v = s.voro(P, 3.2, "DISTANCE_TO_EDGE")
    lw = s.n("LayerWeight", None, 1, Blend=0.5)
    e = s.M("ADD", s.mr(n, 0.4, 0.7, 0.1, 1.0), s.mr(v, 0.0, 0.06, 0.8, 0.0))
    b = s.pbr(
        c,
        0.08,
        None,
        Emission_Color=c,
        Emission_Strength=s.M("MULTIPLY", s.M("ADD", e, s.M("MULTIPLY", lw, 1.2)), st),
        Transmission_Weight=0.6,
        IOR=1.6,
    )
    return fin(name, s, b)


def cobble():
    s = Sh("cobble")
    P = s.pos()
    r = s.attr("cr", 2)
    e = s.attr("edge", 2)
    col = s.ramp(
        r,
        [
            (0, (0.095, 0.088, 0.082)),
            (0.25, (0.16, 0.145, 0.13)),
            (0.45, (0.21, 0.18, 0.15)),
            (0.6, (0.13, 0.135, 0.145)),
            (0.75, (0.18, 0.16, 0.145)),
            (0.9, (0.25, 0.21, 0.17)),
            (1, (0.11, 0.10, 0.10)),
        ],
    )
    sp = s.noise(P, 170, 3, 0.75)
    m = s.noise(P, 26, 5, 0.7)
    big = s.noise(P, 0.55, 4, 0.6)
    col = mul(s, col, sp, 0.45, 1.6, 0.34, 0.66)
    col = mul(s, col, m, 0.6, 1.35)
    col = s.mix(s.M("MULTIPLY", s.mr(e, 0.35, 1.0), 0.85), col, (0.028, 0.024, 0.019))
    wet = s.mr(s.M("ADD", big, s.M("MULTIPLY", s.attr("low", 2), 0.35)), 0.40, 0.60, 0.25, 1.0)
    col = s.mix(s.M("MULTIPLY", wet, 0.55), col, (0.02, 0.018, 0.016))
    h = s.M("ADD", s.M("MULTIPLY", m, 0.8), s.M("MULTIPLY", sp, 0.22))
    b = s.bump(h, 0.55, 0.006)
    return fin(
        "cobble",
        s,
        s.pbr(
            col,
            s.mixf(wet, s.mr(m, 0.3, 0.7, 0.5, 0.72), s.mr(m, 0.3, 0.7, 0.16, 0.36)),
            b,
            Coat_Weight=s.M("MULTIPLY", wet, 0.55),
            Coat_Roughness=0.09,
            Coat_IOR=1.33,
            Coat_Normal=s.bump(m, 0.2, 0.004),
        ),
    )


def soil():
    s = Sh("soil")
    P = s.pos()
    n = s.noise(P, 9, 6, 0.7)
    f = s.noise(P, 90, 4, 0.7)
    moss = s.mr(s.noise(P, 0.9, 4), 0.52, 0.66)
    col = s.mix(n, (0.02, 0.017, 0.013), (0.055, 0.045, 0.034))
    col = s.mix(s.M("MULTIPLY", moss, 0.6), col, (0.03, 0.042, 0.014))
    return fin(
        "soil", s, s.pbr(col, 0.75, s.bump(s.M("ADD", n, s.M("MULTIPLY", f, 0.5)), 0.8, 0.012))
    )


def flag():
    s = Sh("flag")
    P = s.pos()
    r = s.attr("cr", 2)
    col = s.ramp(
        r,
        [
            (0, (0.20, 0.185, 0.165)),
            (0.4, (0.27, 0.245, 0.21)),
            (0.7, (0.225, 0.215, 0.205)),
            (1, (0.32, 0.285, 0.24)),
        ],
    )
    n = s.noise(P, 4.5, 6, 0.66)
    f = s.noise(P, 75, 4, 0.72)
    big = s.noise(P, 0.7, 4)
    sm = s.noise(P, 18, 4, 0.7)
    col = mul(s, col, f, 0.65, 1.3)
    col = mul(s, col, n, 0.62, 1.2)
    wet = s.mr(big, 0.47, 0.60)
    col = s.mix(s.M("MULTIPLY", wet, 0.5), col, (0.035, 0.031, 0.027))
    a = ao(s, 0.1)
    col = s.mix(s.M("MULTIPLY", s.mr(a, 0.9, 0.4), 0.8), col, (0.025, 0.022, 0.016))
    col = s.mix(s.mr(s.voro(P, 9.0), 0.04, 0.02, 0.0, 0.25), col, (0.06, 0.055, 0.05))
    return fin(
        "flag",
        s,
        s.pbr(
            col,
            s.mixf(wet, s.mr(sm, 0.3, 0.7, 0.6, 0.82), s.mr(sm, 0.3, 0.7, 0.2, 0.42)),
            s.bump(s.M("ADD", n, s.M("MULTIPLY", f, 0.35)), 0.4, 0.008),
        ),
    )


def water():
    s = Sh("water")
    P = s.pos()
    b = s.bump(s.noise(P, 7.0, 3, 0.5), 0.025, 0.02)
    fr = s.n("Fresnel", None, 0, IOR=1.33, Normal=b)
    return fin(
        "water",
        s,
        s.mixs(
            fr,
            s.n("BsdfTransparent", None, 0, Color=(1, 1, 1)),
            s.n("BsdfAnisotropic", None, 0, Color=(1, 1, 1), Roughness=0.01, Normal=b),
        ),
    )


def slate():
    s = Sh("slate")
    P = s.pos()
    uv, _, z = wuv(s)
    p = s.xyz(P)
    g = s.xyz(s.n("NewGeometry", None, "True Normal"))
    br = s.n(
        "TexBrick",
        {"offset": 0.5},
        None,
        Vector=uv,
        Color1=(0, 0, 0),
        Color2=(1, 1, 1),
        Mortar=(0, 0, 0),
        Scale=1.0,
        Mortar_Size=0.008,
        Mortar_Smooth=0.1,
        Brick_Width=0.26,
        Row_Height=0.19,
    )
    rd = s.n("SeparateColor", None, 0, Color=br.outputs["Color"])
    n = s.noise(P, 0.5, 5, 0.6)
    f = s.noise(P, 22, 4, 0.7)
    col = s.ramp(
        rd,
        [
            (0, (0.055, 0.06, 0.075)),
            (0.5, (0.085, 0.088, 0.10)),
            (0.8, (0.11, 0.10, 0.105)),
            (1, (0.075, 0.085, 0.09)),
        ],
    )
    col = mul(s, col, f, 0.7, 1.25)
    col = s.mix(s.mr(n, 0.5, 0.7, 0, 0.5), col, (0.10, 0.115, 0.07))
    row = s.M("FRACT", s.M("DIVIDE", p[2], 0.19))
    h = s.M(
        "ADD",
        s.M("MULTIPLY", br.outputs[1], -1.0),
        s.M("ADD", s.M("MULTIPLY", row, -0.8), s.M("MULTIPLY", rd, 0.4)),
    )
    return fin("slate", s, s.pbr(col, s.mr(f, 0.3, 0.7, 0.4, 0.65), s.bump(h, 0.7, 0.02)))


def patina(name="patina", a=(0.20, 0.42, 0.36), b=(0.09, 0.22, 0.19)):
    s = Sh(name)
    P = s.pos()
    n = s.noise(P, 1.2, 6, 0.65)
    st = s.noise(s.mapv(P, (3, 3, 0.2)), 1.0, 5, 0.65)
    f = s.noise(P, 22, 4, 0.7)
    col = s.mix(s.mr(st, 0.35, 0.65), b, a)
    col = mul(s, col, f, 0.75, 1.2)
    br = s.mr(s.M("ADD", n, s.M("MULTIPLY", ao(s, 0.3), 0.25)), 0.78, 0.9)
    col = s.mix(s.M("MULTIPLY", br, 0.7), col, (0.16, 0.09, 0.045))
    return fin(
        name,
        s,
        s.pbr(
            col,
            0.55,
            s.bump(s.M("ADD", n, s.M("MULTIPLY", f, 0.3)), 0.25, 0.02),
            Metallic=s.M("MULTIPLY", br, 0.7),
        ),
    )


def room():
    s = Sh("room")
    O = s.obj()
    P = s.pos()
    r = s.rnd()
    p = s.xyz(O)
    lit = s.mr(r, 0.56, 0.6)
    v = s.n(
        "TexBrick",
        {"offset": 0.37},
        None,
        Vector=s.n("CombineXYZ", None, 0, _0=s.M("ADD", p[0], s.M("MULTIPLY", r, 7.0)), _1=p[2]),
        Color1=(0.05, 0.04, 0.03),
        Color2=(0.8, 0.55, 0.3),
        Mortar=(0.02, 0.02, 0.02),
        Scale=2.2,
        Mortar_Size=0.03,
        Brick_Width=0.45,
        Row_Height=0.6,
    )
    g = s.M("ADD", 0.35, s.M("MULTIPLY", s.mr(p[2], 0.0, 2.2), 0.9))
    em = s.n(
        "Emission",
        None,
        0,
        Color=s.mix(0.55, (1.0, 0.60, 0.26), v.outputs[0], "MULTIPLY"),
        Strength=s.M("MULTIPLY", s.M("MULTIPLY", g, lit), 1.5),
    )
    return fin("room", s, s.add(em, s.n("BsdfDiffuse", None, 0, Color=(0.07, 0.06, 0.05))))


def curtain():
    s = Sh("curtain")
    P = s.pos()
    r = s.rnd()
    c = s.ramp(
        r,
        [
            (0, (0.62, 0.58, 0.50)),
            (0.3, (0.35, 0.07, 0.06)),
            (0.5, (0.66, 0.60, 0.50)),
            (0.65, (0.08, 0.16, 0.15)),
            (0.8, (0.55, 0.46, 0.33)),
            (1, (0.2, 0.09, 0.12)),
        ],
        "CONSTANT",
    )
    return fin(
        "curtain",
        s,
        s.add(
            s.n("BsdfDiffuse", None, 0, Color=c),
            s.n("BsdfTranslucent", None, 0, Color=s.mix(0.7, c, (0, 0, 0))),
        ),
    )


def cloth(name, c1, c2=None, stripe=0.0, tr=0.45, obj=True):
    s = Sh(name)
    O = s.obj() if obj else s.pos()
    p = s.xyz(O)
    n = s.noise(O, 2.2, 5, 0.6)
    w = s.noise(O, 160, 2)
    col = (
        c1
        if not stripe
        else s.mix(s.M("GREATER_THAN", s.M("FRACT", s.M("DIVIDE", p[0], stripe)), 0.5), c1, c2)
    )
    col = s.mix(s.mr(n, 0.4, 0.8, 0, 0.5), col, (0.16, 0.13, 0.10), "MULTIPLY")
    b = s.bump(
        s.M(
            "ADD",
            s.noise(s.mapv(O, (7.0, 7.0, 2.2)), 1.0, 4, 0.6, dist=0.6),
            s.M("MULTIPLY", w, 0.06),
        ),
        0.55,
        0.035,
    )
    col = s.mix(s.mr(s.noise(O, 0.9, 4), 0.45, 0.75, 0.0, 0.28), col, (0.42, 0.36, 0.27))
    return fin(
        name,
        s,
        s.mixs(
            tr, s.pbr(col, 0.85, b, Sheen_Weight=0.2), s.n("BsdfTranslucent", None, 0, Color=col)
        ),
    )


def leaf(name, c1, c2, tr=0.4):
    s = Sh(name)
    r = s.attr("cr", 2)
    c = s.mix(r, c1, c2)
    cc = s.mix(1.0, c, s.ramp(s.rnd(), [(0, 0.75), (1, 1.2)]), "MULTIPLY")
    return fin(
        name,
        s,
        s.mixs(
            tr, s.pbr(cc, 0.42), s.n("BsdfTranslucent", None, 0, Color=s.hsv(cc, 0.49, 1.15, 1.5))
        ),
    )


def farwall(name, c1, c2, fw=2.4, fh=3.1):
    """distant facades : windows in shader"""
    s = Sh(name)
    O = s.obj()
    P = s.pos()
    g = s.n("NewGeometry", None, None)
    nn = s.n(
        "VectorTransform",
        {"vector_type": "NORMAL", "convert_from": "WORLD", "convert_to": "OBJECT"},
        0,
        _0=g.outputs["True Normal"],
    )
    n = s.xyz(nn)
    o = s.xyz(O)
    r = s.rnd()
    u = s.mixf(s.M("GREATER_THAN", s.M("ABSOLUTE", n[0]), 0.6), o[0], o[1])
    fu = s.M("DIVIDE", u, fw)
    fv = s.M("DIVIDE", o[2], fh)
    a = s.M("ABSOLUTE", s.M("SUBTRACT", s.M("FRACT", fu), 0.5))
    b = s.M("SUBTRACT", s.M("FRACT", fv), 0.5)
    wa = s.M("MULTIPLY", s.M("LESS_THAN", a, 0.2), s.M("LESS_THAN", s.M("ABSOLUTE", b), 0.32))
    wa = s.M("MULTIPLY", wa, s.M("LESS_THAN", s.M("ABSOLUTE", n[2]), 0.5))
    tr = s.M("MULTIPLY", s.M("LESS_THAN", a, 0.27), s.M("LESS_THAN", s.M("ABSOLUTE", b), 0.39))
    cell = s.n(
        "TexWhiteNoise",
        {"noise_dimensions": "3D"},
        0,
        Vector=s.n(
            "CombineXYZ",
            None,
            0,
            _0=s.M("FLOOR", fu),
            _1=s.M("FLOOR", fv),
            _2=s.M("MULTIPLY", r, 91.0),
        ),
    )
    col = s.mix(
        s.M("ADD", s.M("MULTIPLY", r, 0.7), s.M("MULTIPLY", s.noise(P, 0.25, 4), 0.3)), c1, c2
    )
    bnd = s.M("LESS_THAN", s.M("FRACT", s.M("ADD", fv, 0.07)), 0.12)
    col = s.mix(s.M("MAXIMUM", tr, bnd), col, tuple(min(1, x * 1.5) for x in c2))
    col = s.mix(streaks(s, P, s.noise(P, 0.1, 3), 0.6), col, (0.05, 0.045, 0.04))
    wall = s.pbr(col, 0.85)
    win = s.add(
        s.pbr((0.02, 0.024, 0.03), 0.08),
        s.n(
            "Emission",
            None,
            0,
            Color=(1.0, 0.62, 0.28),
            Strength=s.M("MULTIPLY", s.M("GREATER_THAN", cell, 0.72), 1.6),
        ),
    )
    return fin(name, s, s.mixs(wa, wall, win))


def rock():
    s = Sh("rock")
    P = s.obj()
    g = s.n("NewGeometry", None, None)
    n = s.xyz(g.outputs["Normal"])
    m = s.noise(P, 0.5, 7, 0.65)
    st = s.noise(s.mapv(P, (0.35, 0.35, 0.06)), 1.0, 6, 0.65)
    f = s.noise(P, 4, 5, 0.7)
    col = s.mix(s.mr(st, 0.3, 0.7), (0.09, 0.08, 0.07), (0.30, 0.26, 0.21))
    col = mul(s, col, f, 0.6, 1.25)
    gr = s.mr(s.M("ADD", n[2], s.M("MULTIPLY", m, 0.5)), 0.75, 0.95)
    col = s.mix(gr, col, s.mix(f, (0.04, 0.075, 0.02), (0.11, 0.14, 0.04)))
    return fin("rock", s, s.pbr(col, 0.9, s.bump(s.M("ADD", m, s.M("MULTIPLY", f, 0.3)), 0.9, 0.6)))


def liquid(name, c, st):
    s = Sh(name)
    lw = s.n("LayerWeight", None, 1, Blend=0.45)
    n = s.noise(s.obj(), 26, 4, 0.6, dist=0.6)
    p = s.xyz(s.obj())
    e = s.M("MULTIPLY", s.mr(n, 0.35, 0.7, 0.05, 1.0), s.M("SUBTRACT", 1.0, lw))
    bd = s.pbr(
        tuple(x * 0.22 + 0.01 for x in c),
        0.04,
        None,
        Emission_Color=c,
        Emission_Strength=s.M("MULTIPLY", e, st),
        Coat_Weight=0.6,
        Coat_Roughness=0.02,
    )
    return fin(name, s, bd)


def build():
    stone(
        "lime",
        (0.36, 0.29, 0.20),
        (0.58, 0.49, 0.36),
        1.0,
        0.42,
        0.009,
        mc=(0.20, 0.165, 0.12),
        bmp=0.75,
    )
    stone("rust", (0.36, 0.295, 0.21), (0.50, 0.42, 0.31), 30.0, 30.0, 0.0001, streak=0.75, bmp=0.7)
    stone(
        "trim",
        (0.46, 0.39, 0.29),
        (0.60, 0.52, 0.40),
        40.0,
        40.0,
        0.0001,
        streak=0.7,
        bmp=0.4,
        rough=0.72,
    )
    stone(
        "grey",
        (0.22, 0.205, 0.185),
        (0.40, 0.365, 0.32),
        0.8,
        0.36,
        0.009,
        mc=(0.15, 0.13, 0.11),
        bmp=0.75,
    )
    stone(
        "brickR",
        (0.20, 0.062, 0.036),
        (0.36, 0.135, 0.075),
        0.225,
        0.075,
        0.0075,
        mc=(0.30, 0.26, 0.21),
        bmp=0.75,
        wob=0.006,
    )
    stone(
        "brickD",
        (0.115, 0.052, 0.036),
        (0.24, 0.115, 0.075),
        0.225,
        0.075,
        0.0075,
        mc=(0.22, 0.195, 0.165),
        bmp=0.75,
        wob=0.006,
    )
    stone(
        "brickY",
        (0.36, 0.25, 0.13),
        (0.52, 0.39, 0.22),
        0.225,
        0.075,
        0.0075,
        mc=(0.34, 0.30, 0.24),
        bmp=0.7,
        wob=0.006,
    )
    stone(
        "stucco",
        (0.52, 0.40, 0.25),
        (0.60, 0.48, 0.31),
        50.0,
        50.0,
        0.0001,
        streak=0.8,
        bmp=0.3,
        rough=0.85,
    )
    stone(
        "granite",
        (0.23, 0.22, 0.21),
        (0.33, 0.31, 0.29),
        1.1,
        50.0,
        0.004,
        bmp=0.35,
        rough=0.55,
        low=0.4,
        aod=0.15,
    )
    paint("green", (0.018, 0.075, 0.062))
    paint("oxblood", (0.16, 0.022, 0.022))
    paint("navy", (0.022, 0.045, 0.10))
    paint("cream", (0.55, 0.49, 0.38), 0.4)
    paint("black", (0.018, 0.018, 0.02), 0.3)
    paint("wframe", (0.50, 0.46, 0.38), 0.42, 0.7)
    paint("oak", (0.17, 0.085, 0.035), 0.45, 0.2)
    paint("wood", (0.26, 0.15, 0.075), 0.6, 0.6, under=(0.12, 0.09, 0.06))
    paint("iron", (0.022, 0.023, 0.026), 0.52, 0.5, under=(0.13, 0.05, 0.02), spec=0.22)
    metal("brass", (0.83, 0.56, 0.22), (0.23, 0.125, 0.045), 0.22, 0.55, 0.12)
    metal("bronze", (0.50, 0.30, 0.13), (0.10, 0.055, 0.026), 0.32, 0.35, 0.4)
    metal("copper", (0.80, 0.38, 0.21), (0.20, 0.075, 0.038), 0.25, 0.45, 0.45)
    metal("gold", (0.95, 0.68, 0.27), (0.50, 0.30, 0.09), 0.2, 0.8, 0.0)
    metal("steel", (0.50, 0.50, 0.50), (0.12, 0.11, 0.105), 0.28, 0.5, 0.0)
    metal("rail", (0.62, 0.60, 0.57), (0.2, 0.17, 0.15), 0.17, 0.75, 0.0, obj=False)
    metal(
        "ironm", (0.16, 0.155, 0.15), (0.05, 0.038, 0.03), 0.4, 0.4, 0.35, patc=(0.16, 0.06, 0.025)
    )
    metal("bigbrass", (0.80, 0.53, 0.21), (0.22, 0.12, 0.05), 0.25, 0.6, 0.25, sc=0.12)
    glass("glass")
    glass("glassc", (0.93, 0.95, 0.93), 0.1)
    glass("stain", (0.35, 0.62, 0.45), 0.4)
    aether("aeth", (0.05, 0.75, 0.68), st=3.0, sc=7.0)
    aether("aethx", (0.06, 0.80, 0.74), 6.0, flow=(0, -1.6, 0), sc=4.0)
    aether("aethv", (0.48, 0.22, 0.95), 7.0)
    crystal("crys", st=0.75)
    crystal("crysv", (0.40, 0.16, 0.9), 3.0)
    crystal("crysB", (0.10, 0.72, 0.80), 0.8)
    emit("amber", (1.0, 0.55, 0.18), 9.0)
    emit("warm", (1.0, 0.66, 0.33), 4.0)
    emit("furn", (1.0, 0.36, 0.08), 5.0)
    emit("dial", (1.0, 0.82, 0.52), 0.42)
    emit("teal", (0.12, 0.9, 0.82), 2.2)
    crystal("crysL", (0.06, 0.66, 0.60), 1.1)
    cobble()
    soil()
    flag()
    water()
    slate()
    patina()
    room()
    curtain()
    rock()
    cloth("awnR", (0.40, 0.04, 0.035), (0.66, 0.58, 0.46), 0.36)
    cloth("awnG", (0.03, 0.16, 0.13), (0.66, 0.58, 0.46), 0.36)
    cloth("banner", (0.03, 0.105, 0.115), tr=0.3)
    cloth("bannerR", (0.21, 0.022, 0.02), tr=0.3)
    cloth("canvas", (0.62, 0.50, 0.34), (0.50, 0.36, 0.22), 11.0, tr=0.3)
    leaf("ivy", (0.018, 0.06, 0.012), (0.06, 0.12, 0.02))
    leaf("flR", (0.55, 0.03, 0.05), (0.75, 0.12, 0.15))
    leaf("flP", (0.45, 0.12, 0.55), (0.7, 0.35, 0.75))
    leaf("flW", (0.8, 0.75, 0.65), (0.85, 0.6, 0.3))
    leaf("litter", (0.13, 0.055, 0.015), (0.30, 0.17, 0.045), 0.25)
    leaf("tree", (0.025, 0.06, 0.012), (0.08, 0.12, 0.025))
    farwall("farA", (0.22, 0.165, 0.115), (0.42, 0.34, 0.24))
    farwall("farB", (0.15, 0.08, 0.055), (0.26, 0.16, 0.115))
    farwall("farC", (0.28, 0.25, 0.21), (0.44, 0.40, 0.34))
    for n, c in (
        ("liqT", (0.05, 0.9, 0.7)),
        ("liqP", (0.6, 0.12, 0.95)),
        ("liqA", (1.0, 0.5, 0.06)),
        ("liqR", (0.95, 0.08, 0.12)),
        ("liqB", (0.1, 0.35, 1.0)),
    ):
        liquid(n, c, 0.28)
