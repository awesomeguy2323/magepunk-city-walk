from util import *
from mats import MAT

pi = math.pi


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def Rz(a):
    return Matrix.Rotation(a, 4, "Z")


def Rx(a):
    return Matrix.Rotation(a, 4, "X")


def Ry(a):
    return Matrix.Rotation(a, 4, "Y")


def put(me, M, name="i"):
    o = bpy.data.objects.new(name, me)
    o.matrix_world = M
    coll("scene").objects.link(o)
    return o


def drv(o, path, i, ex):
    d = o.driver_add(path, i).driver
    d.type = "SCRIPTED"
    d.expression = ex


def fillet(pts, r=0.15, n=5):
    pts = [np.array(p, float) for p in pts]
    out = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
        u = a - b
        v = c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        k = min(r, lu * 0.45, lv * 0.45)
        p0 = b + u / lu * k
        p1 = b + v / lv * k
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1)
    out.append(pts[-1])
    return np.array(out)


def outline(w, h, rise=0.0, n=14, cx=0.0, z0=0.0):
    if rise <= 0:
        p = [(-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0)]
    else:
        a = np.linspace(pi, 0, n + 1)
        p = (
            [(-w / 2, 0)]
            + [(w / 2 * math.cos(t), h + rise * math.sin(t)) for t in a]
            + [(w / 2, 0)]
        )
    return np.array(p) + [cx, z0]


