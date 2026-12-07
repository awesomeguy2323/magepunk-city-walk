from arch import *

LIQ = ["liqT", "liqP", "liqA", "liqR", "liqB", "liqT"]


def bottle(g, x, y, z, r, s=1.0):
    R = r.uniform(0.035, 0.065) * s
    h = r.uniform(0.16, 0.30) * s
    k = int(r.integers(0, 3))
    m = LIQ[int(r.integers(0, 6))]
    pr = [
        [(0, 0), (R, 0), (R, h * 0.55), (R * 0.8, h * 0.66), (R * 0.3, h * 0.74), (R * 0.3, h)],
        [
            (0, 0),
            (R * 0.7, 0),
            (R * 1.15, h * 0.25),
            (R * 1.05, h * 0.42),
            (R * 0.3, h * 0.6),
            (R * 0.26, h),
        ],
        [(0, 0), (R * 1.2, 0), (R * 0.25, h * 0.7), (R * 0.25, h)],
    ][k]
    g.lathe(m, pr, (x, y, z), 12)
    g.lathe(
        "brass",
        [(R * 0.34, h - 0.01), (R * 0.4, h), (R * 0.4, h + 0.03), (0, h + 0.03)],
        (x, y, z),
        8,
    )


def goods(g, a, b, r, kind):
    for z in (1.23, 1.68, 2.13, 0.75):
        x = a + 0.12
        yb = 0.9 if z > 1 else 0.4
        while x < b - 0.12:
            if r.random() < (0.72 if kind == "pot" else 0.3):
                bottle(g, x, yb + r.uniform(-0.1, 0.1), z, r, r.uniform(0.8, 1.35))
                x += r.uniform(0.12, 0.42)
            else:
                q = r.random()
                R = r.uniform(0.08, 0.14)
                if q < 0.4:
                    gear(
                        g,
                        "brass" if q < 0.25 else "copper",
                        R,
                        14,
                        0.03,
                        nsp=5,
                        c=(x, yb, z + R),
                        bolts=False,
                    )
                elif q < 0.65:
                    g.lathe(
                        "brass",
                        [
                            (0, 0),
                            (R * 0.8, 0),
                            (R * 0.8, 0.02),
                            (R * 0.2, 0.05),
                            (R * 0.15, 0.1),
                            (R * 0.4, 0.14),
                            (R * 0.7, 0.2),
                            (R * 0.75, 0.27),
                            (R * 0.6, 0.34),
                            (R * 0.2, 0.38),
                            (0, 0.4),
                        ],
                        (x, yb, z),
                        16,
                    )
                elif q < 0.85:
                    g.torus("gold", R, 0.008, (x, yb, z + R + 0.06), "y", 24, 6)
                    g.torus("gold", R * 0.9, 0.008, (x, yb, z + R + 0.06), "x", 24, 6)
                    g.torus("brass", R * 0.95, 0.008, (x, yb, z + R + 0.06), "z", 24, 6)
                    g.lathe(
                        "oak",
                        [(0, 0), (0.06, 0), (0.05, 0.03), (0.015, 0.05), (0.015, 0.08)],
                        (x, yb, z),
                        12,
                    )
                    g.lathe("liqT", [(0, -0.03), (0.03, 0), (0, 0.03)], (x, yb, z + R + 0.06), 8)
                else:
                    g.box("oak", x - 0.09, x + 0.09, yb - 0.06, yb + 0.08, z, z + 0.3, 0.01)
                    g.lathe("dial", [(0, -0.001), (0.07, 0)], (x, yb - 0.062, z + 0.2), 20, "y")
                    g.torus("brass", 0.072, 0.008, (x, yb - 0.062, z + 0.2), "y", 20, 6)
                x += R * 2 + 0.06


def awning(g, x0, x1, z, m, dr=0.62, pj=1.25):
    n = int((x1 - x0) / 0.06)
    X = np.linspace(x0, x1, n + 1)
    t = np.linspace(0, 1, 9)
    rows = []
    for q in t:
        sag = 0.045 * math.sin(pi * q) * np.abs(np.sin((X - x0) * pi / ((x1 - x0) / 4)))
        rows.append(np.stack([X, np.full(n + 1, -0.16 - pj * q), z - dr * q**0.95 - sag], -1))
    v = np.stack(
        [
            X,
            np.full(n + 1, -0.17 - pj),
            z - dr - 0.13 - 0.08 * np.abs(np.sin((X - x0) * pi / 0.36)),
        ],
        -1,
    )
    rows.append(v)
    g.grid(m, rows)
    g.tube("iron", [(x0, -0.16 - pj, z - dr - 0.01), (x1, -0.16 - pj, z - dr - 0.01)], 0.018, 8)
    for x in (x0 + 0.03, x1 - 0.03):
        g.tube("iron", [(x, -0.12, z - dr - 0.35), (x, -0.16 - pj, z - dr - 0.01)], 0.014, 6)
        g.tube("iron", [(x, -0.12, z), (x, -0.16 - pj, z - dr - 0.01)], 0.012, 6)


def shop(g, M, x0, x1, H, trim, r, col="green", sign="", awn=None, kind="pot", door="r"):
    p = 0.46
    for xp in (x0, x1 - p):
        g.box("granite", xp - 0.03, xp + p + 0.03, -0.17, 0.35, 0, 0.5, 0.025)
        g.box(col, xp, xp + p, -0.11, 0.35, 0.5, 3.2, 0.012)
        g.box(col, xp + 0.07, xp + p - 0.07, -0.14, -0.10, 0.72, 2.86, 0.02)
        g.box(col, xp + 0.13, xp + p - 0.13, -0.16, -0.12, 0.8, 2.78, 0.02)
        g.box(col, xp - 0.03, xp + p + 0.03, -0.16, 0.3, 3.06, 3.2, 0.03)
        for k in range(4):
            g.box(
                col,
                xp + 0.05,
                xp + p - 0.05,
                -0.15 - 0.055 * k,
                0.2,
                3.2 + 0.17 * k,
                3.39 + 0.17 * k,
                0.035,
            )
        g.lathe(
            "gold",
            [(0, -0.05), (0.05, -0.045), (0.06, -0.02), (0.10, -0.015), (0.11, 0)],
            (xp + p / 2, -0.15, 2.98),
            16,
            "y",
        )
    a, b = x0 + p, x1 - p
    g.box(col, a, b, -0.13, 0.3, 3.2, 3.9, 0.012)
    g.box("black", a + 0.08, b - 0.08, -0.15, -0.12, 3.28, 3.82, 0.012)
    for z in (3.29, 3.81):
        g.box("gold", a + 0.09, b - 0.09, -0.165, -0.14, z - 0.012, z + 0.012, 0.005)
    for x in (a + 0.09, b - 0.09):
        g.box("gold", x - 0.012, x + 0.012, -0.165, -0.14, 3.29, 3.81, 0.005)
    if sign:
        text(sign, M @ T((a + b) / 2, -0.155, 3.54), min(0.34, (b - a - 0.45) / (len(sign) * 0.72)))
    g.mold(
        col,
        x0,
        x1,
        3.9,
        [
            (0.13, 0),
            (0.2, 0.04),
            (0.22, 0.1),
            (0.38, 0.15),
            (0.42, 0.2),
            (0.42, 0.26),
            (0.1, 0.36),
            (0, 0.36),
        ],
    )
    g.panel(trim, x0, x1, 4.15, H)
    dw = 1.2
    da, db, xa = (a, b - dw, b - dw) if door == "r" else (a + dw, b, a)
    g.box("granite", da, db, -0.07, 0.3, 0, 0.15, 0.02)
    g.box(col, da, db, -0.02, 0.3, 0.15, 0.66, 0.01)
    n = max(1, int((db - da) / 0.72))
    w = (db - da) / n
    for k in range(n):
        g.box(col, da + k * w + 0.07, da + (k + 1) * w - 0.07, -0.05, 0, 0.24, 0.58, 0.022)
    g.box(col, da, db, -0.11, 0.3, 0.66, 0.75, 0.018)
    n = max(2, round((db - da) / 0.95))
    w = (db - da) / n
    for k in range(n + 1):
        g.lathe(
            "brass",
            [
                (0.045, 0.75),
                (0.045, 0.79),
                (0.022, 0.84),
                (0.02, 1.6),
                (0.022, 2.5),
                (0.05, 2.58),
                (0.05, 2.63),
            ],
            (da + k * w, 0.0, 0),
            10,
        )
    g.box(col, da, db, -0.05, 0.12, 2.62, 2.72, 0.012)
    g.quad("glassc", (da, 0.03, 0.75), (db, 0.03, 0.75), (db, 0.03, 2.62), (da, 0.03, 2.62))
    g.quad("stain", (a, 0.045, 2.72), (b, 0.045, 2.72), (b, 0.045, 3.2), (a, 0.045, 3.2))
    n = int((b - a) / 0.27)
    g.boxes(
        col,
        [[a + (k + 0.5) * (b - a) / n, 0.04, 2.96] for k in range(n)],
        [[0.025, 0.05, 0.5]],
        0.005,
    )
    g.box(col, a, b, 0.02, 0.06, 2.95, 2.97, 0.004)
    for z in (0.74,):
        g.quad("oak", (da, 0.04, z), (db, 0.04, z), (db, 1.6, z), (da, 1.6, z))
    g.quad("oak", (a, 1.6, 0), (b, 1.6, 0), (b, 1.6, 3.25), (a, 1.6, 3.25))
    g.quad("cream", (a, 0.1, 3.22), (b, 0.1, 3.22), (b, 1.6, 3.22), (a, 1.6, 3.22))
    g.quad("oak", (x0 + p, 0.1, 0), (x0 + p, 1.6, 0), (x0 + p, 1.6, 3.2), (x0 + p, 0.1, 3.2))
    g.quad("oak", (x1 - p, 0.1, 0), (x1 - p, 1.6, 0), (x1 - p, 1.6, 3.2), (x1 - p, 0.1, 3.2))
    for z in (1.2, 1.65, 2.1):
        g.box("oak", da + 0.04, db - 0.04, 0.72, 1.12, z, z + 0.03, 0.006)
    g.box("warm", da + 0.15, db - 0.15, 0.45, 0.5, 3.05, 3.08, 0.004)
    g.box("warm", da + 0.1, db - 0.1, 1.1, 1.13, 2.6, 2.63, 0.004)
    goods(g, da, db, r, kind)
    g.box("granite", xa - 0.06, xa + dw + 0.06, -0.22, 0.74, 0, 0.09, 0.025)
    for x in (xa, xa + dw):
        g.quad(col, (x, 0.05, 0), (x, 0.8, 0), (x, 0.8, 3.2), (x, 0.05, 3.2))
    for x0_, x1_ in ((xa + 0.06, xa + 0.2), (xa + dw - 0.2, xa + dw - 0.06)):
        g.box(col, x0_, x1_, 0.68, 0.75, 0.09, 2.5, 0.008)
    g.box(col, xa + 0.06, xa + dw - 0.06, 0.68, 0.75, 0.09, 0.95, 0.008)
    g.box(col, xa + 0.26, xa + dw - 0.26, 0.655, 0.7, 0.25, 0.82, 0.02)
    g.box(col, xa + 0.06, xa + dw - 0.06, 0.68, 0.75, 2.38, 2.55, 0.008)
    g.quad(
        "glass",
        (xa + 0.2, 0.71, 0.95),
        (xa + dw - 0.2, 0.71, 0.95),
        (xa + dw - 0.2, 0.71, 2.4),
        (xa + 0.2, 0.71, 2.4),
    )
    g.quad("stain", (xa, 0.71, 2.55), (xa + dw, 0.71, 2.55), (xa + dw, 0.71, 3.2), (xa, 0.71, 3.2))
    g.lathe(
        "brass",
        [(0, -0.09), (0.03, -0.085), (0.035, -0.06), (0.015, -0.04), (0.03, 0)],
        (xa + 0.25, 0.68, 1.05),
        12,
        "y",
    )
    if awn:
        awning(g, x0 + 0.12, x1 - 0.12, 3.2, awn)


