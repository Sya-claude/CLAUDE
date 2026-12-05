"""Synthesised BGM + SFX, ducked under the voice, loudness-normalised for YouTube.

Everything here is generated from scratch (numpy), so it is copyright-free.
outputs: $WORK/mix.wav  (48 kHz stereo, -14 LUFS integrated, -1 dBTP)
"""
import json, os, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
from timeline import to_new, WORK, ENDCARD_START, TOTAL_DUR
import events

SR = 48000
rng = np.random.default_rng(42)
N = int(round(TOTAL_DUR * SR))


def db(x):
    return 10 ** (x / 20)


def tt(d):
    return np.arange(int(d * SR)) / SR


def env_ad(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def norm(x, peak_db):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * db(peak_db)


def bell(f, d=0.6, dec=0.35):
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (dec / r ** 0.5)) for r, a in ((1, 1), (2.0, .4), (3.01, .2), (4.2, .08)))
    return x * np.minimum(1, t / 0.002)


# ------------------------------------------------------------------ SFX ----
def sfx_pop():
    t = tt(0.12)
    f = 300 + 700 * np.exp(-t / 0.025)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)
    return norm(x, -13)


def sfx_ding():
    return norm(bell(1318.5, 0.9, 0.4), -17)


def sfx_chime():
    out = np.zeros(int(1.6 * SR))
    for i, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):
        b = bell(f, 1.2, 0.5)
        s = int(i * 0.08 * SR)
        out[s:s + len(b)] += b
    return norm(out, -15)


def sfx_whoosh(d=0.7):
    n = int(d * SR)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    k = 24
    for i in range(k):
        a, b = i * n // k, (i + 1) * n // k
        c = 400 + 3500 * np.sin(np.pi * i / k) ** 2
        out[a:b] = bp(x, c * 0.6, min(c * 1.6, 20000))[a:b]
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return norm(out * e, -14)


def sfx_riser(d=1.3):
    t = tt(d)
    f = 180 * (6 ** (t / d))
    x = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * hp(rng.standard_normal(len(t)), 2000)
    return norm(x * (t / d) ** 2, -16)


def sfx_typing(d=3.4):
    out = np.zeros(int(d * SR))
    t = 0.0
    while t < d - 0.05:
        n = int(0.012 * SR)
        c = bp(rng.standard_normal(n), 1500, 6000) * env_ad(n, 0.0005, 0.003)
        s = int(t * SR)
        out[s:s + n] += c * rng.uniform(0.5, 1)
        t += rng.uniform(0.06, 0.17) + (0.35 if rng.random() < 0.08 else 0)
    return norm(out, -24)


def sfx_glitch():
    t = tt(0.3)
    sq = np.sign(np.sin(2 * np.pi * 220 * t)) * (rng.random(len(t)) > 0.3)
    gate = (np.floor(t * 40) % 2 == 0)
    return norm(lp(sq * gate, 5000) * np.exp(-t / 0.2), -18)


def sfx_ticktock(d=3.0):
    out = np.zeros(int(d * SR))
    for i in range(int(d / 0.5)):
        f = 1900 if i % 2 == 0 else 1450
        n = int(0.05 * SR)
        x = np.sin(2 * np.pi * f * tt(0.05)) * env_ad(n, 0.0005, 0.008)
        s = int(i * 0.5 * SR)
        out[s:s + n] += x
    return norm(out, -18)


def sfx_buzzer():
    t = tt(0.55)
    x = np.sign(np.sin(2 * np.pi * 110 * t)) + np.sign(np.sin(2 * np.pi * 116.5 * t))
    x = lp(x, 1800) * np.minimum(1, t / 0.01) * np.minimum(1, (0.55 - t) / 0.05)
    return norm(x, -17)


def sfx_uhoh():
    out = []
    for f, d in ((784, 0.16), (587, 0.3)):
        t = tt(d)
        x = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * f * t)) * np.minimum(1, t / 0.01) * np.exp(-t / (d * 0.7))
        out.append(x)
    return norm(np.concatenate(out), -17)


def sfx_thud():
    t = tt(0.4)
    f = 45 + 80 * np.exp(-t / 0.04)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12) + 0.2 * lp(rng.standard_normal(len(t)), 800) * np.exp(-t / 0.03)
    return norm(x, -12)


def sfx_msg():
    out = np.zeros(int(0.35 * SR))
    for i, f in enumerate((1568, 2093)):
        b = bell(f, 0.25, 0.08)
        s = int(i * 0.09 * SR)
        out[s:s + len(b)] += b
    return norm(out, -17)


def sfx_cash():
    n = int(0.9 * SR)
    out = np.zeros(n)
    k = hp(rng.standard_normal(int(0.08 * SR)), 4000) * env_ad(int(0.08 * SR), 0.001, 0.02)
    out[:len(k)] += k * 0.8
    for i, f in enumerate((2637, 3136)):
        b = bell(f, 0.7, 0.25)
        s = int((0.06 + i * 0.09) * SR)
        out[s:s + len(b)] += b[:n - s]
    return norm(out, -15)


