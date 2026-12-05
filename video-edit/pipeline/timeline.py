"""Cut list and original->edited time mapping for the Bunbee.co promo edit.

All times in the plan/transcript are ORIGINAL video seconds. `to_new()` maps them
onto the edited timeline (after pause cuts + logo speed-up).
"""
import os

WORK = os.environ.get("WORK", "/tmp/claude-0/s/659118894569/scratchpad/vid")
SRC = os.path.join(WORK, "in.mp4")
FPS = 30

# (orig_start, orig_end, speed). Gaps between segments are removed pauses.
SEGMENTS = [
    (0.00, 33.85, 1.0),     # skit
    (34.95, 88.90, 1.0),    # cut 1.1s pause @0:33.6
    (88.90, 96.70, 2.0),    # logo reveal sped up 2x (7.8s -> 3.9s; +1.85s transition = ~5.75s)
    (96.70, 98.55, 1.0),    # logo -> b-roll transition
    (99.85, 163.40, 1.0),   # cut 1.3s silence after logo
    (164.20, 175.75, 1.0),  # cut 0.8s @2:43
    (177.00, 178.25, 1.0),  # cut 1.25s inside telco list
    (179.75, 216.70, 1.0),  # cut 1.5s @2:58 ; keep hand-wipe transition @3:34
    (217.55, 229.35, 1.0),  # cut 0.85s @3:36
    (230.25, 254.10, 1.0),  # cut 0.9s @3:49
    (255.05, 271.20, 1.0),  # cut 0.95s @4:14
    (272.00, 353.80, 1.0),  # cut 0.8s @4:31 ; to end
]
ENDCARD_SRC_T = 96.2   # freeze frame of the logo reveal used behind the end card
ENDCARD_DUR = 5.0

# Voice gain tweaks (orig time ranges, dB) -- promo section was ~2.5 LU hotter
VOICE_GAIN = [(279.0, 326.0, -2.5)]


def seg_len(s):
    return (s[1] - s[0]) / s[2]


BODY_DUR = sum(seg_len(s) for s in SEGMENTS)
TOTAL_DUR = BODY_DUR + ENDCARD_DUR
ENDCARD_START = BODY_DUR


def to_new(t):
    """Map an original timestamp to the edited timeline.
    Times inside a removed gap snap to the start of the next segment."""
    acc = 0.0
    for a, b, sp in SEGMENTS:
        if t < a:
            return acc
        if t <= b:
            return acc + (t - a) / sp
        acc += (b - a) / sp
    return acc


def from_new(T):
    """Inverse of to_new for the body (T < BODY_DUR)."""
    acc = 0.0
    for a, b, sp in SEGMENTS:
        L = (b - a) / sp
        if T < acc + L:
            return a + (T - acc) * sp
        acc += L
    return SEGMENTS[-1][1]


if __name__ == "__main__":
    print(f"body {BODY_DUR:.2f}s  total {TOTAL_DUR:.2f}s  (orig 353.87s)")
    for t in [33.0, 66.0, 88.5, 100.46, 152.62, 168.76, 223.13, 295.47, 352.29]:
        print(t, "->", round(to_new(t), 2))
