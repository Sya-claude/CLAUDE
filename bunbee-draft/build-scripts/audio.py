import sys, subprocess, json
import numpy as np, soundfile as sf
sys.path.insert(0, '/tmp/claude-0/s/317227149756/scratchpad/build')
from timeline import *

SR = 48000
N = int(TOTAL * SR) + SR
rng = np.random.default_rng(7)
B = f'{S}/build'

# ---------------- dialogue: cut by EDL with short fades ----------------
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{S}/src/v.mp4', '-vn', '-ac', '1', '-ar', str(SR), f'{B}/src48.wav'], check=True)
src, _ = sf.read(f'{B}/src48.wav', dtype='float32')
dia = np.zeros(N, np.float32)
fade = int(0.012 * SR)
for s in SEGS:
    a, b = int(s['src_in'] * SR), int(s['src_out'] * SR)
    o = int(s['out_in'] * SR)
    seg = src[a:b].copy()
    n = len(seg)
    f = min(fade, n // 2)
    seg[:f] *= np.linspace(0, 1, f); seg[n - f:] *= np.linspace(1, 0, f)
    dia[o:o + n] += seg
sf.write(f'{B}/dialog_raw.wav', dia, SR)

# ---------------- music synthesis ----------------
def note(m): return 440.0 * 2 ** ((m - 69) / 12)

def env(n, a=0.005, d=0.3, sus=0.0, rel=0.05):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * (sus + (1 - sus) * np.exp(-t / d))
    r = int(rel * SR)
    if r and n > r: e[-r:] *= np.linspace(1, 0, r)
    return e

def epiano(f, dur, vel=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3) + 0.08 * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t * 12)
    x *= 1 + 0.003 * np.sin(2 * np.pi * 5 * t)
    return (x * env(n, 0.004, 0.9, 0.15, 0.2) * vel).astype(np.float32)

def pluck(f, dur, vel=0.3):
    n = int(dur * SR); p = max(int(SR / f), 2)
    buf = rng.uniform(-1, 1, p).astype(np.float32); out = np.zeros(n, np.float32)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.497 * (buf[i % p] + buf[(i + 1) % p])
    return out * vel

PL = {}
def pluck_c(m, dur, vel):
    k = (m, round(dur, 3))
    if k not in PL: PL[k] = pluck(note(m), dur, 1.0)
    return PL[k] * vel

def kick(vel=0.8):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * vel).astype(np.float32)

def snare(vel=0.4, soft=False):
    n = int(0.25 * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n) * np.exp(-t * (18 if not soft else 12))
    if soft:
        x = np.convolve(x, np.ones(8) / 8, 'same')
    return (x * vel).astype(np.float32)

def hat(vel=0.12):
    n = int(0.05 * SR); t = np.arange(n) / SR
    x = np.diff(rng.normal(0, 1, n + 1)) * np.exp(-t * 80)
    return (x * vel).astype(np.float32)

def put(buf, x, t):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    j = min(len(buf), i + len(x)); buf[i:j] += x[:j - i]

music = np.zeros(N, np.float32)

# section times (output)
t_skit_end = s2o(64.0)
t_logo = s2o(93.4)
t_promo = s2o(277.8)
t_wait = s2o(wt('wait', 293.3))
t_outro = s2o(338.9)

# 1) lo-fi skit groove, 78 bpm, Am7 Fmaj7 Cmaj7 G6
bpm = 78; beat = 60 / bpm
chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 59, 64], [55, 59, 62, 64]]
t = 0.0; bar = 0
while t < t_skit_end:
    ch = chords[bar % 4]
    for m in ch: put(music, epiano(note(m), beat * 4, 0.07), t)
    put(music, epiano(note(ch[0] - 12), beat * 4, 0.09), t)
    for b in range(4):
        tb = t + b * beat
        if b in (0, 2): put(music, kick(0.35), tb)
        if b in (1, 3): put(music, snare(0.10, True), tb)
        put(music, hat(0.05), tb + beat / 2)
    t += beat * 4; bar += 1
skit_len = int(t_skit_end * SR)
music[:skit_len] += rng.normal(0, 0.004, skit_len).astype(np.float32)  # vinyl hiss
# fade the skit groove out over the last 1.2 s
fo = int(1.2 * SR); music[skit_len - fo:skit_len] *= np.linspace(1, 0, fo); music[skit_len:] = 0
# stutter when the internet is slow
st0 = s2o(wt('slow', 10.5))
for k in range(8):
    a = int((st0 + k * 0.125 + 0.06) * SR); music[a:a + int(0.06 * SR)] *= 0.05

# 2) upbeat pitch groove, 112 bpm, C G Am F
bpm = 112; beat = 60 / bpm
prog = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]
up = np.zeros(N, np.float32)
t = t_skit_end; bar = 0
end_up = BODY_LEN + HOLD + END_CARD
while t < t_outro:
    ch = prog[bar % 4]
    bright = t >= t_promo
    for k in range(8):
        m = ch[[0, 1, 2, 1, 0, 2, 1, 2][k]] + 12
        put(up, pluck_c(m, beat * 0.9, 0.10 if not bright else 0.12), t + k * beat / 2)
    put(up, pluck_c(ch[0] - 12, beat * 2, 0.22), t); put(up, pluck_c(ch[0] - 12, beat * 2, 0.18), t + beat * 2)
    for b in range(4):
        tb = t + b * beat
        put(up, kick(0.45), tb) if b in (0, 2) else put(up, snare(0.16), tb)
        put(up, hat(0.05), tb + beat / 2)
        if bright: put(up, hat(0.04), tb + beat / 4); put(up, hat(0.04), tb + 3 * beat / 4)
    t += beat * 4; bar += 1
