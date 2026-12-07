from props import *
import mats

X0 = 5.5
TX = -0.75
EL, AZ = 13.5, -10.5  # sun
SUN = Vector(
    (
        math.sin(math.radians(AZ)) * math.cos(math.radians(EL)),
        math.cos(math.radians(AZ)) * math.cos(math.radians(EL)),
        math.sin(math.radians(EL)),
    )
)


# ------------------------------------------------------------------ noise
def _hs(ix, iy, s):
    n = (ix * 374761393 + iy * 668265263 + s * 974711) & 0x7FFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 0xFFFFFF


def vn(x, y, s=0):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    u = x - xi
    v = y - yi
    u = u * u * (3 - 2 * u)
    v = v * v * (3 - 2 * v)
    return (_hs(xi, yi, s) * (1 - u) + _hs(xi + 1, yi, s) * u) * (1 - v) + (
        _hs(xi, yi + 1, s) * (1 - u) + _hs(xi + 1, yi + 1, s) * u
    ) * v


def fbm(x, y, s=0, o=4):
    return sum(
        vn(x * 2**k + k * 17.3, y * 2**k - k * 9.1, s + k) * 0.5**k for k in range(o)
    ) / sum(0.5**k for k in range(o))


def rn(x, y):
    return 0.040 * (fbm(x * 0.5, y * 0.42, 3, 3) - 0.5)


def camber(x):
    return -0.026 * (np.clip(np.abs(x), 0, 3.2) / 3.2) ** 2


def roadz(x, y):
    return camber(x) + rn(x, y)


# ------------------------------------------------------------------ ground
def cobbles():
    px, py = 0.118, 0.112
    r = rng(1)

    def region(x0, x1, y0, y1, m, name, keep=None, sc=1.0, fan=1.0, flat=0.0):
        ax, ay = px * sc, py * sc
        nx = int((x1 - x0) / ax) + 1
        ny = int((y1 - y0) / ay) + 6
        I, J = np.meshgrid(np.arange(nx), np.arange(-4, ny), indexing="ij")
        I = I.ravel()
        J = J.ravel()
        n = len(I)
        x = x0 + (I + 0.5 * (J % 2)) * ax + r.normal(0, 0.05 * ax, n)
        per = 1.7
        xm = np.mod(x + per / 2, per) - per / 2
        f = fan * (np.sqrt(1.25**2 - xm**2) - 1.1)
        th = fan * np.arctan2(-xm, np.sqrt(1.25**2 - xm**2))
        y = y0 + J * ay + f + r.normal(0, 0.045 * ay, n)
        th = th + r.normal(0, 0.05, n)
        ok = (y > y0) & (y < y1) & (x < x1) & (x > x0)
        for xr in (TX - 0.7175, TX + 0.7175):
            ok &= np.abs(x - xr) > 0.095
        ok &= np.abs(x - TX) > 0.118
        if keep is not None:
            ok &= keep(x, y)
        x, y, th = x[ok], y[ok], th[ok]
        n = len(x)
        su = ax / np.cos(th) * 0.5 * r.uniform(0.89, 0.985, n)
        sv = ay * np.cos(th) * 0.5 * r.uniform(0.89, 0.985, n)
        g = np.linspace(-1, 1, m + 1)
        g = np.sign(g) * np.abs(g) ** (1 - 0.45 * flat)
        U, V = np.meshgrid(g, g, indexing="ij")
        U = U.ravel()
        V = V.ravel()
        p = 3.2 + flat * 5
        h = (np.maximum(1 - np.abs(U) ** p, 0) * np.maximum(1 - np.abs(V) ** p, 0)) ** (
            0.36 - 0.12 * flat
        )
        k = 0.16 * (1 - 0.6 * flat)
        cu = U * (1 - k * V**2 * 0.7)
        cv = V * (1 - k * U**2 * 0.7)
        lx = cu[None] * su[:, None]
        ly = cv[None] * sv[:, None]
        c, s = np.cos(th)[:, None], np.sin(th)[:, None]
        wx = x[:, None] + lx * c - ly * s
        wy = y[:, None] + lx * s + ly * c
        z = (
            roadz(x, y)[:, None]
            + r.normal(0, 0.0024, n)[:, None]
            + (
                r.normal(0, 0.0026, n)[:, None] * U[None]
                + r.normal(0, 0.0026, n)[:, None] * V[None]
            )
            + (0.034 - 0.014 * flat) * (h[None] - 1)
            + 0.0028
            * h[None]
            * (
                np.sin(U[None] * r.uniform(1, 4, n)[:, None] + r.uniform(0, 6, n)[:, None])
                * np.sin(V[None] * r.uniform(1, 4, n)[:, None] + r.uniform(0, 6, n)[:, None])
            )
        )
        ii = np.arange((m + 1) ** 2).reshape(m + 1, m + 1)
        q = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
        Q = (q[None] + np.arange(n)[:, None, None] * (m + 1) ** 2).reshape(-1, 4)
        kk = (m + 1) ** 2
        make_mesh(
            name,
            np.stack([wx, wy, z], -1).reshape(-1, 3),
            Q,
            mats=[MAT["cobble"]],
            attrs={
                "cr": np.repeat(r.random(n), kk),
                "edge": np.tile(1 - h, n),
                "low": np.repeat(np.clip(-rn(x, y) / 0.02, 0, 1), kk),
            },
        )
        print(name, n)

    region(-3.2, 3.2, -1, 14, 9, "cobA")
    region(-3.2, 3.2, 14, 30, 6, "cobB")
    region(-3.2, 3.2, 30, 48, 4, "cobC")
    region(
        -30,
        -3.2,
        20.5,
        48,
        7,
        "cobD",
        lambda x, y: np.hypot(x + 5.0, y - 35.5) > 3.5,
        1.5,
        0.0,
        1.0,
    )
    region(3.2, 14, 36.5, 48, 5, "cobE", None, 1.5, 0.0, 1.0)