class G:
    """multi-material builder; front of things faces -Y"""

    def __init__(s):
        s.mb = MB()
        s.nm = []

    def i(s, m):
        if m not in s.nm:
            s.nm.append(m)
        return s.nm.index(m)

    def box(s, m, x0, x1, y0, y1, z0, z1, b=0.012):
        s.mb.boxes(
            [[(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]],
            [[abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)]],
            b,
            s.i(m),
        )

    def boxes(s, m, C, S, b=0.01, **k):
        s.mb.boxes(C, S, b, s.i(m), **k)

    def grid(s, m, P, sm=True, **k):
        s.mb.grid(P, s.i(m), sm=sm, **k)

    def quad(s, m, a, b, c, d):
        s.mb.add([a, b, c, d], [[0, 1, 2, 3]], m=s.i(m), sm=False)

    def fan(s, m, c, P):
        P = np.asarray(P, float)
        n = len(P)
        s.mb.add(
            np.vstack([[c], P]), None, [[0, k + 1, k + 2] for k in range(n - 1)], m=s.i(m), sm=False
        )

    def tube(s, m, P, R, k=10):
        P = np.asarray(P, float)
        s.mb.tubes(
            P[None], np.broadcast_to(np.asarray(R, float), (len(P),))[None].copy(), k, s.i(m)
        )

    def lathe(s, m, prof, c=(0, 0, 0), seg=24, ax="z", sm=True, a0=0.0, sharp=35.0, ph=2 * pi):
        prof = np.asarray(prof, float)
        segs = []
        cur = [prof[0]]
        for k in range(1, len(prof)):
            cur.append(prof[k])
            if k < len(prof) - 1:
                u = prof[k] - prof[k - 1]
                v = prof[k + 1] - prof[k]
                ca = (u @ v) / max(np.linalg.norm(u) * np.linalg.norm(v), 1e-9)
                if ca < math.cos(math.radians(sharp)):
                    segs.append(np.array(cur))
                    cur = [prof[k]]
        segs.append(np.array(cur))
        full = ph > 6.28
        a = a0 + np.arange(seg if full else seg + 1) / seg * ph
        for q in segs:
            rc = q[:, :1] * np.cos(a)[None]
            rs = q[:, :1] * np.sin(a)[None]
            z = np.broadcast_to(q[:, 1:2], rc.shape)
            P = np.stack({"z": (rc, rs, z), "y": (rc, z, rs), "x": (z, rc, rs)}[ax], -1) + np.array(
                c
            )
            s.mb.grid(P, s.i(m), closev=full, sm=sm)

    def torus(s, m, R, r, c=(0, 0, 0), ax="z", n=48, k=10, sx=1.0, sy=1.0):
        u = np.arange(n) / n * 2 * pi
        v = np.arange(k) / k * 2 * pi
        U, V = np.meshgrid(u, v, indexing="ij")
        rr = R + r * sx * np.cos(V)
        q = (rr * np.cos(U), rr * np.sin(U), r * sy * np.sin(V))
        P = np.stack({"z": q, "y": (q[0], q[2], q[1]), "x": (q[2], q[0], q[1])}[ax], -1) + np.array(
            c
        )
        s.mb.grid(P, s.i(m), closeu=True, closev=True)

    def mold(s, m, x0, x1, z, prof, y=0.0):
        p = np.array([(-o + y, z + d) for o, d in prof])
        k = len(p)
        for a, b in zip(p[:-1], p[1:]):
            s.quad(m, (x0, a[0], a[1]), (x1, a[0], a[1]), (x1, b[0], b[1]), (x0, b[0], b[1]))
        for x in (x0, x1):
            s.fan(m, (x, y, z + p[:, 1].mean() - z), [(x, a[0], a[1]) for a in p])

    def panel(s, m, x0, x1, z0, z1, op=None, dp=0.22, y=0.0, rm=None):
        if op is None:
            s.quad(m, (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))
            return None
        cx, w, zb, h, rise = op
        xl, xr = cx - w / 2, cx + w / 2
        o = outline(w, h, rise, 14, cx, zb)
        Q = lambda a, b, c, d: s.quad(m, (a, y, c), (b, y, c), (b, y, d), (a, y, d))
        if xl > x0:
            Q(x0, xl, z0, z1)
        if xr < x1:
            Q(xr, x1, z0, z1)
        if zb > z0:
            Q(xl, xr, z0, zb)
        for p, q in zip(o[1:-2], o[2:-1]):
            if abs(p[0] - q[0]) > 1e-6:
                s.quad(m, (p[0], y, p[1]), (q[0], y, q[1]), (q[0], y, z1), (p[0], y, z1))
        cl = np.vstack([o, o[:1]])
        mm = rm or m
        for p, q in zip(cl[:-1], cl[1:]):
            s.quad(mm, (p[0], y, p[1]), (q[0], y, q[1]), (q[0], y + dp, q[1]), (p[0], y + dp, p[1]))
        return o

    def surround(s, m, o, prof, y=0.0):
        """sweep profile [(offset outward in plane, out toward -y)] along open outline o (x,z)"""
        o = np.asarray(o, float)
        d = nrm(np.diff(o, axis=0))
        nn = np.stack([-d[:, 1], d[:, 0]], -1)
        N = np.zeros_like(o)
        N[0] = nn[0]
        N[-1] = nn[-1]
        for k in range(1, len(o) - 1):
            v = nn[k - 1] + nn[k]
            v /= max(np.linalg.norm(v), 1e-6)
            N[k] = v / max(v @ nn[k], 0.5)
        for (a, ya), (b, yb) in zip(prof[:-1], prof[1:]):
            P = np.zeros((len(o), 2, 3))
            P[:, 0, [0, 2]] = o + N * a
            P[:, 1, [0, 2]] = o + N * b
            P[:, 0, 1] = y - ya
            P[:, 1, 1] = y - yb
            s.mb.grid(P, s.i(m), sm=False)

    def pipe(s, m, pts, r, fl=1.6, mf=None, k=12, fr=0.2):
        P = fillet(pts, max(fr, r * 2.2))
        s.tube(m, P, r, k)
        for a, b in zip(pts[:-1], pts[1:]):
            a = np.array(a, float)
            b = np.array(b, float)
            L = np.linalg.norm(b - a)
            d = (b - a) / max(L, 1e-6)
            n = max(1, int(L / fl))
            for t in (np.arange(n) + 0.5) / n:
                c = a + d * L * t
                s.tube(
                    mf or m,
                    [c - d * 0.045, c - d * 0.044, c + d * 0.044, c + d * 0.045],
                    [r, r * 1.32, r * 1.32, r],
                    k,
                )

    def rail(s, x0, x1, y, z, h=0.95, m="iron", sp=0.12, fancy=True):
        s.box(m, x0, x1, y - 0.028, y + 0.028, z + h - 0.04, z + h, 0.008)
        s.box(m, x0, x1, y - 0.015, y + 0.015, z + 0.08, z + 0.105, 0.004)
        s.box(m, x0, x1, y - 0.012, y + 0.012, z + h - 0.2, z + h - 0.18, 0.004)
        n = max(2, int((x1 - x0) / sp))
        X = np.linspace(x0 + 0.03, x1 - 0.03, n + 1)
        s.boxes(m, [[x, y, z + h / 2] for x in X], [[0.018, 0.018, h]], 0.003)
        if fancy:
            for a, b in zip(X[:-1], X[1:]):
                c = (a + b) / 2
                rr = (b - a) * 0.40
                s.torus(m, rr, 0.007, (c, y, z + h - 0.11), "y", 14, 5)
                s.torus(m, rr, 0.007, (c, y, z + 0.19), "y", 14, 5)
        for x in (x0 + 0.03, x1 - 0.03):
            s.box(m, x - 0.025, x + 0.025, y - 0.025, y + 0.025, z, z + h + 0.06, 0.006)
            s.lathe(
                "brass",
                [(0, 0.09), (0.028, 0.065), (0.034, 0.035), (0.02, 0)],
                (x, y, z + h + 0.04),
                10,
            )

    def mesh(s, name):
        o = s.mb.obj(name, [MAT[n] for n in s.nm], col="lib", hide=True)
        me = o.data
        bpy.data.objects.remove(o)
        return me

    def done(s, name, M=None):
        if not s.nm:
            return None
        me = s.mesh(name)
        return put(me, M if M is not None else Matrix(), name)


