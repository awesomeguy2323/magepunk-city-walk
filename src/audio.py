"""13 s of synthesised location sound for the walk. Everything here is generated; no samples."""

import os as _os

ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
BUILD = _os.path.join(ROOT, "build")
_os.makedirs(BUILD, exist_ok=True)
import numpy as np, math, wave
from scipy.signal import butter, sosfilt, fftconvolve, lfilter

SR = 48000
DUR = 13.0
N = int(SR * DUR)
t = np.arange(N) / SR
R = np.random.default_rng(12)
FS = 1.86
V = 1.38


def bp(x, lo, hi, o=2):
    if lo and hi:
        s = butter(o, [lo, hi], "band", fs=SR, output="sos")
    elif lo:
        s = butter(o, lo, "high", fs=SR, output="sos")
    else:
        s = butter(o, hi, "low", fs=SR, output="sos")
    return sosfilt(s, x)


def noise(n):
    return R.normal(0, 1, n)


def pink(n):
    X = np.fft.rfft(noise(n))
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 18)
    x = np.fft.irfft(X / np.sqrt(f), n)
    return x / x.std()


def slow(n, f, lo=0.0, hi=1.0):
    k = max(4, int(n / SR * f) + 3)
    p = R.random(k)
    x = np.linspace(0, k - 1, n)
    i = np.minimum(x.astype(int), k - 2)
    u = x - i
    u = u * u * (3 - 2 * u)
    return lo + (hi - lo) * (p[i] * (1 - u) + p[i + 1] * u)


def env(n, a, d):
    q = np.arange(n) / SR
    return np.minimum(q / max(a, 1e-5), 1) * np.exp(-q / d)


def resonate(n, fr, dec, amp, jit=0.03):
    q = np.arange(n) / SR
    return sum(
        a * np.sin(2 * np.pi * f * (1 + R.normal(0, jit)) * q + R.uniform(0, 0.6)) * np.exp(-q / d)
        for f, d, a in zip(fr, dec, amp)
    )


def add(b, x, at, g=1.0):
    i = int(at * SR)
    if i >= len(b):
        return
    if i < 0:
        x = x[-i:]
        i = 0
    m = min(len(x), len(b) - i)
    b[i : i + m] += x[:m] * g


# ---------------------------------------------------------------- listener
LOOK = np.array(
    [(0, 2.0), (2.2, 5.0), (4.5, 3.0), (6.5, -2.0), (8.5, -4.0), (10.5, -8.0), (13.5, -10.0)]
)
ly = V * t
lx = 0.45 - 0.45 * t / 13
yaw = np.radians(np.interp(t, LOOK[:, 0], LOOK[:, 1]))


def place(x, px, py, pz=2.0, ref=3.0, wet=0.3, lp=True, pw=1.15):
    """mono source at world position -> (dry stereo, wet send)"""
    dx = px - lx
    dy = py - ly
    d = np.sqrt(dx**2 + dy**2 + (pz - 1.6) ** 2)
    az = np.arctan2(dx, dy) - yaw
    g = (ref / np.maximum(d, ref * 0.6)) ** pw
    p = np.clip(np.sin(az), -1, 1) * 0.82
    back = np.where(np.cos(az) < 0, 0.8, 1.0)
    a = (p + 1) * np.pi / 4
    y = x * g * back
    if lp:
        dm = float(np.mean(np.broadcast_to(d, t.shape)))
        y = 0.5 * y + 0.5 * bp(y, None, min(16000, max(900, 16000 * math.exp(-dm / 45))), 1)
    L = y * np.cos(a) * 1.25
    Rr = y * np.sin(a) * 1.25
    it = int(0.00028 * SR)
    Lf = np.where(p > 0, np.concatenate([np.zeros(it), L[:-it]]), L)
    Rf = np.where(p < 0, np.concatenate([np.zeros(it), Rr[:-it]]), Rr)
    return np.stack([Lf, Rf]), y * wet