def ground():
    cobbles()
    r = rng(5)

    def sheet(name, m, x0, x1, y0, y1, dx, f):
        X, Y = np.meshgrid(np.arange(x0, x1 + dx, dx), np.arange(y0, y1 + dx, dx), indexing="ij")
        P = np.stack([X, Y, f(X, Y)], -1)
        b = MB()
        b.grid(P, 0)
        b.obj(name, [MAT[m]])

    sheet("soil", "soil", -3.3, 3.3, -3, 48, 0.12, lambda x, y: roadz(x, y) - 0.013)
    sheet("soil2", "soil", -40, -3.2, 20, 48.2, 0.6, lambda x, y: rn(x, y) - 0.04)
    sheet("soil3", "soil", 3.2, 18, 36, 48.2, 0.6, lambda x, y: rn(x, y) - 0.04)
    sheet("wat", "water", -3.2, 3.2, -2, 48, 0.4, lambda x, y: camber(x) - 0.0105)
    sheet("wat2", "water", -30, -3.2, 20.6, 48, 1.0, lambda x, y: 0 * x - 0.047)
    b = G()
    Y = np.arange(-3, 48, 0.25)
    for xr in (TX - 0.7175, TX + 0.7175):
        for a, c, z0, m in ((-0.033, 0.033, 0.004, "rail"), (0.062, 0.078, 0.003, "rail")):
            P = np.stack(
                [
                    np.stack([np.full(len(Y), xr + a - 0.004), Y, roadz(xr, Y) - 0.03], -1),
                    np.stack([np.full(len(Y), xr + a), Y, roadz(xr, Y) + z0 - 0.003], -1),
                    np.stack([np.full(len(Y), xr + a + 0.004), Y, roadz(xr, Y) + z0], -1),
                    np.stack([np.full(len(Y), xr + c - 0.004), Y, roadz(xr, Y) + z0], -1),
                    np.stack([np.full(len(Y), xr + c), Y, roadz(xr, Y) + z0 - 0.003], -1),
                    np.stack([np.full(len(Y), xr + c + 0.004), Y, roadz(xr, Y) - 0.03], -1),
                ]
            )
            b.grid(m, P)
    for sx in (-1, 1):
        xx = TX + sx * 0.062
        P = np.stack(
            [
                np.stack([np.full(len(Y), xx - 0.016), Y, roadz(xx, Y) - 0.05], -1),
                np.stack([np.full(len(Y), xx - 0.013), Y, roadz(xx, Y) + 0.003], -1),
                np.stack([np.full(len(Y), xx + 0.013), Y, roadz(xx, Y) + 0.003], -1),
                np.stack([np.full(len(Y), xx + 0.016), Y, roadz(xx, Y) - 0.05], -1),
            ]
        )
        b.grid("brassw", P, sm=False)
    b.grid(
        "glassc",
        np.stack(
            [
                np.stack([np.full(len(Y), TX + d), Y, roadz(TX, Y) - 0.002], -1)
                for d in (-0.05, 0.05)
            ]
        ),
    )
    b.grid(
        "aethx",
        np.stack(
            [
                np.stack([np.full(len(Y), TX + d), Y, roadz(TX, Y) - 0.04 + e], -1)
                for d, e in ((-0.05, 0.0), (-0.025, 0.018), (0, 0.026), (0.025, 0.018), (0.05, 0))
            ]
        ),
    )
    b.done("rails")
    for sd, ye in ((-1, 20.2), (1, 36.5)):
        k = G()
        y = -2.0
        while y < ye:
            l = r.uniform(0.8, 1.25)
            k.boxes(
                "granite",
                [[sd * 3.36, y + l / 2, 0.02 + r.normal(0, 0.003)]],
                [[0.30, l - 0.008, 0.22]],
                0.022,
                rot=[r.normal(0, 0.004)],
            )
            y += l
        y = -2.0
        C = []
        S = []
        cr = []
        Ms = []
        while y < ye:
            l = r.uniform(0.5, 0.85)
            x = 3.52
            while x < X0 - 0.05:
                w = min(r.uniform(0.5, 1.0), X0 + 0.1 - x)
                w = w if X0 - 0.05 - (x + w) > 0.3 else X0 + 0.05 - x
                C.append([sd * (x + w / 2), y + l / 2, 0.085 + r.normal(0, 0.0025)])
                S.append([w - 0.011, l - 0.011, 0.09])
                cr.append(r.random())
                tx, ty = r.normal(0, 0.0035, 2)
                Ms.append(np.array([[1, 0, tx], [0, 1, ty], [-tx, -ty, 1]]))
                x += w
            y += l
        k.mb.boxes(C, S, 0.010, k.i("flag"), M=np.array(Ms), cr=np.array(cr))
        k.quad(
            "soil",
            (sd * 3.3, -3, 0.112),
            (sd * 6, -3, 0.112),
            (sd * 6, ye, 0.112),
            (sd * 3.3, ye, 0.112),
        )
        k.box("granite", sd * 3.22, sd * 5.6, ye - 0.02, ye + 0.28, -0.1, 0.125, 0.02)
        k.done("walk")
    g = G()
    g.lathe(
        "brassw",
        [
            (0, 0.012),
            (0.06, 0.012),
            (0.07, 0.006),
            (0.12, 0.006),
            (0.13, 0.013),
            (0.2, 0.013),
            (0.21, 0.005),
            (0.25, 0.005),
            (0.26, 0.014),
            (0.33, 0.014),
            (0.34, -0.02),
        ],
        (1.5, 5.6, float(roadz(1.5, 5.6)) - 0.006),
        40,
    )
    for k in range(12):
        a = k / 12 * 2 * pi
        g.boxes(
            "teal",
            [[1.5 + math.cos(a) * 0.23, 5.6 + math.sin(a) * 0.23, float(roadz(1.5, 5.6)) + 0.001]],
            [[0.02, 0.06, 0.006]],
            0.001,
            rot=[a + 0.6],
        )
    g.done("hole")
    r = rng(77)
    n = 900
    sd = np.where(r.random(n) < 0.6, 1.0, -1.0)
    ingut = r.random(n) < 0.55
    x = np.where(
        ingut,
        3.17 - np.abs(r.normal(0, 0.22, n)),
        np.minimum(3.6 + np.abs(r.normal(0, 0.9, n)), 5.3),
    )
    x = x * sd
    y = r.uniform(1, 34, n)
    ok = (sd > 0) | (y < 20)
    x, y, ingut = x[ok], y[ok], ingut[ok]
    n = len(x)
    z = np.where(ingut, roadz(x, y) + 0.006, 0.136)
    a = r.uniform(0, 6.28, n)
    D = nrm(np.stack([np.cos(a), np.sin(a), r.uniform(-0.1, 0.35, n)], -1))
    S = nrm(np.stack([-np.sin(a), np.cos(a), r.normal(0, 0.2, n)], -1))
    V, Q, cc = leaves(
        np.stack([x, y, z], -1), D, S, r.uniform(0.025, 0.06, n), r.random(n), "l", 0.4
    )
    g = G()
    g.mb.add(V, Q, m=g.i("litter"), cr=cc)
    g.done("litter")
    # balustrade at the terrace edge
    b = G()
    W = ((-30, 11),)
    for x0, x1 in W:
        b.box("trim", x0, x1, 47.6, 48.2, -0.5, 0.28, 0.03)
        b.box("trim", x0, x1, 47.62, 48.18, 0.98, 1.16, 0.04)
        n = int((x1 - x0) / 0.3)
        g2 = G()
        g2.lathe(
            "trim",
            [
                (0.09, 0),
                (0.09, 0.06),
                (0.05, 0.1),
                (0.06, 0.16),
                (0.105, 0.32),
                (0.06, 0.52),
                (0.05, 0.6),
                (0.09, 0.65),
                (0.09, 0.7),
            ],
            seg=12,
        )
        me = g2.mesh("bal")
        for k in range(n):
            put(me, T(x0 + (k + 0.5) * 0.3, 47.9, 0.28))
        for k in range(int((x1 - x0) / 4) + 1):
            b.box("trim", x0 + k * 4 - 0.3, x0 + k * 4 + 0.3, 47.55, 48.25, -0.5, 1.25, 0.03)
            b.lathe(
                "trim",
                [
                    (0.22, 1.25),
                    (0.24, 1.32),
                    (0.1, 1.42),
                    (0.18, 1.55),
                    (0.25, 1.75),
                    (0.18, 1.95),
                    (0.06, 2.05),
                    (0, 2.1),
                ],
                (x0 + k * 4, 47.9, 0),
                14,
            )
    b.done("balu")


