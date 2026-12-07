"""camera finishing: aerial haze, light shafts, sun glare, bloom, AgX, lens, grain.  python post.py in.exr out.(png|jpg) frame [json params]"""

import sys, os, json, math, numpy as np
from scipy.ndimage import gaussian_filter, zoom, map_coordinates, minimum_filter, maximum_filter
import OpenEXR
from PIL import Image

P = dict(
    skyk=0.5,
    exp=1.38,
    sig=1 / 1250.0,
    near=30.0,
    hz=(0.27, 0.30, 0.37),
    g1=(0.50, 0.35, 0.20),
    g2=(1.15, 0.78, 0.42),
    rays=0.8,
    air=0.012,
    bloom=0.075,
    sun=60.0,
    glare=0.8,
    spike=0.6,
    sat=1.24,
    con=1.20,
    wb=(1.015, 1.0, 0.985),
    grain=0.0055,
    vig=0.20,
    ghost=0.45,
    clar=0.16,
    toneS=(0.985, 1.0, 1.03),
    toneH=(1.01, 1.0, 0.98),
)


def load(p):
    f = OpenEXR.File(p, separate_channels=True)
    C = {}
    for q in f.parts:
        nm = q.name() if callable(q.name) else q.name
        for n, ch in q.channels.items():
            C[str(nm) + "|" + n] = np.asarray(ch.pixels, np.float32)
    g = lambda s: [v for n, v in C.items() if n.endswith(s)][0]
    return (
        np.stack([g("Combined." + x) for x in "RGB"], -1),
        [v for n, v in C.items() if "Mist" in n][0],
    )


AM = np.array(
    [
        [0.842479062253094, 0.0784335999999992, 0.0792237451477643],
        [0.0423282422610123, 0.878468636469772, 0.0791661274605434],
        [0.0423756549057051, 0.0784336, 0.879142973793104],
    ],
    np.float32,
)
AI = np.array(
    [
        [1.19687900512017, -0.0980208811401368, -0.0990297440797205],
        [-0.0528968517574562, 1.15190312990417, -0.0989611768448433],
        [-0.0529716355144438, -0.0980434501171241, 1.15107367264116],
    ],
    np.float32,
)
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)


def agx(c, p):
    v = np.maximum(c @ AM.T, 1e-10)
    v = np.clip((np.log2(v) + 12.47393) / 16.5, 0, 1)
    x2 = v * v
    x4 = x2 * x2
    v = (
        15.5 * x4 * x2
        - 40.14 * x4 * v
        + 31.96 * x4
        - 6.868 * x2 * v
        + 0.4298 * x2
        + 0.1191 * v
        - 0.00232
    )
    v = np.maximum(v, 0) ** p["con"]
    l = (v @ LW)[..., None]
    v = l + (v - l) * p["sat"]
    v = np.clip(v @ AI.T, 0, 1)
    l = (v @ LW)[..., None]
    w = l * l * (3 - 2 * l)
    return np.clip(
        v * (np.array(p["toneS"], np.float32) * (1 - w) + np.array(p["toneH"], np.float32) * w),
        0,
        1,
    )


def down(a, q):
    h, w = a.shape[0] // q, a.shape[1] // q
    return a[: h * q, : w * q].reshape((h, q, w, q) + a.shape[2:]).mean((1, 3))


def up(a, h, w):
    Y = np.clip((np.arange(h) + 0.5) * a.shape[0] / h - 0.5, 0, a.shape[0] - 1.001)
    X = np.clip((np.arange(w) + 0.5) * a.shape[1] / w - 0.5, 0, a.shape[1] - 1.001)
    y0 = Y.astype(int)
    x0 = X.astype(int)
    fy = (Y - y0).astype(np.float32)
    fx = (X - x0).astype(np.float32)
    if a.ndim == 3:
        fy = fy[:, None, None]
        fx = fx[None, :, None]
    else:
        fy = fy[:, None]
        fx = fx[None, :]
    t = a[y0] * (1 - fy) + a[y0 + 1] * fy
    return t[:, x0] * (1 - fx) + t[:, x0 + 1] * fx


