"""ray-marched procedural cloudscape -> lat/long EXRs (R sun scatter, G ambient, B alpha)"""

import sys, math, numpy as np

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
try:
    import cupy as xp
    from cupyx.scipy.ndimage import map_coordinates
except ImportError:
    import numpy as xp
    from scipy.ndimage import map_coordinates
K = float(A.get("scale", "1"))
import os as _os

ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
BUILD = _os.path.join(ROOT, "build")
_os.makedirs(BUILD, exist_ok=True)
EL, AZ = 13.5, -10.5
N = 128
SD = int(A.get("seed", "58"))
COV = float(A.get("cov", ".365"))
OX = float(A.get("ox", ".37"))
F = xp.float32


def pn(f, seed, o=4, g=0.5):
    out = 0
    a = 1
    t = 0
    for k in range(o):
        m = f * 2**k
        if m > 64:
            break
        l = xp.asarray(np.random.RandomState(seed + k).rand(m, m, m).astype(np.float32))
        c = xp.arange(N) / N * m
        C = xp.stack(xp.meshgrid(c, c, c, indexing="ij")).reshape(3, -1).astype(F)
        out = out + a * map_coordinates(l, C, order=3, mode="grid-wrap").reshape(N, N, N)
        t += a
        a *= g
    return out / t