def RM(y1):
    return T(X0, y1, 0) @ Rz(-pi / 2)


def LM(y0):
    return T(-X0, y0, 0) @ Rz(pi / 2)


def street():
    facade(
        "R1",
        RM(13.0),
        11.0,
        "brickR",
        "trim",
        4.4,
        (
            (shop, 5.6, dict(col="green", sign="ALEMBIC & DAUGHTERS", kind="pot")),
            (shop, 5.4, dict(col="navy", sign="AETHER LAMPS", kind="clk", door="l")),
        ),
        ((3.6, "A"), (3.3, "D"), (3.0, "C")),
        4,
        "mansard",
        1,
        planters=0.5,
        ivy=0,
    )
    facade(
        "R2",
        RM(24.0),
        11.0,
        "lime",
        "trim",
        5.0,
        (
            (archu, 3.6, dict(kind="machine")),
            (archu, 3.8, dict(kind="door")),
            (archu, 3.6, dict(kind="machine")),
        ),
        ((3.7, "F"), (3.2, "D")),
        3,
        "flat",
        2,
        fr="iron",
    )
    facade(
        "R3",
        RM(36.0),
        12.0,
        "stucco",
        "trim",
        4.4,
        (
            (shop, 6.0, dict(col="oxblood", sign="THE GILDED COG", kind="clk", awn="awnR")),
            (shop, 6.0, dict(col="green", sign="STARGLASS", kind="pot", awn="awnG")),
        ),
        ((3.5, "E"), (3.3, "B"), (3.0, "C")),
        5,
        "mansard",
        3,
        planters=0.7,
        ivy=2,
    )
    facade(
        "L1",
        LM(1.5),
        11.0,
        "grey",
        "trim",
        4.4,
        (
            (shop, 6.0, dict(col="oxblood", sign="MADAME VESPER  ORACLE", kind="pot", awn="awnR")),
            (archu, 5.0, dict(kind="door", wall="grey")),
        ),
        ((3.6, "E"), (3.2, "B"), (3.0, "C")),
        4,
        "mansard",
        4,
        planters=0.8,
        ivy=2,
    )
    facade(
        "L2",
        LM(12.5),
        7.0,
        "brickD",
        "trim",
        4.4,
        ((shop, 7.0, dict(col="navy", sign="CLOCKWORK  SONGBIRDS", kind="clk", door="l")),),
        ((3.6, "A"), (3.2, "B")),
        3,
        "mansard",
        6,
        planters=0.8,
        ivy=1,
    )
    b = G()
    b.box("brickD", X0, X0 + 9, -45, 1.9, 0, 14, 0.01)
    b.box("brickD", -X0 - 9, -X0, -45, 1.4, 0, 14, 0.01)
    b.box("brickY", -14, 14, -60, -46, 0, 16, 0.01)
    b.quad("soil", (-6, -45, 0), (6, -45, 0), (6, -2.9, 0), (-6, -2.9, 0))
    b.done("back")
    # corner turret on L2
    g = G()
    c = (-X0 + 0.1, 19.5, 0)
    g.lathe(
        "trim",
        [
            (0.0, 2.75),
            (0.12, 2.85),
            (0.2, 3.05),
            (0.12, 3.15),
            (0.3, 3.2),
            (0.45, 3.3),
            (0.5, 3.42),
            (0.56, 3.46),
            (0.56, 3.54),
            (0.72, 3.6),
            (0.86, 3.75),
            (0.9, 3.86),
            (0.98, 3.9),
            (0.98, 3.99),
            (1.12, 4.02),
            (1.3, 4.2),
            (1.38, 4.36),
            (1.46, 4.4),
            (1.62, 4.5),
            (1.66, 4.58),
            (1.66, 4.74),
            (1.5, 4.8),
        ],
        c,
        48,
    )
    [
        g.tube(
            "trim",
            [
                (c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, z)
                for q, z in (
                    (0.58, 3.55),
                    (0.76, 3.62),
                    (0.9, 3.77),
                    (1.0, 3.92),
                    (1.16, 4.03),
                    (1.34, 4.2),
                    (1.42, 4.36),
                )
            ],
            0.05,
            6,
        )
        for a in np.arange(18) / 18 * 2 * pi
    ]
    g.lathe("brickD", [(1.5, 4.8), (1.5, 13.0)], c, 40)
    for z in (7.9, 11.2):
        g.lathe(
            "trim",
            [(1.5, z), (1.62, z + 0.05), (1.66, z + 0.15), (1.66, z + 0.25), (1.5, z + 0.3)],
            c,
            40,
        )
    g.lathe(
        "trim",
        [
            (1.5, 12.9),
            (1.6, 13.0),
            (1.65, 13.2),
            (1.95, 13.4),
            (2.0, 13.6),
            (2.0, 13.7),
            (1.7, 13.8),
        ],
        c,
        40,
    )
    g.lathe(
        "patina",
        [
            (1.75, 13.75),
            (1.9, 14.2),
            (1.85, 14.8),
            (1.5, 15.5),
            (0.95, 16.1),
            (0.5, 16.6),
            (0.3, 17.2),
            (0.22, 18.0),
        ],
        c,
        40,
    )
    g.lathe(
        "gold",
        [
            (0.22, 18),
            (0.3, 18.1),
            (0.12, 18.25),
            (0.25, 18.5),
            (0.3, 18.7),
            (0.2, 18.95),
            (0.05, 19.1),
            (0.03, 20.4),
            (0, 20.5),
        ],
        c,
        20,
    )
    for k in range(10):
        a = k / 10 * 2 * pi
        g.tube(
            "patina",
            [
                (c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, z)
                for q, z in (
                    (1.77, 13.75),
                    (1.92, 14.2),
                    (1.87, 14.8),
                    (1.52, 15.5),
                    (0.97, 16.1),
                    (0.52, 16.6),
                )
            ],
            0.04,
            6,
        )
    for z in (5.6, 8.7, 11.6):
        for a in (-pi * 0.5, -pi * 0.2, pi * 0.1):
            M = T(*c) @ Rz(a + pi / 2) @ T(0, -1.34, z)
            h = 1.5 if z < 11 else 0.9
            g3 = G()
            o = outline(0.7, h, 0.35)
            g3.surround("trim", o, [(p[0], p[1] * 1.2 + 0.14) for p in ARCHI])
            g3.box("trim", -0.5, 0.5, -0.34, 0.1, -0.12, 0, 0.02)
            g3.done("ts", M)
            put(window(0.7, h, 0.35, 2), M)
    g.done("turret")
    # projecting clock
    g = G()
    g.tube("iron", [(0, 0, 0.9), (1.9, 0, 0.9)], 0.04, 8)
    g.tube("iron", [(0, 0, 0.0), (1.0, 0, 0.5), (1.9, 0, 0.9)], 0.03, 8)
    g.tube("iron", [(1.35, 0, 0.9), (1.35, 0, 0.62)], 0.03, 8)
    t = np.linspace(0, 5.2, 30)
    g.tube(
        "iron",
        np.stack([0.5 + 0.05 * t * np.cos(t), 0 * t, 0.55 + 0.05 * t * np.sin(t)], -1),
        0.016,
        6,
    )
    clockface(g, (1.35, 0, -0.18), 0.78)
    g.done("pclock", T(X0, 17.2, 6.6) @ Rz(pi))
    g = G()
    g.tube("iron", [(0, 0, 0), (1.5, 0, 0)], 0.025, 8)
    g.tube("iron", [(0, 0, -0.6), (1.0, 0, 0)], 0.016, 8)
    g.done("sb", T(-X0, 9.2, 4.0))
    s = G()
    s.lathe("navy", [(0, -0.03), (0.46, -0.03), (0.46, 0.03), (0, 0.03)], (0, 0, -0.62), 40, "y")
    s.torus("gold", 0.46, 0.03, (0, 0, -0.62), "y", 40, 8)
    for sd in (-0.04, 0.04):
        s.lathe("gold", [(0, sd), (0.1, sd)], (0, 0, -0.62), 24, "y")
        [
            s.boxes(
                "gold",
                [[math.cos(a) * 0.26, sd, -0.62 + math.sin(a) * 0.26]],
                [[0.22, 0.015, 0.035]],
                0.004,
                M=rotM(a)[None],
            )
            for a in np.arange(8) / 8 * 2 * pi
        ]
    for x in (-0.25, 0.25):
        s.tube("ironm", [(x, 0, 0), (x, 0, -0.24)], 0.01, 6)
    o = s.done("sign", T(-X0 + 1.0, 9.2, 4.0))
    drv(o, "rotation_euler", 0, ".06*sin(frame*.07)+.03*sin(frame*.17)")
    bridge(16.6)
    for y, z, mm, ph, sd in (
        (14.0, 8.6, "bannerR", 0.0, 1),
        (21.6, 8.6, "banner", 2.0, 1),
        (27.2, 8.2, "bannerR", 3.0, 1),
        (10.6, 8.4, "banner", 1.0, -1),
    ):
        x = sd * (X0 - 0.75)
        ban(T(x, y, z), mm, ph, 0.95, 2.6)
        gg = G()
        gg.tube("iron", [(sd * X0, y, z), (x - sd * 0.65, y, z)], 0.022, 8)
        gg.tube("iron", [(sd * X0, y, z + 0.5), (x, y, z)], 0.012, 6)
        gg.done("pole")
    g = G()
    for y0, z0, y1, z1, sg in (
        (9.0, 6.2, 10.5, 7.0, 0.5),
        (12.6, 7.6, 12.2, 6.6, 0.6),
        (9.6, 6.4, 15.0, 9.4, 0.4),
    ):
        t = np.linspace(0, 1, 24)
        g.tube(
            "black",
            np.stack(
                [-X0 + 2 * X0 * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t - sg * 4 * t * (1 - t)],
                -1,
            ),
            0.009,
            5,
        )
    for R in (4.6, 5.5):
        g.lathe(
            "brassw",
            [(R, -0.012), (R + 0.015, -0.004), (R + 0.08, -0.004), (R + 0.095, -0.012)],
            (-5, 35.5, 0),
            120,
        )
    g.lathe(
        "teal",
        [(5.02, -0.012), (5.03, -0.006), (5.075, -0.006), (5.085, -0.012)],
        (-5, 35.5, 0),
        120,
    )
    for q in range(24):
        a = q / 24 * 2 * pi
        g.boxes(
            "brassw",
            [[-5 + math.cos(a) * 4.83, 35.5 + math.sin(a) * 4.83, -0.006]],
            [[0.30, 0.035, 0.012]],
            0.003,
            rot=[a],
        )
        g.boxes(
            "teal",
            [[-5 + math.cos(a + 0.13) * 5.28, 35.5 + math.sin(a + 0.13) * 5.28, -0.006]],
            [[(0.22, 0.1)[q % 2], 0.03, 0.01]],
            0.002,
            rot=[a + (0.13, 0.9)[q % 2]],
        )
    g.done("runes")
    # wall pipes
    g = G()
    for x, y0, y1, z, r, m in (
        (X0 - 0.16, 13.1, 23.8, 5.35, 0.11, "copper"),
        (X0 - 0.14, 13.1, 23.8, 5.65, 0.06, "ironm"),
        (-X0 + 0.16, 12.6, 18.6, 4.75, 0.10, "copper"),
        (X0 - 0.15, 24.2, 35.8, 4.75, 0.09, "ironm"),
    ):
        g.pipe(m, [(x, y0, z), (x, y1, z)], r, 1.3, "brass")
    for x, y, h, r, m in (
        (X0 - 0.16, 13.05, 15, 0.10, "copper"),
        (X0 - 0.13, 23.95, 13, 0.08, "ironm"),
        (-X0 + 0.16, 12.5, 14, 0.10, "ironm"),
        (X0 - 0.15, 12.75, 9, 0.06, "brass"),
        (-X0 + 0.13, 12.8, 11, 0.055, "copper"),
    ):
        g.pipe(m, [(x, y, 0), (x, y, h)], r, 1.5, "brass")
    g.pipe(
        "copper",
        [
            (X0 - 0.2, 19.6, 0.1),
            (X0 - 0.2, 19.6, 3.2),
            (X0 - 0.2, 18.4, 3.2),
            (X0 - 0.2, 18.4, 5.35),
        ],
        0.09,
        0.9,
        "brass",
    )
    (
        g.lathe("brass", [(0.0, -0.1), (0.16, -0.1), (0.18, -0.05), (0.18, 0)], (0, 0, 0), 24, "x")
        if 0
        else None
    )
    g.done("pipes")
    # furniture
    L = lamp()
    h2 = G()
    head(h2, 0)
    for x, y in (
        (-3.62, 5.2),
        (-3.62, 13.6),
        (-3.62, 19.9),
        (3.62, 8.2),
        (3.62, 19.5),
        (3.62, 30.5),
        (-12, 30),
        (-20, 42),
        (6.5, 44),
    ):
        put(L, T(x, y, 0.12 if y < 37 and abs(x) < 5 else 0.0) @ Rz(pi / 2))
    carriage(T(2.35, 12.6, roadz(2.35, 12.6).item()) @ Rz(0.04))
    b = barrel()
    c = crate()
    for x, y, a, k in (
        (-5.0, 7.6, 0.3, c),
        (-5.05, 8.35, 0.1, c),
        (-4.5, 7.9, 0.8, b),
        (5.0, 13.4, 0.2, b),
        (4.95, 14.15, 1.0, b),
        (5.02, 21.9, 0.3, c),
    ):
        put(k, T(x, y, 0.13) @ Rz(a))
    put(crate(0.5), T(-5.02, 7.9, 0.83) @ Rz(0.5))
    bo = bollard()
    for y in np.arange(15.5, 24.3, 2.1):
        put(bo, T(3.62, y, 0.12))
    for x in np.arange(-3.2, 3.3, 1.6):
        put(bo, T(x, 37.5, 0)) if abs(x - TX) > 1 else None
    u = urn()
    for x, y, k in (
        (4.85, 16.6, "flR"),
        (4.85, 20.4, "flP"),
        (-4.9, 11.9, "flW"),
        (-4.9, 9.4, "flP"),
        (-4.9, 12.4, "flR"),
        (4.9, 30.0, "flW"),
        (-6.4, 23.5, "flR"),
    ):
        put(u, T(x, y, 0.12 if y < 20 or x > 0 else 0.0))
        put(bush(k, 1, 700, (0.42, 0.42, 0.40), 110), T(x, y, 0.9 if y < 20 or x > 0 else 0.8))
    orrery(T(-5.0, 35.5, 0))
    fl = floatlantern()
    rg = ringmesh(0.30, 0.010, "gold", 48, 0.5, 1.6, 12)
    r = rng(8)
    for k, (x, y, z) in enumerate(
        (
            (-2.6, 7.2, 4.0),
            (2.7, 9.6, 4.5),
            (-2.9, 12.2, 5.0),
            (1.9, 18.5, 4.9),
            (-2.2, 20.5, 4.3),
            (2.9, 23.0, 4.2),
            (-1.2, 26.5, 5.2),
            (2.2, 29.0, 4.6),
            (-3.0, 30.5, 4.4),
            (0.6, 33.0, 5.6),
            (-8, 30, 4.2),
            (-12, 36, 5.0),
            (3.0, 14.0, 4.1),
            (-9, 41, 4.4),
        )
    ):
        o = put(fl, T(x, y, z) @ Rz(k))
        drv(o, "location", 2, "%f+.07*sin(frame*%f+%f)" % (z, 0.05 + 0.01 * (k % 3), k * 1.7))
        drv(o, "rotation_euler", 2, "frame*.006+%f" % k)
        o = put(rg, T(x, y, z) @ Rx(0.3))
        drv(o, "location", 2, "%f+.07*sin(frame*%f+%f)" % (z - 0.1, 0.05 + 0.01 * (k % 3), k * 1.7))
        drv(o, "rotation_euler", 0, ".35+.2*sin(frame*.03+%f)" % k)
        drv(o, "rotation_euler", 2, "frame*.03+%f" % k)
    for x, y, z, e, col in (
        (4.6, 9.5, 2.7, 60, (1, 0.68, 0.36)),
        (-4.6, 15.8, 2.7, 50, (1, 0.68, 0.36)),
        (-4.6, 5.5, 2.7, 50, (1, 0.68, 0.36)),
        (5.9, 14.6, 1.2, 90, (1, 0.42, 0.12)),
        (5.9, 21.8, 1.2, 90, (1, 0.42, 0.12)),
    ):
        q = bpy.data.lights.new("p", "POINT")
        q.energy = e
        q.color = col
        q.shadow_soft_size = 0.15
        o = bpy.data.objects.new("p", q)
        o.location = (x + (1.6 if x > 0 and x < 5.5 else (-1.6 if x < 0 else 1.2)), y, z)
        coll("scene").objects.link(o)