def rotM(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def spin(o, w, ph=0.0):
    drv(o, "rotation_euler", 1, "frame*%.6f+%.4f" % (w / 30, ph))


def archu(g, M, x0, x1, H, trim, r, w=2.5, hs=2.0, kind="machine", wall="lime"):
    cx = (x0 + x1) / 2
    R = w / 2
    g.panel(wall, x0, x1, 0, H, (cx, w, 0, hs, R), 0.55)
    g.box("granite", x0, cx - R, -0.14, 0.1, 0, 0.6, 0.03)
    g.box("granite", cx + R, x1, -0.14, 0.1, 0, 0.6, 0.03)
    z = 0.62
    while z < hs - 0.05:
        for a, b in ((x0, cx - R), (cx + R, x1)):
            g.box("rust", a + 0.01, b - 0.01, -0.08, 0.05, z, min(z + 0.44, hs), 0.03)
        z += 0.455
    n = 15
    for k in range(n):
        key = k == n // 2
        a0, a1 = pi * (k + 0.025) / n, pi * (k + 0.975) / n
        r0, r1 = R - 0.004, R + (0.50 if not key else 0.68)
        yf = -0.10 if not key else -0.18
        ch = 0.022
        da = ch / R
        mm = trim if key else "rust"
        Pp = lambda a, q, y: (cx + math.cos(a) * q, y, hs + math.sin(a) * q)
        F = [
            Pp(a0 + da, r0 + ch, yf),
            Pp(a1 - da, r0 + ch, yf),
            Pp(a1 - da * 0.7, r1 - ch, yf),
            Pp(a0 + da * 0.7, r1 - ch, yf),
        ]
        B = [Pp(a0, r0, yf + ch), Pp(a1, r0, yf + ch), Pp(a1, r1, yf + ch), Pp(a0, r1, yf + ch)]
        C = [Pp(a0, r0, 0.06), Pp(a1, r0, 0.06), Pp(a1, r1, 0.06), Pp(a0, r1, 0.06)]
        g.quad(mm, *F)
        for i in range(4):
            j = (i + 1) % 4
            g.quad(mm, F[i], F[j], B[j], B[i])
            g.quad(mm, B[i], B[j], C[j], C[i])
    if kind == "door":
        for sx in (-1, 1):
            xa, xb = (cx - R, cx - 0.005) if sx < 0 else (cx + 0.005, cx + R)
            g.box("oak", xa, xb, 0.4, 0.48, 0, hs, 0.01)
            for z in (0.2, 0.95, 1.6):
                g.box(
                    "oak",
                    xa + 0.12,
                    xb - 0.12,
                    0.365,
                    0.42,
                    z,
                    z + 0.55 if z < 1 else hs - 0.1,
                    0.03,
                )
            for z in (0.16, 0.9, hs - 0.25):
                g.box("ironm", xa, xb, 0.35, 0.4, z - 0.035, z + 0.035, 0.008)
            g.torus("brass", 0.085, 0.014, (cx + sx * 0.13, 0.36, 1.1), "y", 20, 8)
        g.box("oak", cx - R, cx + R, 0.38, 0.5, hs - 0.06, hs + 0.08, 0.015)
        o = outline(w, 0.0, R, 18, cx, hs + 0.05)
        g.fan("glass", (cx, 0.45, hs + 0.05), [(p[0], 0.45, p[1]) for p in o])
        for t in np.linspace(0, pi, 7)[1:-1]:
            g.tube(
                "iron",
                [(cx, 0.43, hs), (cx + math.cos(t) * R, 0.43, hs + math.sin(t) * R)],
                0.02,
                6,
            )
        g.quad(
            "room", (cx - R, 1.4, 0), (cx + R, 1.4, 0), (cx + R, 1.4, hs + R), (cx - R, 1.4, hs + R)
        )
    else:
        g.quad(
            "brickD",
            (cx - R - 0.3, 3.0, 0),
            (cx + R + 0.3, 3.0, 0),
            (cx + R + 0.3, 3.0, hs + R),
            (cx - R - 0.3, 3.0, hs + R),
        )
        for x in (cx - R - 0.3, cx + R + 0.3):
            g.quad("brickD", (x, 0.5, 0), (x, 3.0, 0), (x, 3.0, 4), (x, 0.5, 4))
        g.quad(
            "flag", (cx - R, 0.5, 0.02), (cx + R, 0.5, 0.02), (cx + R, 3, 0.02), (cx - R, 3, 0.02)
        )
        g.box("furn", cx - 0.5, cx + 0.5, 2.7, 2.95, 0.25, 0.8, 0.02)
        g.lathe(
            "ironm",
            [(0.55, 0), (0.55, 1.5), (0.45, 1.75), (0.2, 1.95), (0.2, 4)],
            (cx + 0.1, 2.3, 0.0),
            20,
        )
        g.box("furn", cx - 0.12, cx + 0.3, 1.73, 1.76, 0.3, 0.55, 0.01)
        g.rail(cx - R, cx + R, 0.42, 0.0, 1.05)
        g.pipe(
            "copper",
            [(cx - R + 0.18, 0.75, 0), (cx - R + 0.18, 0.75, hs + 0.6), (cx + R, 0.75, hs + 0.6)],
            0.07,
            0.8,
            "brass",
        )
        R1 = R * 0.62
        for dx, dz, RR, nt, s, ph, m in (
            (-0.12, hs * 0.5 + 0.35, R1, 26, 1.0, 0.0, "bronze"),
            (0.0, 0, R1 * 0.5, 13, -2.0, 0.12, "brass"),
            (0, 0, R1 * 0.36, 9, 0, 0, "copper"),
        ):
            if s == 0:
                continue
            if s < 0:
                a = 0.7
                dx = -0.12 + math.cos(a) * (R1 * 1.44)
                dz = hs * 0.5 + 0.35 + math.sin(a) * R1 * 1.44
            o = put(gearobj(RR, nt, 0.13, m, "ironm"), M @ T(cx + dx, 1.0, dz))
            spin(o, 0.55 * s, ph)
        g.tube(
            "steel",
            [(cx - 0.12, 0.9, hs * 0.5 + 0.35), (cx - 0.12, 2.9, hs * 0.5 + 0.35)],
            0.06,
            10,
        )


def lamp(h=3.6, m="iron", arm=False):
    g = G()
    g.lathe(
        m,
        [
            (0.21, 0),
            (0.21, 0.10),
            (0.17, 0.14),
            (0.17, 0.38),
            (0.13, 0.45),
            (0.15, 0.52),
            (0.10, 0.58),
            (0.075, 0.75),
            (0.07, 1.0),
            (0.095, 1.04),
            (0.095, 1.1),
            (0.06, 1.16),
            (0.048, h * 0.62),
            (0.045, h - 0.55),
            (0.08, h - 0.5),
            (0.09, h - 0.44),
            (0.05, h - 0.38),
            (0.045, h - 0.1),
            (0.10, h - 0.02),
            (0.12, h),
        ],
        seg=20,
    )
    for k in range(8):
        a = k / 8 * 2 * pi
        g.boxes(
            m,
            [[math.cos(a) * 0.175, math.sin(a) * 0.175, 0.26]],
            [[0.03, 0.05, 0.2]],
            0.01,
            rot=[a],
        )
    g.box(m, -0.42, 0.42, -0.018, 0.018, h - 0.52, h - 0.48, 0.008)
    for sx in (-1, 1):
        g.lathe("brass", [(0, -0.05), (0.04, 0), (0, 0.05)], (sx * 0.43, 0, h - 0.5), 10)
        t = np.linspace(0, 1.6 * pi, 18)
        g.tube(
            m,
            np.stack(
                [
                    sx * (0.10 + 0.10 * t / 5 * np.cos(t) + 0.05),
                    0 * t,
                    h - 0.35 + 0.10 * np.sin(t) * (1 - t / 8),
                ],
                -1,
            ),
            0.011,
            6,
        )
    head(g, h)
    return g.mesh("lamp")


def head(g, z, s=1.0, core="crysL", mm="brass"):
    L = lambda m, p, seg=6, **k: g.lathe(m, [(a * s, b * s) for a, b in p], (0, 0, z), seg, **k)
    L(mm, [(0, 0), (0.13, 0), (0.16, 0.04), (0.15, 0.07)])
    L("glassc", [(0.14, 0.07), (0.215, 0.50)], sm=False)
    L(
        mm,
        [
            (0.24, 0.49),
            (0.25, 0.54),
            (0.20, 0.56),
            (0.17, 0.66),
            (0.08, 0.76),
            (0.07, 0.80),
            (0.09, 0.83),
            (0.05, 0.9),
            (0.02, 0.94),
            (0.03, 0.97),
            (0, 1.02),
        ],
    )
    for k in range(6):
        a = k / 6 * 2 * pi
        g.tube(
            mm,
            [
                (math.cos(a) * 0.145 * s, math.sin(a) * 0.145 * s, z + 0.06 * s),
                (math.cos(a) * 0.22 * s, math.sin(a) * 0.22 * s, z + 0.52 * s),
            ],
            0.013 * s,
            6,
        )
        g.lathe(
            mm,
            [(0, 0.06 * s), (0.018 * s, 0.03 * s), (0.02 * s, 0)],
            (math.cos(a) * 0.24 * s, math.sin(a) * 0.24 * s, z + 0.53 * s),
            6,
        )
    L(core, [(0, 0.14), (0.065, 0.27), (0.05, 0.38), (0, 0.46)], 5, sm=False)
    L(mm, [(0.05, 0.07), (0.03, 0.12), (0.012, 0.16)], 8)


def floatlantern():
    g = G()
    head(g, -0.35, 0.62)
    return g.mesh("flant")


def ringmesh(R, r, m="gold", n=64, sx=0.35, sy=1.3, ticks=0):
    g = G()
    g.torus(m, R, r, (0, 0, 0), "z", n, 10, sx, sy)
    for k in range(ticks):
        a = k / ticks * 2 * pi
        g.boxes(
            m,
            [[math.cos(a) * R, math.sin(a) * R, 0]],
            [[r * 1.6, r * 0.8, r * 3.2]],
            r * 0.15,
            rot=[a],
        )
    return g.mesh("ring")


def barrel():
    g = G()
    t = np.linspace(0, 1, 9)
    g.lathe(
        "wood",
        [(0, 0)]
        + [(0.25 + 0.07 * math.sin(pi * q), 0.9 * q) for q in t]
        + [(0.23, 0.9), (0.23, 0.86), (0, 0.86)],
        seg=20,
    )
    for q in (0.06, 0.24, 0.76, 0.94):
        g.lathe(
            "ironm",
            [
                (0.253 + 0.07 * math.sin(pi * (q - 0.02)), 0.9 * (q - 0.025)),
                (0.262 + 0.07 * math.sin(pi * q), 0.9 * (q - 0.02)),
                (0.262 + 0.07 * math.sin(pi * q), 0.9 * (q + 0.02)),
                (0.253 + 0.07 * math.sin(pi * (q + 0.02)), 0.9 * (q + 0.025)),
            ],
            seg=20,
        )
    return g.mesh("barrel")


def crate(s=0.7):
    g = G()
    n = 5
    for k in range(n):
        z = (k + 0.5) / n * s
        g.box(
            "wood",
            -s / 2,
            s / 2,
            -s / 2,
            -s / 2 + 0.025,
            z - s / n / 2 + 0.004,
            z + s / n / 2 - 0.004,
            0.005,
        )
        g.box(
            "wood",
            -s / 2,
            s / 2,
            s / 2 - 0.025,
            s / 2,
            z - s / n / 2 + 0.004,
            z + s / n / 2 - 0.004,
            0.005,
        )
        g.box(
            "wood",
            -s / 2,
            -s / 2 + 0.025,
            -s / 2,
            s / 2,
            z - s / n / 2 + 0.004,
            z + s / n / 2 - 0.004,
            0.005,
        )
        g.box(
            "wood",
            s / 2 - 0.025,
            s / 2,
            -s / 2,
            s / 2,
            z - s / n / 2 + 0.004,
            z + s / n / 2 - 0.004,
            0.005,
        )
        g.box(
            "wood",
            -s / 2 + k * s / n + 0.004,
            -s / 2 + (k + 1) * s / n - 0.004,
            -s / 2,
            s / 2,
            s - 0.02,
            s,
            0.005,
        )
    for x in (-1, 1):
        for y in (-1, 1):
            g.box(
                "wood",
                x * s / 2 - 0.04 + x * 0.012,
                x * s / 2 + 0.04 + x * 0.012,
                y * s / 2 - 0.04 + y * 0.012,
                y * s / 2 + 0.04 + y * 0.012,
                0,
                s,
                0.006,
            )
            g.box(
                "brass",
                x * s / 2 - 0.05 + x * 0.018,
                x * s / 2 + 0.05 + x * 0.018,
                y * s / 2 - 0.05 + y * 0.018,
                y * s / 2 + 0.05 + y * 0.018,
                0,
                0.07,
                0.008,
            )
            g.box(
                "brass",
                x * s / 2 - 0.05 + x * 0.018,
                x * s / 2 + 0.05 + x * 0.018,
                y * s / 2 - 0.05 + y * 0.018,
                y * s / 2 + 0.05 + y * 0.018,
                s - 0.06,
                s + 0.008,
                0.008,
            )
    return g.mesh("crate")


def bollard():
    g = G()
    g.lathe(
        "iron",
        [
            (0.16, 0),
            (0.16, 0.06),
            (0.12, 0.10),
            (0.10, 0.16),
            (0.085, 0.6),
            (0.11, 0.63),
            (0.11, 0.68),
            (0.07, 0.72),
            (0.10, 0.80),
            (0.095, 0.87),
            (0.05, 0.92),
            (0, 0.93),
        ],
        seg=18,
    )
    g.lathe("brass", [(0.095, 0.42), (0.1, 0.44), (0.1, 0.5), (0.093, 0.52)], seg=18)
    return g.mesh("bollard")


def urn():
    g = G()
    g.lathe(
        "trim",
        [
            (0.28, 0),
            (0.28, 0.08),
            (0.2, 0.12),
            (0.12, 0.2),
            (0.14, 0.28),
            (0.30, 0.42),
            (0.40, 0.62),
            (0.42, 0.78),
            (0.47, 0.84),
            (0.45, 0.88),
            (0.38, 0.86),
            (0.36, 0.8),
        ],
        seg=28,
    )
    return g.mesh("urn")


def wheel(R=0.55, n=12, m="oxblood"):
    g = G()
    g.torus(m, R - 0.04, 0.04, (0, 0, 0), "x", 48, 8, 0.7, 0.6)
    g.torus("ironm", R, 0.02, (0, 0, 0), "x", 48, 6, 0.6, 1.6)
    for k in range(n):
        a = k / n * 2 * pi
        g.tube(
            m,
            [
                (0, math.cos(a) * 0.08, math.sin(a) * 0.08),
                (0, math.cos(a) * (R - 0.05), math.sin(a) * (R - 0.05)),
            ],
            [0.022, 0.014],
            7,
        )
    g.lathe(
        "brass",
        [(0, -0.1), (0.05, -0.09), (0.07, -0.05), (0.09, 0), (0.07, 0.05), (0.05, 0.09), (0, 0.1)],
        (0, 0, 0),
        16,
        "x",
    )
    return g.mesh("wheel")


def carriage(M):
    """parked steam carriage, forward = -Y (local)"""
    g = G()
    wf, wr = wheel(0.46, 12), wheel(0.62, 14)
    for x in (-0.78, 0.78):
        put(wf, M @ T(x, -1.15, 0.46))
        put(wr, M @ T(x, 1.05, 0.62))
    g.tube("ironm", [(-0.78, -1.15, 0.46), (0.78, -1.15, 0.46)], 0.03, 8)
    g.tube("ironm", [(-0.78, 1.05, 0.62), (0.78, 1.05, 0.62)], 0.035, 8)
    g.box("black", -0.5, 0.5, -1.9, 1.5, 0.62, 0.72, 0.02)
    for x in (-0.52, 0.52):
        g.tube("ironm", [(x, -1.9, 0.6), (x, 1.5, 0.6)], 0.03, 8)
        t = np.linspace(-0.5, 0.5, 9)
        g.tube("ironm", np.stack([np.full(9, x), 1.05 + t, 0.80 - 0.5 * t * t], -1), 0.022, 6)
        g.tube(
            "ironm", np.stack([np.full(9, x), -1.15 + t * 0.8, 0.66 - 0.5 * t * t], -1), 0.022, 6
        )
    g.lathe(
        "copper",
        [
            (0, -1.98),
            (0.1, -1.98),
            (0.28, -1.93),
            (0.38, -1.85),
            (0.38, -0.55),
            (0.40, -0.55),
            (0.40, -0.45),
            (0, -0.45),
        ],
        (0, 0, 1.10),
        32,
        "y",
    )
    for y in (-1.8, -1.45, -1.1, -0.75):
        g.lathe(
            "brass",
            [(0.382, y - 0.03), (0.395, y - 0.025), (0.395, y + 0.025), (0.382, y + 0.03)],
            (0, 0, 1.10),
            32,
            "y",
        )
    for y in (-1.8, -1.45, -1.1, -0.75):
        for k in range(20):
            a = k / 20 * 2 * pi
            g.lathe(
                "gold",
                [(0, 0.012), (0.011, 0.008), (0.013, 0)],
                (math.cos(a) * 0.393, y, 1.10 + math.sin(a) * 0.393),
                6,
            )
    g.lathe(
        "bronze",
        [
            (0.23, 0),
            (0.23, -0.035),
            (0.21, -0.05),
            (0.16, -0.06),
            (0.14, -0.075),
            (0.05, -0.085),
            (0, -0.09),
        ],
        (0, -1.95, 1.1),
        40,
        "y",
    )
    for k in range(20):
        a = k / 20 * 2 * pi
        g.lathe(
            "brass",
            [(0, -0.022), (0.012, -0.018), (0.015, 0)],
            (math.cos(a) * 0.30, -1.915, 1.1 + math.sin(a) * 0.30),
            6,
            "y",
            sm=False,
        )
    for k in range(12):
        a = k / 12 * 2 * pi
        g.lathe(
            "brass",
            [(0, -0.018), (0.009, -0.014), (0.011, 0)],
            (math.cos(a) * 0.195, -2.0, 1.1 + math.sin(a) * 0.195),
            6,
            "y",
            sm=False,
        )
    g.lathe(
        "brass", [(0, -0.10), (0.025, -0.095), (0.03, -0.05), (0.04, 0)], (0, -2.03, 1.1), 14, "y"
    )
    g.boxes("steel", [[0, -2.105, 1.1]], [[0.24, 0.018, 0.022]], 0.006, M=rotM(0.5)[None])
    g.boxes("steel", [[0, -2.09, 1.1]], [[0.18, 0.016, 0.02]], 0.006, M=rotM(1.9)[None])
    g.boxes("ironm", [[-0.15, -2.02, 1.2], [-0.15, -2.02, 1.0]], [[0.28, 0.02, 0.035]], 0.006)
    g.tube("ironm", [(-0.275, -1.98, 0.95), (-0.275, -1.98, 1.25)], 0.018, 8)
    g.box("brass", -0.16, 0.16, -2.0, -1.985, 0.70, 0.78, 0.006)
    g.lathe(
        "ironm",
        [(0.10, 0), (0.10, 0.5), (0.13, 0.56), (0.16, 0.75), (0.18, 0.8), (0.14, 0.8)],
        (0, -1.6, 1.42),
        20,
    )
    g.lathe(
        "brass", [(0.103, 0.2), (0.112, 0.22), (0.112, 0.27), (0.103, 0.29)], (0, -1.6, 1.42), 20
    )
    g.lathe(
        "brass",
        [
            (0.09, 0),
            (0.12, 0.04),
            (0.12, 0.18),
            (0.10, 0.26),
            (0.04, 0.31),
            (0.03, 0.36),
            (0, 0.37),
        ],
        (0, -1.05, 1.46),
        20,
    )
    for sx in (-1, 1):
        g.lathe(
            "brass",
            [
                (0.13, -0.215),
                (0.145, -0.215),
                (0.15, -0.19),
                (0.14, -0.12),
                (0.1, -0.02),
                (0.04, 0.04),
                (0, 0.05),
            ],
            (sx * 0.5, -1.75, 1.0),
            32,
            "y",
        )
        g.lathe(
            "gold",
            [(0.132, -0.21), (0.12, -0.16), (0.07, -0.10), (0, -0.08)],
            (sx * 0.5, -1.75, 1.0),
            32,
            "y",
        )
        g.lathe(
            "glassc",
            [(0, -0.245), (0.07, -0.235), (0.132, -0.212)],
            (sx * 0.5, -1.75, 1.0),
            32,
            "y",
        )
        g.lathe(
            "warm",
            [(0, -0.15), (0.022, -0.135), (0.022, -0.11), (0, -0.1)],
            (sx * 0.5, -1.75, 1.0),
            12,
            "y",
        )
        g.tube("ironm", [(sx * 0.5, -1.7, 0.9), (sx * 0.5, -1.7, 0.68)], 0.018, 8)
        g.pipe(
            "copper",
            [
                (sx * 0.38, -1.5, 1.2),
                (sx * 0.55, -1.5, 1.2),
                (sx * 0.55, -0.5, 1.05),
                (sx * 0.55, 0.3, 0.8),
            ],
            0.035,
            0.5,
            "brass",
        )
        t = np.linspace(0, pi, 12)
        g.grid(
            "oxblood",
            np.stack(
                [
                    np.stack(
                        [
                            np.full(12, sx * 0.78 + d),
                            1.05 - np.cos(t) * 0.72,
                            0.62 + np.sin(t) * 0.72,
                        ],
                        -1,
                    )
                    for d in (-0.13, 0.13)
                ]
            ),
        )
        g.grid(
            "oxblood",
            np.stack(
                [
                    np.stack(
                        [
                            np.full(12, sx * 0.78 + d),
                            -1.15 - np.cos(t) * 0.55,
                            0.46 + np.sin(t) * 0.55,
                        ],
                        -1,
                    )
                    for d in (-0.12, 0.12)
                ]
            ),
        )
        [
            g.tube(
                "gold",
                np.stack(
                    [
                        np.full(12, sx * 0.78 + d),
                        1.05 - np.cos(t) * 0.725,
                        0.62 + np.sin(t) * 0.725,
                    ],
                    -1,
                ),
                0.009,
                6,
            )
            for d in (-0.13, 0.13)
        ]
        [
            g.tube(
                "gold",
                np.stack(
                    [
                        np.full(12, sx * 0.78 + d),
                        -1.15 - np.cos(t) * 0.555,
                        0.46 + np.sin(t) * 0.555,
                    ],
                    -1,
                ),
                0.009,
                6,
            )
            for d in (-0.12, 0.12)
        ]
        g.box("oxblood", sx * 0.56 - 0.02, sx * 0.56 + 0.02, -0.4, 1.45, 0.72, 1.25, 0.03)
        g.box("gold", sx * 0.58 - 0.005, sx * 0.58 + 0.006, -0.3, 1.35, 1.16, 1.175, 0.003)
        g.box("gold", sx * 0.58 - 0.005, sx * 0.58 + 0.006, -0.3, 1.35, 0.80, 0.815, 0.003)
        g.tube("brass", [(sx * 0.55, -0.38, 1.2), (sx * 0.55, -0.30, 2.2)], 0.016, 8)
        g.tube("brass", [(sx * 0.55, 1.4, 1.2), (sx * 0.55, 1.4, 2.2)], 0.016, 8)
    g.box("oxblood", -0.56, 0.56, -0.45, -0.40, 0.72, 1.4, 0.02)
    g.box("oxblood", -0.56, 0.56, 1.42, 1.47, 0.72, 1.5, 0.02)
    g.box("oak", -0.54, 0.54, 0.35, 0.95, 0.8, 1.02, 0.06)
    g.box("oak", -0.54, 0.54, 0.9, 1.05, 0.95, 1.5, 0.07)
    P = [
        [(x, y, 2.22 + 0.10 * (1 - (x / 0.65) ** 2)) for x in np.linspace(-0.65, 0.65, 11)]
        for y in np.linspace(-0.55, 1.6, 5)
    ]
    g.grid("black", P)
    [
        g.tube("brass", np.array(q), 0.014, 6)
        for q in (P[0], P[-1], [r_[0] for r_ in P], [r_[-1] for r_ in P])
    ]
    g.tube("brass", [(0, -0.35, 1.3), (0, 0.1, 1.5)], 0.015, 8)
    g.torus("oak", 0.17, 0.014, (0, 0.1, 1.5), "y", 24, 8)
    g.lathe("brass", [(0, -0.03), (0.07, -0.03), (0.08, 0)], (0.2, -0.4, 1.5), 20, "y")
    g.lathe("dial", [(0, -0.032), (0.06, -0.032)], (0.2, -0.4, 1.5), 20, "y")
    g.done("carriage", M)


def clockface(g, c, R, m="brass", ax=1):
    """two sided clock in xz plane at c"""
    for sd in (-1, 1):
        y = sd * 0.14
        g.lathe("dial", [(0, y), (R * 0.9, y)], c, 48, "y")
        for k in range(60):
            a = k / 60 * 2 * pi
            l = R * (0.12 if k % 5 == 0 else 0.04)
            rr = R * 0.86 - l / 2
            g.boxes(
                "black",
                [[c[0] + math.cos(a) * rr, c[1] + y * 1.02, c[2] + math.sin(a) * rr]],
                [[l, 0.012, R * (0.045 if k % 5 == 0 else 0.014)]],
                0.002,
                M=rotM(a)[None],
            )
        for a, l, w in ((2.3, R * 0.5, R * 0.06), (0.6, R * 0.74, R * 0.04)):
            g.boxes(
                "black",
                [[c[0] + math.cos(a) * l * 0.42, c[1] + y * 1.12, c[2] + math.sin(a) * l * 0.42]],
                [[l, 0.014, w]],
                0.004,
                M=rotM(a)[None],
            )
        g.lathe("gold", [(0, y * 1.3), (R * 0.07, y * 1.25), (R * 0.08, y)], c, 16, "y")
        g.torus(m, R * 0.94, R * 0.06, (c[0], c[1] + y, c[2]), "y", 56, 10)
    g.lathe(m, [(R * 0.97, -0.14), (R * 1.0, -0.08), (R * 1.0, 0.08), (R * 0.97, 0.14)], c, 56, "y")
    for k in range(12):
        a = (k + 0.5) / 12 * 2 * pi
        g.lathe(
            "gold",
            [(0, 0.05), (0.03, 0.03), (0.035, 0)],
            (c[0] + math.cos(a) * R, c[1], c[2] + math.sin(a) * R),
            8,
        )


def bridge(Y, W=5.5):
    M = T(0, Y, 0)
    g = G()
    X = np.linspace(-W, W, 23)
    zb = 5.55 + 1.35 * (1 - (X / W) ** 2)
    zt = 8.35
    for y in (0.0, 1.8):
        for a in range(22):
            g.tube("iron", [(X[a], y, zb[a]), (X[a + 1], y, zb[a + 1])], 0.085, 8)
        for d in (0, 0.16):
            g.box("iron", -W, W, y - 0.07, y + 0.07, zt - d - 0.05, zt - d + 0.05, 0.01)
        for a in range(0, 23):
            g.box("iron", X[a] - 0.035, X[a] + 0.035, y - 0.035, y + 0.035, zb[a], zt, 0.008)
        for a in range(22):
            s = 1 if a < 11 else 0
            p, q = (a, a + 1) if s else (a + 1, a)
            g.tube("iron", [(X[p], y, zb[p]), (X[q], y, zt - 0.15)], 0.022, 6)
        for a in range(23):
            g.lathe(
                "ironm",
                [(0, -0.05), (0.05, -0.045), (0.06, 0)],
                (X[a], y - 0.07, zt - 0.08),
                10,
                "y",
            )
            g.lathe(
                "ironm", [(0, -0.05), (0.055, -0.04), (0.07, 0)], (X[a], y - 0.07, zb[a]), 10, "y"
            )
        P = np.stack(
            [
                np.stack([X, np.full(23, y - 0.05), zb - 0.10], -1),
                np.stack([X, np.full(23, y - 0.05), zb - 0.26], -1),
            ]
        )
        g.grid("brass", P)
        g.boxes(
            "brass", [[x, y - 0.05, z - 0.31] for x, z in zip(X, zb)], [[0.09, 0.03, 0.14]], 0.02
        )
    for a in range(23):
        g.box("iron", X[a] - 0.03, X[a] + 0.03, 0, 1.8, zb[a] - 0.05, zb[a] + 0.05, 0.01)
    g.box("oak", -W, W, -0.1, 1.9, zt + 0.02, zt + 0.10, 0.01)
    g.rail(-W, W, -0.05, zt + 0.10, 1.0, "iron", 0.15)
    g.rail(-W, W, 1.85, zt + 0.10, 1.0, "iron", 0.15, False)
    g.pipe("copper", [(-W - 0.3, 0.45, 7.75), (W + 0.3, 0.45, 7.75)], 0.17, 1.1, "brass")
    g.pipe("ironm", [(-W - 0.3, 1.0, 7.5), (W + 0.3, 1.0, 7.5)], 0.11, 1.4)
    g.pipe(
        "copper",
        [
            (-W, -0.2, 8.05),
            (-3.9, -0.2, 8.05),
            (-3.9, -0.2, 9.9),
            (-3.2, -0.2, 9.9),
            (-3.2, -0.2, 8.2),
        ],
        0.06,
        0.6,
        "brass",
    )
    P = np.stack([X, np.full(23, -0.32), zb - 0.05 + 0.5], -1)
    g.tube("glassc", P, 0.115, 14)
    g.tube("aeth", P, 0.042, 12)
    for a in range(1, 23, 3):
        d = np.array([X[min(a + 1, 22)] - X[a - 1], 0, zb[min(a + 1, 22)] - zb[a - 1]])
        d /= np.linalg.norm(d)
        g.tube(
            "brass",
            [P[a] - d * 0.1, P[a] - d * 0.099, P[a] + d * 0.099, P[a] + d * 0.1],
            [0.115, 0.16, 0.16, 0.115],
            16,
        )
    g.lathe(
        "brass",
        [(0.34, -0.02), (0.36, 0), (0.36, 0.06), (0.30, 0.08), (0, 0.1)],
        (2.9, -0.3, 7.75),
        28,
        "y",
    )
    g.lathe("dial", [(0, -0.03), (0.31, -0.03)], (2.9, -0.3, 7.75), 28, "y")
    g.boxes("oxblood", [[2.95, -0.345, 7.85]], [[0.03, 0.01, 0.3]], 0.003, M=rotM(-0.4)[None])
    for k in range(11):
        a = -0.6 + k * 0.44
        g.boxes(
            "black",
            [[2.9 + math.cos(a) * 0.25, -0.338, 7.75 + math.sin(a) * 0.25]],
            [[0.06, 0.008, 0.012]],
            0.002,
            M=rotM(a)[None],
        )
    g.tube("iron", [(0, -0.1, zb[11] - 0.1), (0, -0.1, zb[11] - 0.5)], 0.015, 6)
    g.done("bridge", M)
    h = G()
    head(h, -0.95, 0.95)
    put(h.mesh("hl"), M @ T(0, -0.1, zb[11] - 0.45))
    R1, R2, R3 = 1.12, 0.74, 0.5
    c1 = (-1.75, 7.35)
    a = 0.12
    c2 = (c1[0] + math.cos(a) * (R1 + R2) * 0.955, c1[1] + math.sin(a) * (R1 + R2) * 0.955)
    a = -0.62
    c3 = (c2[0] + math.cos(a) * (R2 + R3) * 0.955, c2[1] + math.sin(a) * (R2 + R3) * 0.955)
    for c, R, nt, m, s, ph in (
        (c1, R1, 30, "bronze", 1.0, 0),
        (c2, R2, 20, "brass", -1.5, 0.05),
        (c3, R3, 13, "copper", 1.5 * 20 / 13, 0.1),
    ):
        o = put(
            gearobj(R, nt, 0.14, m, "bronze" if m == "brass" else "brass", 6 if R > 0.6 else 5),
            M @ T(c[0], -0.28, c[1]),
        )
        spin(o, 0.5 * s, ph)
    for sx, mm in ((-3.6, "banner"), (3.75, "bannerR")):
        ban(M @ T(sx, -0.15, np.interp(sx, X, zb) - 0.3), mm, sx)


def ban(M, mm, ph=0.0, W=1.0, L=1.9):
    n = 30
    t = np.linspace(0, 1, n)
    u = np.linspace(-0.5, 0.5, 14)
    g2 = G()
    U, V = np.meshgrid(u, t, indexing="ij")
    g2.grid(
        mm,
        np.stack(
            [
                U * W * (1 - 0.05 * V + 0.02 * np.sin(V * 9 + ph)),
                0.06 * np.sin(V * 6 + U * 2 + ph) * V
                + 0.035 * np.sin(U * 15 + V * 3 + ph) * (0.35 + 0.65 * V)
                + 0.012 * np.sin(U * 37 + V * 11),
                -V * L - 0.35 * (0.5 - np.abs(U)) * V * W,
            ],
            -1,
        ),
    )
    hem = [
        g2.tube(
            "bunt",
            np.stack(
                [
                    q * W * 0.47 * (1 - 0.05 * t + 0.02 * np.sin(t * 9 + ph)),
                    0.06 * np.sin(t * 6 + q * 0.94 + ph) * t
                    + 0.035 * np.sin(q * 7.05 + t * 3 + ph) * (0.35 + 0.65 * t)
                    - 0.012,
                    -t * L - 0.35 * 0.03 * t * W,
                ],
                -1,
            ),
            0.012,
            5,
        )
        for q in (-1, 1)
    ]
    g2.lathe(
        "gold",
        [(0.16 * W, -0.012), (0.18 * W, -0.012), (0.18 * W, 0.0)],
        (0, -0.05, -0.42 * L),
        28,
        "y",
    )
    [
        g2.boxes(
            "gold",
            [[math.cos(a) * 0.25 * W, -0.05, -0.42 * L + math.sin(a) * 0.25 * W]],
            [[0.10 * W, 0.006, 0.02 * W]],
            0.001,
            M=rotM(a)[None],
        )
        for a in np.arange(12) / 12 * 2 * pi
    ]
    o = g2.done("ban", M)
    drv(
        o,
        "rotation_euler",
        0,
        "%f+.05*sin(frame*.06+%f)+.03*sin(frame*.15)" % (o.rotation_euler[0], ph),
    )
    gg = G()
    gg.box("iron", -0.6 * W, 0.6 * W, -0.02, 0.02, -0.02, 0.02, 0.005)
    [
        gg.lathe("gold", [(0, -0.05), (0.04, 0), (0, 0.05)], (x * 0.62 * W, 0, 0), 10, "x")
        for x in (-1, 1)
    ]
    gg.done("bar", M)


def orrery(M):
    g = G()
    g.lathe(
        "grey",
        [
            (3.6, 0),
            (3.6, 0.17),
            (3.57, 0.2),
            (3.22, 0.2),
            (3.22, 0.37),
            (3.19, 0.4),
            (2.84, 0.4),
            (2.84, 0.47),
            (2.78, 0.5),
            (2.78, 0.84),
            (2.86, 0.88),
            (2.86, 0.97),
            (2.8, 1.0),
            (2.55, 1.0),
            (2.5, 0.96),
            (2.5, 0.6),
            (0, 0.6),
        ],
        seg=8,
        sm=False,
        a0=pi / 8,
    )
    for k in range(8):
        a = k / 8 * 2 * pi
        ca, sa = math.cos(a), math.sin(a)
        r0 = 1.06 * math.cos(pi / 8)
        g.boxes(
            "bronze",
            [[ca * (r0 + 0.02), sa * (r0 + 0.02), 1.65]],
            [[0.05, 0.5, 0.62]],
            0.02,
            rot=[a],
        )
        g.lathe("gold", [(0, 0.05), (0.12, 0.04), (0.16, 0)], (0, 0, 0), 4) if 0 else None
        g.boxes(
            "gold",
            [[ca * (r0 + 0.05), sa * (r0 + 0.05), 1.65]],
            [[0.02, 0.26, 0.36]],
            0.01,
            rot=[a],
        )
        g.boxes("bronze", [[ca * 2.6, sa * 2.6, 0.72]], [[0.06, 0.7, 0.16]], 0.02, rot=[a])
        a += pi / 8
        ca, sa = math.cos(a), math.sin(a)
        g.lathe(
            "bronze",
            [
                (0.10, 1.0),
                (0.08, 1.06),
                (0.05, 1.1),
                (0.05, 1.3),
                (0.11, 1.36),
                (0.13, 1.46),
                (0.08, 1.56),
                (0.02, 1.6),
                (0, 1.68),
            ],
            (ca * 2.72, sa * 2.72, 0),
            12,
        )
        g.lathe(
            "trim",
            [(1.3, 0.6), (1.3, 1.1), (1.1, 1.2), (1.0, 2.1), (1.2, 2.25), (1.25, 2.4), (0, 2.45)],
            seg=8,
            sm=False,
            a0=pi / 8,
        )
    g.lathe(
        "bronze",
        [
            (0.8, 2.4),
            (0.75, 2.6),
            (0.35, 2.8),
            (0.25, 3.2),
            (0.4, 3.3),
            (0.4, 3.38),
            (0.2, 3.5),
            (0.12, 3.75),
            (0, 3.8),
        ],
        seg=24,
    )
    for k in range(0):
        a = (k + 0.5) / 8 * 2 * pi
        g.lathe(
            "bronze",
            [(0.14, 0), (0.1, 0.1), (0.07, 1.0), (0.12, 1.1), (0.16, 1.25), (0.08, 1.45), (0, 1.5)],
            (math.cos(a) * 1.6, math.sin(a) * 1.6, 0.6),
            12,
        )
    for k in range(4):
        a = k / 4 * 2 * pi + pi / 4
        t = np.linspace(0, 1, 14)
        g.tube(
            "bronze",
            np.stack(
                [
                    math.cos(a) * (0.5 + 2.2 * np.sin(t * pi * 0.5)),
                    math.sin(a) * (0.5 + 2.2 * np.sin(t * pi * 0.5)),
                    2.5 + 3.2 * t**1.6,
                ],
                -1,
            ),
            np.linspace(0.11, 0.06, 14),
            10,
        )
    g.torus("bronze", 2.72, 0.09, (0, 0, 5.7), "z", 72, 10, 0.6, 1.6)
    g.lathe("water", [(0, 0.8), (2.5, 0.8)], seg=32)
    g.done("orr", M)
    c = M @ T(0, 0, 5.7)
    for R, r, ax, w, ti, m in (
        (2.45, 0.07, (0.5, 0.2), 0.35, 0.0, "brass"),
        (2.1, 0.065, (1.2, -0.6), -0.5, 24, "bronze"),
        (1.75, 0.06, (-0.8, 0.9), 0.7, 0, "gold"),
        (1.35, 0.05, (1.5, 0.3), -1.0, 36, "brass"),
    ):
        o = put(ringmesh(R, r, m, 72, 0.4, 1.5, int(ti)), c @ Rx(ax[0]) @ Ry(ax[1]))
        o.rotation_mode = "XYZ"
        e = o.rotation_euler
        drv(o, "rotation_euler", 0, "%f+frame*%f" % (e[0], w / 30))
        drv(o, "rotation_euler", 2, "%f+frame*%f" % (e[2], w * 0.6 / 30))
    k = G()
    k.lathe("crys", [(0, -0.75), (0.42, -0.1), (0.36, 0.2), (0, 0.95)], seg=6, sm=False)
    o = put(k.mesh("core"), c)
    drv(o, "rotation_euler", 2, "frame*.02")
    drv(o, "location", 2, "%f+.08*sin(frame*.07)" % c.translation[2])
    for R, s, w, m in (
        (1.05, 0.11, 1.1, "gold"),
        (1.55, 0.15, -0.7, "copper"),
        (1.95, 0.12, 0.5, "patina"),
    ):
        k = G()
        k.lathe(
            m, [(s * math.sin(t), -s * math.cos(t)) for t in np.linspace(0, pi, 14)], (R, 0, 0), 18
        )
        k.tube("brass", [(0, 0, 0), (R, 0, 0)], 0.014, 6)
        o = put(k.mesh("pl"), c)
        drv(o, "rotation_euler", 2, "frame*%f" % (w / 30))


def airship(S=1.0):
    """length 40 along X, nose +X, origin centre of envelope"""
    g = G()
    n = 72
    k = 96
    t = np.linspace(0, 1, n)
    x = 20 - 40 * t
    R = 5.6 * (np.sin(pi * t**0.82) ** 0.62)
    R[0] = R[-1] = 0.02
    a = np.arange(k) / k * 2 * pi
    lob = 1 - 0.028 * (1 - np.abs(np.sin(a * 8)))[None] * np.ones((n, 1))
    rib = 1 - 0.022 * (1 - np.abs(np.sin(t * pi * 10))[:, None]) ** 2
    rr = R[:, None] * lob * rib
    g.grid(
        "canvas",
        np.stack([np.broadcast_to(x[:, None], rr.shape), rr * np.cos(a), rr * np.sin(a)], -1),
        closev=True,
    )
    g.lathe(
        "bigbrass",
        [(0, 20.6), (0.25, 20.4), (0.3, 20.1), (1.4, 19.6), (2.5, 18.6), (2.45, 18.5)],
        (0, 0, 0),
        32,
        "x",
    )
    g.lathe("bigbrass", [(0, -20.4), (0.9, -19.4), (1.5, -18.2)], (0, 0, 0), 24, "x")
    for q in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        j = int(q * (n - 1))
        g.torus("bigbrass", R[j] * 1.005, 0.09, (x[j], 0, 0), "x", 64, 6)
    for b in range(16):
        aa = b / 16 * 2 * pi
        g.tube(
            "ironm",
            np.stack([x[2:-2], R[2:-2] * 1.01 * np.cos(aa), R[2:-2] * 1.01 * np.sin(aa)], -1),
            0.045,
            5,
        )
    for aa in (0, pi / 2, pi, 3 * pi / 2):
        u = np.array([0, math.cos(aa), math.sin(aa)])
        P = [
            np.array([-11.5, 0, 0]) + u * 3.4,
            np.array([-18.8, 0, 0]) + u * 1.2,
            np.array([-20.5, 0, 0]) + u * 6.4,
            np.array([-16.2, 0, 0]) + u * 6.6,
        ]
        for d in (-0.07, 0.07):
            w = np.cross(u, [1, 0, 0]) * d
            g.quad("canvas", *[tuple(p + w) for p in P])
        for p, q in ((0, 3), (3, 2), (1, 2)):
            g.tube("bigbrass", [P[p], P[q]], 0.12, 8)
    hb = [(-9, 0), (-8, 1.2), (7, 1.25), (9.5, 0.75), (11, 0.1)]
    zc = -7.6
    xs = np.linspace(-9.5, 11, 28)
    wd = np.interp(xs, [-9.5, -8, 6, 9.5, 11], [0.5, 1.25, 1.35, 0.8, 0.06])
    ph = np.linspace(-pi * 0.02, pi * 1.02, 15)
    P = np.stack(
        [
            np.stack(
                [
                    np.full(15, xx),
                    w * np.cos(ph),
                    zc - (0.95 if xx < 8 else 0.95 - 0.2 * (xx - 8) / 3) * np.sin(ph) * 1.1 - 0.1,
                ],
                -1,
            )
            for xx, w in zip(xs, wd)
        ]
    )
    g.grid("oak", P)
    g.box("oak", -8.8, 9, -1.2, 1.2, zc - 0.15, zc, 0.05)
    g.box("cream", -7.5, 5.5, -1.1, 1.1, zc, zc + 1.7, 0.08)
    g.box("patina", -7.8, 5.9, -1.3, 1.3, zc + 1.7, zc + 1.85, 0.06)
    for xx in np.arange(-7, 5.2, 0.95):
        for sd in (-1, 1):
            g.box(
                "amber" if int(xx * 3) % 3 else "glass",
                xx - 0.28,
                xx + 0.28,
                sd * 1.1,
                sd * 1.13,
                zc + 0.55,
                zc + 1.35,
                0.02,
            )
            g.box("bigbrass", xx - 0.33, xx + 0.33, sd * 1.1, sd * 1.12, zc + 0.48, zc + 0.55, 0.01)
    for sd in (-1, 1):
        g.box("bigbrass", -8.8, 9, sd * 1.25 - 0.03, sd * 1.25 + 0.03, zc + 0.55, zc + 0.62, 0.01)
        g.boxes(
            "bigbrass",
            [[q, sd * 1.25, zc + 0.3] for q in np.arange(-8.6, 9, 0.6)],
            [[0.05, 0.05, 0.6]],
            0.01,
        )
        for xx in np.arange(-8, 9, 2.0):
            g.tube("ironm", [(xx, sd * 1.2, zc + 0.3), (xx * 1.25, sd * 4.2, -3.4)], 0.03, 5)
        g.lathe(
            "copper",
            [(0, -1.5), (0.35, -1.4), (0.5, -0.8), (0.5, 0.9), (0.3, 1.3), (0.1, 1.5), (0, 1.5)],
            (-4.5, sd * 3.4, zc + 0.7),
            20,
            "x",
        )
        g.tube("ironm", [(-4.5, sd * 1.2, zc + 0.9), (-4.5, sd * 3.4, zc + 0.7)], 0.12, 8)
        g.tube("ironm", [(-4.5, sd * 1.2, zc + 1.6), (-4.5, sd * 3.4, zc + 0.9)], 0.07, 8)
        g.lathe("teal", [(0.51, -0.1), (0.53, 0), (0.51, 0.1)], (-4.5, sd * 3.4, zc + 0.7), 20, "x")
    g.lathe(
        "copper",
        [(0, -2.2), (0.55, -2.1), (0.75, -1.5), (0.75, 1.5), (0.55, 2.1), (0, 2.2)],
        (-1, 0, zc + 2.6),
        20,
        "x",
    )
    g.lathe("crysB", [(0, -0.8), (0.5, 0), (0, 0.9)], (8.2, 0, zc - 0.2), 6, sm=False)
    me = g.mesh("airship")
    p = G()
    for k in range(4):
        aa = k / 4 * 2 * pi
        p.mb.add(
            [
                (
                    0.05,
                    math.cos(aa) * 0.2 - math.sin(aa) * 0.1,
                    math.sin(aa) * 0.2 + math.cos(aa) * 0.1,
                ),
                (
                    -0.1,
                    math.cos(aa) * 0.2 + math.sin(aa) * 0.18,
                    math.sin(aa) * 0.2 - math.cos(aa) * 0.18,
                ),
                (
                    -0.06,
                    math.cos(aa) * 1.7 + math.sin(aa) * 0.22,
                    math.sin(aa) * 1.7 - math.cos(aa) * 0.22,
                ),
                (
                    0.06,
                    math.cos(aa) * 1.7 - math.sin(aa) * 0.1,
                    math.sin(aa) * 1.7 + math.cos(aa) * 0.1,
                ),
            ],
            [[0, 1, 2, 3]],
            m=p.i("oak"),
            sm=False,
        )
    p.lathe("bigbrass", [(0, -0.5), (0.15, -0.3), (0.22, 0)], (0, 0, 0), 12, "x")
    pm = p.mesh("prop")

    def inst(M, keys=None):
        e = bpy.data.objects.new("air", None)
        coll("scene").objects.link(e)
        e.matrix_world = M
        o = put(me, Matrix())
        o.parent = e
        for sd in (-1, 1):
            q = put(pm, T(-6.05, sd * 3.4, zc + 0.7))
            q.parent = e
            drv(q, "rotation_euler", 0, "frame*%f" % (sd * 0.75))
        return e

    return inst


def pinn(g, m, x, y, z, r, h, seg=6, cap="patina"):
    g.lathe(
        m,
        [(r, 0), (r, h * 0.35), (r * 1.25, h * 0.36), (r * 1.25, h * 0.4)],
        (x, y, z),
        seg,
        sm=False,
    )
    g.lathe(
        cap,
        [(r * 1.2, h * 0.4), (r * 0.55, h * 0.62), (r * 0.16, h * 0.95), (0.0, h)],
        (x, y, z),
        seg,
        sm=False,
    )
    g.lathe("bigbrass", [(0, -0.35 * r), (0.3 * r, 0), (0, 0.5 * r)], (x, y, z + h), 8)


def spire(M):
    g = G()

    def tier(z0, z1, r0, r1, m="farC", arch=True, wh=0.7, glow=0.5, butt=True):
        g.lathe(m, [(r0, z0), (r1, z1)], seg=8, sm=False, a0=pi / 8)
        g.lathe(
            "trimF",
            [
                (r1, z1 - 1.4),
                (r1 + 0.5, z1 - 1.2),
                (r1 + 0.5, z1 - 0.9),
                (r1 + 1.2, z1 - 0.3),
                (r1 + 1.2, z1 + 0.2),
                (r1 - 0.6, z1 + 0.3),
            ],
            seg=8,
            sm=False,
            a0=pi / 8,
        )
        ap = math.cos(pi / 8)
        for k in range(8):
            a = k / 8 * 2 * pi + pi / 8
            c, s = math.cos(a), math.sin(a)
            if butt:
                g.boxes(
                    "trimF",
                    [[c * (r0 + 0.5), s * (r0 + 0.5), (z0 + z1) / 2 - 1]],
                    [[2.0, 1.5, z1 - z0 - 2]],
                    0.15,
                    rot=[a],
                )
                pinn(g, "trimF", c * (r0 + 0.7), s * (r0 + 0.7), z1 - 2, 0.8, 7.5)
            a = k / 8 * 2 * pi
            c, s = math.cos(a), math.sin(a)
            R = (r0 + r1) / 2 * ap + 0.06
            w = r0 * 0.17
            h = (z1 - z0) * wh * 0.5
            zc = z0 + (z1 - z0) * 0.22
            for off in (-1, 1):
                u = np.array([-s, c, 0])
                t = np.linspace(0, pi, 9)
                out = (
                    [(-w, 0)]
                    + [(-w * math.cos(q), h + w * 1.5 * math.sin(q)) for q in t]
                    + [(w, 0)]
                )
                B = np.array([c * R, s * R, zc]) + u * off * w * 1.5
                g.fan(
                    "spwin",
                    B + np.array([0, 0, h * 0.5]) + np.array([c, s, 0]) * 0.05,
                    [
                        B + u * p[0] + np.array([0, 0, p[1]]) + np.array([c, s, 0]) * 0.05
                        for p in out
                    ],
                )
                g.tube(
                    "trimF",
                    [
                        B + u * p[0] * 1.1 + np.array([0, 0, p[1]]) + np.array([c, s, 0]) * 0.15
                        for p in out
                    ],
                    0.22,
                    5,
                )
                g.tube(
                    "trimF",
                    [
                        B + np.array([c, s, 0]) * 0.2,
                        B + np.array([0, 0, h + w * 1.3]) + np.array([c, s, 0]) * 0.2,
                    ],
                    0.12,
                    4,
                )

    tier(-14, 24, 13.5, 12.8)
    tier(24, 48, 10.2, 9.6)
    tier(48, 66, 7.4, 7.0)
    for k in range(8):
        a = k / 8 * 2 * pi + pi / 8
        t = np.linspace(0, 1, 8)
        for r0, z0, r1, z1 in ((16.5, 15, 10.2, 34), (11.8, 40, 7.6, 56)):
            P = np.stack(
                [
                    math.cos(a) * (r0 + (r1 - r0) * t),
                    math.sin(a) * (r0 + (r1 - r0) * t),
                    z0 + (z1 - z0) * np.sin(t * pi / 2),
                ],
                -1,
            )
            g.tube("trimF", P, 0.45, 5)
        g.pipe(
            "bigbrass",
            [
                (math.cos(a + 0.2) * 13.6, math.sin(a + 0.2) * 13.6, -10),
                (math.cos(a + 0.2) * 13.3, math.sin(a + 0.2) * 13.3, 26),
                (math.cos(a + 0.2) * 10.2, math.sin(a + 0.2) * 10.2, 28),
                (math.cos(a + 0.2) * 9.8, math.sin(a + 0.2) * 9.8, 46),
            ],
            0.38,
            6.0,
        )
    for k in range(4):
        a = k / 4 * 2 * pi - pi / 2
        c, s = math.cos(a), math.sin(a)
        R = 9.75
        Mq = np.array([[-s, c, 0], [c, s, 0], [0, 0, 1]])
        q = G()
        clockface(q, (0, 0, 0), 3.4, "bigbrass")
        q.done("clk", M @ T(c * R, s * R, 40) @ Rz(a + pi / 2))
    for k in range(8):
        a = k / 8 * 2 * pi + pi / 8
        g.lathe(
            "trimF",
            [(0.75, 66), (0.6, 67), (0.55, 75), (0.8, 76.5)],
            (math.cos(a) * 5.6, math.sin(a) * 5.6, 0),
            8,
        )
    g.lathe("trimF", [(6.6, 76.3), (7.0, 76.6), (7.0, 77.6), (6.2, 78)], seg=8, sm=False, a0=pi / 8)
    g.lathe("bigbrass", [(2.4, 66), (2.2, 70), (1.2, 72), (1.2, 76)], seg=16)
    g.lathe(
        "patina",
        [
            (6.3, 78),
            (6.2, 80),
            (5.6, 82.5),
            (4.4, 85),
            (3.0, 86.8),
            (1.9, 87.6),
            (1.9, 89.2),
            (2.3, 89.4),
            (1.5, 90.5),
            (0.6, 91.5),
            (0.45, 93.5),
            (0, 94.5),
        ],
        seg=24,
    )
    for k in range(12):
        a = k / 12 * 2 * pi
        g.tube(
            "bigbrass",
            [
                (math.cos(a) * r, math.sin(a) * r, z)
                for r, z in ((6.4, 78), (6.3, 80), (5.7, 82.5), (4.5, 85), (3.1, 86.8), (2.0, 87.6))
            ],
            0.16,
            5,
        )
    for k in range(6):
        a = k / 6 * 2 * pi
        t = np.linspace(0, 1, 10)
        g.tube(
            "bigbrass",
            np.stack(
                [
                    np.cos(a + t * 0.9) * (1.5 + 5.2 * np.sin(t * pi * 0.75)),
                    np.sin(a + t * 0.9) * (1.5 + 5.2 * np.sin(t * pi * 0.75)),
                    88 + t * 11,
                ],
                -1,
            ),
            np.linspace(0.35, 0.08, 10),
            6,
        )
    g.done("spire", M)
    c = M @ T(0, 0, 104)
    k = G()
    k.lathe("crysB", [(0, -6.5), (2.6, -1.5), (2.3, 1.5), (0, 8)], seg=6, sm=False)
    o = put(k.mesh("sc"), c)
    drv(o, "rotation_euler", 2, "frame*.008")
    for R, r, ax, w, ti in (
        (12.5, 0.55, (0.35, 0.15), 0.16, 48),
        (10.3, 0.5, (1.25, -0.4), -0.22, 0),
        (8.2, 0.42, (-0.7, 0.8), 0.3, 36),
    ):
        o = put(ringmesh(R, r, "bigbrass", 128, 0.45, 1.8, ti), c @ Rx(ax[0]) @ Ry(ax[1]))
        e = o.rotation_euler
        drv(o, "rotation_euler", 0, "%f+frame*%f" % (e[0], w / 30))
        drv(o, "rotation_euler", 2, "%f+frame*%f" % (e[2], w * 0.7 / 30))
    for k in range(7):
        q = G()
        r = rng(k + 40)
        s = r.uniform(0.6, 1.5)
        q.lathe("crysB", [(0, -s), (s * 0.35, 0), (0, s * 1.3)], seg=5, sm=False)
        a = k / 7 * 2 * pi
        o = put(q.mesh("sh"), c @ T(math.cos(a) * 16, math.sin(a) * 16, r.uniform(-4, 5)))
        drv(o, "location", 2, "%f+.6*sin(frame*.04+%f)" % (o.location[2], k))


def island(seed=0, R=14.0, H=20.0):
    r = rng(seed)
    g = G()
    n = 96
    k = 40
    a = np.arange(n) / n * 2 * pi
    t = np.linspace(0, 1, k)
    ph = r.uniform(0, 6, (8,))
    prof = np.where(
        t < 0.22,
        np.sin(t / 0.22 * pi / 2) ** 0.6,
        np.maximum(1 - (t - 0.22) / 0.78, 0) ** 0.75 * (1 + 0.12 * np.sin(t * 23)),
    )
    P = np.zeros((k, n, 3))
    for i in range(k):
        rr = (
            R
            * prof[i]
            * (
                1
                + 0.16 * np.sin(a * 2 + ph[0])
                + 0.10 * np.sin(a * 3 + ph[1])
                + 0.06 * np.sin(a * 7 + ph[2] + t[i] * 6)
                + 0.05 * np.sin(a * 13 + ph[3] + t[i] * 11)
                + 0.035 * np.sin(a * 23 + t[i] * 17)
            )
        )
        z = np.where(
            t[i] < 0.22,
            -0.02 * R * (t[i] / 0.22) ** 3 * np.ones(n)
            + 0.06 * R * np.cos(t[i] / 0.22 * pi / 2) * (1 + 0.3 * np.sin(a * 2)),
            -H * ((t[i] - 0.22) / 0.78) ** 1.25
            + 0.10 * H * np.sin(a * 5 + ph[4]) * (t[i] - 0.22)
            + 0.05 * H * np.sin(a * 11 + ph[5]) * (t[i] - 0.22),
        )
        P[i] = np.stack([rr * np.cos(a), rr * np.sin(a), z], -1)
    g.grid("rock", P, closev=True)
    for q in range(26):
        aa = r.uniform(0, 2 * pi)
        rr = R * math.sqrt(r.uniform(0.02, 0.8))
        s = r.uniform(1.2, 2.6)
        x, y = rr * math.cos(aa), rr * math.sin(aa)
        nn = 240
        d = nrm(r.normal(size=(nn, 3)))
        p = d * np.array([s, s, s * 1.25]) * r.uniform(0.6, 1.0, (nn, 1)) + [x, y, s * 1.5]
        D = nrm(d + r.normal(0, 0.6, (nn, 3)))
        V, Q, c = leaves(
            p,
            D,
            nrm(np.cross(D, r.normal(size=(nn, 3)))),
            r.uniform(0.4, 0.9, nn),
            r.random(nn),
            "t",
            0.5,
        )
        g.mb.add(V, Q, m=g.i("tree"), cr=c)
        g.tube("wood", [(x, y, -0.2), (x, y, s * 1.4)], 0.18, 5)
    for q in range(3):
        aa = q * 2.1 + seed
        far = R * 0.3
        pinn(
            g,
            "farC",
            far * math.cos(aa),
            far * math.sin(aa),
            0.0,
            1.6 + 0.8 * (q == 0),
            13 + 7 * (q == 0),
            8,
        )
    g.torus("bigbrass", R * 0.62, 0.35, (0, 0, -H * 0.45), "z", 64, 8, 0.6, 1.6)
    g.lathe("crysB", [(0, -3.5), (1.3, -0.5), (1.0, 1.0), (0, 2)], (0, 0, -H * 1.12), 6, sm=False)
    return g.mesh("island")