# ------------------------------------------------------------------ gears
def gear(g, m, R, nt, th, rim=0.14, hub=0.2, nsp=6, tooth=0.085, m2=None, c=(0, 0, 0), bolts=True):
    m2 = m2 or m
    p = 2 * pi / nt
    a = []
    ro = []
    for k in range(nt):
        for f, o in ((-0.33, -tooth), (-0.2, 0.0), (0.2, 0.0), (0.33, -tooth)):
            a.append((k + f) * p)
            ro.append(R * (1 + o))
    a = np.array(a)
    ro = np.array(ro)
    ri = R * (1 - tooth - rim)
    ch = min(0.02, th * 0.15)
    h = th / 2
    n = len(a)
    rings = [
        (np.full(n, ri), -h * 0.8),
        (np.full(n, ri + 0.03 * R), -h),
        (ro - ch, -h),
        (ro, -h + ch),
        (ro, h - ch),
        (ro - ch, h),
        (np.full(n, ri + 0.03 * R), h),
        (np.full(n, ri), h * 0.8),
        (np.full(n, ri), -h * 0.8),
    ]
    P = np.stack(
        [np.stack([r * np.cos(a), np.full(n, y), r * np.sin(a)], -1) for r, y in rings]
    ) + np.array(c)
    for q0, q1 in zip(range(8), range(1, 9)):
        g.mb.grid(P[[q0, q1]], g.i(m), closev=True, sm=False)
    rh = R * hub
    A = np.arange(nsp) / nsp * 2 * pi
    L = ri - rh * 0.7
    rm = rh * 0.7 + L / 2
    Ms = np.stack(
        [
            np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])
            for t in A
        ]
    )
    C = np.array(c) + np.stack([np.cos(A) * rm, 0 * A, np.sin(A) * rm], -1)
    g.boxes(m2, C, [[L * 1.04, th * 0.5, R * 0.085]], 0.012, M=Ms)
    g.boxes(m2, C, [[L * 1.04, th * 0.8, R * 0.03]], 0.006, M=Ms)
    g.lathe(
        m2,
        [
            (0, -h * 1.5),
            (rh * 0.35, -h * 1.5),
            (rh * 0.42, -h * 1.3),
            (rh * 0.42, -h * 1.15),
            (rh * 0.9, -h * 1.1),
            (rh, -h * 0.9),
            (rh, h * 0.9),
            (0, h),
        ],
        c,
        28,
        "y",
    )
    if bolts:
        nb = nsp * 3
        for t in np.arange(nb) / nb * 2 * pi + 0.1:
            rr = ri + R * rim * 0.5
            g.lathe(
                m2,
                [(0, -0.012 * R), (0.02 * R, -0.010 * R), (0.024 * R, 0)],
                (c[0] + rr * math.cos(t), c[1] - h, c[2] + rr * math.sin(t)),
                6,
                "y",
                sm=False,
            )


def gearobj(R, nt, th, m="bronze", m2=None, nsp=6, **k):
    g = G()
    gear(g, m, R, nt, th, nsp=nsp, m2=m2, **k)
    return g.mesh("gear")


# ------------------------------------------------------------------ windows
_W = {}


