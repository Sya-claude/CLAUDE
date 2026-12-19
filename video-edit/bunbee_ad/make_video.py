"""Bunbee.co Click & Pay awareness ad (plan: ../BUNBEE_AWARENESS_PLAN.md).

usage: python3 make_video.py <frames_out> [t1 t2 ...]
Facts come from the original Bunbee video transcript; service sections and logos come
from the app screen recording (assets/logos_app). No Bunbee logo file yet,
so the name is set in type; payment methods are shown by name, not logo.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

W, H = 720, 1280
FPS = 24
DUR = 45.6

FD = "/usr/share/fonts/opentype/inter/"
def F(name, size):
    return ImageFont.truetype(FD + name, size)

F_HOOK = F("InterDisplay-Bold.otf", 54)
F_BRAND = F("InterDisplay-Bold.otf", 96)
F_TAG = F("InterDisplay-SemiBold.otf", 34)
F_SUBT = F("Inter-Medium.otf", 26)
F_CHIP = F("Inter-SemiBold.otf", 26)
F_PRICE_S = F("Inter-SemiBold.otf", 28)
F_PRICE_B = F("InterDisplay-Bold.otf", 92)
F_CARD = F("InterDisplay-SemiBold.otf", 40)
F_PILL = F("Inter-SemiBold.otf", 26)
F_CHAT = F("Inter-Medium.otf", 21)
F_CHATH = F("Inter-SemiBold.otf", 22)
F_SMALL = F("Inter-Medium.otf", 20)
F_NOTE_T = F("Inter-SemiBold.otf", 22)
F_NOTE_B = F("Inter-Regular.otf", 20)
F_CLOCK = F("InterDisplay-Medium.otf", 84)
F_HEAD = F("InterDisplay-SemiBold.otf", 56)
F_CTA = F("InterDisplay-Bold.otf", 34)

# palette sampled from the Bunbee.co TikTok posting-schedule poster
PINK = (233, 76, 140)          # hot pink banners
PINK_HI = (214, 60, 128)       # pink text on light backgrounds
PURPLE = (150, 92, 205)        # accent
HONEY = (255, 205, 80)
GLOW = (236, 120, 190)
WHITE = (255, 255, 255)
INK = (63, 44, 40)             # dark brown text
INK2 = (110, 80, 92)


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


def ease_back(p):
    c = 1.6
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def inout(t, a, b, fi=0.4, fo=0.35):
    """1 while inside [a, b], eased in/out at the edges."""
    return ease_out(prog(t, a, a + fi)) * (1 - ease_io(prog(t, b - fo, b)))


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


def scaled(img, s):
    if abs(s - 1) < 0.01:
        return img
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BICUBIC)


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


def text_img(txt, font, col, shadow=True):
    bb = font.getbbox(txt)
    pad = 24
    im = Image.new("RGBA", (bb[2] + 2 * pad, bb[3] + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (255, 255, 255, 0))
        ImageDraw.Draw(sh).text((pad, pad + 3), txt, font=font, fill=(255, 255, 255, 200))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text((pad, pad), txt, font=font, fill=col)
    return im


def pill(text, font, fill, outline, pad_x=26, h=None, text_col=WHITE, glow_col=None):
    bb = font.getbbox(text)
    w = bb[2] - bb[0] + 2 * pad_x
    h = h or int(font.size * 1.9)
    s = 3
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * s - 1, h * s - 1), h * s // 2, fill=fill, outline=outline, width=2 * s)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, h / 2), text, font=font, fill=text_col, anchor="mm")
    out = Image.new("RGBA", (w + 70, h + 70), (0, 0, 0, 0))
    if glow_col:
        gl = Image.new("RGBA", out.size, (233, 76, 140, 0))
        ImageDraw.Draw(gl).rounded_rectangle((35, 35, 35 + w, 35 + h), h // 2, fill=glow_col)
        out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(im, (35, 35))
    return out


def ripple(canvas, x, y, p, rmax=50):
    if p <= 0 or p >= 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = 10 + rmax * ease_out(p)
    d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(210 * (1 - p))), width=3)
    dot = 15 * (1 - 0.3 * p)
    d.ellipse((x - dot, y - dot, x + dot, y + dot), fill=(255, 255, 255, int(170 * (1 - p) ** 0.5)))
    canvas.alpha_composite(lay)


# ---------------------------------------------------------------- background
def make_bg():
    """pastel pink -> lavender with soft sky-blue and pink clouds, like the poster."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    t = (yy / H)[..., None]
    img = np.array([252, 228, 240]) * (1 - t) + np.array([238, 222, 248]) * t
    def blob(cx, cy, rx, ry, col, k):
        m = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))[..., None]
        return m * (np.array(col) - img) * k
    img = img + blob(W * 0.15, H * 0.18, W * 0.45, H * 0.16, (200, 232, 250), 0.85)
    img = img + blob(W * 0.95, H * 0.55, W * 0.40, H * 0.20, (205, 228, 250), 0.75)
    img = img + blob(W * 0.85, H * 0.08, W * 0.45, H * 0.15, (246, 200, 222), 0.8)
    img = img + blob(W * 0.10, H * 0.88, W * 0.55, H * 0.18, (244, 205, 226), 0.8)
    img = img + blob(W * 0.60, H * 1.02, W * 0.55, H * 0.12, (222, 205, 245), 0.7)
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8")).convert("RGBA")