def sfx_scratch():
    d = 0.45
    t = tt(d)
    x = rng.standard_normal(len(t))
    out = np.zeros(len(t))
    k = 30
    for i in range(k):
        a, b = i * len(t) // k, (i + 1) * len(t) // k
        ph = i / k
        c = 300 + 2500 * (np.sin(ph * np.pi * 2.2) ** 2)
        out[a:b] = bp(x, c * 0.7, c * 1.4)[a:b]
    tone = np.sin(2 * np.pi * np.cumsum(200 + 900 * np.abs(np.sin(t * np.pi * 4.4))) / SR) * 0.4
    return norm((out + tone) * np.minimum(1, (d - t) / 0.05), -12)


def sfx_notif():
    """phone notification: two quick bright tones"""
    out = np.zeros(int(0.5 * SR))
    for i, f in enumerate((1760.0, 2349.3)):
        b = bell(f, 0.35, 0.12)
        s = int(i * 0.11 * SR)
        out[s:s + len(b)] += b[:len(out) - s]
    return norm(out, -14)


def sfx_swish():
    return norm(sfx_whoosh(0.28), -22)


def sfx_tick():
    t = tt(0.04)
    return norm(bp(rng.standard_normal(len(t)), 2500, 7000) * env_ad(len(t), 0.0005, 0.006), -26)


def sfx_chime_s():
    out = np.zeros(int(1.0 * SR))
    for i, f in enumerate((1568.0, 2093.0)):
        b = bell(f, 0.8, 0.3)
        s = int(i * 0.07 * SR)
        out[s:s + len(b)] += b[:len(out) - s]
    return norm(out, -19)


def sfx_whoosh_s():
    return norm(sfx_whoosh(0.45), -18)


SFX = dict(notif=sfx_notif, swish=sfx_swish, tick=sfx_tick, chime_s=sfx_chime_s, whoosh_s=sfx_whoosh_s, pop=sfx_pop, ding=sfx_ding, chime=sfx_chime, whoosh=sfx_whoosh, riser=sfx_riser, typing=sfx_typing,
           glitch=sfx_glitch, ticktock=sfx_ticktock, buzzer=sfx_buzzer, uhoh=sfx_uhoh, thud=sfx_thud, msg=sfx_msg,
           cash=sfx_cash, scratch=sfx_scratch)


# ------------------------------------------------------------------ BGM ----
def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pad_note(f, d):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * f * det * t + p) for det, p in ((1, 0), (1.004, 1), (0.996, 2)))
    x += 0.25 * sum(np.sin(2 * np.pi * 2 * f * det * t) for det in (1.003, 0.997))
    e = np.minimum(1, t / 0.35) * np.minimum(1, (d - t) / 0.4)
    return x * e


def pluck(f, d=0.45, bright=1.0):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) + 0.35 * bright * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.08) \
        + 0.15 * bright * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.05)
    return x * env_ad(len(t), 0.003, 0.18)


def kick():
    t = tt(0.35)
    f = 48 + 110 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13)


def hat(n_dec=0.025):
    n = int(0.06 * SR)
    return hp(rng.standard_normal(n), 7000) * env_ad(n, 0.0005, n_dec)


def clap():
    n = int(0.18 * SR)
    x = bp(rng.standard_normal(n), 900, 4000) * env_ad(n, 0.001, 0.05)
    return x


def add(buf, x, t, g=1.0):
    s = int(t * SR)
    if s >= len(buf) or s + len(x) <= 0:
        return
    e = min(len(buf), s + len(x))
    buf[s:e] += x[:e - s] * g


def render_cue(t0, t1, bpm, chords, drums, energy=1.0, arp_pattern=(0, 1, 2, 1, 0, 2, 1, 2)):
    """chords: list of midi triads (root first). One chord per bar."""
    buf = np.zeros(N)
    beat = 60 / bpm
    bar = 4 * beat
    nbars = int(np.ceil((t1 - t0) / bar)) + 1
    for b in range(nbars):
        ch = chords[b % len(chords)]
        tb = t0 + b * bar
        if tb >= t1:
            break
        for m in ch:
            add(buf, pad_note(midi(m), bar + 0.3), tb, 0.06)
        add(buf, pluck(midi(ch[0] - 24), bar * 0.9, 0.3), tb, 0.30)          # bass
        add(buf, pluck(midi(ch[0] - 24), beat * 1.5, 0.3), tb + 2.5 * beat, 0.22)
        for i, k in enumerate(arp_pattern):                                   # 8th-note arpeggio
            add(buf, pluck(midi(ch[k] + 12), 0.4, 1.0), tb + i * beat / 2, 0.07 * energy)
        if drums:
            for q in range(4):
                if q in (0, 2):
                    add(buf, kick(), tb + q * beat, 0.45)
                if q in (1, 3):
                    add(buf, clap(), tb + q * beat, 0.10 * energy)
                add(buf, hat(), tb + q * beat + beat / 2, 0.10 * energy)
                if energy > 1.1:
                    add(buf, hat(0.012), tb + q * beat + beat / 4, 0.05)
                    add(buf, hat(0.012), tb + q * beat + 3 * beat / 4, 0.05)
    # cue envelope: short fades
    i0, i1 = int(t0 * SR), min(N, int(t1 * SR))
    env = np.zeros(N)
    env[i0:i1] = 1
    fi, fo = int(1.2 * SR), int(1.0 * SR)
    env[i0:i0 + fi] *= np.linspace(0, 1, min(fi, i1 - i0))[:len(env[i0:i0 + fi])]
    env[max(i0, i1 - fo):i1] *= np.linspace(1, 0, i1 - max(i0, i1 - fo))
    return buf * env