def window(w, h, rise=0.0, v=0, fr="wframe", nx=2, nz=4):
    key = (round(w, 2), round(h, 2), round(rise, 2), v, fr, nx, nz)
    if key in _W:
        return _W[key]
    r = rng(v * 77 + 5)
    g = G()
    y = 0.15
    f = 0.06
    for x in (-w / 2, w / 2 - f):
        g.box(fr, x, x + f, y, y + 0.07, 0, h, 0.008)
    g.box(fr, -w / 2, w / 2, y - 0.015, y + 0.075, 0, 0.085, 0.01)
    g.box(fr, -w / 2, w / 2, y - 0.006, y + 0.07, h - 0.06, h, 0.008)
    g.box(fr, -w / 2, w / 2, y - 0.004, y + 0.06, h * 0.52 - 0.022, h * 0.52 + 0.022, 0.006)
    for k in range(1, nx):
        x = -w / 2 + w * k / nx
        g.box(fr, x - 0.014, x + 0.014, y + 0.012, y + 0.05, 0, h, 0.004)
    for k in range(1, nz):
        if abs(k / nz - 0.52) > 0.06:
            g.box(
                fr,
                -w / 2,
                w / 2,
                y + 0.014,
                y + 0.048,
                h * k / nz - 0.012,
                h * k / nz + 0.012,
                0.004,
            )
    o = outline(w, h, rise)
    if rise > 0:
        a = np.linspace(pi, 0, 17)
        C = lambda k: np.stack([np.cos(a) * w / 2 * k, np.sin(a) * rise * k + h], -1)
        for (k0, y0), (k1, y1) in zip(
            [(1.0, y), (1 - 2 * f / w, y), (1 - 2 * f / w, y + 0.07)][:-1],
            [(1 - 2 * f / w, y), (1 - 2 * f / w, y + 0.07)],
        ):
            P = np.zeros((17, 2, 3))
            P[:, 0, [0, 2]] = C(k0)
            P[:, 1, [0, 2]] = C(k1)
            P[:, 0, 1] = y0
            P[:, 1, 1] = y1
            g.grid(fr, P)
        for t in (pi * 0.25, pi * 0.5, pi * 0.75):
            g.tube(
                fr,
                [
                    (0, y + 0.03, h),
                    (math.cos(t) * w * 0.48, y + 0.03, h + math.sin(t) * rise * 0.96),
                ],
                0.013,
                6,
            )
        g.tube(
            fr,
            np.stack(
                [np.cos(a) * w * 0.22, np.full(17, y + 0.03), h + np.sin(a) * rise * 0.45], -1
            ),
            0.012,
            6,
        )
    g.fan(
        "glass", (0, y + 0.032, h * 0.5), [(p[0], y + 0.032, p[1]) for p in np.vstack([o, o[:1]])]
    )
    zt = h + rise * 0.75
    if v % 4 != 3:
        for sd in (-1, 1):
            cw = w * r.uniform(0.16, 0.42)
            n = 18
            t = np.linspace(0, 1, n)
            rows = []
            for zz, kw in ((zt, 1.0), (h * 0.62, r.uniform(0.5, 1.0)), (0.05, r.uniform(0.6, 1.0))):
                x = sd * (w / 2 - 0.02 - t * cw * kw)
                yy = y + 0.15 + 0.028 * np.sin(t * cw * 52 + v) + 0.012 * np.sin(t * 23 + sd)
                rows.append(np.stack([x, yy, np.full(n, zz)], -1))
            g.grid("curtain", rows)
    if v % 4 >= 2:
        g.quad(
            "curtain",
            (-w / 2, y + 0.11, h * r.uniform(0.45, 0.75)),
            (w / 2, y + 0.11, h * 0.6),
            (w / 2, y + 0.11, zt),
            (-w / 2, y + 0.11, zt),
        )
    W = w / 2 + 0.5
    D = 1.5
    zb, zh = -0.4, h + rise + 0.3
    g.quad("room", (-W, D, zb), (W, D, zb), (W, D, zh), (-W, D, zh))
    g.quad("room", (-W, 0.25, zb), (-W, D, zb), (-W, D, zh), (-W, 0.25, zh))
    g.quad("room", (W, 0.25, zb), (W, D, zb), (W, D, zh), (W, 0.25, zh))
    g.quad("room", (-W, 0.25, zh), (W, 0.25, zh), (W, D, zh), (-W, D, zh))
    g.quad("room", (-W, 0.25, zb), (W, 0.25, zb), (W, D, zb), (-W, D, zb))
    _W[key] = g.mesh("win")
    return _W[key]


# ------------------------------------------------------------------ leaves
def leaves(P, D, S, l, r, mat, w=0.36, fold=0.12):
    """P pos, D dir, S side (n,3) -> adds"""
    N = np.cross(D, S)
    l = l[:, None]
    V = np.stack(
        [
            P,
            P + D * l * 0.45 + S * l * w + N * l * fold,
            P + D * l,
            P + D * l * 0.45 - S * l * w + N * l * fold,
        ],
        1,
    )
    n = len(P)
    return V.reshape(-1, 3), np.arange(n * 4).reshape(n, 4), np.repeat(r, 4)