def ir(rt, n, lp0=7000, seed=1, pre=0.012, early=()):
    r = np.random.default_rng(seed)
    m = int(n * SR)
    q = np.arange(m) / SR
    out = []
    for c in range(2):
        x = np.zeros(m)
        for lo, hi, k in ((80, 500, 1.15), (500, 2000, 1.0), (2000, lp0, 0.55)):
            x += bp(r.normal(0, 1, m), lo, hi) * np.exp(-q * 6.9 / (rt * k))
        x *= np.minimum(q / 0.03, 1)
        x = np.concatenate([np.zeros(int(pre * SR)), x])[:m]
        for tt, g in early:
            x[int((tt + c * 0.0017) * SR)] += g * r.uniform(0.7, 1.2) * 18
        out.append(x / np.sqrt((x**2).sum()))
    return np.stack(out)


IR1 = ir(
    1.1,
    1.5,
    7500,
    1,
    0.012,
    ((0.021, 0.5), (0.034, 0.6), (0.047, 0.35), (0.068, 0.4), (0.091, 0.25)),
)
IR2 = ir(3.0, 4.0, 3800, 2, 0.06)
mix = np.zeros((2, N))
send1 = np.zeros(N)
send2 = np.zeros(N)


def out(dw, g=1.0, far=False):
    global mix, send1, send2
    mix += dw[0] * g
    if far:
        send2 += dw[1] * g
    else:
        send1 += dw[1] * g


# ---------------------------------------------------------------- footsteps on wet setts
foot = np.zeros((2, N))
k = 0
while True:
    st = (0.0796 + k) / FS + R.normal(0, 0.006)
    if st > DUR - 0.02:
        break
    s = 1 if k % 2 else -1
    lv = R.uniform(0.82, 1.12)
    b = np.zeros(int(0.42 * SR))
    n = len(b)
    add(
        b,
        resonate(
            int(0.12 * SR),
            [172, 335, 640, 1180, 2050, 3350],
            [0.030, 0.024, 0.016, 0.011, 0.008, 0.005],
            [0.8, 0.75, 0.6, 0.5, 0.38, 0.22],
            0.07,
        )
        * np.minimum(np.arange(int(0.12 * SR)) / (0.0006 * SR), 1),
        0.0,
        0.55,
    )
    add(
        b,
        np.sin(2 * np.pi * R.uniform(72, 88) * np.arange(int(0.14 * SR)) / SR)
        * env(int(0.14 * SR), 0.003, 0.032),
        0.0,
        0.85,
    )
    add(b, bp(noise(int(0.05 * SR)), 1400, 9000) * env(int(0.05 * SR), 0.0004, 0.0055), 0.0, 0.34)
    gr = noise(int(0.16 * SR)) * (R.random(int(0.16 * SR)) > 0.965)
    add(b, bp(gr, 1800, 8500) * env(int(0.16 * SR), 0.02, 0.05), 0.012, 1.15)  # grit
    add(
        b,
        bp(noise(int(0.17 * SR)), 480, 2100)
        * np.sin(np.linspace(0, np.pi, int(0.17 * SR))) ** 2
        * slow(int(0.17 * SR), 70),
        0.035,
        0.085,
    )  # wet roll
    td = R.uniform(0.118, 0.142)
    add(
        b,
        resonate(
            int(0.08 * SR),
            [230, 460, 910, 1650],
            [0.02, 0.015, 0.010, 0.007],
            [0.5, 0.5, 0.35, 0.25],
            0.08,
        ),
        td,
        0.22,
    )
    add(b, bp(noise(int(0.06 * SR)), 1800, 9000) * env(int(0.06 * SR), 0.001, 0.010), td, 0.14)
    if k in (3, 4, 11, 17):
        add(
            b,
            bp(noise(int(0.2 * SR)), 700, 6000)
            * env(int(0.2 * SR), 0.004, 0.045)
            * (0.6 + 0.4 * slow(int(0.2 * SR), 120)),
            0.006,
            0.22,
        )
        [
            add(
                b,
                np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.8, int(0.018 * SR))) / SR)
                * env(int(0.018 * SR), 0.001, 0.006),
                R.uniform(0.03, 0.17),
                0.10,
            )
            for f in R.uniform(700, 1900, 7)
        ]
    g = lv * 0.43
    pan = 0.5 + 0.07 * s
    add(foot[0], b, st, g * (1 - pan) * 1.4)
    add(foot[1], b, st, g * pan * 1.4)
    add(send1, b, st, g * 0.42)
    c = (
        bp(noise(int(0.26 * SR)), 900, 5200)
        * np.sin(np.linspace(0, np.pi, int(0.26 * SR))) ** 2
        * slow(int(0.26 * SR), 60, 0.2, 1.0)
    )
    add(foot[0], c, st + 0.16, 0.010 * (1.1 + 0.3 * s))
    add(foot[1], c, st + 0.16, 0.010 * (1.1 - 0.3 * s))  # coat rustle
    k += 1
