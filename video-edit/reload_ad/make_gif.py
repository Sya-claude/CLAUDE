"""Preview GIF for the prepaid reload ad (storyboard in ../RELOAD_AD_PLAN.md).

usage: python3 make_gif.py <frames_dir>
Writes PNG frames; encode with encode_gif.sh.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

W, H = 540, 960
FPS = 15
DUR = 20.5
STEP = 2 * math.pi / 11

FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_HEAD = ImageFont.truetype(FONT_DIR + "InterDisplay-SemiBold.otf", 36)
F_PILL = ImageFont.truetype(FONT_DIR + "Inter-SemiBold.otf", 18)
F_CTA = ImageFont.truetype(FONT_DIR + "InterDisplay-Bold.otf", 26)

BLUE = (10, 77, 162)
BLUE_HI = (40, 120, 235)
GLOW = (108, 199, 255)
UM_ORANGE = (255, 122, 0)


# ---------- helpers ----------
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
    """alpha-composite sprite centred at (cx, cy), clipped to canvas."""
    w, h = sprite.size
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    ix0, iy0 = max(x0, 0), max(y0, 0)
    ix1, iy1 = min(x0 + w, W), min(y0 + h, H)
    if ix1 <= ix0 or iy1 <= iy0:
        return
    canvas.alpha_composite(sprite.crop((ix0 - x0, iy0 - y0, ix1 - x0, iy1 - y0)), (ix0, iy0))


def rr_mask(size, r, scale=4):
    w, h = size
    m = Image.new("L", (w * scale, h * scale), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * scale - 1, h * scale - 1), r * scale, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def perspective_coeffs(dst, src):
    import numpy as np
    A, B = [], []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y]); B.append(X)
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y]); B.append(Y)
    return list(np.linalg.solve(np.array(A, float), np.array(B, float)))


def tilt(img, k):
    """Fake y-rotation: k>0 pushes the right edge away, k<0 the left edge."""
    if abs(k) < 0.02:
        return img
    w, h = img.size
    s, d = 0.09 * abs(k), 0.11 * abs(k)
    if k > 0:
        dst = [(0, 0), (w * (1 - s), h * d), (w * (1 - s), h * (1 - d)), (0, h)]
    else:
        dst = [(w * s, h * d), (w, 0), (w, h), (w * s, h * (1 - d))]
    c = perspective_coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)])
    return img.transform(img.size, Image.PERSPECTIVE, c, Image.BICUBIC)


def ripple(canvas, x, y, p, rmax=38):
    """touch indicator: fingertip dot + expanding ring, p in 0..1."""
    if p <= 0 or p >= 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = 8 + rmax * ease_out(p)
    d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(200 * (1 - p))), width=3)
    dot = 13 * (1 - 0.3 * p)
    d.ellipse((x - dot, y - dot, x + dot, y + dot), fill=(255, 255, 255, int(150 * (1 - p) ** 0.5)))
    canvas.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))


def touch_dot(lay_draw, x, y, a):
    r = 12
    lay_draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(160 * a)),
                     outline=(255, 255, 255, int(230 * a)), width=2)


# ---------- background ----------
def make_bg():
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.42) / H) ** 2)
    t = np.clip(d / 0.75, 0, 1)[..., None]
    c0, c1 = np.array([10, 30, 68]), np.array([1, 3, 10])
    img = c0 * (1 - t) + c1 * t
    key = np.exp(-(((xx - W * 0.15) / (W * 0.55)) ** 2 + ((yy + H * 0.05) / (H * 0.35)) ** 2))[..., None]
    img = img + key * np.array([40, 60, 95]) * 0.55
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8")).convert("RGBA")


BG = make_bg()

# ---------- phone ----------
SRC = Image.open(os.path.join(ASSETS, "source_screenshot.jpg")).convert("RGB")
TOP_CUT = 110  # drop the status bar
XS = [(76, 309), (345, 577), (614, 846)]
YS = [(520, 744), (789, 1013), (1058, 1282), (1326, 1551)]
NAMES = ["njoi", "hotlink", "umobile", "tunetalk", "xox", "celcom", "digi", "redone", "yes", "eastel", "vibe"]
UM = 2
INSET = 4


def tile_rect(i):
    (x0, x1), (y0, y1) = XS[i % 3], YS[i // 3]
    return x0 + INSET, y0 + INSET, x1 - INSET + 1, y1 - INSET + 1


screen = SRC.copy()
sd = ImageDraw.Draw(screen)
for i in range(11):
    (x0, x1), (y0, y1) = XS[i % 3], YS[i // 3]
    sd.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=(255, 255, 255))
    sd.rounded_rectangle((x0, y0, x1, y1), 8, outline=(232, 234, 238), width=2)
screen = screen.crop((0, TOP_CUT, SRC.width, SRC.height))

SCR_H = 760
K = SCR_H / screen.height
SCR_W = round(screen.width * K)
BEZ = 12
PW, PH = SCR_W + 2 * BEZ, SCR_H + 2 * BEZ

screen_s = screen.resize((SCR_W, SCR_H), Image.LANCZOS).convert("RGBA")
screen_s.putalpha(rr_mask((SCR_W, SCR_H), 34))
PHONE = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
pd = ImageDraw.Draw(PHONE)
pd.rounded_rectangle((0, 0, PW - 1, PH - 1), 46, fill=(12, 15, 22, 255))
pd.rounded_rectangle((1, 1, PW - 2, PH - 2), 45, outline=(90, 120, 170, 255), width=2)
PHONE.alpha_composite(screen_s, (BEZ, BEZ))
PHONE_GLOW = Image.new("RGBA", (PW + 160, PH + 160), (0, 0, 0, 0))
ImageDraw.Draw(PHONE_GLOW).rounded_rectangle((80, 80, PW + 80, PH + 80), 46, fill=(40, 110, 220, 110))
PHONE_GLOW = PHONE_GLOW.filter(ImageFilter.GaussianBlur(38))


def phone_map(sx, sy, cx, cy, S):
    lx, ly = BEZ + sx * K, BEZ + (sy - TOP_CUT) * K
    return cx + (lx - PW / 2) * S, cy + (ly - PH / 2) * S


def draw_phone(canvas, cx, cy, S, bright, alpha=1.0):
    if alpha <= 0:
        return
    size = (max(1, round(PW * S)), max(1, round(PH * S)))
    ph = PHONE.resize(size, Image.BILINEAR)
    if bright < 0.999:
        a = ph.getchannel("A")
        ph = ImageEnhance.Brightness(ph.convert("RGB")).enhance(bright).convert("RGBA")
        ph.putalpha(a)
    g = PHONE_GLOW.resize((round(PHONE_GLOW.width * S), round(PHONE_GLOW.height * S)), Image.BILINEAR)
    composite(canvas, with_alpha(g, alpha * (0.4 + 0.6 * bright)), cx, cy)
    composite(canvas, with_alpha(ph, alpha), cx, cy)


# ---------- logo panels ----------
TILES = []
for i, n in enumerate(NAMES):
    im = Image.open(os.path.join(ASSETS, "logos_hd", f"{i + 1:02d}_{n}_hd.png")).convert("RGBA")
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)  # ~450px working copy
    TILES.append(im)
ASPECT = TILES[0].height / TILES[0].width


def panel(i, w, glow=0.0, k=0.0, blur=0.0, alpha=1.0, glow_col=GLOW):
    w = max(8, int(round(w)))
    h = max(8, int(round(w * ASPECT)))
    r = max(2, int(w * 0.035 + glow * w * 0.03))
    card = TILES[i].resize((w, h), Image.LANCZOS)
    card.putalpha(rr_mask((w, h), r))
    pad = int(w * 0.28)
    S = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if glow > 0.01:
        sh = Image.new("RGBA", S.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + w * 0.07, pad + w, pad + h + w * 0.07), r,
                                            fill=(0, 0, 0, int(150 * glow)))
        S.alpha_composite(sh.filter(ImageFilter.GaussianBlur(w * 0.07)))
        gl = Image.new("RGBA", S.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).rounded_rectangle((pad - 2, pad - 2, pad + w + 1, pad + h + 1), r + 2,
                                            outline=glow_col + (int(255 * glow),), width=max(2, w // 40))
        S.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2, w * 0.045))))
    S.alpha_composite(card, (pad, pad))
    if glow > 0.01:
        # glass sheen on the upper part + crisp rim
        sheen = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        sm = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(max(0, 1 - v / 255 / 0.45) * 46 * glow))
        sheen.putalpha(Image.composite(sm, Image.new("L", (w, h), 0), rr_mask((w, h), r)))
        S.alpha_composite(sheen, (pad, pad))
        ImageDraw.Draw(S).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), r,
                                            outline=(220, 240, 255, int(200 * glow)), width=1)
    S = tilt(S, k)
    if blur > 0.3:
        S = S.filter(ImageFilter.GaussianBlur(blur))
    return with_alpha(S, alpha)


def ring_base(t):
    target = -UM * STEP
    start = target + 2.2 * STEP
    if t < 9.0:
        return start + 0.08 * STEP * (9.0 - t)
    return lerp(start, target, ease_out(prog(t, 9.0, 11.0)))


def ring_pos(i, base, spread=1.0):
    th = base + i * STEP
    z = math.cos(th)
    depth = (z + 1) / 2
    x = W / 2 + 205 * spread * math.sin(th)
    y = 400 + 50 * z
    w = 150 * (0.55 + 0.45 * depth)
    return dict(x=x, y=y, w=w, k=math.sin(th) * 0.9, z=z, depth=depth)


# ---------- service pills (tabs from the screenshot) ----------
PILLS = ["E-Reload", "Pin-Reload", "Internet", "International Reload"]
PILL_POS = [(148, 585), (392, 585), (148, 655), (392, 655)]
PILL_W, PILL_H = 228, 50
TAB_SRC = [(95, 284), (300, 284), (500, 284), (768, 284)]


def pill_img(j):
    s = 3
    im = Image.new("RGBA", (PILL_W * s, PILL_H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    box = (0, 0, PILL_W * s - 1, PILL_H * s - 1)
    if j == 0:
        d.rounded_rectangle(box, PILL_H * s // 2, fill=BLUE + (245,), outline=(140, 200, 255, 255), width=2 * s)
    else:
        d.rounded_rectangle(box, PILL_H * s // 2, fill=(14, 28, 56, 210), outline=(120, 170, 230, 200), width=s)
    im = im.resize((PILL_W, PILL_H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.text((PILL_W / 2, PILL_H / 2), PILLS[j], font=F_PILL, fill=(255, 255, 255, 255), anchor="mm")
    out = Image.new("RGBA", (PILL_W + 60, PILL_H + 60), (0, 0, 0, 0))
    gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    col = (80, 160, 255, 150) if j == 0 else (60, 120, 220, 70)
    ImageDraw.Draw(gl).rounded_rectangle((30, 30, 30 + PILL_W, 30 + PILL_H), PILL_H // 2, fill=col)
    out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)))
    out.alpha_composite(im, (30, 30))
    return out


PILL_IMG = [pill_img(j) for j in range(4)]


def bezier(p0, p1, p2, p3, n=60):
    pts = []
    for s in range(n + 1):
        u = s / n
        a, b, c, d = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def link_curves(cx, cy, half):
    """connector curves from the U Mobile panel to each pill."""
    bot = cy + half * ASPECT
    L, R = cx - half, cx + half
    return [
        bezier((cx - 40, bot), (cx - 40, bot + 40), (148, PILL_POS[0][1] - 70), (148, PILL_POS[0][1] - PILL_H / 2)),
        bezier((cx + 40, bot), (cx + 40, bot + 40), (392, PILL_POS[1][1] - 70), (392, PILL_POS[1][1] - PILL_H / 2)),
        bezier((L, cy + 20), (L - 90, cy + 60), (6, PILL_POS[2][1]), (148 - PILL_W / 2, PILL_POS[2][1])),
        bezier((R, cy + 20), (R + 90, cy + 60), (W - 6, PILL_POS[3][1]), (392 + PILL_W / 2, PILL_POS[3][1])),
    ]


def draw_links(canvas, curves, progs, alpha):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for pts, p in zip(curves, progs):
        if p <= 0:
            continue
        n = max(2, int(len(pts) * p))
        d.line(pts[:n], fill=UM_ORANGE + (int(255 * alpha),), width=4)
    glow = lay.filter(ImageFilter.GaussianBlur(5))
    crisp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(crisp)
    for pts, p in zip(curves, progs):
        if p <= 0:
            continue
        n = max(2, int(len(pts) * p))
        d.line(pts[:n], fill=(255, 196, 140, int(255 * alpha)), width=2)
        if p < 1:
            x, y = pts[n - 1]
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 230, 200, int(255 * alpha)))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(glow)
    canvas.alpha_composite(crisp)


# ---------- headline / CTA ----------
HEAD = ["Your Network.", "Your Reload.", "Your Choice."]
HEAD_Y = [78, 124, 170]


def text_img(txt, font, col):
    bb = font.getbbox(txt)
    im = Image.new("RGBA", (bb[2] + 20, bb[3] + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), txt, font=font, fill=col)
    return im


HEAD_IMG = [text_img(HEAD[0], F_HEAD, (255, 255, 255, 255)), text_img(HEAD[1], F_HEAD, (255, 255, 255, 255)),
            text_img(HEAD[2], F_HEAD, (120, 190, 255, 255))]
CTA_POS, CTA_W, CTA_H = (W / 2, 888), 300, 64


def cta_img(w, h, glow, label_a):
    w, h = max(4, int(w)), max(4, int(h))
    pad = 40
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((pad, pad, pad + w, pad + h), h // 2, fill=(60, 140, 255, int(200 * glow)))
    out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(16)))
    grad = Image.linear_gradient("L").rotate(90, expand=True).resize((w, h))
    body = Image.composite(Image.new("RGBA", (w, h), BLUE_HI + (255,)), Image.new("RGBA", (w, h), BLUE + (255,)), grad)
    body.putalpha(rr_mask((w, h), h // 2))
    out.alpha_composite(body, (pad, pad))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), h // 2, outline=(170, 215, 255, 220), width=1)
    if label_a > 0:
        d.text((pad + w / 2, pad + h / 2), "Reload Now", font=F_CTA, fill=(255, 255, 255, int(255 * label_a)), anchor="mm")
    return out


# ---------- timeline ----------
def phone_state(t):
    """(cx, cy, S, bright, alpha)"""
    if t < 4.3:
        p = ease_out(prog(t, 0, 2.2))
        return W / 2, 480, lerp(0.94, 1.0, p), clamp(t / 1.2) ** 1.5, clamp(t / 0.8)
    if t < 17.0:
        p = ease_io(prog(t, 4.3, 6.4))
        return W / 2, lerp(480, 1070, p), lerp(1.0, 0.72, p), lerp(1.0, 0.32, p), 1.0
    p = ease_io(prog(t, 17.0, 18.3))
    return W / 2, lerp(1070, 522, p), lerp(0.72, 0.78, p), lerp(0.32, 1.0, p), 1.0


def slot(i, ph):
    x0, y0, x1, y1 = tile_rect(i)
    cx, cy, S = ph[0], ph[1], ph[2]
    x, y = phone_map((x0 + x1) / 2, (y0 + y1) / 2, cx, cy, S)
    return x, y, (x1 - x0) * K * S


def frame(t):
    c = BG.copy()
    ph = phone_state(t)
    draw_phone(c, ph[0], ph[1], ph[2], ph[3], ph[4])

    # shot 2: tap on E-Reload tab, underline glow
    tx, ty = phone_map(95, 284, ph[0], ph[1], ph[2])
    if 2.0 <= t < 4.3:
        ux0, uy = phone_map(38, 340, ph[0], ph[1], ph[2])
        ux1, _ = phone_map(154, 340, ph[0], ph[1], ph[2])
        a = math.sin(math.pi * prog(t, 2.5, 4.3))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).line((ux0, uy, ux1, uy), fill=(90, 170, 255, int(255 * a)), width=5)
        c.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4)))
        c.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))
    ripple(c, tx, ty, prog(t, 2.3, 3.1))

    base = ring_base(t)
    p6 = ease_io(prog(t, 11.0, 12.2))
    fade_others = 1 - ease_io(prog(t, 15.0, 15.8))  # make room for the headline
    back = [ease_io(prog(t, 17.0 + i * 0.05, 18.2 + i * 0.05)) for i in range(11)]

    # where the U Mobile hero panel sits once selected
    hero = dict(x=W / 2, y=360, w=270)

    items = []
    for i in range(11):
        rp = ring_pos(i, base, 1 + 0.18 * p6)
        lift = ease_io(prog(t, 4.0 + i * 0.12, 5.4 + i * 0.12))
        sx, sy, sw = slot(i, ph)
        x, y, w = lerp(sx, rp["x"], lift), lerp(sy, rp["y"], lift), lerp(sw, rp["w"], lift)
        k = rp["k"] * lift
        glow = lift * (0.45 + 0.55 * rp["depth"])
        blur = lift * (1 - rp["depth"]) * 1.8
        alpha = 1 - lift * (1 - (0.45 + 0.55 * rp["depth"]))
        z = lerp(-2, rp["z"], lift)
        if i == UM:
            x, y, w = lerp(x, hero["x"], p6), lerp(y, hero["y"], p6), lerp(w, hero["w"], p6)
            k *= 1 - p6
            glow = max(glow, p6)
            z += 3 * p6
        else:
            alpha *= (1 - 0.65 * p6) * fade_others
            blur += 3 * p6
        if back[i] > 0:  # shot 9: everything returns into the phone
            sx, sy, sw = slot(i, ph)
            b = back[i]
            x, y, w = lerp(x, sx, b), lerp(y, sy, b), lerp(w, sw, b)
            k *= 1 - b
            glow *= 1 - b
            blur *= 1 - b
            alpha = lerp(alpha, 1.0, b) if i == UM else lerp(alpha, 1.0, b ** 0.5)
            z = lerp(z, -2, b)
        items.append((z, i, x, y, w, k, glow, blur, alpha))

    # tiles still sitting in the phone are drawn first (flat), floating ones by depth
    for z, i, x, y, w, k, glow, blur, alpha in sorted(items):
        if alpha <= 0.01:
            continue
        gc = GLOW
        if i == UM and p6 > 0:
            gc = tuple(int(lerp(a, b, p6 * (1 - back[i]))) for a, b in zip(GLOW, (255, 170, 90)))
        composite(c, panel(i, w, glow, k, blur, alpha, gc), x, y)

    # shot 5 swipe indicator
    if 9.0 <= t < 10.0:
        p = ease_out(prog(t, 9.0, 9.8))
        a = math.sin(math.pi * prog(t, 9.0, 10.0))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        x = lerp(390, 150, p)
        for s in range(8):
            q = clamp(p - s * 0.04)
            xx = lerp(390, 150, q)
            d.ellipse((xx - 5, 535 - 5, xx + 5, 535 + 5), fill=(255, 255, 255, int(60 * a * (1 - s / 8))))
        touch_dot(d, x, 535, a)
        c.alpha_composite(lay)

    # shot 6 pinch indicator
    if 11.0 <= t < 12.2:
        p = ease_out(prog(t, 11.0, 12.0))
        a = math.sin(math.pi * prog(t, 11.0, 12.2))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cx, cy = lerp(W / 2, hero["x"], p6), lerp(450, hero["y"], p6)
        off = lerp(22, 120, p)
        touch_dot(d, cx - off, cy + off * 0.8, a)
        touch_dot(d, cx + off, cy - off * 0.8, a)
        c.alpha_composite(lay)

    # shot 7: service pills + connector lines
    if t >= 13.0:
        hx, hy, hw = hero["x"], hero["y"], hero["w"]
        out_p = ease_io(prog(t, 17.0, 17.7))
        line_a = 1 - ease_io(prog(t, 17.0, 17.4))
        curves = link_curves(hx, hy, hw / 2)
        progs = [ease_io(prog(t, 13.1 + j * 0.15, 13.7 + j * 0.15)) for j in range(4)]
        if line_a > 0:
            draw_links(c, curves, progs, line_a)
        for j in range(4):
            p = ease_out(prog(t, 13.0 + j * 0.15, 13.6 + j * 0.15))
            if p <= 0:
                continue
            px, py = lerp(hx, PILL_POS[j][0], p), lerp(hy + 60, PILL_POS[j][1], p)
            sc = lerp(0.3, 1.0, p)
            a = p
            if out_p > 0:
                tx2, ty2 = phone_map(*TAB_SRC[j], ph[0], ph[1], ph[2])
                px, py = lerp(px, tx2, out_p), lerp(py, ty2, out_p)
                sc *= lerp(1, 0.35, out_p)
                a *= 1 - out_p
            im = PILL_IMG[j]
            im = im.resize((max(2, int(im.width * sc)), max(2, int(im.height * sc))), Image.BILINEAR)
            composite(c, with_alpha(im, a), px, py)

    # shot 8: headline
    for j in range(3):
        p = ease_out(prog(t, 15.0 + j * 0.45, 15.55 + j * 0.45))
        if p > 0:
            composite(c, with_alpha(HEAD_IMG[j], p), W / 2, HEAD_Y[j] + 18 * (1 - p))

    # shot 9: Continue -> Reload Now
    if t >= 18.3:
        bx, by = phone_map(461, 1766, ph[0], ph[1], ph[2])
        bw, bh = 829 * K * ph[2], 92 * K * ph[2]
        pulse = math.sin(math.pi * prog(t, 18.3, 18.9))
        if pulse > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(lay).rounded_rectangle((bx - bw / 2 - 3, by - bh / 2 - 3, bx + bw / 2 + 3, by + bh / 2 + 3),
                                                  bh / 2, outline=(120, 190, 255, int(255 * pulse)), width=3)
            c.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
        p = ease_io(prog(t, 18.6, 19.3))
        if p > 0:
            hit = math.sin(math.pi * prog(t, 19.7, 20.3))
            w = lerp(bw, CTA_W, p) * (1 + 0.04 * hit)
            h = lerp(bh, CTA_H, p) * (1 + 0.04 * hit)
            img = cta_img(w, h, 0.6 * p + 0.4 * hit, clamp((p - 0.5) * 2))
            composite(c, img, lerp(bx, CTA_POS[0], p), lerp(by, CTA_POS[1], p))
        ripple(c, CTA_POS[0] + 40, CTA_POS[1] + 6, prog(t, 19.6, 20.4), 46)

    # gentle fade from black at start
    if t < 0.5:
        c = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), c, t / 0.5)
    return c.convert("RGB")


if __name__ == "__main__":
    only = [float(a) for a in sys.argv[2:]]
    times = only or [n / FPS for n in range(int(DUR * FPS))]
    for n, t in enumerate(times):
        name = f"t{t:05.2f}.png" if only else f"f{n:04d}.png"
        frame(t).save(os.path.join(OUT, name))