def doorlights():
    for x, y, z, e in (
        (X0 + 0.42, 8.35, 2.75, 16),
        (X0 + 0.42, 6.55, 2.75, 16),
        (-X0 - 0.42, 13.55, 2.75, 14),
        (X0 + 0.42, 30.8, 2.75, 14),
    ):
        q = bpy.data.lights.new("d", "POINT")
        q.energy = e
        q.color = (1.0, 0.70, 0.40)
        q.shadow_soft_size = 0.06
        o = bpy.data.objects.new("d", q)
        o.location = (x, y, z)
        coll("scene").objects.link(o)


# ------------------------------------------------------------------ far city
def hz(x, y):
    t = np.clip((y - 105) / 230, 0, 1)
    t = t * t * (3 - 2 * t)
    q = np.clip((y - 430) / 400, 0, 1)
    return (
        -15
        + t * (24 * np.exp(-(((x - 25) / 150) ** 2)) + 4) * (1 - 0.8 * q)
        + 7 * (fbm(x * 0.012, y * 0.012, 9, 3) - 0.5) * np.clip((y - 60) / 60, 0, 1)
    )


def house(seed):
    g = G()
    r = rng(seed)
    w, d, h = r.uniform(8, 14), r.uniform(8, 12), r.uniform(10, 20)
    m = ["farA", "farB", "farC"][seed % 3]
    kind = seed % 6
    z0 = -9

    def walls(x0, x1, y0, y1, z0, z1, mm):
        for a, b in (
            ((x0, y0), (x1, y0)),
            ((x1, y0), (x1, y1)),
            ((x1, y1), (x0, y1)),
            ((x0, y1), (x0, y0)),
        ):
            g.quad(mm, (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1))
        g.box("trimF", x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, z1 - 0.3, z1 + 0.15, 0.05)

    if kind in (0, 1, 3):
        walls(-w / 2, w / 2, -d / 2, d / 2, z0, h, m)
        hr = r.uniform(4, 7)
        e = 0.5
        for sd in (-1, 1):
            g.quad(
                "slateF",
                (-w / 2 - e, sd * (d / 2 + e), h - 0.2),
                (w / 2 + e, sd * (d / 2 + e), h - 0.2),
                (w / 2 + e, 0, h + hr),
                (-w / 2 - e, 0, h + hr),
            )
        for x in (-w / 2, w / 2):
            g.fan(m, (x, 0, h + hr * 0.4), [(x, -d / 2, h), (x, 0, h + hr), (x, d / 2, h)])
        for k in range(int(w / 3.2)):
            x = -w / 2 + 1.8 + k * 3.2
            g.box(m, x - 0.6, x + 0.6, -d / 2 + 0.3, -d / 2 + 2.5, h + 0.6, h + 2.4, 0.02)
            g.box("patina", x - 0.8, x + 0.8, -d / 2 + 0.1, -d / 2 + 2.6, h + 2.4, h + 2.6, 0.02)
            g.box("spwin", x - 0.3, x + 0.3, -d / 2 + 0.27, -d / 2 + 0.3, h + 1.0, h + 2.1, 0.01)
        for k in range(2):
            x = (-1, 1)[k] * (w / 2 - 1.2)
            g.box("brickF", x - 0.7, x + 0.7, -0.5, 0.5, h + hr * 0.4, h + hr + 2.0, 0.03)
            [
                g.lathe("brickF", [(0.2, 0), (0.17, 0.9)], (x - 0.35 + 0.7 * q, 0, h + hr + 2.0), 8)
                for q in range(2)
            ]
        if kind == 3:
            g.lathe(m, [(2.4, z0), (2.4, h + 3)], (-w / 2, -d / 2, 0), 12, sm=False)
            g.lathe(
                "trimF", [(2.4, h + 2.6), (2.9, h + 2.9), (2.9, h + 3.2)], (-w / 2, -d / 2, 0), 12
            )
            g.lathe(
                "slateF",
                [(3.0, h + 3.2), (1.6, h + 6.5), (0.4, h + 10.5), (0, h + 12)],
                (-w / 2, -d / 2, 0),
                16,
            )
    elif kind == 2:
        walls(-w / 2, w / 2, -d / 2, d / 2, z0, h, m)
        g.lathe(
            "trimF",
            [(w * 0.4, h), (w * 0.4, h + 2.5), (w * 0.43, h + 2.6), (w * 0.43, h + 3)],
            seg=24,
        )
        g.lathe(
            "patina",
            [
                (w * 0.4 * math.cos(t), h + 3 + w * 0.42 * math.sin(t))
                for t in np.linspace(0, pi / 2 * 0.94, 10)
            ],
            seg=28,
        )
        g.lathe(
            "trimF",
            [
                (w * 0.07, h + 3 + w * 0.39),
                (w * 0.07, h + 3.9 + w * 0.42),
                (w * 0.085, h + 4.0 + w * 0.42),
                (w * 0.03, h + 4.6 + w * 0.42),
            ],
            seg=12,
        )
        g.lathe(
            "bigbrass",
            [
                (w * 0.02, h + 4.5 + w * 0.42),
                (w * 0.012, h + 5.6 + w * 0.42),
                (0, h + 6.6 + w * 0.42),
            ],
            seg=8,
        )
        for k in range(16):
            a = k / 16 * 2 * pi
            g.box(
                "spwin",
                w * 0.405 * math.cos(a) - 0.2,
                w * 0.405 * math.cos(a) + 0.2,
                w * 0.405 * math.sin(a) - 0.2,
                w * 0.405 * math.sin(a) + 0.2,
                h + 0.5,
                h + 2.1,
                0.02,
            )
        for sx in (-1, 1):
            for sy in (-1, 1):
                pinn(g, "trimF", sx * (w / 2 - 0.6), sy * (d / 2 - 0.6), h, 0.7, 4.5)
    elif kind == 4:
        R = r.uniform(3, 4.2)
        H = h + r.uniform(8, 16)
        g.lathe(m, [(R * 1.15, z0), (R, h * 0.6), (R, H)], seg=8, sm=False)
        g.lathe("trimF", [(R, H - 1), (R + 0.9, H - 0.4), (R + 0.9, H + 0.3)], seg=8, sm=False)
        g.lathe("trimF", [(R * 0.8, H), (R * 0.8, H + 3.2), (R, H + 3.4)], seg=8, sm=False)
        g.lathe(
            "patina" if seed % 2 else "slateF",
            [(R * 1.05, H + 3.3), (R * 0.5, H + 8), (R * 0.12, H + 14), (0, H + 16)],
            seg=8,
            sm=False,
        )
        for k in range(8):
            a = (k + 0.5) / 8 * 2 * pi
            g.box(
                "spwin",
                R * 0.76 * math.cos(a) - 0.35,
                R * 0.76 * math.cos(a) + 0.35,
                R * 0.76 * math.sin(a) - 0.35,
                R * 0.76 * math.sin(a) + 0.35,
                H + 0.5,
                H + 2.6,
                0.02,
            )
            pinn(g, "trimF", (R + 0.5) * math.cos(a), (R + 0.5) * math.sin(a), H, 0.4, 3.4)
        walls(-w / 2, w / 2, 0, d, z0, h * 0.7, m)
        g.quad(
            "slateF",
            (-w / 2, -0.3, h * 0.7),
            (w / 2, -0.3, h * 0.7),
            (w / 2, d / 2, h * 0.7 + 4),
            (-w / 2, d / 2, h * 0.7 + 4),
        )
    else:
        walls(-w / 2, w / 2, -d / 2, d / 2, z0, h * 0.75, "farB")
        n = 3
        for k in range(n):
            x0 = -w / 2 + k * w / n
            g.quad(
                "slateF",
                (x0, -d / 2, h * 0.75),
                (x0, d / 2, h * 0.75),
                (x0 + w / n, d / 2, h * 0.75 + 2.6),
                (x0 + w / n, -d / 2, h * 0.75 + 2.6),
            )
            g.quad(
                "spwin",
                (x0 + w / n, -d / 2, h * 0.75),
                (x0 + w / n, d / 2, h * 0.75),
                (x0 + w / n, d / 2, h * 0.75 + 2.6),
                (x0 + w / n, -d / 2, h * 0.75 + 2.6),
            )
            g.fan(
                "farB",
                (x0 + w / n * 0.6, -d / 2, h * 0.75 + 0.8),
                [
                    (x0, -d / 2, h * 0.75),
                    (x0 + w / n, -d / 2, h * 0.75 + 2.6),
                    (x0 + w / n, -d / 2, h * 0.75),
                ],
            )
        for k in range(2):
            x = (-1, 1)[k] * w * 0.3
            H = h + r.uniform(10, 20)
            g.lathe(
                "brickF",
                [(1.5, 0), (1.0, H), (1.3, H + 0.3), (1.3, H + 1), (0.8, H + 1)],
                (x, d * 0.3, 0),
                16,
            )
            [
                g.lathe(
                    "bigbrass",
                    [
                        (1.52 - 0.5 * q / H, q),
                        (1.6 - 0.5 * q / H, q + 0.1),
                        (1.6 - 0.5 * q / H, q + 0.5),
                        (1.5 - 0.5 * q / H, q + 0.6),
                    ],
                    (x, d * 0.3, 0),
                    16,
                )
                for q in (H * 0.4, H * 0.7, H * 0.9)
            ]
        g.lathe(
            "bigbrass",
            [(2.6, 0), (2.6, 4), (2.2, 5.2), (1.2, 5.9), (0, 6.1)],
            (0, -d / 2 + 1, h * 0.75 - 1),
            24,
        )
    return g.mesh("h%d" % seed)