BG = make_bg()


def hex_layer():
    """honeycomb clusters in two corners + a very faint honeycomb texture."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = 46
    for row in range(-1, 18):
        for col in range(-1, 10):
            cx = col * r * 1.732 + (row % 2) * r * 0.866
            cy = row * r * 1.5
            pts = [(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            d.polygon(pts, outline=(233, 76, 140, 14))
    def comb(cx, cy, rr):
        pts = [(cx + rr * math.cos(math.radians(60 * k + 30)), cy + rr * math.sin(math.radians(60 * k + 30))) for k in range(6)]
        d.polygon(pts, fill=(255, 232, 160, 150), outline=(250, 200, 80, 230), width=4)
    rr = 34
    for dx, dy in ((0, 0), (1, 0), (0.5, 1), (1.5, 1)):
        comb(W - 115 + dx * rr * 1.75, 40 + dy * rr * 1.5, rr)
    for dx, dy in ((0, 0), (1, 0), (0.5, -1)):
        comb(30 + dx * rr * 1.75, H - 40 + dy * rr * 1.5, rr)
    return lay


HEX = hex_layer()

# ---------------------------------------------------------------- logos
def load_logo(path, whiten=False):
    im = Image.open(path).convert("RGB")
    if whiten:  # lift the grey tile tint to white
        a = np.array(im).astype(int)
        m = (a.min(2) > 215) & ((a.max(2) - a.min(2)) < 14)
        a[m] = 255
        im = Image.fromarray(a.astype("uint8"))
    return im.convert("RGBA")


HD = os.path.join(ASSETS, "logos_hd")
EX = os.path.join(ASSETS, "logos_extra")
TELCO = [load_logo(os.path.join(HD, "06_celcom_hd.png")), load_logo(os.path.join(HD, "07_digi_hd.png")),
         load_logo(os.path.join(HD, "03_umobile_hd.png")), load_logo(os.path.join(HD, "04_tunetalk_hd.png")),
         load_logo(os.path.join(EX, "unifi.png")), load_logo(os.path.join(HD, "09_yes_hd.png"))]
TELCO = [t.resize((300, int(300 * t.height / t.width)), Image.LANCZOS) for t in TELCO]
BILLS = [load_logo(os.path.join(EX, "tnb.png"), whiten=True), load_logo(os.path.join(EX, "indahwater.png"), whiten=True)]
BILLS = [b.resize((360, int(360 * b.height / b.width)), Image.LANCZOS) for b in BILLS]


APP = os.path.join(ASSETS, "logos_app")


def group(name):
    fs = sorted(f for f in os.listdir(os.path.join(APP, name)) if f.endswith(".png"))
    return [load_logo(os.path.join(APP, name, f), whiten=True) for f in fs]


LOGOS = {g: group(g) for g in ["ereload", "pin", "internet", "bill_ew", "bill_net", "bill_post", "bill_assess"]}


def panel(src, w, glow=1.0, k=0.0, blur=0.0, alpha=1.0, h=None):
    w = max(8, int(round(w)))
    h = h or max(8, int(round(w * src.height / src.width)))
    r = max(4, int(min(w, h) * 0.08))
    card = src.resize((w, h), Image.LANCZOS)
    card.putalpha(rr_mask((w, h), r))
    pad = int(max(w, h) * 0.22) + 8
    S = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", S.size, (120, 50, 100, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + h * 0.08, pad + w, pad + h * 1.08), r, fill=(120, 50, 100, int(90 * glow)))
    S.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, h * 0.08))))
    gl = Image.new("RGBA", S.size, GLOW + (0,))
    ImageDraw.Draw(gl).rounded_rectangle((pad - 2, pad - 2, pad + w + 1, pad + h + 1), r + 2,
                                        outline=GLOW + (int(255 * glow),), width=max(2, min(w, h) // 36))
    S.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2, min(w, h) * 0.05))))
    S.alpha_composite(card, (pad, pad))
    sm = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(max(0, 1 - v / 255 / 0.45) * 40 * glow))
    sheen = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    sheen.putalpha(Image.composite(sm, Image.new("L", (w, h), 0), rr_mask((w, h), r)))
    S.alpha_composite(sheen, (pad, pad))
    ImageDraw.Draw(S).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), r, outline=(255, 230, 240, int(190 * glow)), width=1)
    S = tilt(S, k)
    if blur > 0.3:
        S = S.filter(ImageFilter.GaussianBlur(blur))
    return with_alpha(S, alpha)


# ---------------------------------------------------------------- phone (drawn)
PW, PH = 400, 820


def phone_frame(screen):
    ph = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, PW - 1, PH - 1), 52, fill=(14, 12, 18, 255))
    d.rounded_rectangle((1, 1, PW - 2, PH - 2), 51, outline=(200, 120, 160, 255), width=2)
    sc = screen.copy()
    sc.putalpha(rr_mask(sc.size, 40))
    ph.alpha_composite(sc, (14, 14))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((PW / 2 - 50, 26, PW / 2 + 50, 50), 12, fill=(0, 0, 0, 255))   # camera notch
    return ph


SW, SHh = PW - 28, PH - 28
PHONE_GLOW = Image.new("RGBA", (PW + 200, PH + 200), (190, 110, 220, 0))
ImageDraw.Draw(PHONE_GLOW).rounded_rectangle((100, 100, PW + 100, PH + 100), 52, fill=(190, 110, 220, 110))
PHONE_GLOW = PHONE_GLOW.filter(ImageFilter.GaussianBlur(46))


def lock_screen(t):
    """S1: dark lock screen with two notifications sliding in."""
    sc = Image.new("RGBA", (SW, SHh), (0, 0, 0, 255))
    g = Image.linear_gradient("L").resize((SW, SHh))
    sc = Image.composite(Image.new("RGBA", (SW, SHh), (20, 10, 28, 255)), Image.new("RGBA", (SW, SHh), (58, 22, 60, 255)), g)
    d = ImageDraw.Draw(sc)
    d.text((SW / 2, 150), "11:47", font=F_CLOCK, fill=(255, 255, 255, 235), anchor="mm")
    d.text((SW / 2, 210), "Tuesday", font=F_SMALL, fill=(255, 255, 255, 170), anchor="mm")
    for i, (title, body, icon, t0) in enumerate([("Mobile data", "0 MB left", "data", 0.7),
                                                ("Electricity bill", "Not paid yet", "bolt", 1.5)]):
        p = ease_back(prog(t, t0, t0 + 0.5))
        if p <= 0:
            continue
        cw, chh = SW - 36, 92
        card = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((0, 0, cw - 1, chh - 1), 22, fill=(255, 255, 255, 225))
        cd.ellipse((16, 20, 68, 72), fill=PINK + (255,) if icon == "data" else HONEY + (255,))
        if icon == "data":   # signal bars
            for k in range(4):
                bh = 8 + k * 7
                cd.rectangle((27 + k * 8, 60 - bh, 32 + k * 8, 60), fill=(255, 255, 255, 255 if k < 1 else 110))
        else:                # lightning bolt
            cd.polygon([(46, 27), (31, 49), (42, 49), (37, 66), (55, 41), (44, 41), (50, 27)], fill=(255, 255, 255, 255))
        cd.text((84, 24), title, font=F_NOTE_T, fill=(20, 20, 24, 255))
        cd.text((84, 52), body, font=F_NOTE_B, fill=(200, 30, 80, 255) if i == 0 else (90, 90, 100, 255))
        y = 300 + i * 108
        x = 18 + (1 - p) * 60
        sc.alpha_composite(with_alpha(card, clamp(p * 1.2)), (int(x), y))
    return sc


CHAT_MSGS = [  # (time, side, text)  side: 'me' customer, 'bb' Bunbee
    (25.25, "me", "Hi! I need a mobile top-up."),
    (25.75, "bb", "Sure! Send your number, provider and amount."),
    (26.3, "bb", "Please confirm your order and make your payment."),
    (27.3, "bb", "Payment received. Processing now..."),
    (28.2, "bb", "Done! Here is your confirmation receipt."),
]


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if font.getlength(nxt) <= maxw:
            cur = nxt
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines


def chat_screen(t):
    sc = Image.new("RGBA", (SW, SHh), (236, 229, 221, 255))
    d = ImageDraw.Draw(sc)
    d.rectangle((0, 0, SW, 120), fill=(18, 110, 90, 255))
    d.ellipse((22, 56, 70, 104), fill=PINK + (255,))
    d.text((46, 80), "B", font=F_CHATH, fill=WHITE, anchor="mm")
    d.text((84, 66), "Bunbee.co Click & Pay", font=F_CHATH, fill=WHITE)
    d.text((84, 92), "online", font=F_SMALL, fill=(210, 240, 230, 255))
    y = 140
    shown = [m for m in CHAT_MSGS if t >= m[0]]
    blocks = []
    for (t0, side, text) in shown:
        lines = wrap(text, F_CHAT, SW * 0.68)
        bw = int(max(F_CHAT.getlength(l) for l in lines)) + 32
        bh = len(lines) * 28 + 22
        if t0 == 28.2:
            bh += 96
        blocks.append((t0, side, lines, bw, bh))
    total = sum(b[4] + 12 for b in blocks)
    y = max(140, SHh - 30 - total)   # newest at the bottom, scroll up
    for t0, side, lines, bw, bh in blocks:
        p = ease_back(prog(t, t0, t0 + 0.35))
        b = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        bd.rounded_rectangle((0, 0, bw - 1, bh - 1), 16, fill=(217, 253, 211, 255) if side == "me" else (255, 255, 255, 255))
        for i, l in enumerate(lines):
            bd.text((16, 11 + i * 28), l, font=F_CHAT, fill=(25, 25, 30, 255))
        if t0 == 28.2:   # tiny receipt card
            ry = len(lines) * 28 + 18
            bd.rounded_rectangle((16, ry, bw - 16, ry + 80), 10, fill=(248, 246, 250, 255), outline=(220, 210, 225, 255))
            bd.text((30, ry + 12), "RECEIPT", font=F_SMALL, fill=PINK + (255,))
            for k in range(2):
                bd.rounded_rectangle((30, ry + 44 + k * 16, bw - 60 - k * 50, ry + 52 + k * 16), 4, fill=(205, 200, 210, 255))
            bd.ellipse((bw - 58, ry + 26, bw - 26, ry + 58), fill=(40, 170, 110, 255))
            bd.line((bw - 50, ry + 42, bw - 44, ry + 49, bw - 33, ry + 35), fill=WHITE, width=4)
        b = scaled(b, lerp(0.6, 1.0, clamp(p)))
        x = SW - b.width - 16 if side == "me" else 16
        sc.alpha_composite(with_alpha(b, clamp(p * 1.5)), (int(x), int(y + (bh - b.height) / 2)))
        y += bh + 12
    return sc


# ---------------------------------------------------------------- static sprites
HOOK = [text_img("Out of data?", F_HOOK, INK), text_img("Bills not paid yet?", F_HOOK, PINK_HI)]
BRAND = text_img("Bunbee.co", F_BRAND, INK)
BRAND_SMALL = scaled(BRAND, 0.5)
CLICKPAY = pill("Click & Pay", F_TAG, PINK + (255,), (255, 255, 255, 255), pad_x=34, glow_col=(233, 76, 140, 120))
SUBT = text_img("Mobile top-ups & bill payments", F_SUBT, INK2)


def chip(text):
    return pill(text, F_CHIP, PINK + (255,), (255, 255, 255, 255), glow_col=(233, 76, 140, 90))


def subchip(text):
    return pill(text, F_SMALL, (255, 255, 255, 240), PURPLE + (255,), pad_x=20, h=38, text_col=PURPLE + (255,))


CHIPS = [(chip("E-Reload"), 7.0, 11.8, 0), (chip("Pin-Reload"), 12.0, 15.8, 0), (chip("Internet"), 16.0, 18.8, 0),
         (chip("Bill Payment"), 19.0, 25.8, 0),
         (subchip("Electricity & Water"), 19.2, 21.0, 1), (subchip("Internet"), 21.0, 22.6, 1),
         (subchip("Postpaid Bills"), 22.6, 24.3, 1), (subchip("Assessment"), 24.3, 25.8, 1),
         (chip("Pay your way"), 30.0, 34.8, 0)]


def price_tag(small, big):
    s_im = text_img(small, F_PRICE_S, INK2, shadow=False)
    b_im = text_img(big, F_PRICE_B, PINK_HI + (255,), shadow=False)
    w = max(s_im.width, b_im.width) + 40
    h = s_im.height + b_im.height - 30
    out = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    gl = Image.new("RGBA", out.size, (233, 76, 140, 0))
    ImageDraw.Draw(gl).rounded_rectangle((40, 40, 40 + w, 40 + h), 34, fill=(233, 76, 140, 60))
    out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(20)))
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(body).rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(255, 255, 255, 245), outline=PINK + (255,), width=3)
    out.alpha_composite(body, (40, 40))
    out.alpha_composite(s_im, (40 + (w - s_im.width) // 2, 40 - 8))
    out.alpha_composite(b_im, (40 + (w - b_im.width) // 2, 40 + s_im.height - 40))
    return out


TAG_TOPUP = price_tag("Top-ups from", "RM5")
TAG_BILL = price_tag("Bill payments from", "RM10")


def no_card(word):
    w, h = 470, 96
    s = 2
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), 26 * s, fill=(255, 255, 255, 240), outline=PINK + (230,), width=2 * s)
    cx, cy, r = 56 * s, h * s / 2, 28 * s
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PINK + (255,))
    k = 11 * s
    d.line((cx - k, cy - k, cx + k, cy + k), fill=WHITE, width=5 * s)
    d.line((cx - k, cy + k, cx + k, cy - k), fill=WHITE, width=5 * s)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((104, h / 2), word, font=F_CARD, fill=INK, anchor="lm")
    out = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    gl = Image.new("RGBA", out.size, (233, 76, 140, 0))
    ImageDraw.Draw(gl).rounded_rectangle((30, 30, 30 + w, 30 + h), 26, fill=(233, 76, 140, 50))
    out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(im, (30, 30))
    return out


NO_CARDS = [no_card("No traveling"), no_card("No queues"), no_card("No cash")]
SMARTPHONE = text_img("All you need is your smartphone", F_SUBT, INK2)
SMARTPHONE2 = text_img("and a simple WhatsApp message.", F_SUBT, INK2)

PAY = ["DuitNow QR", "MAE", "Touch 'n Go eWallet", "Setel", "GrabPay", "ShopeePay", "Boost"]
PAY_IMG = [pill(p, F_PILL, (255, 255, 255, 250), PURPLE + (255,), text_col=INK + (255,),
                glow_col=(255, 120, 180, 110), h=60) for p in PAY]

STEPS = ["Step 1 · WhatsApp us", "Step 2 · Confirm & pay", "Step 3 · We process it", "Step 4 · Receipt on WhatsApp"]
STEP_T = [25.0, 26.2, 27.2, 28.1]
STEP_IMG = [pill(s, F_CHIP, PINK + (255,), (255, 255, 255, 255), glow_col=(233, 76, 140, 100)) for s in STEPS]

HEAD = [text_img("Simple.", F_HEAD, INK), text_img("Convenient.", F_HEAD, PURPLE), text_img("Hassle-free.", F_HEAD, PINK_HI)]
CTA = pill("WhatsApp Us", F_CTA, PINK + (255,), (255, 255, 255, 255), pad_x=60, h=92, glow_col=(233, 76, 140, 150))
CTA_SUB = text_img("Mobile top-ups & bill payments", F_SMALL, INK2, shadow=False)


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    a = 1 - ease_io(prog(t, 3.5, 4.1))
    if a <= 0:
        return
    s = lerp(0.96, 1.0, ease_out(prog(t, 0, 2.5))) * lerp(1, 1.15, ease_io(prog(t, 3.5, 4.1)))
    ph = phone_frame(lock_screen(t))
    composite(c, with_alpha(scaled(PHONE_GLOW, s), a * 0.8), W / 2, 760)
    composite(c, with_alpha(scaled(ph, s), a), W / 2, 760)
    # little buzz when a notification lands
    for j, t0 in enumerate((0.9, 1.7)):
        p = ease_out(prog(t, t0 + 0.2, t0 + 0.6))
        if p > 0:
            composite(c, with_alpha(HOOK[j], p * a), W / 2, 150 + j * 74 + 18 * (1 - p))


def scene_brand(c, t):
    a = inout(t, 4.0, 7.2, 0.5, 0.4)
    if a <= 0:
        return
    p = ease_out(prog(t, 4.0, 4.8))
    # light sweep behind the name
    lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    r = lerp(40, 330, p)
    ImageDraw.Draw(lay).ellipse((W / 2 - r, 560 - r * 0.45, W / 2 + r, 560 + r * 0.45), fill=(255, 255, 255, int(200 * a)))
    c.alpha_composite(lay.filter(ImageFilter.GaussianBlur(60)))
    composite(c, with_alpha(scaled(BRAND, lerp(0.85, 1.0, p)), a * p), W / 2, 560)
    q = ease_back(prog(t, 4.6, 5.2))
    if q > 0:
        composite(c, with_alpha(scaled(CLICKPAY, max(0.2, q)), a * clamp(q)), W / 2, 680)
    q2 = ease_out(prog(t, 5.2, 5.7))
    if q2 > 0:
        composite(c, with_alpha(SUBT, a * q2), W / 2, 772 + 14 * (1 - q2))


def chips(c, t):
    for im, a, b, row in CHIPS:
        p = inout(t, a, b, 0.35, 0.3)
        if p > 0:
            composite(c, with_alpha(im, p), W / 2, (118, 178)[row] + 14 * (1 - p))


# (group, t_in, t_out, cols, panel width, row gap, top y)
SECTIONS = [
    ("ereload", 7.2, 11.9, 3, 150, 150, 300),
    ("pin", 12.2, 15.9, 4, 128, 140, 300),
    ("internet", 16.2, 18.9, 3, 165, 185, 360),
    ("bill_ew", 19.3, 21.0, 3, 150, 160, 330),
    ("bill_net", 21.1, 22.6, 3, 160, 180, 360),
    ("bill_post", 22.7, 24.3, 3, 150, 160, 330),
    ("bill_assess", 24.4, 25.9, 3, 160, 180, 360),
]


def scene_sections(c, t):
    for name, a, b, cols, pw, dy, y0 in SECTIONS:
        if not a - 0.05 <= t < b + 0.05:
            continue
        logos = LOGOS[name]
        n = len(logos)
        gap = 22
        for i, lg in enumerate(logos):
            r, col = divmod(i, cols)
            in_row = min(cols, n - r * cols)
            x = W / 2 + (col - (in_row - 1) / 2) * (pw + gap)
            y = y0 + r * dy
            stagger = min(0.07, 0.9 / n)
            p = ease_out(prog(t, a + i * stagger, a + 0.6 + i * stagger))
            q = ease_io(prog(t, b - 0.5 + i * 0.01, b))
            if p <= 0 or q >= 1:
                continue
            bob = 5 * math.sin(t * 1.7 + i)
            cx, cy = lerp(W / 2, x, p), lerp(620, y + bob, p) - 90 * q
            k = (x - W / 2) / 420 * (1 - q)
            composite(c, panel(lg, lerp(50, pw, p), glow=p, k=k, alpha=clamp(p * 1.4) * (1 - q)), cx, cy)


def scene_tags(c, t):
    for im, a, b, y in ((TAG_TOPUP, 8.6, 11.9, 1000), (TAG_BILL, 19.8, 25.9, 1050)):
        p = ease_back(prog(t, a, a + 0.5))
        q = ease_io(prog(t, b - 0.5, b))
        if p > 0 and q < 1:
            composite(c, with_alpha(scaled(im, max(0.3, p)), clamp(p) * (1 - q)), W / 2, y + 40 * q)


def scene_nos(c, t):
    if not 16.0 <= t < 20.2:
        return
    q = ease_io(prog(t, 19.6, 20.1))
    for i, im in enumerate(NO_CARDS):
        p = ease_back(prog(t, 16.2 + i * 0.5, 16.7 + i * 0.5))
        if p <= 0:
            continue
        x = lerp(W + 300, W / 2, clamp(p)) if p < 1 else W / 2
        composite(c, with_alpha(scaled(im, 1 + 0.06 * (p - clamp(p))), clamp(p) * (1 - q)), x, 380 + i * 130 - 60 * q)
    p = ease_out(prog(t, 18.0, 18.5))
    if p > 0:
        composite(c, with_alpha(SMARTPHONE, p * (1 - q)), W / 2, 820 + 12 * (1 - p))
    p = ease_out(prog(t, 18.3, 18.8))
    if p > 0:
        composite(c, with_alpha(SMARTPHONE2, p * (1 - q)), W / 2, 862 + 12 * (1 - p))


PAY_ROWS = [[0, 1], [2], [3, 4], [5, 6]]


def scene_pay(c, t):
    if not 20.0 <= t < 25.1:
        return
    q = ease_io(prog(t, 24.4, 25.0))
    focus = int((t - 21.3) / 0.45) if 21.3 <= t < 24.45 else -1
    order = 0
    for r, row in enumerate(PAY_ROWS):
        widths = [PAY_IMG[i].width - 70 for i in row]
        total = sum(widths) + 22 * (len(row) - 1)
        x = W / 2 - total / 2
        for i, w in zip(row, widths):
            cx = x + w / 2
            x += w + 22
            p = ease_back(prog(t, 20.25 + order * 0.12, 20.75 + order * 0.12))
            order += 1
            if p <= 0:
                continue
            hl = 1.0 if focus % 7 == i else 0.0
            im = scaled(PAY_IMG[i], max(0.3, p) * (1 + 0.1 * hl))
            bob = 4 * math.sin(t * 1.8 + i)
            y = 400 + r * 115 + bob - 40 * q
            if hl and p >= 0.9:
                g = Image.new("RGBA", (im.width, im.height), (255, 110, 175, 0))
                ImageDraw.Draw(g).rounded_rectangle((28, 28, im.width - 28, im.height - 28), 30, fill=(255, 110, 175, 160))
                composite(c, g.filter(ImageFilter.GaussianBlur(16)), cx, y)
            composite(c, with_alpha(im, clamp(p) * (1 - q)), cx, y)


WA = os.path.join(ASSETS, "wa_chat")
CW = 412                                   # chat screen width on the canvas
CK = CW / 1280
WA_HEAD = Image.open(os.path.join(WA, "chat_header.png")).convert("RGBA")
WA_HEAD = WA_HEAD.resize((CW, round(WA_HEAD.height * CK)), Image.LANCZOS)
WA_IN = Image.open(os.path.join(WA, "chat_input.png")).convert("RGBA")
WA_IN = WA_IN.resize((CW, round(WA_IN.height * CK)), Image.LANCZOS)
WA_DOC = Image.open(os.path.join(WA, "chat_doc.png")).convert("RGBA")
WA_DOC = WA_DOC.resize((CW, round(WA_DOC.height * CK)), Image.LANCZOS)
CH = 880
VIEW = CH - WA_HEAD.height - WA_IN.height
# scroll keyframes: (scene time, viewport top in recording pixels)
SCROLL = [(25.3, 1250), (26.3, 1250), (27.2, 2100), (27.8, 2100), (28.7, 3500), (29.6, 3500), (30.5, 4994)]
HILITE = [((180, 2252, 905, 2328), 26.4, 27.9),       # "Jumlah perlu dibayar: RM10"
          ((50, 3990, 594, 5222), 28.8, 29.7)]        # sample receipt
STEPS_T = [25.0, 26.3, 27.9, 29.7]
CHAT_END = 31.9


def scroll_y(t):
    if t <= SCROLL[0][0]:
        return SCROLL[0][1]
    for (t0, y0), (t1, y1) in zip(SCROLL, SCROLL[1:]):
        if t <= t1:
            return lerp(y0, y1, ease_io(prog(t, t0, t1)))
    return SCROLL[-1][1]


def wa_screen(t):
    sc = Image.new("RGBA", (CW, CH), (11, 20, 26, 255))
    y = scroll_y(t)
    top = int(round(y * CK))
    sc.alpha_composite(WA_DOC.crop((0, top, CW, top + VIEW)), (0, WA_HEAD.height))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for (x0, y0, x1, y1), a, b in HILITE:
        p = inout(t, a, b, 0.3, 0.3)
        if p > 0:
            box = (x0 * CK - 4, (y0 - y) * CK + WA_HEAD.height - 4, x1 * CK + 4, (y1 - y) * CK + WA_HEAD.height + 4)
            d.rounded_rectangle(box, 14, outline=PINK + (int(255 * p),), width=4)
    sc.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    sc.alpha_composite(lay)
    sc.alpha_composite(WA_HEAD, (0, 0))
    sc.alpha_composite(WA_IN, (0, CH - WA_IN.height))
    return sc


def wa_phone(screen):
    pw, ph = CW + 28, CH + 28
    out = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 52, fill=(14, 12, 18, 255))
    d.rounded_rectangle((1, 1, pw - 2, ph - 2), 51, outline=(200, 120, 160, 255), width=2)
    sc = screen.copy()
    sc.putalpha(rr_mask(sc.size, 40))
    out.alpha_composite(sc, (14, 14))
    return out


WA_GLOW = Image.new("RGBA", (CW + 228, CH + 228), (190, 110, 220, 0))
ImageDraw.Draw(WA_GLOW).rounded_rectangle((100, 100, CW + 128, CH + 128), 52, fill=(190, 110, 220, 110))
WA_GLOW = WA_GLOW.filter(ImageFilter.GaussianBlur(46))


def scene_chat(c, t):
    a = inout(t, 24.9, CHAT_END, 0.45, 0.4)
    if a <= 0:
        return
    y = lerp(1500, 735, ease_out(prog(t, 24.9, 25.5)))
    composite(c, with_alpha(WA_GLOW, a * 0.8), W / 2, y)
    composite(c, with_alpha(wa_phone(wa_screen(t)), a), W / 2, y)
    for i, t0 in enumerate(STEPS_T):
        nxt = STEPS_T[i + 1] if i + 1 < len(STEPS_T) else CHAT_END
        p = inout(t, t0, nxt, 0.3, 0.2)
        if p > 0:
            composite(c, with_alpha(STEP_IMG[i], a * p), W / 2, 200 + 14 * (1 - p))


def scene_end(c, t):
    if t < 29.2:
        return
    p = ease_out(prog(t, 29.3, 29.9))
    composite(c, with_alpha(BRAND_SMALL, p), W / 2, 230 + 12 * (1 - p))
    for j in range(3):
        q = ease_out(prog(t, 29.7 + j * 0.45, 30.3 + j * 0.45))
        if q > 0:
            composite(c, with_alpha(HEAD[j], q), W / 2, 420 + j * 80 + 18 * (1 - q))
    q = ease_back(prog(t, 31.2, 31.8))
    if q > 0:
        hit = math.sin(math.pi * prog(t, 32.0, 32.5))
        composite(c, with_alpha(scaled(CTA, max(0.3, q) * (1 + 0.04 * hit)), clamp(q)), W / 2, 820)
        composite(c, with_alpha(CTA_SUB, clamp(q)), W / 2, 920)
    ripple(c, W / 2 + 60, 830, prog(t, 31.95, 32.7), 60)


def frame(t):
    c = BG.copy()
    c.alpha_composite(with_alpha(HEX, 0.6 + 0.4 * math.sin(t * 0.6)))
    scene_hook(c, t)
    scene_brand(c, t)
    chips(c, t)
    scene_sections(c, t)
    # scene_tags(c, t)  # price tags removed per user request
    scene_nos(c, t - 10)
    scene_pay(c, t - 10)
    scene_chat(c, t - 10)
    scene_end(c, t - 12.6)
    if t < 0.5:
        c = Image.blend(Image.new("RGBA", (W, H), (252, 232, 242, 255)), c, t / 0.5)
    return c.convert("RGB")


if __name__ == "__main__":
    only = [float(a) for a in sys.argv[2:]]
    if only:
        for t in only:
            frame(t).save(os.path.join(OUT, f"t{t:05.2f}.png"))
    else:
        start, step = int(os.environ.get("START", 0)), int(os.environ.get("STEP", 1))
        for n in range(start, int(DUR * FPS), step):
            frame(n / FPS).save(os.path.join(OUT, f"f{n:04d}.png"))