mix += foot
# ---------------------------------------------------------------- air of the city
for c in range(2):
    mix[c] += (
        bp(pink(N), 28, 240) * slow(N, 0.5, 0.7, 1.1) * 0.030
        + bp(pink(N), 240, 1500) * slow(N, 0.8, 0.6, 1.1) * 0.0115
        + bp(noise(N), 1500, 9000) * slow(N, 0.6, 0.5, 1.0) * 0.0022
    )
    mix[c] += bp(noise(N), 180, 700) * (slow(N, 0.45) ** 2) * 0.012  # breeze
# distant hammering / works
for _ in range(9):
    b = resonate(
        int(0.5 * SR),
        [R.uniform(700, 1300), R.uniform(1600, 2500), R.uniform(2900, 3900)],
        [0.10, 0.07, 0.04],
        [1, 0.6, 0.35],
    )
    at = R.uniform(0, 12.6)
    x = np.zeros(N)
    add(x, b * np.minimum(np.arange(len(b)) / 48, 1), at)
    out(place(x, R.uniform(-60, 30), R.uniform(70, 120), 4, 3, 0.9), 0.85, True)
# ---------------------------------------------------------------- steam carriage  (2.35,12)
x = np.zeros(N)
hiss = bp(noise(N), 2200, 11000)
ev = np.zeros(N)
cc = 0.35
while cc < 13:
    add(
        ev,
        np.minimum(np.arange(int(0.62 * SR)) / (0.035 * SR), 1)
        * np.exp(-np.arange(int(0.62 * SR)) / (0.17 * SR)),
        cc,
    )
    b = bp(noise(int(0.4 * SR)), 60, 420) * env(int(0.4 * SR), 0.012, 0.10)
    add(x, b, cc, 0.8)
    add(
        x,
        resonate(
            int(0.2 * SR), [96, 148, 410, 760], [0.05, 0.05, 0.03, 0.02], [0.5, 0.35, 0.14, 0.1]
        ),
        cc + 0.02,
        0.35,
    )
    cc += 0.86 + R.normal(0, 0.012)
x += hiss * (0.10 + 0.34 * ev) + bp(pink(N), 45, 170) * 0.20 + bp(noise(N), 5000, 12000) * 0.03
bub = np.zeros(N)
for _ in range(70):
    f = R.uniform(260, 700)
    m = int(0.03 * SR)
    add(
        bub,
        np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.6, m)) / SR) * env(m, 0.003, 0.010),
        R.uniform(0, 13),
        R.uniform(0.03, 0.10),
    )
