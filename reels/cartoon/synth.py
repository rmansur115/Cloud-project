import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(42)


def t_arr(d):
    return np.arange(int(d * SR)) / SR


def adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na > 0:
        e[:na] = np.linspace(0, 1, na)
    if nr > 0:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def filt(x, kind, fc):
    wn = np.array(fc) / (SR / 2)
    return sosfilt(butter(2, wn, btype=kind, output="sos"), x)


def tv_lowpass(x, fc):
    y, s = np.zeros_like(x), 0.0
    a = 1 - np.exp(-2 * np.pi * fc / SR)
    for i in range(len(x)):
        s += a[i] * (x[i] - s)
        y[i] = s
    return y


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def saw(f, t):
    s = np.zeros_like(t)
    k = 1
    while k < 14 and f * k < 9000:
        s += ((-1) ** (k + 1)) * np.sin(2 * np.pi * f * k * t) / k
        k += 1
    return s * (2 / np.pi)


# ---------------- instruments ----------------
def kick():
    t = t_arr(0.45)
    f = 45 + 110 * np.exp(-t / 0.035)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)
    click = rng.standard_normal(len(t)) * np.exp(-t / 0.003) * 0.3
    return np.tanh(1.6 * (s + click))


def clap():
    t = t_arr(0.3)
    n = filt(rng.standard_normal(len(t)), "band", [900, 5000])
    e = np.exp(-t / 0.07)
    for d in (0.0, 0.012, 0.024):
        idx = int(d * SR)
        e[idx:] += np.exp(-t[: len(t) - idx] / 0.02) * 0.6
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.04) * 0.4
    return n * e * 0.55 + body


def hat(open_=False):
    t = t_arr(0.25 if open_ else 0.06)
    n = filt(rng.standard_normal(len(t)), "high", 7000)
    return n * np.exp(-t / (0.08 if open_ else 0.018))


def bass_note(m, d):
    t = t_arr(d)
    f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t)
    s = np.tanh(1.4 * s) + 0.5 * np.sin(2 * np.pi * f / 2 * t)  # sub an octave down
    return s * adsr(len(t), 0.005, 0.06) * np.exp(-t / 0.7)


def pad_chord(ms, d):
    t = t_arr(d)
    s = np.zeros_like(t)
    for m in ms:
        for det in (-0.09, 0.09):
            s += saw(midi(m) * 2 ** (det / 12), t)
    return filt(s, "low", 1500) / (2 * len(ms)) * adsr(len(t), 0.3, 0.45)


def pluck(m, d=0.35):
    t = t_arr(d)
    f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.1 * np.sin(2 * np.pi * 3 * f * t)
    return s * np.exp(-t / 0.11) * adsr(len(t), 0.002, 0.03)


# ---------------- sound effects ----------------
def whoosh(d=0.55):
    n = rng.standard_normal(int(d * SR))
    x = np.linspace(0, 1, len(n))
    fc = 250 + 5200 * np.sin(np.pi * x) ** 1.5
    s = tv_lowpass(tv_lowpass(n, fc), fc)
    return s * np.sin(np.pi * x) ** 2 * 2.2


def riser(d):
    n = rng.standard_normal(int(d * SR))
    x = np.linspace(0, 1, len(n))
    s = tv_lowpass(n, 300 + 7000 * x ** 2)
    return s * x ** 2 * 1.6


def pop(f0=950.0, f1=430.0):
    t = t_arr(0.1)
    f = f1 + (f0 - f1) * np.exp(-t / 0.02)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03)


def tick(f):
    t = t_arr(0.03)
    return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.006)


def kaching(big=False):
    t = t_arr(1.3)
    ka = filt(rng.standard_normal(len(t)), "band", [2500, 7500]) * np.exp(-t / 0.012) * 0.9
    bell = np.zeros_like(t)
    st = int(0.05 * SR)
    tb = t[: len(t) - st]
    partials = [(2093, 1.0, 0.38), (2637, 0.7, 0.32), (3136, 0.6, 0.26), (4186, 0.4, 0.18), (5274, 0.25, 0.12)]
    if big:
        partials = [(f, a, tau * 1.5) for f, a, tau in partials] + [(1568, 0.6, 0.5)]
    for f, a, tau in partials:
        bell[st:] += a * np.sin(2 * np.pi * f * tb) * np.exp(-tb / tau)
    return ka + bell * 0.32


def minus():
    t1, t2 = t_arr(0.08), t_arr(0.16)
    sq = lambda f, t: np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t)
    a = sq(620, t1) * adsr(len(t1), 0.003, 0.01)
    b = sq(415, t2) * np.exp(-t2 / 0.07) * adsr(len(t2), 0.003, 0.02)
    return np.concatenate([a, b]) * 0.8


def horn(d):
    t = t_arr(d)
    s = saw(233.08, t) + 0.9 * saw(277.18, t) + 0.6 * saw(349.23, t)
    return np.tanh(1.5 * filt(s, "low", 1800)) * adsr(len(t), 0.02, 0.08)



def lead(m, d):
    """Bright band-limited square lead with a little vibrato (original melody below)."""
    t = t_arr(d)
    f = midi(m)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))) / SR
    s = np.zeros_like(t)
    k = 1
    while f * k < 8000:
        s += np.sin(k * ph) / k
        k += 2
    return filt(s, "low", 3800) * adsr(len(t), 0.01, 0.06) * (0.7 + 0.3 * np.exp(-t / 0.2))


def impact():
    t = t_arr(1.2)
    f = 38 + 90 * np.exp(-t / 0.08)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35)
    noise = filt(rng.standard_normal(len(t)), "low", 2500) * np.exp(-t / 0.05) * 0.6
    return np.tanh(2.0 * (boom + noise))




def marimba(m, d=0.45):
    t = t_arr(d)
    f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
    return s * np.exp(-t / 0.32) * adsr(len(t), 0.002, 0.03)


def boing():
    t = t_arr(0.6)
    f = 180 + 260 * (1 - np.exp(-t / 0.08)) + 25 * np.sin(2 * np.pi * 14 * t) * np.exp(-t / 0.25)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.22) * adsr(len(t), 0.005, 0.05)


def honk():
    out = []
    for d in (0.13, 0.22):
        t = t_arr(d)
        s = np.sign(np.sin(2 * np.pi * 330 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 415 * t)) * 0.5
        out += [filt(s, "low", 2200) * adsr(len(t), 0.01, 0.03), np.zeros(int(0.07 * SR))]
    return np.concatenate(out)