def mtn(k):
    s = Sh("mt%d" % k)
    mats.fin(
        "mt%d" % k,
        s,
        s.n(
            "Emission",
            None,
            0,
            Color=((0.30, 0.33, 0.41), (0.40, 0.43, 0.51), (0.50, 0.53, 0.60))[k],
            Strength=0.8,
        ),
    )
    return MAT["mt%d" % k]


def far():
    r = rng(3)
    kit = [house(s) for s in range(18)]
    n = 0
    SX, SY = -14.0, 236.0
    y = 64.0
    while y < 440:
        st = 9.5 + y * 0.02
        x = -(45 + y * 0.62)
        while x < (30 + y * 0.55):
            xx = x + r.uniform(-2, 2)
            yy = y + r.uniform(-4, 4)
            s = r.uniform(0.75, 1.15) * (1 + 0.0006 * y)
            if math.hypot(xx - SX, yy - SY) > 24 and not (yy < 100 and abs(xx + 10) < 14 and 0):
                k = int(r.integers(0, 18))
                if (k % 6 in (4, 5) and r.random() < 0.45) or (k % 6 == 4 and yy < 135):
                    k = k // 6 * 6
                z = float(hz(xx, yy))
                z = z - (5 if yy < 110 else 0)
                put(
                    kit[k],
                    T(xx, yy, z)
                    @ Rz(r.normal(0, 0.22) + (0 if r.random() < 0.8 else pi / 2))
                    @ Matrix.Scale(s * (0.8 if yy < 110 else 1.0), 4),
                )
                n += 1
            x += st * r.uniform(1.0, 1.5)
        y += 13 + y * 0.02
    print("far", n)
    X, Y = np.meshgrid(np.linspace(-520, 520, 130), np.linspace(48.5, 900, 110), indexing="ij")
    b = MB()
    b.grid(np.stack([X, Y, hz(X, Y)], -1))
    b.obj("terr", [MAT["terr"]])
    # mountains
    for k, (yy, hh, s) in enumerate(((1700, 230, 3), (2600, 420, 5), (4200, 760, 8))):
        a = np.linspace(-1.2, 1.2, 420)
        f = fbm(a * 5 + s * 3, 0 * a + s, s, 6)
        f2 = 1 - np.abs(2 * fbm(a * 9 + s, 0 * a + 3.0, s + 9, 5) - 1)
        H = hh * (0.35 + 1.1 * f * f2)
        rows = [
            np.stack([np.sin(a) * yy * q, np.cos(a) * yy * q, -40 + H * w], -1)
            for q, w in ((0.8, 0), (0.92, 0.55), (1.0, 1.0), (1.1, 0.4))
        ]
        b = MB()
        b.grid(np.array(rows))
        b.obj("mt%d" % k, [mtn(k)])
    spire(T(SX, SY, 1))
    # viaduct + train
    g = G()
    yv = 118.0
    for k in range(-26, 5):
        x = k * 9.0
        g.panel("trimF", x - 4.5, x + 4.5, -18, 9.6, (x, 6.6, -18, 21.4, 3.3), 4.6, y=yv)
        g.surround(
            "trimF",
            outline(6.6, 21.4, 3.3, 14, x, -18),
            [(0, 0), (0, 0.25), (0.5, 0.25), (0.5, 0)],
            y=yv,
        )
        g.box("trimF", x - 5.3, x - 3.7, yv - 0.5, yv + 5.1, 2.6, 3.2, 0.06)
        g.box("trimF", x - 4.9, x - 4.1, yv - 0.4, yv, 3.2, 9.6, 0.06)
        g.box("trimF", x - 5.1, x - 3.9, yv - 0.8, yv, -18, 2.6, 0.1)
    g.box("trimF", -239, 41, yv - 0.8, yv + 5.4, 9.4, 9.9, 0.1)
    g.box("trimF", -239, 41, yv - 0.5, yv + 5.1, 9.0, 9.4, 0.1)
    (
        g.rail(-239, 41, yv - 0.5, 9.9, 1.2, "ironm", 0.9, False)
        if 0
        else g.boxes(
            "trimF",
            [[q, yv - 0.5, 10.4] for q in np.arange(-239, 41, 0.8)],
            [[0.25, 0.2, 0.9]],
            0.03,
        )
    )
    g.box("trimF", -239, 41, yv - 0.65, yv - 0.35, 10.8, 11.0, 0.04)
    g.done("viad")
    t = G()
    for k in range(5):
        xx = k * 9.5 + 9
        t.box("oxblood" if k % 2 else "green", xx, xx + 8.6, -1.3, 1.3, 1.0, 3.6, 0.2)
        t.box("cream", xx - 0.1, xx + 8.7, -1.4, 1.4, 3.6, 3.9, 0.1)
        t.boxes(
            "spwin", [[xx + 0.9 + q * 1.12, -1.31, 2.6] for q in range(7)], [[0.7, 0.04, 0.9]], 0.02
        )
    t.lathe("green", [(0, 0), (1.1, 0.1), (1.15, 0.6), (1.15, 6.0), (0, 6.0)], (0, 0, 2.2), 20, "x")
    t.box("oxblood", 5.6, 8.4, -1.3, 1.3, 0.8, 4.2, 0.1)
    t.lathe("bigbrass", [(0.35, 0), (0.35, 1.3), (0.5, 1.7), (0.4, 1.7)], (1.1, 0, 3.2), 12)
    t.lathe("bigbrass", [(0.5, 0), (0.5, 0.5), (0, 1.0)], (3.5, 0, 3.2), 12)
    t.box("black", 0, 56, -1.1, 1.1, 0.4, 1.0, 0.05)
    o = t.done("train", T(-70, yv + 2.5, 9.6))
    drv(o, "location", 0, "-12-frame/30*4.5")
    A = airship()
    for p, v, rz, s in (
        ((22, 198, 49), (-0.65, -1.9, 0.15), math.radians(-112), 1.0),
        ((-95, 330, 86), (2.4, -0.5, 0), math.radians(-14), 1.15),
        ((70, 560, 150), (-2.5, -1, 0), math.radians(-160), 1.2),
        ((-190, 420, 96), (2.0, 0.3, 0), 0.1, 1.0),
    ):
        e = A(T(*p) @ Rz(rz) @ Matrix.Scale(s, 4))
        for i in range(3):
            drv(
                e,
                "location",
                i,
                "%f+frame*%f%s" % (p[i], v[i] / 30, "+.5*sin(frame*.02)" if i == 2 else ""),
            )
    I = [island(0, 14, 21), island(3, 10, 17), island(7, 19, 30)]
    for k, (m, p, s) in enumerate(
        (
            (1, (-64, 250, 82), 1.0),
            (0, (-82, 235, 60), 1.0),
            (2, (-128, 400, 108), 1.0),
            (1, (-150, 360, 92), 1.3),
            (0, (66, 330, 78), 0.8),
        )
    ):
        o = put(I[m], T(*p) @ Rz(k * 1.3) @ Matrix.Scale(s, 4))
        drv(o, "location", 2, "%f+.5*sin(frame*.02+%f)" % (p[2], k))
    # birds
    for k in range(16):
        q = G()
        q.lathe(
            "bird",
            [
                (0, 0.30),
                (0.035, 0.26),
                (0.05, 0.20),
                (0.075, 0.05),
                (0.07, -0.08),
                (0.03, -0.24),
                (0, -0.3),
            ],
            (0, 0, 0),
            8,
            "y",
        )
        X = np.array([0.03, 0.22, 0.45, 0.68, 0.86, 0.95])
        le = np.array([0.12, 0.19, 0.17, 0.08, -0.04, -0.13])
        tr = np.array([-0.10, -0.07, -0.06, -0.09, -0.14, -0.16])
        zz = np.array([0.0, 0.10, 0.15, 0.13, 0.07, 0.02])
        for sd in (-1, 1):
            q.grid(
                "bird",
                np.stack(
                    [
                        np.stack([X * sd, le, zz], -1),
                        np.stack([X * sd, (le + tr) / 2, zz + 0.012], -1),
                        np.stack([X * sd, tr, zz - 0.006], -1),
                    ]
                ),
            )
        q.mb.add(
            [(-0.03, -0.22, 0), (0.03, -0.22, 0), (0.10, -0.46, 0.0), (-0.10, -0.46, 0)],
            [[0, 1, 2, 3]],
            m=q.i("bird"),
        )
        o = q.done("bird", T())
        a = k * 2.4
        drv(
            o,
            "location",
            0,
            "%f+%f*sin(frame*%f+%f)" % (-14 + (k % 4) * 3, 9 + (k % 5) * 2, 0.016, a * 0.25),
        )
        drv(
            o,
            "location",
            1,
            "%f+%f*cos(frame*%f+%f)" % (70 + (k % 3) * 5, 8 + (k % 4) * 2, 0.016, a * 0.25),
        )
        drv(o, "location", 2, "%f+1.2*sin(frame*.03+%f)" % (17 + (k % 5) * 1.6, k))
        drv(o, "rotation_euler", 2, "%f-frame*.016" % (-a * 0.25 - 1.57))
        drv(o, "scale", 2, "1.0+2.6*sin(frame*%f+%f)" % (0.55 + 0.05 * (k % 3), k))