out(place(x + bub, 2.35, 11.6, 1.3, 2.2, 0.30), 0.27)
out(place(bp(noise(N), 3200, 12500) * slow(N, 2.2, 0.5, 1.0), 2.75, 15.4, 0.6, 1.8, 0.2), 0.075)
# pressure release, over the arch
x = np.zeros(N)
m = int(1.5 * SR)
q = np.arange(m) / SR
b = bp(noise(m), 1500, 13000) * np.minimum(q / 0.05, 1) * np.exp(-np.maximum(q - 0.35, 0) / 0.28)
add(x, b, 6.55)
add(
    x,
    bp(noise(m), 300, 1400) * np.minimum(q / 0.04, 1) * np.exp(-np.maximum(q - 0.25, 0) / 0.2),
    6.55,
    0.5,
)
out(place(x, -3.2, 16.3, 9.0, 4.0, 0.55), 0.16)
# ---------------------------------------------------------------- engine hall on the right
x = bp(pink(N), 38, 130) * 0.5 * (0.8 + 0.2 * np.sin(2 * np.pi * 1.8 * t))
cc = 0.2
while cc < 13:
    add(
        x,
        resonate(int(0.5 * SR), [61, 98, 171, 262], [0.12, 0.10, 0.06, 0.04], [1, 0.7, 0.4, 0.2]),
        cc,
        0.62,
    )
    add(
        x,
        resonate(
            int(0.5 * SR),
            [418, 977, 1533, 2280, 3140],
            [0.11, 0.09, 0.07, 0.05, 0.03],
            [0.3, 0.35, 0.28, 0.2, 0.12],
        )
        * np.minimum(np.arange(int(0.5 * SR)) / 60, 1),
        cc + 0.015,
        0.26,
    )
    add(x, bp(noise(int(0.5 * SR)), 1800, 8000) * env(int(0.5 * SR), 0.05, 0.12), cc + 0.30, 0.22)
    add(
        x,
        resonate(int(0.3 * SR), [540, 1210, 1890], [0.07, 0.05, 0.04], [0.3, 0.3, 0.2]),
        cc + 0.56,
        0.15,
    )
    cc += 1.12
a = place(x * 0.6, 6.8, 14.6, 1.5, 2.6, 0.5)
out(a, 0.58)
xx = np.concatenate([np.zeros(int(0.4 * SR)), x])[:N]
out(place(xx * 0.6, 6.8, 22.2, 1.5, 2.6, 0.5), 0.55)
# ---------------------------------------------------------------- gear train on the bridge
x = np.zeros(N)
tk = 0.1
i = 0
TR = 0.5 * 30 / (2 * np.pi)
while tk < 13:
    b = resonate(
        int(0.16 * SR),
        [1480, 2310, 3420, 5210, 7350],
        [0.045, 0.035, 0.026, 0.018, 0.010],
        [0.5, 0.6, 0.5, 0.35, 0.2],
        0.02,
    ) * np.minimum(np.arange(int(0.16 * SR)) / 20, 1)
    add(x, b, tk + R.normal(0, 0.004), 0.55 if i % 2 == 0 else 0.36)
    add(
        x, resonate(int(0.12 * SR), [205, 390, 720], [0.03, 0.02, 0.015], [0.6, 0.4, 0.2]), tk, 0.35
    )
    add(x, b * 0.35, tk + 0.5 / TR, 0.5)
    tk += 1 / TR
    i += 1
x += bp(noise(N), 500, 1600) * (0.5 + 0.5 * np.sin(2 * np.pi * TR * t)) * 0.02
out(place(x, -0.5, 16.3, 7.2, 4.2, 0.6), 0.38)
# shop clocks
x = np.zeros(N)
tk = 0.2
while tk < 13:
    add(
        x,
        resonate(int(0.05 * SR), [2900, 4700, 6900], [0.007, 0.005, 0.004], [0.5, 0.5, 0.3]),
        tk,
        0.6,
    )
    add(
        x,
        resonate(int(0.05 * SR), [2300, 3900, 6100], [0.007, 0.005, 0.004], [0.5, 0.4, 0.3]),
        tk + 0.25,
        0.5,
    )
    tk += 0.5
out(place(x, -5.2, 15.0, 1.6, 2.0, 0.3), 0.40)
# ---------------------------------------------------------------- clockwork songbirds + music box, shop on the left
x = np.zeros(N)


def chirp(f0, f1, d, tr=0.0, am=0.0):
    m = int(d * SR)
    q = np.arange(m) / SR
    f = f0 * (f1 / f0) ** (q / d) * (1 + tr * np.sin(2 * np.pi * 31 * q))
    ph = 2 * np.pi * np.cumsum(f) / SR
    e = np.sin(np.pi * np.clip(q / d, 0, 1)) ** 0.7
    return (
        (np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3.02 * ph))
        * e
        * (1 - am * 0.5 * (1 + np.sin(2 * np.pi * 44 * q)))
    )


