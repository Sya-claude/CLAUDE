"""Ad cut built from the app screen recording (plan: ../P2U_RECORDING_PLAN.md).

usage: python3 make_video.py <keys_dir> <pin_clip_dir> <frames_out> [t1 t2 ...]
  keys_dir      full-res stills from the recording, named k<seconds>.png
  pin_clip_dir  Pin-Reload scroll, recording 34.0-37.0 s at 24 fps (c001.png ...)
Personal data (wallet balances, account number) is blurred here, before anything is drawn.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

KEYS, PIN_DIR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)

W, H = 720, 1280
FPS = 24
DUR = 35.0

FD = "/usr/share/fonts/opentype/inter/"
F_CHIP = ImageFont.truetype(FD + "Inter-SemiBold.otf", 24)
F_SUB = ImageFont.truetype(FD + "Inter-Medium.otf", 20)
F_HEAD = ImageFont.truetype(FD + "InterDisplay-SemiBold.otf", 46)
F_CTA = ImageFont.truetype(FD + "InterDisplay-Bold.otf", 32)

BLUE = (10, 77, 162)
BLUE_HI = (40, 120, 235)
GLOW = (108, 199, 255)


# ---------------------------------------------------------------- helpers
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, a, b):
    return clamp((t - a) / (b - a))


def lerp(a, b, p):
    return a + (b - a) * p


def ease_io(p):
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def ease_out(p):
    return 1 - (1 - p) ** 3


def with_alpha(img, a):
    if a >= 0.999:
        return img
    r = img.copy()
    r.putalpha(r.getchannel("A").point(lambda v: int(v * max(a, 0))))
    return r


def composite(canvas, sprite, cx, cy):
    w, h = sprite.size
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    ix0, iy0, ix1, iy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if ix1 > ix0 and iy1 > iy0:
        canvas.alpha_composite(sprite.crop((ix0 - x0, iy0 - y0, ix1 - x0, iy1 - y0)), (ix0, iy0))


def rr_mask(size, r, s=4):
    w, h = size
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def perspective_coeffs(dst, src):
    A, B = [], []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y]); B.append(X)
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y]); B.append(Y)
    return list(np.linalg.solve(np.array(A, float), np.array(B, float)))


def tilt(img, k):
    if abs(k) < 0.02:
        return img
    w, h = img.size
    s, d = 0.09 * abs(k), 0.11 * abs(k)
    if k > 0:
        dst = [(0, 0), (w * (1 - s), h * d), (w * (1 - s), h * (1 - d)), (0, h)]
    else:
        dst = [(w * s, h * d), (w, 0), (w, h), (w * s, h * (1 - d))]
    return img.transform(img.size, Image.PERSPECTIVE,
                         perspective_coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)


def ripple(canvas, x, y, p, rmax=44):
    if p <= 0 or p >= 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = 10 + rmax * ease_out(p)
    d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(210 * (1 - p))), width=3)
    dot = 15 * (1 - 0.3 * p)
    d.ellipse((x - dot, y - dot, x + dot, y + dot), fill=(255, 255, 255, int(160 * (1 - p) ** 0.5)))
    d.ellipse((x - dot, y - dot, x + dot, y + dot), outline=(40, 110, 220, int(200 * (1 - p) ** 0.5)), width=2)
    canvas.alpha_composite(lay)


# ---------------------------------------------------------------- background
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.42) / H) ** 2)
    t = np.clip(d / 0.75, 0, 1)[..., None]
    img = np.array([10, 30, 68]) * (1 - t) + np.array([1, 3, 10]) * t
    key = np.exp(-(((xx - W * 0.15) / (W * 0.55)) ** 2 + ((yy + H * 0.05) / (H * 0.35)) ** 2))[..., None]
    img = img + key * np.array([40, 60, 95]) * 0.55
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8")).convert("RGBA")


BG = make_bg()

# ---------------------------------------------------------------- screens
SRC_W, SRC_H = 1280, 2772
TOP = 130                        # status bar cropped off
SH = 1000
K = SH / (SRC_H - TOP)
SW = round((SRC_W) * K)
BEZ = 14
PW, PH = SW + 2 * BEZ, SH + 2 * BEZ

# privacy: blurred before use (source pixel boxes)
BLUR = {
    "42.0": [(0, 495, 1280, 755)],             # wallet balances
    "62.5": [(40, 770, 760, 910)],             # customer account number
    "66.5": [(40, 770, 760, 910)],
    "67.5": [(370, 1935, 930, 2125)],
}
SCREEN_MASK = rr_mask((SW, SH), 36)
FULL = {}


def load_key(name):
    im = Image.open(os.path.join(KEYS, f"k{name}.png")).convert("RGB")
    for box in BLUR.get(name, []):
        reg = im.crop(box)
        small = reg.resize((max(1, reg.width // 24), max(1, reg.height // 24)), Image.BILINEAR)
        reg = small.resize(reg.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(10))
        im.paste(reg, box[:2])
    if name == "66.5":                         # hide the keyboard sliding away
        ImageDraw.Draw(im).rectangle((0, 2470, SRC_W, SRC_H), fill=(255, 255, 255))
    FULL[name] = im
    return to_screen(im)


def to_screen(im):
    s = im.crop((0, TOP, SRC_W, SRC_H)).resize((SW, SH), Image.LANCZOS).convert("RGBA")
    return s


SCR = {n: load_key(n) for n in ["42.0", "17.0", "29.0", "33.5", "39.0", "45.0", "49.0", "53.0",
                                 "47.6", "62.5", "66.5", "67.5"]}
PIN = [to_screen(Image.open(os.path.join(PIN_DIR, f)).convert("RGB"))
       for f in sorted(os.listdir(PIN_DIR)) if f.endswith(".png")]

# (start, screen, transition, duration)
SCHEDULE = [
    (0.0, "42.0", None, 0),
    (2.4, "17.0", "slide", 0.4),
    (9.0, "29.0", "slide", 0.35),
    (12.0, "33.5", "slide", 0.35),
    (14.6, "PIN", None, 0),
    (16.0, "39.0", "slide", 0.35),
    (18.0, "45.0", "fade", 0.4),
    (20.2, "47.6", "slide", 0.3),
    (22.0, "49.0", "slide", 0.3),
    (23.5, "53.0", "slide", 0.3),
    (25.0, "62.5", "fade", 0.4),
    (26.6, "66.5", "fade", 0.25),
    (27.6, "67.5", "slide", 0.35),
    (30.2, "17.0", "fade", 0.5),
]


def screen_img(name, t):
    if name == "PIN":
        p = prog(t, 14.6, 16.0)
        return PIN[min(len(PIN) - 1, int(p * (len(PIN) - 1)))]
    return SCR[name]


def screen_at(t):
    idx = max(i for i, s in enumerate(SCHEDULE) if s[0] <= t)
    t0, name, kind, dur = SCHEDULE[idx]
    cur = screen_img(name, t)
    if idx == 0 or kind is None or t >= t0 + dur:
        return cur
    prev = screen_img(SCHEDULE[idx - 1][1], t0 - 1e-3)
    p = ease_io(prog(t, t0, t0 + dur))
    if kind == "fade":
        return Image.blend(prev, cur, p)
    out = Image.new("RGBA", (SW, SH), (255, 255, 255, 255))
    out.paste(prev, (int(-p * SW), 0))
    out.paste(cur, (int((1 - p) * SW), 0))
    return out


PHONE_BASE = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
_d = ImageDraw.Draw(PHONE_BASE)
_d.rounded_rectangle((0, 0, PW - 1, PH - 1), 48, fill=(12, 15, 22, 255))
_d.rounded_rectangle((1, 1, PW - 2, PH - 2), 47, outline=(90, 120, 170, 255), width=2)
PHONE_GLOW = Image.new("RGBA", (PW + 180, PH + 180), (0, 0, 0, 0))
ImageDraw.Draw(PHONE_GLOW).rounded_rectangle((90, 90, PW + 90, PH + 90), 48, fill=(40, 110, 220, 110))
PHONE_GLOW = PHONE_GLOW.filter(ImageFilter.GaussianBlur(42))


def draw_phone(canvas, t, cx, cy, S, bright, alpha=1.0):
    if alpha <= 0:
        return
    ph = PHONE_BASE.copy()
    scr = screen_at(t).copy()
    scr.putalpha(SCREEN_MASK)
    ph.alpha_composite(scr, (BEZ, BEZ))
    ph = ph.resize((max(1, round(PW * S)), max(1, round(PH * S))), Image.BILINEAR)
    if bright < 0.999:
        a = ph.getchannel("A")
        ph = ImageEnhance.Brightness(ph.convert("RGB")).enhance(bright).convert("RGBA")
        ph.putalpha(a)
    g = PHONE_GLOW.resize((round(PHONE_GLOW.width * S), round(PHONE_GLOW.height * S)), Image.BILINEAR)
    composite(canvas, with_alpha(g, alpha * (0.4 + 0.6 * bright)), cx, cy)
    composite(canvas, with_alpha(ph, alpha), cx, cy)


def phone_map(sx, sy, ph):
    cx, cy, S = ph[0], ph[1], ph[2]
    lx, ly = BEZ + sx * K, BEZ + (sy - TOP) * K
    return cx + (lx - PW / 2) * S, cy + (ly - PH / 2) * S


# ---------------------------------------------------------------- floating panels
def grid_boxes(cols, rows, n, inset=5):
    out = []
    for r, (y0, y1) in enumerate(rows):
        for c, (x0, x1) in enumerate(cols):
            if len(out) < n:
                out.append((x0 + inset, y0 + inset, x1 - inset, y1 - inset))
    return out


COLS = [(105, 429), (478, 801), (851, 1174)]
GROUPS = {
    # E-Reload: Prabayar NJOI ... Vibe (11)
    "ereload": ("17.0", grid_boxes(COLS, [(685, 997), (1057, 1369), (1430, 1742), (1802, 2114)], 11)),
    # Amount chips RM 5 / 10 / 30 / 50 / 100
    "amount": ("29.0", [(300, 1046, 628, 1194), (652, 1046, 980, 1194), (300, 1225, 628, 1375),
                        (652, 1225, 980, 1375), (300, 1402, 628, 1543)]),
    # Pin-Reload first 4 rows (12)
    "pin": ("33.5", grid_boxes(COLS, [(771, 1082), (1143, 1455), (1516, 1827), (1888, 2200)], 12)),
    # Prepaid Internet (5)
    "internet": ("39.0", grid_boxes(COLS, [(575, 887), (948, 1260)], 5)),
    # Bill Payment, Electricity & Water rows 2-4 (9)
    "bill": ("45.0", grid_boxes([(32, 401), (453, 822), (872, 1242)], [(795, 1145), (1187, 1538), (1580, 1930)], 9)),
    # Bill Payment, Internet: TM, maxis, yes, astro, unifi
    "billnet": ("47.6", grid_boxes([(32, 400), (452, 821), (873, 1241)], [(527, 876), (919, 1268)], 5)),
    # Confirmation total row
    "total": ("67.5", [(40, 1050, 1240, 1200)]),
}
SPRITES = {}
for g, (key, boxes) in GROUPS.items():
    SPRITES[g] = [FULL[key].crop(b).convert("RGBA") for b in boxes]


def panel(src, w, glow=0.0, k=0.0, blur=0.0, alpha=1.0):
    w = max(8, int(round(w)))
    h = max(8, int(round(w * src.height / src.width)))
    r = max(3, int(min(w, h) * 0.06))
    card = src.resize((w, h), Image.LANCZOS)
    card.putalpha(rr_mask((w, h), r))
    pad = int(max(w, h) * 0.22) + 6
    S = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if glow > 0.01:
        sh = Image.new("RGBA", S.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + h * 0.07, pad + w, pad + h * 1.07), r,
                                            fill=(0, 0, 0, int(150 * glow)))
        S.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, h * 0.07))))
        gl = Image.new("RGBA", S.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).rounded_rectangle((pad - 2, pad - 2, pad + w + 1, pad + h + 1), r + 2,
                                            outline=GLOW + (int(255 * glow),), width=max(2, min(w, h) // 40))
        S.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2, min(w, h) * 0.05))))
    S.alpha_composite(card, (pad, pad))
    if glow > 0.01:
        sm = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(max(0, 1 - v / 255 / 0.45) * 46 * glow))
        sheen = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        sheen.putalpha(Image.composite(sm, Image.new("L", (w, h), 0), rr_mask((w, h), r)))
        S.alpha_composite(sheen, (pad, pad))
        ImageDraw.Draw(S).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), r,
                                            outline=(220, 240, 255, int(200 * glow)), width=1)
    S = tilt(S, k)
    if blur > 0.3:
        S = S.filter(ImageFilter.GaussianBlur(blur))
    return with_alpha(S, alpha)


# ---------------------------------------------------------------- chips / headline / CTA
def chip_img(text, font, active=True):
    bb = font.getbbox(text)
    tw, th = bb[2] - bb[0], 0
    w, h = tw + 44, 46 if font is F_CHIP else 38
    s = 3
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if active:
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), h * s // 2, fill=BLUE + (240,), outline=(140, 200, 255, 255), width=2 * s)
    else:
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), h * s // 2, fill=(14, 28, 56, 215), outline=(120, 170, 230, 210), width=s)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, h / 2), text, font=font, fill=(255, 255, 255, 255), anchor="mm")
    out = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((30, 30, 30 + w, 30 + h), h // 2, fill=(70, 150, 255, 140 if active else 70))
    out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)))
    out.alpha_composite(im, (30, 30))
    return out


# (text, t_in, t_out, row)  row 0 = main label, row 1 = sub label
CHIPS = [
    ("E-Reload", 3.0, 11.9, 0),
    ("Pin-Reload", 12.0, 15.9, 0),
    ("Internet", 16.0, 17.9, 0),
    ("Bill Payment", 18.0, 29.9, 0),
    ("Electricity & Water", 18.3, 20.2, 1),
    ("Internet", 20.2, 22.0, 1),
    ("Postpaid Bills", 22.0, 23.5, 1),
    ("Assessment", 23.5, 25.0, 1),
]
CHIP_IMG = [chip_img(c[0], F_CHIP if c[3] == 0 else F_SUB, c[3] == 0) for c in CHIPS]
CHIP_Y = [72, 124]

HEAD = ["Your Network.", "Your Reload.", "Your Choice."]
HEAD_Y = [88, 146, 204]


def text_img(txt, font, col):
    bb = font.getbbox(txt)
    im = Image.new("RGBA", (bb[2] + 24, bb[3] + 24), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((12, 12), txt, font=font, fill=col)
    return im


HEAD_IMG = [text_img(HEAD[0], F_HEAD, (255, 255, 255, 255)), text_img(HEAD[1], F_HEAD, (255, 255, 255, 255)),
            text_img(HEAD[2], F_HEAD, (120, 190, 255, 255))]
CTA_POS, CTA_W, CTA_H = (W / 2, 1172), 420, 88


def cta_img(w, h, glow, label_a):
    w, h = max(4, int(w)), max(4, int(h))
    pad = 46
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((pad, pad, pad + w, pad + h), h // 2, fill=(60, 140, 255, int(200 * glow)))
    out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(18)))
    grad = Image.linear_gradient("L").rotate(90, expand=True).resize((w, h))
    body = Image.composite(Image.new("RGBA", (w, h), BLUE_HI + (255,)), Image.new("RGBA", (w, h), BLUE + (255,)), grad)
    body.putalpha(rr_mask((w, h), h // 2))
    out.alpha_composite(body, (pad, pad))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), h // 2, outline=(170, 215, 255, 220), width=1)
    if label_a > 0:
        d.text((pad + w / 2, pad + h / 2), "Reload Now", font=F_CTA, fill=(255, 255, 255, int(255 * label_a)), anchor="mm")
    return out


# ---------------------------------------------------------------- phone motion
HOME = (W / 2, 660, 0.95, 1.0)
DOWN = (W / 2, 1190, 0.80, 0.32)        # pushed back while panels float
DIM = (W / 2, 690, 0.90, 0.45)          # stays in place, dimmed
END = (W / 2, 650, 0.78, 1.0)

# (t0, t1, from, to)
MOVES = [
    (3.6, 4.9, HOME, DOWN), (8.0, 9.0, DOWN, HOME),
    (9.4, 9.9, HOME, DIM), (11.3, 11.9, DIM, HOME),
    (12.3, 12.9, HOME, DOWN), (14.0, 14.6, DOWN, HOME),
    (16.15, 16.6, HOME, DIM), (17.3, 17.9, DIM, HOME),
    (18.35, 18.9, HOME, DOWN), (19.6, 20.15, DOWN, HOME),
    (20.45, 20.9, HOME, DIM), (21.35, 21.9, DIM, HOME),
    (27.8, 28.3, HOME, DIM), (28.9, 29.3, DIM, HOME),
    (30.0, 31.0, HOME, END),
]


def phone_state(t):
    st = HOME
    for t0, t1, a, b in MOVES:
        if t >= t1:
            st = b
        elif t >= t0:
            p = ease_io(prog(t, t0, t1))
            return tuple(lerp(x, y, p) for x, y in zip(a, b))
    return st


def slot(group, i, ph):
    key, boxes = GROUPS[group]
    x0, y0, x1, y1 = boxes[i]
    x, y = phone_map((x0 + x1) / 2, (y0 + y1) / 2, ph)
    return x, y, (x1 - x0) * K * ph[2]


STEP = 2 * math.pi / 11


def ereload_target(i, t):
    base = 0.55 * STEP - 0.22 * (t - 3.4)          # slow carousel spin
    th = base + i * STEP
    z = math.cos(th)
    depth = (z + 1) / 2
    return dict(x=W / 2 + 270 * math.sin(th), y=560 + 70 * z, w=200 * (0.55 + 0.45 * depth),
                k=math.sin(th) * 0.9, z=z, depth=depth)


def wall_target(i, cols, x0, y0, dx, dy, w, t):
    c, r = i % cols, i // cols
    bob = 6 * math.sin(t * 1.6 + i * 0.7)
    kk = (c - (cols - 1) / 2) / max(1, (cols - 1) / 2) * 0.45
    return dict(x=x0 + c * dx, y=y0 + r * dy + bob, w=w, k=kk, z=0, depth=1)


AMOUNT_POS = [(220, 400), (500, 400), (220, 540), (500, 540), (360, 680)]
NET_POS = [(190, 420), (360, 400), (530, 420), (270, 600), (450, 600)]


def group_items(t, ph):
    """returns list of (z, sprite_src, x, y, w, k, glow, blur, alpha)."""
    items = []

    def fly(group, i, lift_t, lift_d, ret_t, ret_d, tgt):
        lift = ease_io(prog(t, lift_t, lift_t + lift_d))
        back = ease_io(prog(t, ret_t, ret_t + ret_d))
        if lift <= 0 or back >= 1:
            return
        sx, sy, sw = slot(group, i, ph)
        x, y, w = lerp(sx, tgt["x"], lift), lerp(sy, tgt["y"], lift), lerp(sw, tgt["w"], lift)
        k = tgt["k"] * lift
        glow = lift * (0.45 + 0.55 * tgt["depth"])
        blur = lift * (1 - tgt["depth"]) * 2.0
        alpha = 1 - lift * (1 - (0.5 + 0.5 * tgt["depth"]))
        z = lerp(-2, tgt["z"], lift)
        if back > 0:
            x, y, w = lerp(x, sx, back), lerp(y, sy, back), lerp(w, sw, back)
            k *= 1 - back; glow *= 1 - back; blur *= 1 - back
            alpha = lerp(alpha, 1, back); z = lerp(z, -2, back)
        items.append((z, SPRITES[group][i], x, y, w, k, glow, blur, alpha))

    if 3.3 < t < 9.1:
        for i in range(11):
            fly("ereload", i, 3.4 + i * 0.1, 1.2, 8.0 + i * 0.04, 0.8, ereload_target(i, t))
    if 9.5 < t < 12.0:
        for j in range(5):
            x, y = AMOUNT_POS[j]
            fly("amount", j, 9.6 + j * 0.12, 0.6, 11.25 + j * 0.03, 0.55,
                dict(x=x, y=y + 5 * math.sin(t * 1.8 + j), w=240, k=0, z=0, depth=1))
    if 12.3 < t < 14.7:
        for i in range(12):
            fly("pin", i, 12.4 + i * 0.06, 0.9, 14.0 + i * 0.02, 0.55, wall_target(i, 3, 170, 250, 190, 190, 168, t))
    if 16.1 < t < 18.0:
        for i in range(5):
            x, y = NET_POS[i]
            fly("internet", i, 16.2 + i * 0.07, 0.7, 17.3 + i * 0.03, 0.55,
                dict(x=x, y=y + 5 * math.sin(t * 1.8 + i), w=165, k=(x - W / 2) / 300, z=0, depth=1))
    if 18.3 < t < 20.2:
        for i in range(9):
            fly("bill", i, 18.4 + i * 0.06, 0.8, 19.6 + i * 0.03, 0.5, wall_target(i, 3, 170, 330, 190, 190, 178, t))
    if 20.4 < t < 22.0:
        for i in range(5):
            x, y = NET_POS[i]
            fly("billnet", i, 20.5 + i * 0.06, 0.6, 21.35 + i * 0.03, 0.5,
                dict(x=x, y=y + 5 * math.sin(t * 1.8 + i), w=175, k=(x - W / 2) / 300, z=0, depth=1))
    if 27.8 < t < 29.5:
        fly("total", 0, 27.9, 0.6, 28.9, 0.45, dict(x=W / 2, y=400, w=620, k=0, z=0, depth=1))
    return items


# taps: (time, screen x, screen y) in recording pixels, drawn on the phone
TAPS = [(1.6, 411, 1590), (11.7, 414, 393), (15.7, 693, 393), (19.9, 580, 393), (21.7, 885, 393),
        (23.2, 1190, 393), (25.6, 789, 1089), (29.35, 640, 2655)]


# ---------------------------------------------------------------- frame
def frame(t):
    c = BG.copy()
    ph = phone_state(t)
    alpha = clamp(t / 0.8)
    draw_phone(c, t, ph[0], ph[1], ph[2], ph[3] * clamp(t / 1.0) ** 1.3 if t < 1.0 else ph[3], alpha)

    for z, src, x, y, w, k, glow, blur, a in sorted(group_items(t, ph), key=lambda it: it[0]):
        composite(c, panel(src, w, glow, k, blur, a), x, y)

    for tt0, sx, sy in TAPS:
        x, y = phone_map(sx, sy, ph)
        ripple(c, x, y, prog(t, tt0, tt0 + 0.75))

    for (text, a, b, row), im in zip(CHIPS, CHIP_IMG):
        pin_ = ease_out(prog(t, a, a + 0.35)) * (1 - ease_io(prog(t, b - 0.25, b)))
        if pin_ > 0:
            composite(c, with_alpha(im, pin_), W / 2, CHIP_Y[row] + 14 * (1 - pin_))

    # finale
    for j in range(3):
        p = ease_out(prog(t, 30.6 + j * 0.45, 31.2 + j * 0.45))
        if p > 0:
            composite(c, with_alpha(HEAD_IMG[j], p), W / 2, HEAD_Y[j] + 20 * (1 - p))
    if t >= 32.0:
        bx, by = phone_map(640, 2444, ph)
        bw, bh = 1150 * K * ph[2], 135 * K * ph[2]
        pulse = math.sin(math.pi * prog(t, 32.0, 32.6))
        if pulse > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(lay).rounded_rectangle((bx - bw / 2 - 3, by - bh / 2 - 3, bx + bw / 2 + 3, by + bh / 2 + 3),
                                                  bh / 2, outline=(120, 190, 255, int(255 * pulse)), width=3)
            c.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
        p = ease_io(prog(t, 32.3, 33.1))
        if p > 0:
            hit = math.sin(math.pi * prog(t, 33.5, 34.1))
            w = lerp(bw, CTA_W, p) * (1 + 0.04 * hit)
            h = lerp(bh, CTA_H, p) * (1 + 0.04 * hit)
            composite(c, cta_img(w, h, 0.6 * p + 0.4 * hit, clamp((p - 0.5) * 2)),
                      lerp(bx, CTA_POS[0], p), lerp(by, CTA_POS[1], p))
        ripple(c, CTA_POS[0] + 50, CTA_POS[1] + 8, prog(t, 33.45, 34.25), 54)

    if t < 0.6:
        c = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), c, t / 0.6)
    if t > DUR - 0.4:
        c = Image.blend(c, Image.new("RGBA", (W, H), (0, 0, 0, 255)), prog(t, DUR - 0.4, DUR) * 0.0)
    return c.convert("RGB")


if __name__ == "__main__":
    only = [float(a) for a in sys.argv[4:]]
    if only:
        for t in only:
            frame(t).save(os.path.join(OUT, f"t{t:05.2f}.png"))
    else:
        start = int(os.environ.get("START", 0)); step = int(os.environ.get("STEP", 1))
        for n in range(start, int(DUR * FPS), step):
            frame(n / FPS).save(os.path.join(OUT, f"f{n:04d}.png"))