def worley(f, seed):
    p = xp.asarray(np.random.RandomState(seed).rand(f, f, f, 3).astype(np.float32))
    c = ((xp.arange(N) + 0.5) / N * f).astype(F)
    X = xp.stack(xp.meshgrid(c, c, c, indexing="ij"), -1)
    I = xp.floor(X).astype(int)
    best = xp.full((N, N, N), 9.0, F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                J = I + xp.array([dx, dy, dz])
                q = J + p[J[..., 0] % f, J[..., 1] % f, J[..., 2] % f]
                best = xp.minimum(best, xp.sqrt(((X - q) ** 2).sum(-1)))
    return xp.clip(1 - best, 0, 1)


nz = lambda a: (a - a.min()) / (a.max() - a.min())
P = nz(pn(4, SD, 4))
W = nz(0.62 * worley(6, SD + 3) + 0.26 * worley(12, SD + 4) + 0.12 * worley(24, SD + 5))
base = xp.clip((P - (W * 0.75 - 0.75)) / (1 - (W * 0.75 - 0.75) + 1e-3), 0, 1).astype(F)
base = nz(0.55 * base + 0.45 * W).astype(F)
det = nz(0.6 * worley(7, SD + 11) + 0.28 * worley(14, SD + 12) + 0.12 * worley(28, SD + 13)).astype(
    F
)
cov = pn(3, SD + 31, 4, 0.55)
cov = ((cov - cov.mean()) / cov.std()).astype(F)
ci = nz(pn(4, SD + 50, 5, 0.6)).astype(F)


def smp(t, x, y, z):
    return map_coordinates(
        t,
        xp.stack([xp.mod(x, 1) * N, xp.mod(y, 1) * N, xp.mod(z, 1) * N]).astype(F),
        order=1,
        mode="grid-wrap",
    )


Z0, Z1 = 1250.0, 3300.0


def rm(v, a, b):
    return xp.clip((v - a) / (b - a + 1e-6), 0, 1)


def dens(x, y, z, d=True):
    h = (z - Z0) / (Z1 - Z0)
    c = xp.clip(COV + 0.20 * smp(cov, x / 26000.0 + OX, y / 26000.0 + 0.12, 0 * x + 0.3), 0, 0.92)
    b = smp(base, x / 4300.0, y / 4300.0, z / 4300.0)
    top = xp.clip(0.35 + 1.0 * (c - 0.25), 0.15, 1.0)
    g = xp.clip(h / 0.07, 0, 1) * xp.clip((top - h) / (0.6 * top), 0, 1) ** 0.6
    v = rm(b * g, 1 - c, 1.0)
    if d:
        e = smp(det, x / 900.0, y / 900.0, z / 900.0)
        v = rm(v, (1 - e) * 0.42 * xp.clip(1.3 - 2.2 * v, 0, 1), 1.0)
    return xp.clip(v * 3.2, 0, 1)


s = [
    math.sin(math.radians(AZ)) * math.cos(math.radians(EL)),
    math.cos(math.radians(AZ)) * math.cos(math.radians(EL)),
    math.sin(math.radians(EL)),
]


def hg(c, g):
    return (1 - g * g) / (4 * math.pi * (1 + g * g - 2 * g * c) ** 1.5)


def render(az0, az1, w, el0, el1, h, steps=110, ch=128):
    out = np.zeros((h, w, 3), np.float32)
    AA_ = xp.radians(az0 + (xp.arange(w) + 0.5) / w * (az1 - az0))
    R = 6.37e6
    for j0 in range(0, h, ch):
        el = xp.radians(el1 - (xp.arange(j0, min(h, j0 + ch)) + 0.5) / h * (el1 - el0))
        E, AA = xp.meshgrid(el, AA_, indexing="ij")
        dx, dy, dz = xp.sin(AA) * xp.cos(E), xp.cos(AA) * xp.cos(E), xp.sin(E)
        tt = lambda H: -R * dz + xp.sqrt((R * dz) ** 2 + 2 * R * H + H * H)
        t0, t1 = tt(Z0), tt(Z1)
        t1 = xp.minimum(t1, t0 + 14000)
        dt = (t1 - t0) / steps
        jj = xp.asarray(np.random.RandomState(j0).rand(*E.shape).astype(np.float32))
        T = xp.ones(E.shape, F)
        Ls = xp.zeros(E.shape, F)
        La = xp.zeros(E.shape, F)
        D = xp.zeros(E.shape, F)
        ct = dx * s[0] + dy * s[1] + dz * s[2]
        for k in range(steps):
            t = t0 + (k + jj) * dt
            x, y = dx * t, dy * t
            z = dz * t + t * t * (1 - dz * dz) / (2 * R)
            d = dens(x.ravel(), y.ravel(), z.ravel()).reshape(E.shape)
            idx = xp.nonzero((d > 0.004) & (T > 0.01))
            if len(idx[0]) == 0:
                continue
            xs, ys, zs = x[idx], y[idx], z[idx]
            od = xp.zeros_like(xs)
            for q, l in enumerate((60, 180, 420, 900, 1800)):
                w_ = (60, 120, 240, 480, 900)[q]
                od += (
                    dens(xs + s[0] * l, ys + s[1] * l, zs + s[2] * l, q < 3)
                    * w_
                    * (zs + s[2] * l < Z1)
                )
            od *= 0.030
            c = ct[idx]
            L = 0
            for q in range(5):
                a = 0.52**q
                L = L + a * xp.exp(-od * a) * (
                    0.70 * hg(c, 0.78 * 0.6**q) + 0.30 * hg(c, -0.15 * 0.6**q)
                )
            hh = xp.clip((zs - Z0) / (Z1 - Z0), 0, 1)
            sg = d[idx] * 0.034
            tr = xp.exp(-sg * dt[idx])
            Ti = T[idx]
            hz = xp.exp(-t[idx] / 22000.0)
            Ls[idx] += Ti * (1 - tr) * L * hz
            La[idx] += Ti * (1 - tr) * (0.55 + 0.45 * hh) * hz
            D[idx] += Ti * (1 - tr) * hz
            T[idx] = Ti * tr
        t = tt(8200.0)
        x, y = (dx * t).ravel(), (dy * t).ravel()
        wx = smp(ci, x / 60000.0, y / 60000.0, 0 * x + 0.7) - 0.5
        wy = smp(ci, x / 60000.0, y / 60000.0, 0 * x + 0.2) - 0.5
        a = 0.5
        xr, yr = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        f = (
            0.5 * smp(ci, xr / 90000.0 + wx * 0.5, yr / 22000.0 + wy * 0.6, 0 * x + 0.1)
            + 0.32 * smp(ci, xr / 30000.0 + wx, yr / 6500.0 + wy, 0 * x + 0.45)
            + 0.18 * smp(ci, xr / 11000.0 + wx, yr / 1900.0 + wy * 2, 0 * x + 0.8)
        )
        f = f.reshape(E.shape)
        dn = xp.clip((f - 0.47) / 0.22, 0, 1) ** 1.4 * 0.34 * xp.exp(-t / 90000.0)
        Ls += T * dn * (0.62 * hg(ct, 0.72) + 0.38 * hg(ct, 0.1))
        La += T * dn * 0.75
        D += T * dn
        out[j0 : j0 + E.shape[0]] = (xp.asnumpy if hasattr(xp, "asnumpy") else xp.asarray)(
            xp.stack([Ls, La, D], -1)
        )
    return out


import OpenEXR


def save(p, a):
    OpenEXR.File(
        {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
        {"RGB": a.astype(np.float16)},
    ).write(p)


hi = render(-60, 60, int(3584 * K), 0, 48, int(1408 * K), 96)
lo = render(-180, 180, 1024, 0, 90, 256, 56)
full = np.zeros((512, 1024, 3), np.float32)
full[:256] = lo
save(BUILD + "/cl_hi.exr", hi)
save(BUILD + "/cl_lo.exr", full)
print("clouds", hi.mean((0, 1)), hi.max((0, 1)))