tt = 1.1
while tt < 12.8:
    kind = R.integers(0, 4)
    f = R.uniform(2500, 3600)
    if kind == 0:
        for j in range(int(R.integers(4, 8))):
            add(x, chirp(f * 1.25, f * 0.92, 0.062), tt, 0.5)
            tt += 0.085
    elif kind == 1:
        for j, r_ in enumerate((1, 1.19, 1.5, 1.33, 1.78)):
            add(x, chirp(f * r_ * 0.8, f * r_ * 0.86, 0.10), tt, 0.45)
            tt += 0.115
    elif kind == 2:
        add(x, chirp(f, f * 1.12, 0.42, 0.035, 0.6), tt, 0.45)
        tt += 0.45
    else:
        add(x, chirp(f * 1.5, f * 0.8, 0.16), tt, 0.45)
        tt += 0.2
        add(x, chirp(f * 0.9, f * 1.4, 0.14), tt, 0.45)
        tt += 0.18
    tt += R.uniform(0.5, 1.3)
out(place(x, -5.4, 15.2, 2.2, 2.2, 0.55), 0.17)
x = np.zeros(N)
bt = 0.262
D5 = 587.33
sc = {"D": 0, "E": 2, "F": 3, "G": 5, "A": 7, "B": 9, "C": 10}
mel = "D5 - A5 | F5 E5 D5 | C6 - A5 | G5 - - | F5 G5 A5 | D6 - C6 | A5 - F5 | E5 - - | D5 - A5 | F5 E5 D5 | C6 - A5 | B5 - - | D6 C6 A5 | G5 F5 E5 | D5 - - | - - -".replace(
    "|", ""
).split()
bass = [
    "D4",
    "D4",
    "C4",
    "C4",
    "F4",
    "F4",
    "A4",
    "A4",
    "D4",
    "D4",
    "F4",
    "G4",
    "A4",
    "A4",
    "D4",
    "D4",
]
fr = lambda s: D5 * 2 ** (
    (sc[s[0]] + 12 * (int(s[1]) - 5) + (0 if s[0] not in "ABC" or 1 else 0)) / 12
)


def tine(f, g=1.0):
    m = int(1.6 * SR)
    q = np.arange(m) / SR
    return (
        g
        * (
            np.sin(2 * np.pi * f * q) * np.exp(-q / 0.50)
            + 0.35 * np.sin(2 * np.pi * 2.005 * f * q) * np.exp(-q / 0.22)
            + 0.22 * np.sin(2 * np.pi * 5.42 * f * q) * np.exp(-q / 0.06)
            + 0.07 * np.sin(2 * np.pi * 8.9 * f * q) * np.exp(-q / 0.03)
        )
        * np.minimum(q / 0.0012, 1)
    )