a = int(t_skit_end * SR); fi = int(0.8 * SR)
up[a:a + fi] *= np.linspace(0, 1, fi)
# drop out for "But wait" (1.3 s), riser before it
w0 = int(t_wait * SR); up[w0:w0 + int(1.3 * SR)] *= 0.08
# logo: let music breathe a little louder handled in mix via no ducking
o0 = int(t_outro * SR); fo = int(1.5 * SR); up[o0 - fo:o0] *= np.linspace(1, 0.3, fo); up[o0:] = 0
music += up

# 3) warm outro pad: Fmaj7 -> Cmaj7, slow
pad = np.zeros(N, np.float32)
t = t_outro - 1.0; k = 0
outro_chords = [[53, 57, 60, 64], [48, 52, 55, 59], [50, 53, 57, 60], [55, 59, 62, 65]]
while t < end_up:
    for m in outro_chords[k % 4]: put(pad, epiano(note(m), 3.2, 0.06), t)
    put(pad, epiano(note(outro_chords[k % 4][0] - 12), 3.2, 0.08), t)
    t += 3.0; k += 1
music += pad
e = int(end_up * SR); fo = int(2.0 * SR)
music[e - fo:e] *= np.linspace(1, 0, fo); music[e:] = 0

# ---------------- SFX ----------------
sfx = np.zeros(N, np.float32)
def s_pop(v=0.25):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(900 * np.exp(-t * 30) + 250) / SR) * np.exp(-t * 40) * v).astype(np.float32)
def s_swipe(v=0.18, d=0.28):
    n = int(d * SR); x = rng.normal(0, 1, n); t = np.arange(n) / SR
    k = np.linspace(2, 30, n).astype(int); y = np.array([x[max(0, i - kk):i + 1].mean() for i, kk in enumerate(k)])
    return (y * np.sin(np.pi * t / d) * v * 3).astype(np.float32)
def s_whoosh(v=0.3): return s_swipe(v, 0.6)
def s_glitch(v=0.35):
    out = []
    for _ in range(6):
        n = int(rng.uniform(0.02, 0.06) * SR)
        x = np.round(rng.normal(0, 1, n) * 3) / 3 if rng.random() < .5 else np.sign(np.sin(2 * np.pi * rng.uniform(200, 1200) * np.arange(n) / SR))
        out.append(x * v); out.append(np.zeros(int(0.015 * SR)))
    return np.concatenate(out).astype(np.float32)
def tone(f, d, decay, v):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * decay) * np.minimum(1, t / 0.003) * v).astype(np.float32)
def s_notif(v=0.35):
    x = np.zeros(int(0.5 * SR), np.float32); a = tone(988, 0.3, 9, v); b = tone(1319, 0.35, 8, v)
    x[:len(a)] += a; x[int(0.13 * SR):int(0.13 * SR) + len(b)] += b; return x
def s_chime(v=0.25, f=1568):
    return tone(f, 1.6, 2.5, v) + tone(f * 2.76, 1.6, 5, v * 0.35) + tone(f * 5.4, 1.6, 9, v * 0.15)
def s_tick(v=0.25):
    n = int(0.03 * SR); return (rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 200) * v).astype(np.float32)
def s_kaching(v=0.3):
    x = s_chime(v, 2093); x[:int(0.05 * SR)] += rng.normal(0, v * 0.4, int(0.05 * SR)); return x
def s_send(v=0.25):
    n = int(0.18 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(500 + 2500 * t / 0.18) / SR) * np.exp(-t * 14) * v).astype(np.float32)
def s_stop(v=0.35):
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 400 * np.exp(-t * 5)
    return (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 * np.exp(-t * 4) * v).astype(np.float32)
def s_riser(d=1.6, v=0.2):
    n = int(d * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n) * (t / d) ** 2 * 0.5 + np.sin(2 * np.pi * np.cumsum(200 + 900 * (t / d) ** 2) / SR) * (t / d) * 0.4
    return (x * v).astype(np.float32)

import render  # reuse graphic cue times
render.build_elements()
for e in render.EL:
    if e['anim'] == 'pop': put(sfx, s_pop(0.16), e['t0'])
    elif e['anim'] in ('slideL', 'slideR', 'slideU'): put(sfx, s_swipe(0.12), e['t0'])

put(sfx, s_glitch(), st0)
put(sfx, s_glitch(0.25), s2o(wt('loading', 17.5)))
put(sfx, s_notif(), s2o(wt('run', 31)))
put(sfx, s_whoosh(), t_skit_end - 0.25)
put(sfx, s_chime(0.18), s2o(wt('name', 68.0)))
put(sfx, s_chime(0.3), t_logo + 0.2)
put(sfx, s_chime(0.22), s2o(wt('ringgit', 162.8)))
put(sfx, s_chime(0.22, 1760), s2o(wt('bill', 182.6)))
put(sfx, s_whoosh(0.22), s2o(wt('show', 219.5)))
put(sfx, s_send(), s2o(223.2))
put(sfx, s_kaching(), s2o(wt('confirmation', 268.5)))
put(sfx, s_riser(), t_wait - 1.6)
put(sfx, s_stop(), t_wait)
put(sfx, s_chime(0.28), s2o(wt('one', 299.0)))
put(sfx, s_chime(0.28, 1760), s2o(wt('three', 303.2)))
for k in range(4): put(sfx, s_tick(0.3), s2o(wt('1st', 320.0)) + k * 0.5)
put(sfx, s_chime(0.3, 1319), BODY_LEN + HOLD + 0.1)
for name, x in (('music', music), ('sfx', sfx)):
    sf.write(f'{B}/{name}.wav', x, SR)
print('t_skit_end', t_skit_end, 't_wait', t_wait, 'len', TOTAL)