def process(src, dst, info, frame=1, **kw):
    p = dict(P)
    p.update(kw)
    c, m = load(src)
    A = lambda v: np.array(v, np.float32)
    h, w = c.shape[:2]
    k = w / 1920.0
    c = np.nan_to_num(c)
    m0 = minimum_filter(m, 5)
    mx = maximum_filter(m, 5)
    edge = mx > 0.97
    mm = np.minimum(m0, 0.75)
    sky = np.where(edge, np.clip((m - mm) / (1 - mm), 0, 1), 0.0)
    sky = np.where(m0 > 0.97, 1.0, sky).astype(np.float32)
    d = np.where(edge & (m0 < 0.75), m0, np.minimum(m, 0.8)) * info["mist"]
    M = A(info["cam"])
    fx = info["fx"] * w
    jx, iy = np.meshgrid((np.arange(w) + 0.5 - w / 2) / fx, (h / 2 - np.arange(h) - 0.5) / fx)
    D = jx[..., None].astype(np.float32) * M[0] + iy[..., None].astype(np.float32) * M[1] + M[2]
    D /= np.linalg.norm(D, axis=-1, keepdims=True)
    S = A(info["sun"])
    th = np.degrees(np.arccos(np.clip(D @ S, -1, 1))).astype(np.float32)
    sc = [float(M[i] @ S) for i in range(3)]
    sx, sy = w / 2 + sc[0] / sc[2] * fx, h / 2 - sc[1] / sc[2] * fx
    q = 4
    hs, ws = h // q, w // q
    sk = down(sky, q) * np.exp(-down(th, q) / 9.0)
    ray = np.zeros_like(sk)
    Y, X = np.mgrid[0:hs, 0:ws].astype(np.float32)
    n = 56
    for i in range(n):
        f = 1 - 0.80 * (i + 0.5) / n
        ray += map_coordinates(
            sk, [sy / q + (Y - sy / q) * f, sx / q + (X - sx / q) * f], order=1, mode="nearest"
        )
    ray = up(gaussian_filter(ray / n, 1.2 * k), h, w)
    rs = np.clip(ray / (np.exp(-th / 9.0) * 0.5 + 0.02), 0, 1.6)
    T = np.exp(-p["sig"] * np.maximum(d - p["near"], 0))
    T = (T + (1 - T) * sky)[..., None]
    e1 = np.exp(-th / 26.0)[..., None]
    e2 = np.exp(-th / 7.0)[..., None]
    sh = ((1 - p["rays"]) + p["rays"] * rs)[..., None]
    L = A(p["hz"]) + (A(p["g1"]) * e1 + A(p["g2"]) * e2) * sh
    c = c * T + L * (1 - T)
    c = c + A(p["g2"]) * e2 * sh * p["air"] * (1 - sky[..., None])
    c = c * (1 - p["skyk"] * np.exp(-((th / 10.0) ** 1.15)) * sky)[..., None]
    y0, y1, x0, x1 = [
        int(v)
        for v in (
            max(sy - 9 * k, 0),
            max(min(sy + 9 * k, h), 0),
            max(sx - 9 * k, 0),
            max(min(sx + 9 * k, w), 0),
        )
    ]
    vis = float(sky[y0:y1, x0:x1].mean()) if y1 > y0 and x1 > x0 else 0.0
    if sc[2] > 0.05 and vis > 0:
        disc = np.clip((0.33 - th) / 0.06, 0, 1) * sky
        ph = np.arctan2(np.arange(h)[:, None] + 0.5 - sy, np.arange(w)[None] + 0.5 - sx)
        sp = (
            np.abs(np.cos(ph * 4 + 0.35)) ** 120 * 0.8 + np.abs(np.cos(ph * 9 + 1.1)) ** 70 * 0.3
        ) * p["spike"]
        gl = (
            30 * np.exp(-((th / 0.62) ** 2))
            + 3.4 / (1 + (th / 1.05) ** 2) ** 1.5
            + 0.34 * np.exp(-th / 5.0)
            + 0.045 * np.exp(-th / 18.0)
            + sp * 2.2 * np.exp(-th / 1.9)
        )
        c = (
            c
            + disc[..., None] * A([1.0, 0.88, 0.70]) * p["sun"]
            + (gl * vis)[..., None] * A([1.0, 0.80, 0.54]) * p["glare"]
        )
    c = c * (p["exp"] * A(p["wb"]))
    b = np.minimum(down(c, q), 60.0)
    B = 0
    for s, a in ((2.0, 0.42), (6.0, 0.28), (18.0, 0.17), (48.0, 0.09), (110.0, 0.04)):
        B = B + a * gaussian_filter(b, (s * k * 0.5, s * k * 0.5, 0), truncate=3.0)
    c = c * (1 - p["bloom"]) + up(B, h, w) * p["bloom"]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    if vis > 0 and p["ghost"] > 0:
        vx, vy = w / 2 - sx, h / 2 - sy
        for t, rr, col in (
            (1.35, 34, (0.25, 0.6, 0.5)),
            (1.62, 18, (0.7, 0.4, 0.2)),
            (2.1, 60, (0.18, 0.35, 0.6)),
            (0.55, 12, (0.6, 0.5, 0.2)),
            (2.5, 26, (0.5, 0.3, 0.6)),
        ):
            g = np.hypot(X - (sx + vx * t), Y - (sy + vy * t)) / (rr * k)
            a = np.clip((1.05 - g) / 0.12, 0, 1) * (0.35 + 0.65 * np.clip(g, 0, 1) ** 3)
            c = c + a[..., None] * A(col) * 0.045 * vis * p["ghost"]
    u, v = (X - w / 2) / (w / 2), (Y - h / 2) / (w / 2)
    r2 = u * u + v * v
    for ch, s in ((0, 0.0006), (2, -0.0006)):
        c[..., ch] = map_coordinates(
            c[..., ch],
            [h / 2 + (Y - h / 2) * (1 + s * r2 * 1.4), w / 2 + (X - w / 2) * (1 + s * r2 * 1.4)],
            order=1,
            mode="nearest",
        )
    c = c * (1 / (1 + p["vig"] * r2) ** 2)[..., None]
    o = agx(c, p)
    l = o @ LW
    lb = up(gaussian_filter(down(l, q), 14 * k), h, w)
    o = (
        o * (1 + p["clar"] * np.clip(l - lb, -0.35, 0.35) * (4 * l * (1 - l)))[..., None]
        + (p["clar"] * 0.5 * np.clip(l - lb, -0.3, 0.3) * (4 * l * (1 - l)))[..., None]
    )
    o = o + 0.16 * (o - gaussian_filter(o, (0.9 * k, 0.9 * k, 0)))
    rg = np.random.default_rng(frame)
    n = gaussian_filter(rg.normal(0, 1, (h, w)).astype(np.float32), 0.6 * k)
    n /= n.std()
    l = np.clip(o.mean(-1), 0, 1)
    o = o + (n * p["grain"] * (0.4 + 0.9 * np.sqrt(l * (1 - l) * 4)))[..., None]
    o = (np.clip(o, 0, 1) * 255 + rg.random((h, w, 1)) - 0.5).clip(0, 255).astype(np.uint8)
    if dst is None:
        return o
    Image.fromarray(o).save(
        dst, **({"quality": 93} if dst.endswith("jpg") else {"compress_level": 1})
    )
    return vis


if __name__ == "__main__":
    info = json.load(open(sys.argv[1][:-4] + ".json"))
    kw = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
    print(sys.argv[2], process(sys.argv[1], sys.argv[2], info, int(sys.argv[3]), **kw))