_B = {}


def bush(kind="flR", seed=0, n=420, R=(0.34, 0.22, 0.24), nf=70, flat=False, ls=0.075):
    k = (kind, seed, n, R, flat)
    if k in _B:
        return _B[k]
    r = rng(seed + 3)
    g = G()
    q = nrm(r.normal(size=(n, 3)))
    if flat:
        P = np.stack(
            [
                r.normal(0, R[0] * 0.5, n),
                -np.abs(r.normal(0, 0.07, n)) - 0.01,
                r.normal(0, R[2] * 0.5, n),
            ],
            -1,
        )
        D = nrm(
            np.stack(
                [r.normal(0, 0.5, n), -0.35 + r.normal(0, 0.25, n), -1 + r.normal(0, 0.4, n)], -1
            )
        )
        nn = nrm(np.stack([r.normal(0, 0.35, n), -np.ones(n), 0.4 + r.normal(0, 0.3, n)], -1))
        S = nrm(np.cross(D, nn))
    else:
        P = q * np.array(R) * r.uniform(0.55, 1.0, (n, 1))
        P[:, 2] += R[2] * 0.7
        D = nrm(q + r.normal(0, 0.5, (n, 3)) + [0, 0, 0.1])
        S = nrm(np.cross(D, r.normal(size=(n, 3))))
    V, Q, a = leaves(
        P, D, S, r.uniform(0.6, 1.3, n) * ls, r.random(n), "ivy", 0.42 if flat else 0.3
    )
    g.mb.add(V, Q, m=g.i("ivy"), cr=a)
    if nf:
        c = (
            nrm(r.normal(size=(nf, 3)) + [0, -0.4, 0.5]) * np.array(R) * 1.04
            if not flat
            else np.stack(
                [
                    r.normal(0, R[0] * 0.45, nf),
                    -r.uniform(0.06, 0.16, nf),
                    r.normal(0, R[2] * 0.45, nf),
                ],
                -1,
            )
        )
        if not flat:
            c[:, 2] += R[2] * 0.7
        pn = 6
        PP = np.repeat(c, pn, 0)
        t = np.tile(np.arange(pn) / pn * 2 * pi, nf)
        ax = np.repeat(nrm(c * [1, 1, 1] - [0, 0, R[2] * 0.5] + r.normal(0, 0.2, (nf, 3))), pn, 0)
        u = nrm(np.cross(ax, [0.3, 0.2, 1.0]))
        w = np.cross(ax, u)
        D = nrm(u * np.cos(t)[:, None] + w * np.sin(t)[:, None] + ax * 0.35)
        S = nrm(np.cross(D, ax))
        V, Q, a = leaves(PP, D, S, np.full(len(PP), 0.034), np.repeat(r.random(nf), pn), "f", 0.5)
        g.mb.add(V, Q, m=g.i(kind), cr=a)
    _B[k] = g.mesh("bush")
    return _B[k]


# ------------------------------------------------------------------ mouldings / styles
BAND = [
    (0, 0),
    (0.05, 0.02),
    (0.05, 0.09),
    (0.09, 0.12),
    (0.11, 0.16),
    (0.11, 0.22),
    (0.02, 0.26),
    (0, 0.26),
]
CORN = [
    (0, 0),
    (0.07, 0.04),
    (0.07, 0.30),
    (0.13, 0.34),
    (0.15, 0.38),
    (0.46, 0.42),
    (0.46, 0.50),
    (0.50, 0.52),
    (0.56, 0.60),
    (0.60, 0.70),
    (0.60, 0.74),
    (0.12, 0.82),
    (0, 0.82),
]
ARCHI = [
    (0, -0.05),
    (0, 0.045),
    (0.03, 0.045),
    (0.035, 0.07),
    (0.11, 0.07),
    (0.12, 0.095),
    (0.17, 0.095),
    (0.17, 0),
]
WST = {
    "A": dict(ow=1.12, oh=1.95, rise=0.0, sill=0.62, hood="ped"),
    "B": dict(ow=1.08, oh=1.75, rise=0.0, sill=0.68, hood="flat"),
    "C": dict(ow=1.0, oh=1.35, rise=0.5, sill=0.72, hood="key"),
    "D": dict(ow=1.2, oh=1.7, rise=0.6, sill=0.55, hood="key"),
    "E": dict(ow=1.05, oh=2.2, rise=0.0, sill=0.28, hood="flat", bal=True),
    "F": dict(ow=1.5, oh=1.7, rise=0.75, sill=0.5, hood="key"),
}