def build_bgm():
    B = events.BGM
    C, G, Am, F, Dm, E = [60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]
    skit = render_cue(0.0, to_new(B["skit_end"]), 84, [Am, F, Dm, E], drums=False, energy=0.8,
                      arp_pattern=(0, 2, 1, 2, 0, 2, 1, 2))
    main1 = render_cue(to_new(B["main_start"]), to_new(B["stop"]) + 0.05, 104, [C, G, Am, F], drums=True)
    # hard stop under the record scratch
    main1[int((to_new(B["stop"]) + 0.02) * SR):] = 0
    main2 = render_cue(to_new(B["resume"]), TOTAL_DUR, 104, [F, G, C, Am], drums=True, energy=1.25)
    bgm = skit * 0.9 + main1 + main2
    # duck under the logo reveal (it has its own music)
    lg0, lg1 = to_new(B["logo"][0]), to_new(B["logo"][1])
    g = np.ones(N)
    t = np.arange(N) / SR
    g -= np.clip(1 - np.abs(np.clip(t, lg0, lg1) - t) / 0.6, 0, 1) * 0.9
    # gentle end: ring out over the end card
    g *= np.clip((TOTAL_DUR - t) / 2.5, 0, 1)
    return bgm * g


# ------------------------------------------------------------------ mix ----
def envelope(x, att=0.01, rel=0.35, win=0.02):
    n = int(win * SR)
    p = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, mode="same"))
    out = np.zeros_like(p)
    aa, ar = np.exp(-1 / (att * SR / 64)), np.exp(-1 / (rel * SR / 64))
    ds = p[::64]
    o = np.zeros_like(ds)
    for i in range(1, len(ds)):
        c = aa if ds[i] > o[i - 1] else ar
        o[i] = c * o[i - 1] + (1 - c) * ds[i]
    return np.interp(np.arange(len(x)), np.arange(len(ds)) * 64, o)


def main():
    sr, v = wavfile.read(os.path.join(WORK, "voice_raw.wav"))
    v = v.astype(np.float64) / 32768
    v = np.pad(v, (0, max(0, N - len(v))))[:N]
    v = hp(v, 70)                                      # rumble clean-up

    bgm = build_bgm()
    venv = envelope(v)
    speech = np.clip((20 * np.log10(venv + 1e-9) + 42) / 10, 0, 1)   # 0 = silence, 1 = talking
    duck = 1 - 0.62 * speech                           # ~ -8.4 dB under speech
    bgm = bgm / (np.sqrt(np.mean(bgm[bgm != 0] ** 2)) + 1e-9) * db(-24) * duck

    fx = np.zeros(N)
    for name, t in events.sfx_cues():
        add(fx, SFX[name](), to_new(t))
    for name, t in events.S_NEW:
        add(fx, SFX[name](), ENDCARD_START + float(t.split("+")[1]))

    mix = v + bgm + fx * db(-2)
    # mild stereo: voice centre, BGM slightly widened via tiny delay
    d = int(0.012 * SR)
    L = v + bgm + fx * db(-2)
    R = v + np.concatenate([np.zeros(d), bgm[:-d]]) + fx * db(-2)
    st = np.stack([L, R], 1)
    st /= max(1.0, np.max(np.abs(st)) / 0.95)
    pre = os.path.join(WORK, "mix_pre.wav")
    wavfile.write(pre, SR, (st * 32767).astype(np.int16))
    for name, arr in (("bgm_only.wav", bgm), ("sfx_only.wav", fx)):
        wavfile.write(os.path.join(WORK, name), SR, (np.clip(arr, -1, 1) * 32767).astype(np.int16))

    # two-pass EBU R128 normalisation for YouTube
    target = "I=-14:TP=-1.0:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", pre, "-af", f"loudnorm={target}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", af, "-ar", "48000", "-c:a", "pcm_s16le",
                    os.path.join(WORK, "mix.wav")], check=True)
    print("pass1", {k: m[k] for k in ("input_i", "input_tp", "input_lra")})


if __name__ == "__main__":
    main()