_st = [0]


def steam(M, H, R0, R1, D, bend=0.3, vel=1.2, sc=1.0, an=0.45, parent=None, long=False):
    """rising steam / smoke in a local box, z up"""
    _st[0] += 1
    k = _st[0]
    s = Sh("steam%d" % k)
    O = s.obj()
    p = s.xyz(O)
    tm = s.n("Value", None, None)
    tm.outputs[0].driver_add("default_value").driver.expression = "frame/30"
    t = tm.outputs[0]
    zz = s.M("DIVIDE", p[2], H, clamp=True)
    bx = s.M("MULTIPLY", s.M("POWER", zz, 1.5), bend * H)
    Rr = s.M("ADD", R0, s.M("MULTIPLY", s.M("POWER", zz, 0.8), R1 - R0))
    q = s.n("CombineXYZ", None, 0, _0=s.M("SUBTRACT", p[0], bx), _1=p[1], _2=0.0)
    rd = s.M("DIVIDE", s.V("LENGTH", q, out=1), Rr)
    v = s.V(
        "ADD",
        O,
        s.n(
            "CombineXYZ",
            None,
            0,
            _0=s.M("MULTIPLY", t, -vel * bend * 0.8),
            _1=k * 7.3,
            _2=s.M("MULTIPLY", t, -vel),
        ),
    )
    n = s.noise(v, 1.15 * sc, 6, 0.60, dist=0.7, w=s.M("ADD", s.M("MULTIPLY", t, 0.22), k * 3.1))
    dn = s.M(
        "SUBTRACT",
        s.M("ADD", n, s.M("MULTIPLY", s.M("SUBTRACT", 1.0, zz), 0.14)),
        s.M("ADD", 0.47, s.M("MULTIPLY", s.M("MULTIPLY", rd, rd), 0.30)),
    )
    dn = s.M(
        "MULTIPLY",
        s.M("MULTIPLY", dn, 6.0, clamp=True),
        s.M("MULTIPLY", s.M("POWER", s.M("SUBTRACT", 1.0, zz), 0.9), s.mr(zz, 0.0, 0.03)),
    )
    dn = s.M("MULTIPLY", dn, D)
    vs = s.n("VolumeScatter", None, 0, Color=(0.96, 0.96, 0.97), Density=dn, Anisotropy=an)
    s.t.links.new(vs, s.out.inputs[1])
    m = s.m
    try:
        m.cycles.volume_sampling = "MULTIPLE_IMPORTANCE"
        m.cycles.volume_step_rate = 1.0
    except Exception as e:
        print(e)
    W = R1 * 1.35
    xa, xb = -W + min(0, bend * H), W + max(0, bend * H)
    b = MB()
    b.boxes([[(xa + xb) / 2, 0, H / 2]], [[xb - xa, 2 * W, H]], 0.0001)
    o = b.obj("st", [m])
    o.matrix_world = M
    return o