st = 1.2
for j, n_ in enumerate(mel):
    at = st + j * bt * 0.92 + R.normal(0, 0.006)
    if n_ != "-":
        add(x, tine(fr(n_) * 1.0), at, 0.5)
    if j % 3 == 0:
        add(x, tine(fr(bass[j // 3])), at, 0.30)
    elif j % 3 == 1 or True:
        add(x, tine(fr(bass[j // 3]) * 1.5), at, 0.12)
out(place(x, -5.2, 17.6, 1.7, 2.6, 0.75), 0.112)


# ---------------------------------------------------------------- arcane hum : street line, lanterns, orrery
def pad(fs, seed):
    r = np.random.default_rng(seed)
    y = np.zeros((2, N))
    for f, a in fs:
        for d in (-0.0021, 0.0017, 0.0005):
            am = 0.55 + 0.45 * np.sin(2 * np.pi * r.uniform(0.11, 0.35) * t + r.uniform(0, 6))
            pn = r.uniform(0.25, 0.75)
            s = (
                np.sin(
                    2 * np.pi * f * (1 + d) * t
                    + r.uniform(0, 6)
                    + 0.5 * np.sin(2 * np.pi * r.uniform(0.2, 0.6) * t)
                )
                * am
                * a
            )
            y[0] += s * (1 - pn)
            y[1] += s * pn
    return y


p1 = (
    pad(
        [
            (73.4, 0.55),
            (110, 0.5),
            (146.8, 0.42),
            (220, 0.26),
            (293.7, 0.16),
            (329.6, 0.10),
            (440, 0.09),
        ],
        4,
    )
    * 0.0075
)
p2 = (
    pad([(880, 0.5), (1174.7, 0.4), (1318.5, 0.3), (1760, 0.25), (2637, 0.14), (3520, 0.07)], 5)
    * 0.0013
)
near = np.clip(1.25 - np.abs(13 * 0.75 - t) / 13, 0.55, 1.2)
mix += p1 * near * (0.85 + 0.15 * np.sin(2 * np.pi * 0.7 * t)) + p2
send2 += (p2.sum(0) + p1.sum(0) * 0.25) * 0.8
sp = np.zeros((2, N))
pent = [2349, 2637, 3136, 3520, 3951, 4699, 5274]
for _ in range(34):
    f = pent[int(R.integers(0, 7))] * R.choice([1, 1, 0.5])
    m = int(0.9 * SR)
    q = np.arange(m) / SR
    b = (
        (np.sin(2 * np.pi * f * q) + 0.4 * np.sin(2 * np.pi * f * 2.76 * q) * np.exp(-q / 0.05))
        * np.exp(-q / R.uniform(0.12, 0.3))
        * np.minimum(q / 0.004, 1)
    )
    at = R.uniform(0.2, 12.5)
    pn = R.random()
    g = R.uniform(0.002, 0.0065)
    add(sp[0], b, at, g * (1 - pn))
    add(sp[1], b, at, g * pn)
    add(send2, b, at, g * 1.1)
mix += sp
x = (
    np.sin(2 * np.pi * 146.8 * t)
    + 0.6 * np.sin(2 * np.pi * 220.4 * t)
    + 0.3 * np.sin(2 * np.pi * 440 * t)
) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.9 * t)) + bp(noise(N), 900, 2600) * 0.5 * (
    0.5 + 0.5 * np.sin(2 * np.pi * 1.4 * t)
)
out(place(x, -5, 35.5, 5.5, 4.0, 0.5), 0.085)
# ---------------------------------------------------------------- far things : train, whistle, airship, bell, birds
x = np.zeros(N)
cc = 0.0
while cc < 13:
    add(
        x,
        bp(noise(int(0.22 * SR)), 90, 700) * env(int(0.22 * SR), 0.012, 0.055),
        cc,
        1.0 if int(round(cc / 0.27)) % 4 == 0 else 0.7,
    )
    cc += 0.27
x += bp(pink(N), 60, 260) * 0.12
mix += np.stack([x * 0.62, x * 0.5]) * 0.020
send2 += x * 0.035
m = int(2.3 * SR)
q = np.arange(m) / SR
e = np.minimum(q / 0.10, 1) * np.where(q < 1.35, 1, np.exp(-(q - 1.35) / 0.07))
e2 = np.where(
    (q > 1.52),
    np.minimum((q - 1.52) / 0.06, 1) * np.where(q < 2.0, 1, np.exp(-(q - 2.0) / 0.07)),
    0,
)
ee = e * (q < 1.5) + e2
bend = 1 - 0.035 * np.exp(-q / 0.10) - 0.02 * np.clip((q - 1.2) / 0.2, 0, 1) * (q < 1.5)
w = 0
for f, a in ((440, 0.8), (523.3, 0.9), (659.3, 0.7), (880, 0.25), (1046, 0.22), (1318, 0.12)):
    ph = 2 * np.pi * np.cumsum(f * bend * (1 + 0.003 * np.sin(2 * np.pi * 5.1 * q))) / SR
    w = w + a * (np.sin(ph) + 0.25 * np.sin(2 * ph))
w = (w + bp(noise(m), 900, 3600) * 0.5) * ee
w = bp(w, 200, 2400)
x = np.zeros(N)
add(x, w, 2.35)
mix += np.stack([x * 0.55, x * 0.42]) * 0.006
send2 += x * 0.023
saw = lambda f: 2 * ((f * t) % 1) - 1
x = (
    bp(saw(57.5) + saw(58.9) + 0.7 * saw(86.6), 30, 260)
    * (0.75 + 0.25 * np.sin(2 * np.pi * 9.3 * t))
    * slow(N, 0.5, 0.75, 1.0)
)
mix += np.stack([x * 0.45, x * 0.6]) * 0.0085
send2 += x * 0.004


def bell(f0):
    m = int(5.5 * SR)
    q = np.arange(m) / SR
    return sum(
        a
        * np.sin(2 * np.pi * f0 * r_ * (1 + R.normal(0, 0.0008)) * q + R.uniform(0, 6))
        * np.exp(-q / d)
        for r_, a, d in (
            (0.5, 0.55, 3.6),
            (1, 0.8, 2.6),
            (1.19, 0.6, 2.1),
            (1.5, 0.3, 1.5),
            (2, 0.7, 1.4),
            (2.51, 0.28, 0.9),
            (2.67, 0.25, 0.8),
            (3.01, 0.3, 0.7),
            (4.1, 0.22, 0.45),
            (5.4, 0.15, 0.3),
            (6.8, 0.1, 0.2),
        )
    ) * np.minimum(q / 0.003, 1)


x = np.zeros(N)
add(x, bell(174.6), 8.35)
add(x, bell(174.6), 10.75, 0.95)
x = bp(x, 70, 3000)
mix += np.stack([x * 0.5, x * 0.46]) * 0.013
send2 += x * 0.030
x = np.zeros(N)
for _ in range(10):
    at = R.uniform(0.3, 12.4)
    f = R.uniform(1800, 2600)
    for j in range(int(R.integers(2, 5))):
        add(x, chirp(f * 1.1, f * 0.82, 0.13), at + j * 0.19, R.uniform(0.3, 0.6))
mix += np.stack([x * 0.6, x * 0.4]) * 0.010
send2 += x * 0.018
x = np.zeros(N)  # wings passing over
for j in range(16):
    add(
        x,
        bp(noise(int(0.09 * SR)), 400, 2600) * np.sin(np.linspace(0, np.pi, int(0.09 * SR))) ** 2,
        9.1 + j * 0.105,
        0.5 * math.sin(math.pi * (j + 1) / 17),
    )
out(place(x, -4, 24, 7, 4, 0.4), 0.34)
# gutter trickle + banners
x = bp(noise(N), 1100, 5200) * slow(N, 24, 0.15, 1.0) * 0.5
for _ in range(220):
    f = R.uniform(900, 2600)
    m = int(0.02 * SR)
    add(
        x,
        np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 1.7, m)) / SR) * env(m, 0.002, 0.006),
        R.uniform(0, 13),
        R.uniform(0.1, 0.5),
    )
out(place(x, 3.1, 9.0, 0.0, 1.6, 0.15), 0.065)
x = bp(noise(N), 120, 1500) * (slow(N, 6) ** 3)
out(place(x, 3.7, 16.4, 5.5, 2.5, 0.3), 0.20)
# ---------------------------------------------------------------- space + master
w1 = np.stack([fftconvolve(send1, IR1[c])[:N] for c in range(2)])
w2 = np.stack([fftconvolve(send2, IR2[c])[:N] for c in range(2)])
mix = mix + w1 * 0.75 + w2 * 1.0
mix = np.stack([bp(m_, 32, None) for m_ in mix])
a = np.abs(mix).max(0)
e = lfilter([1 - 0.9992], [1, -0.9992], a)
mix *= np.minimum(1, (0.22 / np.maximum(e, 0.22)) ** 0.35)  # gentle glue
rms = np.sqrt((mix**2).mean())
mix *= 10 ** (-18.8 / 20) / rms
mix = np.tanh(mix * 1.05) / 1.05
pk = np.abs(mix).max()
mix *= min(1, 0.89 / pk)
f = np.ones(N)
f[: int(0.06 * SR)] = np.linspace(0, 1, int(0.06 * SR)) ** 1.5
f[-int(0.35 * SR) :] = np.cos(np.linspace(0, np.pi / 2, int(0.35 * SR))) ** 1.3
mix *= f
o = (np.clip(mix.T, -1, 1) * 32767 + R.random((N, 2)) - 0.5).astype(np.int16)
with wave.open(BUILD + "/audio.wav", "wb") as wv:
    wv.setnchannels(2)
    wv.setsampwidth(2)
    wv.setframerate(SR)
    wv.writeframes(o.tobytes())
print("peak", np.abs(mix).max(), "rms dB", 20 * np.log10(np.sqrt((mix**2).mean())), "steps", k)