def text(body, M, size, mat="gold", ext=0.01):
    c = bpy.data.curves.new("t", "FONT")
    c.body = body
    c.size = size
    c.extrude = ext
    c.bevel_depth = 0.002
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.space_character = 1.22
    c.materials.append(MAT[mat])
    return put(c, M @ Rx(pi / 2))


def hood(g, m, kind, cx, w, zt):
    if kind == "flat":
        g.mold(
            m,
            cx - w / 2 - 0.26,
            cx + w / 2 + 0.26,
            zt + 0.2,
            [
                (0, 0),
                (0.06, 0.02),
                (0.06, 0.10),
                (0.16, 0.14),
                (0.22, 0.19),
                (0.22, 0.24),
                (0.04, 0.30),
                (0, 0.30),
            ],
        )
    elif kind == "ped":
        a, b = cx - w / 2 - 0.3, cx + w / 2 + 0.3
        z = zt + 0.2
        g.mold(
            m,
            a,
            b,
            z,
            [
                (0, 0),
                (0.06, 0.02),
                (0.06, 0.12),
                (0.2, 0.17),
                (0.22, 0.22),
                (0.05, 0.24),
                (0, 0.24),
            ],
        )
        rr = 0.36
        for sd in (-1, 1):
            e = a if sd < 0 else b
            for o, d0, d1 in ((0.22, 0.06, 0.14), (0.15, -0.02, 0.06)):
                g.mb.add(
                    [
                        (e, -o, z + 0.2 + d0),
                        (cx, -o, z + 0.2 + rr + d0),
                        (cx, -o, z + 0.2 + rr + d1),
                        (e, -o, z + 0.2 + d1),
                        (e, 0, z + 0.2 + d0),
                        (cx, 0, z + 0.2 + rr + d0),
                        (cx, 0, z + 0.2 + rr + d1),
                        (e, 0, z + 0.2 + d1),
                    ],
                    [[0, 1, 2, 3], [3, 2, 6, 7], [0, 1, 5, 4], [0, 3, 7, 4]],
                    m=g.i(m),
                    sm=False,
                )
        g.fan(
            m,
            (cx, -0.03, z + 0.3),
            [(a, -0.03, z + 0.22), (cx, -0.03, z + 0.2 + rr), (b, -0.03, z + 0.22)],
        )
        g.lathe(m, [(0, -0.09), (0.07, -0.07), (0.1, 0)], (cx, -0.03, z + 0.36), 16, "y")
        for x in (a + 0.13, b - 0.13):
            g.box(m, x - 0.07, x + 0.07, -0.17, 0, z - 0.28, z + 0.02, 0.02)
            g.box(m, x - 0.055, x + 0.055, -0.1, 0, z - 0.42, z - 0.26, 0.02)
    elif kind == "key":
        g.box(m, cx - 0.11, cx + 0.11, -0.17, 0.02, zt - 0.12, zt + 0.33, 0.03)
        g.box(m, cx - 0.14, cx + 0.14, -0.19, 0.02, zt + 0.27, zt + 0.36, 0.015)


def quoins(g, m, x, z0, z1, sd):
    z = z0
    k = 0
    while z < z1 - 0.2:
        w = 0.52 if k % 2 else 0.34
        g.box(m, x, x + sd * w, -0.055, 0.05, z + 0.006, z + 0.36, 0.018)
        z += 0.37
        k += 1


def chimney(g, x, y, z, h=2.4, w=1.1, m="brickD", pots=3):
    g.box(m, x - w / 2, x + w / 2, y - 0.32, y + 0.32, z, z + h, 0.01)
    g.box("trim", x - w / 2 - 0.08, x + w / 2 + 0.08, y - 0.4, y + 0.4, z + h, z + h + 0.14, 0.02)
    g.box(
        m, x - w / 2 - 0.04, x + w / 2 + 0.04, y - 0.36, y + 0.36, z + h - 0.3, z + h - 0.15, 0.01
    )
    for k in range(pots):
        g.lathe(
            "copper" if k % 2 else "rust",
            [(0.15, 0), (0.13, 0.1), (0.11, 0.5), (0.14, 0.55), (0.14, 0.62), (0.09, 0.62)],
            (x - w / 2 + w * (k + 0.5) / pots, y, z + h + 0.14),
            12,
        )