def steams():
    steam(T(2.41, 11.0, 2.24), 3.6, 0.11, 0.95, 7.0, -0.25, 1.3, 2.2)
    steam(T(2.75, 15.4, 0.0), 2.6, 0.22, 0.75, 2.6, -0.35, 0.7, 2.0)
    steam(T(-3.2, 16.3, 9.9), 5.0, 0.12, 1.2, 4.0, 0.35, 1.4, 1.6)
    for x, y, z in ((7.9, 15.5, 14.5), (-7.9, 18.2, 15.5), (7.9, 27, 18.5)):
        steam(T(x, y, z), 10.0, 0.3, 2.2, 1.3, -0.35, 1.6, 0.8)
    for x, y, z, s in (
        (-34, 104, 8, 1.0),
        (-78, 150, 14, 1.3),
        (26, 140, 16, 1.1),
        (-12, 170, 18, 1.2),
        (-140, 190, 16, 1.6),
        (44, 250, 34, 1.6),
        (-50, 215, 20, 1.2),
    ):
        steam(T(x, y, z), 34 * s, 0.9 * s, 6.5 * s, 0.30, -0.4, 3.0, 0.22)
    o = steam(
        T(0, 119.5, 13) @ Matrix.Rotation(math.radians(74), 4, "Y"),
        34,
        0.5,
        3.2,
        0.8,
        -0.15,
        4.5,
        0.4,
    )
    drv(o, "location", 0, "-10.9-frame/30*4.5")


