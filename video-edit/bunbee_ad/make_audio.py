"""Music + SFX for the Bunbee.co awareness ad (timings follow make_video.py), synthesised from scratch (copyright-free).

usage: python3 make_audio.py <out.wav>
Timings follow make_gif.py. Loudness (-14 LUFS / -1 dBTP) is applied in ffmpeg afterwards.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 45.6
N = int(DUR * SR)
rng = np.random.default_rng(7)


def db(x):
    return 10 ** (x / 20)


def tt(d):
    return np.arange(int(d * SR)) / SR


def env_ad(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def filt(x, f, kind, order=2):
    return sosfilt(butter(order, f, btype=kind, fs=SR, output="sos"), x)


def norm(x, peak_db):
    return x / (np.max(np.abs(x)) + 1e-9) * db(peak_db)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def add(buf, x, t, g=1.0):
    s = int(t * SR)
    e = min(len(buf), s + len(x))
    if s < len(buf):
        buf[s:e] += x[:e - s] * g


def bell(f, d=0.8, dec=0.35):
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (dec / r ** 0.5))
            for r, a in ((1, 1), (2.0, .35), (3.01, .15), (4.2, .06)))
    return x * np.minimum(1, t / 0.002)


# ---------------- SFX (kept soft and short: UI, not sci-fi) ----------------
def tick():
    t = tt(0.05)
    return norm(np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.008) + 0.3 * filt(rng.standard_normal(len(t)), 3000, "high") * np.exp(-t / 0.004), -20)


def pop():
    t = tt(0.14)
    f = 260 + 600 * np.exp(-t / 0.03)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.045), -18)


def whoosh(d=0.9, reverse=False):
    n = int(d * SR)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    k = 24
    for i in range(k):
        a, b = i * n // k, (i + 1) * n // k
        c = 350 + 3000 * np.sin(np.pi * i / k) ** 2
        out[a:b] = filt(x, [c * 0.6, min(c * 1.6, 20000)], "band")[a:b]
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    out = out * e
    return norm(out[::-1] if reverse else out, -19)


def riser(d=1.2):
    t = tt(d)
    f = 200 * (5 ** (t / d))
    x = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * filt(rng.standard_normal(len(t)), 2500, "high")
    return norm(x * (t / d) ** 2.2, -21)


def soft_hit(f):
    t = tt(0.9)
    body = np.sin(2 * np.pi * np.cumsum(55 + 50 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.18)
    return norm(0.8 * body + 0.5 * bell(f, 0.9, 0.3), -17)


def ding():
    return norm(bell(midi(84), 1.4, 0.5) + 0.6 * bell(midi(91), 1.4, 0.45), -16)


# ---------------- music: 105 BPM, C - G - Am - F ----------------
BPM = 105
BEAT = 60 / BPM
BAR = 4 * BEAT


def pad_note(f, d):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * f * det * t + p) for det, p in ((1, 0), (1.004, 1), (0.996, 2)))
    e = np.minimum(1, t / 0.5) * np.minimum(1, np.maximum(0, d - t) / 0.5)
    return x * e


def pluck(f, d=0.4, bright=1.0):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) + 0.3 * bright * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.08)
    return x * env_ad(len(t), 0.003, 0.16)


def kick():
    t = tt(0.35)
    return np.sin(2 * np.pi * np.cumsum(48 + 100 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.12)


def hat(dec=0.022):
    n = int(0.06 * SR)
    return filt(rng.standard_normal(n), 7000, "high") * env_ad(n, 0.0005, dec)


def clap():
    n = int(0.18 * SR)
    return filt(rng.standard_normal(n), [900, 4000], "band") * env_ad(n, 0.001, 0.05)


def music():
    C, G, Am, F = [60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]
    prog = [C, G, Am, F]
    buf = np.zeros(N)
    nbars = int(np.ceil(DUR / BAR))
    for b in range(nbars):
        tb = b * BAR
        ch = prog[b % 4] if b < 18 else C                     # resolve to C for the end card (41.1 s)
        last = b >= 18
        for m in ch:
            add(buf, pad_note(midi(m), BAR + 0.4), tb, 0.05)
        if b >= 1:                                            # arp enters with the tap
            for i, k in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
                if last and i > 0:
                    break
                add(buf, pluck(midi(ch[k] + 12)), tb + i * BEAT / 2, 0.06 if b >= 3 else 0.04)
        if b >= 2 and not last:                               # beat drops in at ~4.6 s (brand reveal)
            add(buf, pluck(midi(ch[0] - 24), BAR * 0.9, 0.3), tb, 0.28)
            for q in range(4):
                if q in (0, 2):
                    add(buf, kick(), tb + q * BEAT, 0.24)
                if q in (1, 3):
                    add(buf, clap(), tb + q * BEAT, 0.08)
                add(buf, hat(), tb + q * BEAT + BEAT / 2, 0.08)
        if last:                                              # final chord rings out
            add(buf, pluck(midi(ch[0] - 24), 2.0, 0.3), tb, 0.30)
            add(buf, kick(), tb, 0.26)
    t = np.arange(N) / SR
    env = np.minimum(1, t / 1.5) * np.clip((DUR - t) / 1.2, 0, 1)
    return buf * env


def buzz():
    t = tt(0.35)
    x = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.5 + np.sin(2 * np.pi * 150 * t)
    x = filt(x, 1200, "low") * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * t))) * np.exp(-t / 0.25)
    return norm(x, -24)


def msg():
    out = np.zeros(int(0.3 * SR))
    for i, f in enumerate((1175, 1568)):
        b = bell(f, 0.2, 0.06)
        s0 = int(i * 0.07 * SR)
        out[s0:s0 + len(b)] += b
    return norm(out, -20)


def sfx():
    buf = np.zeros(N)
    up = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96, 98, 100, 103]

    def chimes(t0, n, gap, lvl=-27):
        for i in range(n):
            add(buf, norm(bell(midi(up[i % len(up)]), 0.6, 0.18), lvl), t0 + i * gap)

    def section(t0, n, label=True):
        add(buf, whoosh(0.6), t0 - 0.3)
        if label:
            add(buf, pop() * db(-3), t0 - 0.2)
        chimes(t0, n, min(0.07, 0.9 / n))

    add(buf, buzz(), 0.7); add(buf, buzz(), 1.5)                      # notifications
    add(buf, tick() * db(2), 1.1); add(buf, tick() * db(2), 1.9)      # hook lines
    add(buf, whoosh(0.8, reverse=True), 3.4)
    add(buf, riser(0.9), 3.3)
    add(buf, ding(), 4.15)                                            # Bunbee.co
    add(buf, pop(), 4.65)                                             # Click & Pay
    section(7.2, 11)                                                  # E-Reload
    add(buf, soft_hit(midi(76)), 8.6)                                 # RM5
    add(buf, whoosh(0.6, reverse=True), 11.4)
    section(12.2, 14)                                                 # Pin-Reload
    add(buf, whoosh(0.6, reverse=True), 15.4)
    section(16.2, 5)                                                  # Internet
    add(buf, whoosh(0.6, reverse=True), 18.4)
    add(buf, soft_hit(midi(72)) * db(-3), 19.0)                       # Bill Payment
    section(19.3, 9, label=False)
    add(buf, soft_hit(midi(79)), 19.8)                                # RM10
    for t0, n in ((21.1, 5), (22.7, 8), (24.4, 5)):                   # bill sub-tabs
        add(buf, tick() * db(2), t0 - 0.15)
        section(t0, n, label=False)
    add(buf, whoosh(0.7, reverse=True), 25.4)
    T = 10.0                                                          # rest is the earlier cut, shifted
    for i in range(3):                                                # No traveling / queues / cash
        add(buf, whoosh(0.35) * db(-4), T + 16.15 + i * 0.5)
        add(buf, norm(bell(midi(84 + i * 3), 0.5, 0.2), -20), T + 16.4 + i * 0.5)
    add(buf, whoosh(0.7, reverse=True), T + 19.5)
    add(buf, pop() * db(-3), T + 20.0)                                # Pay your way
    for i in range(7):
        add(buf, tick() * db(1), T + 20.25 + i * 0.12)
    add(buf, whoosh(0.9), T + 24.5)                                   # chat phone rises
    add(buf, msg(), T + 25.3)
    for t0 in (26.3, 27.8, 29.6):                                     # chat scrolls
        add(buf, whoosh(0.7) * db(-5), T + t0)
    for t0 in (25.0, 26.3, 27.9, 29.7):                               # step labels
        add(buf, pop() * db(-4), T + t0)
    add(buf, tick() * db(2), T + 26.4)                                # RM10 highlight
    add(buf, norm(bell(midi(88), 0.8, 0.3) + bell(midi(91), 0.8, 0.3), -21), T + 28.8)   # sample receipt
    add(buf, msg(), T + 30.6)                                         # "Siap! Transaksi berjaya"
    add(buf, whoosh(0.8, reverse=True), T + 31.5)
    E = T + 2.6                                                       # end card starts 2.6 s later than before
    for j, m in enumerate((72, 76, 79)):                              # Simple / Convenient / Hassle-free
        add(buf, soft_hit(midi(m)), E + 29.7 + j * 0.45)
    add(buf, ding(), E + 31.25)                                       # CTA
    add(buf, tick() * db(4), E + 31.95)
    add(buf, norm(bell(midi(88), 1.0, 0.35) + bell(midi(91), 1.0, 0.35), -19), E + 32.0)
    return buf


if __name__ == "__main__":
    mix = music() + db(6) * sfx()
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * db(-3)
    st = np.stack([mix, mix], axis=1)
    wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