def dormer(g, M, cx, y, z, v, fr):
    w, h = 0.95, 1.25
    g.panel("trim", cx - 0.75, cx + 0.75, z, z + 1.75, (cx, w, z + 0.25, h, 0.0), 0.15, y=y)
    put(window(w, h, 0.0, v, fr), M @ T(cx, y, z + 0.25))
    hood(g, "trim", "flat", cx, w, z + 1.35)
    for sd in (-1, 1):
        g.quad(
            "patina",
            (cx + sd * 0.75, y, z),
            (cx + sd * 0.75, y + 1.4, z),
            (cx + sd * 0.75, y + 1.4, z + 1.75),
            (cx + sd * 0.75, y, z + 1.75),
        )
    a = np.linspace(0, pi, 13)
    for q, o in (((0.85), -0.12),):
        g.grid(
            "patina",
            np.stack(
                [
                    np.stack(
                        [cx + np.cos(a) * 0.88, np.full(13, y + d), z + 1.72 + np.sin(a) * 0.5], -1
                    )
                    for d in (o, 1.4)
                ]
            ),
        )
        g.fan(
            "trim",
            (cx, y, z + 1.75),
            [(cx + math.cos(t) * 0.85, y - 0.02, z + 1.72 + math.sin(t) * 0.48) for t in a],
        )