def extra_mats():
    def simp(n, c1, c2, ro=0.85, sc=0.4, obj=False):
        s = Sh(n)
        P = s.obj() if obj else s.pos()
        q = s.noise(P, sc, 6, 0.65)
        c = s.mix(q, c1, c2)
        c = s.mix(streaks_(s, P), c, (0.05, 0.045, 0.04))
        mats.fin(n, s, s.pbr(c, ro))

    def streaks_(s, P):
        st = s.noise(s.mapv(P, (0.5, 0.5, 0.05)), 1.0, 4, 0.6)
        return s.mr(st, 0.5, 0.75, 0, 0.5)

    mats.stone(
        "trimF",
        (0.24, 0.20, 0.145),
        (0.46, 0.39, 0.29),
        1.5,
        0.7,
        0.02,
        mc=(0.15, 0.125, 0.10),
        streak=0.9,
        bmp=0.8,
        low=0.0,
        aod=1.2,
    )
    simp("slateF", (0.07, 0.075, 0.09), (0.13, 0.125, 0.13), 0.5, 0.8)
    simp("brickF", (0.17, 0.075, 0.05), (0.27, 0.13, 0.085))
    simp("mtn", (0.1, 0.1, 0.12), (0.12, 0.12, 0.14))
    simp("terr", (0.045, 0.055, 0.028), (0.11, 0.10, 0.06), 0.95, 0.06)
    mats.leaf("bird", (0.03, 0.03, 0.035), (0.06, 0.055, 0.05), 0.1)
    mats.cloth("bunt", (0.75, 0.52, 0.14), tr=0.4)
    mats.emit("spwin", (1.0, 0.62, 0.28), 2.2)
    mats.metal("brassw", (0.72, 0.48, 0.2), (0.2, 0.12, 0.05), 0.28, 0.55, 0.15, obj=False)


def build():
    mats.build()
    extra_mats()
    ground()
    street()
    far()
    steams()
    doorlights()