def facade(
    name,
    M,
    L,
    wall="brickR",
    trim="trim",
    gfh=4.4,
    gf=(),
    floors=((3.6, "A"), (3.3, "B"), (3.0, "C")),
    bays=4,
    roof="mansard",
    seed=0,
    fr="wframe",
    depth=9.0,
    planters=0.0,
    flk=("flR", "flP", "flW"),
    ivy=0,
):
    g = G()
    r = rng(seed + 11)
    bw = L / bays
    z = gfh
    x = 0.0
    for u in gf:
        u[0](g, M, x, x + u[1], gfh, trim, r, **(u[2] if len(u) > 2 else {}))
        x += u[1]
    for fi, (h, st) in enumerate(floors):
        S = WST[st]
        g.mold(trim, 0, L, z - 0.06, BAND)
        for j in range(bays):
            cx = (j + 0.5) * bw
            zb = z + S["sill"]
            w, oh, ri = S["ow"], S["oh"], S["rise"]
            o = g.panel(wall, j * bw, (j + 1) * bw, z, z + h, (cx, w, zb, oh, ri))
            g.surround(trim, o, ARCHI)
            g.box(trim, cx - w / 2 - 0.22, cx + w / 2 + 0.22, -0.16, 0.14, zb - 0.10, zb, 0.018)
            for sx in (-1, 1):
                g.box(
                    trim,
                    cx + sx * (w / 2 + 0.08) - 0.05,
                    cx + sx * (w / 2 + 0.08) + 0.05,
                    -0.12,
                    0,
                    zb - 0.26,
                    zb - 0.09,
                    0.02,
                )
            hood(g, trim, S["hood"], cx, w, zb + oh + ri)
            put(window(w, oh, ri, int(r.integers(0, 6)), fr), M @ T(cx, 0, zb))
            if S.get("bal"):
                g.box(
                    trim, cx - w / 2 - 0.35, cx + w / 2 + 0.35, -0.62, 0, z - 0.02, z + 0.12, 0.02
                )
                g.rail(cx - w / 2 - 0.32, cx + w / 2 + 0.32, -0.58, z + 0.12, 0.9)
                for sx in (-1, 1):
                    xx = cx + sx * (w / 2 + 0.2)
                    g.mb.add(
                        [
                            (xx - 0.06, -0.5, z),
                            (xx + 0.06, -0.5, z),
                            (xx + 0.06, 0, z),
                            (xx - 0.06, 0, z),
                            (xx - 0.06, 0, z - 0.45),
                            (xx + 0.06, 0, z - 0.45),
                        ],
                        [[0, 1, 5, 4], [0, 1, 2, 3]],
                        [[0, 3, 4], [1, 2, 5]],
                        m=g.i(trim),
                        sm=False,
                    )
                for sx in (-1, 1):
                    xx = cx + sx * (w / 2 + 0.32)
                    g.box("iron", xx - 0.02, xx + 0.02, -0.58, 0, z + 0.98, z + 1.02, 0.004)
                    g.boxes(
                        "iron",
                        [[xx, -0.58 + 0.1 * q, z + 0.57] for q in range(1, 6)],
                        [[0.016, 0.016, 0.9]],
                        0.003,
                    )
            elif r.random() < planters:
                g.box(
                    "wood",
                    cx - w / 2 - 0.1,
                    cx + w / 2 + 0.1,
                    -0.42,
                    -0.17,
                    zb - 0.02,
                    zb + 0.2,
                    0.012,
                )
                for q in range(3):
                    put(
                        bush(flk[int(r.integers(0, len(flk)))], int(r.integers(0, 2))),
                        M
                        @ T(cx - w / 3 + q * w / 3, -0.3, zb + 0.12)
                        @ Rz(r.uniform(0, 6))
                        @ Matrix.Scale(r.uniform(0.75, 1.1), 4),
                    )
        z += h
    H = z
    quoins(g, trim, 0, gfh + 0.25, H, 1)
    quoins(g, trim, L, gfh + 0.25, H, -1)
    g.mold(trim, 0, L, H - 0.35, CORN)
    n = int(L / 0.46)
    X = (np.arange(n) + 0.5) / n * L
    g.boxes(trim, [[q, -0.27, H - 0.0] for q in X], [[0.14, 0.32, 0.13]], 0.02)
    g.boxes(
        trim,
        [[q, -0.10, H - 0.16] for q in (np.arange(n * 3) + 0.5) / (n * 3) * L],
        [[0.08, 0.1, 0.11]],
        0.008,
    )
    zt = H + 0.47
    D = depth
    if roof == "mansard":
        hm = 3.1
        g.quad(
            "slate", (0, 0.1, zt - 0.1), (L, 0.1, zt - 0.1), (L, 1.5, zt + hm), (0, 1.5, zt + hm)
        )
        g.mold(
            "patina", 0, L, zt + hm - 0.02, [(0, 0), (0.1, 0.02), (0.12, 0.12), (0.0, 0.2)], y=1.5
        )
        for j in range(bays):
            if (j + seed) % 2 == 0 or bays < 4:
                dormer(g, M, (j + 0.5) * bw, 0.35, zt - 0.05, int(r.integers(0, 6)), fr)
        n = int(L / 0.3)
        g.boxes(
            "iron",
            [[(q + 0.5) / n * L, 1.6, zt + hm + 0.42] for q in range(n)],
            [[0.02, 0.02, 0.5]],
            0.004,
        )
        g.box("iron", 0, L, 1.585, 1.615, zt + hm + 0.5, zt + hm + 0.53, 0.004)
        for k, xx in enumerate((0.75, L - 0.75)):
            chimney(
                g,
                xx,
                2.4,
                zt + 0.8,
                hm + 1.6 + 0.6 * ((seed + k) % 2),
                1.2,
                "brickD" if wall != "brickD" else "brickR",
                3,
            )
        top = zt + hm
    else:
        g.box(trim, 0, L, -0.1, 0.25, zt - 0.1, zt + 0.9, 0.02)
        g.mold(trim, 0, L, zt + 0.85, [(0.1, 0), (0.2, 0.05), (0.2, 0.14), (0, 0.2)])
        top = zt + 0.4
        for xx in (0.6, L / 2, L - 0.6):
            g.lathe(
                trim,
                [
                    (0.28, 0),
                    (0.28, 0.12),
                    (0.12, 0.2),
                    (0.16, 0.4),
                    (0.34, 0.7),
                    (0.3, 0.95),
                    (0.1, 1.1),
                    (0.05, 1.35),
                    (0, 1.4),
                ],
                (xx, 0.08, zt + 1.03),
                16,
            )
        chimney(g, L * 0.28, 3.2, zt, 3.2, 1.4, "brickD", 4)
    for xx in (0.0, L):
        g.quad("brickD", (xx, 0.0, 0), (xx, D, 0), (xx, D, H + 0.3), (xx, 0.0, H + 0.3))
        g.quad("brickD", (xx, 0.1, H + 0.2), (xx, D, H + 0.2), (xx, D, top), (xx, 1.5, top))
    g.quad("slate", (0, 1.5, top), (L, 1.5, top), (L, D, top), (0, D, top))
    g.box("brickD", 0.02, L - 0.02, 1.75, D, 0, H, 0.01)
    g.quad("brickD", (0, D, 0), (L, D, 0), (L, D, top), (0, D, top))
    for k in range(ivy):
        put(
            bush("flW", k % 3 + 20, 900, (1.9, 0.2, 2.4), 0, True, 0.11),
            M @ T(r.uniform(1.8, L - 1.8), -0.05, r.uniform(4.5, H - 3)),
        )
    g.done(name, M)
    return H
