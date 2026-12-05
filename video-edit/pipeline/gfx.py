"""Motion-graphics + subtitle renderer.

Produces transparent RGBA frames for the edited timeline and streams them to
stdout (raw rgba). Design space is 1920x1080; everything scales to W x H.

usage: python3 gfx.py <W> <H> [--draft] [--start s --end s] [--png t1,t2,...]
"""
import math, os, re, sys, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from timeline import to_new, from_new, ENDCARD_START, TOTAL_DUR, FPS, WORK
import events
import layout

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = int(sys.argv[1]), int(sys.argv[2])
S = W / 1920.0      # design -> output
K = 2 * S           # sprites are drawn at 2x then downsampled (anti-aliasing)
DRAFT = "--draft" in sys.argv

F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
F_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

PINK, DPINK = (232, 70, 124), (205, 45, 100)
BROWN, YEL, CREAM = (74, 44, 32), (255, 200, 61), (255, 246, 233)
WHITE, GREEN, RED, DARK = (255, 255, 255), (37, 190, 95), (226, 52, 52), (28, 28, 34)
BLUE = (40, 140, 220)
COLORS = dict(pink=PINK, red=RED, white=WHITE, yellow=YEL, brown=BROWN)


@functools.lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, max(4, int(round(size * K))))


def tsize(f, text):
    b = f.getbbox(text)
    return b[2] - b[0], b[3] - b[1], b


def canvas(w, h):
    return Image.new("RGBA", (max(1, int(w)), max(1, int(h))), (0, 0, 0, 0))


def finish(img, shadow=True, blur=10, off=6, op=0.35):
    img = img.resize((max(1, img.width // 2), max(1, img.height // 2)), Image.LANCZOS)
    if not shadow:
        return img
    b, o = int(blur * S) + 1, int(off * S)
    out = canvas(img.width + 2 * b, img.height + 2 * b + o)
    sh = Image.new("RGBA", img.size, (40, 10, 20, 0))
    sh.putalpha(img.getchannel("A").point(lambda v: int(v * op)))
    out.alpha_composite(sh, (b, b + o))
    out = out.filter(ImageFilter.GaussianBlur(b / 2))
    out.alpha_composite(img, (b, b))
    return out


def text_c(d, cx, cy, text, f, fill, stroke=0, sfill=None):
    """draw text centred on (cx, cy)"""
    w, h, b = tsize(f, text)
    d.text((cx - w / 2 - b[0], cy - h / 2 - b[1]), text, font=f, fill=fill,
           stroke_width=int(stroke), stroke_fill=sfill)


# ---------------------------------------------------------------- icons ----
def icon(d, cx, cy, r, kind):
    bg, glyph, gcol = {
        "x": (RED, "✗", WHITE), "check": (GREEN, "✓", WHITE), "phone": (PINK, "☎", WHITE),
        "bill": (YEL, "RM", BROWN), "star": (YEL, "★", WHITE), "dot": (PINK, "", WHITE),
        "bolt": (YEL, "⚡", BROWN), "drop": (BLUE, "≈", WHITE), "heart": (PINK, "♥", WHITE),
    }[kind]
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    if glyph:
        f = ImageFont.truetype(F_BOLD if glyph == "RM" else F_SYM, int(r * (0.9 if glyph == "RM" else 1.15)))
        text_c(d, cx, cy, glyph, f, gcol)
    else:
        d.ellipse((cx - r * .35, cy - r * .35, cx + r * .35, cy + r * .35), fill=WHITE)


# -------------------------------------------------------------- sprites ----
def chip(text, icon_kind=None, size=40, tag=None):
    f = font(F_XB, size)
    tw, th, _ = tsize(f, text)
    h = size * 1.9 * K
    r = h * 0.36
    pad = h * 0.32
    iw = (2 * r + pad * 0.6) if icon_kind else 0
    w = pad + iw + tw + pad * 1.2
    tagf = font(F_BLACK, size * 0.5)
    tgw = tsize(tagf, tag)[0] + 24 * K if tag else 0
    img = canvas(w + tgw * 0.7 + 8 * K, h + 30 * K)
    d = ImageDraw.Draw(img)
    y0 = 20 * K
    d.rounded_rectangle((4 * K, y0, w, y0 + h - 4 * K), radius=h / 2, fill=WHITE, outline=PINK, width=int(4 * K))
    if icon_kind:
        icon(d, 4 * K + pad * 0.7 + r - 6 * K, y0 + h / 2 - 2 * K, r, icon_kind)
    text_c(d, 4 * K + pad * 0.7 + iw + tw / 2, y0 + h / 2 - 2 * K, text, f, BROWN)
    if tag:
        tx = w - tgw * 0.3
        d.rounded_rectangle((tx, 0, tx + tgw, 30 * K * size / 40 + 6 * K), radius=8 * K, fill=RED)
        text_c(d, tx + tgw / 2, (30 * K * size / 40 + 6 * K) / 2, tag, tagf, WHITE)
    return finish(img)


def headline(lines, size=72, color="white"):
    f = font(F_BLACK, size)
    fill = COLORS.get(color, WHITE)
    sfill = BROWN if color == "white" else WHITE
    st = size * 0.14 * K
    lh = size * 1.08 * K
    ws = [tsize(f, l)[0] for l in lines]
    img = canvas(max(ws) + 4 * st, lh * len(lines) + 4 * st)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        text_c(d, img.width / 2, 2 * st + lh * (i + 0.5), l, f, fill, st, sfill)
    return finish(img, op=0.45)


def word(text, size=64):
    f = font(F_BLACK, size)
    st = size * 0.13 * K
    tw, th, _ = tsize(f, text)
    img = canvas(tw + 4 * st, th + 4 * st + size * 0.25 * K)
    d = ImageDraw.Draw(img)
    text_c(d, img.width / 2, img.height / 2, text, f, WHITE, st, PINK)
    return finish(img, op=0.4)


def title(text, small=False):
    size = 50 if small else 68
    f = font(F_BLACK, size)
    tw, th, _ = tsize(f, text)
    pw, ph = tw + 70 * K, size * 1.75 * K
    img = canvas(pw + 20 * K, ph + 34 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10 * K, 10 * K, 10 * K + pw, 10 * K + ph), radius=22 * K, fill=PINK)
    d.rounded_rectangle((10 * K + pw * 0.2, ph + 2 * K, 10 * K + pw * 0.8, ph + 22 * K), radius=8 * K, fill=YEL)
    text_c(d, 10 * K + pw / 2, 10 * K + ph / 2 - 2 * K, text, f, WHITE)
    return finish(img)


def stamp(text, sub, small=False):
    f, fs = (font(F_BLACK, 92), font(F_XB, 30)) if not small else (font(F_BLACK, 76), font(F_XB, 24))
    tw = max(tsize(f, text)[0], tsize(fs, sub)[0])
    w, h = tw + (90 if not small else 50) * K, (200 if not small else 160) * K
    img = canvas(w + 20 * K, h + 20 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10 * K, 10 * K, 10 * K + w, 10 * K + h), radius=26 * K, fill=RED)
    d.rounded_rectangle((22 * K, 22 * K, w - 2 * K, h - 2 * K), radius=18 * K, outline=WHITE, width=int(5 * K))
    text_c(d, 10 * K + w / 2, 10 * K + h * 0.42, text, f, WHITE)
    text_c(d, 10 * K + w / 2, 10 * K + h * 0.76, sub, fs, YEL)
    return finish(img)


def step(n, caption):
    fb, fc = font(F_BLACK, 40), font(F_XB, 38)
    lab = f"STEP {n}"
    lw, cw = tsize(fb, lab)[0] + 50 * K, tsize(fc, caption)[0] + 50 * K
    h = 86 * K
    img = canvas(lw + cw + 20 * K, h + 20 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10 * K, 10 * K, 10 * K + lw + cw, 10 * K + h), radius=h / 2, fill=WHITE, outline=PINK, width=int(4 * K))
    d.rounded_rectangle((10 * K, 10 * K, 10 * K + lw, 10 * K + h), radius=h / 2, fill=PINK)
    text_c(d, 10 * K + lw / 2, 10 * K + h / 2 - 2 * K, lab, fb, WHITE)
    text_c(d, 10 * K + lw + cw / 2 - 6 * K, 10 * K + h / 2 - 2 * K, caption, fc, BROWN)
    return finish(img)


def list_card(items):
    f = font(F_XB, 32)
    lh = 52 * K
    w = max(tsize(f, t)[0] for t in items) + 70 * K
    img = canvas(w + 20 * K, lh * len(items) + 40 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10 * K, 10 * K, 10 * K + w, 10 * K + lh * len(items) + 20 * K), radius=20 * K, fill=CREAM, outline=YEL, width=int(4 * K))
    for i, t in enumerate(items):
        w0 = tsize(f, t)[0]
        d.text((40 * K, 20 * K + lh * i + (lh - 32 * K) / 2 - 6 * K), t, font=f, fill=BROWN)
    return finish(img)


def card(w, h, fill=WHITE, outline=PINK, r=26):
    img = canvas((w + 20) * K, (h + 20) * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10 * K, 10 * K, (10 + w) * K, (10 + h) * K), radius=r * K, fill=fill, outline=outline, width=int(4 * K))
    return img, d


def spinner(t, label):
    img, d = card(360, 130)
    cx, cy, r = 80 * K, 75 * K, 34 * K
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(235, 225, 230), width=int(9 * K))
    a = (t * 400) % 360
    d.arc((cx - r, cy - r, cx + r, cy + r), a, a + 100, fill=PINK, width=int(9 * K))
    d.text((140 * K, 52 * K), label, font=font(F_XB, 36), fill=BROWN)
    return finish(img)


def progress(t, label, pct):
    img, d = card(420, 150)
    d.text((34 * K, 28 * K), label, font=font(F_XB, 32), fill=BROWN)
    p = min(pct, pct * min(1, t / 0.9))
    x0, x1, y0 = 34 * K, 330 * K, 95 * K
    d.rounded_rectangle((x0, y0, x1, y0 + 30 * K), radius=15 * K, fill=(240, 228, 232))
    d.rounded_rectangle((x0, y0, x0 + (x1 - x0) * p / 100, y0 + 30 * K), radius=15 * K, fill=PINK)
    d.text((345 * K, 88 * K), f"{int(p)}%", font=font(F_BLACK, 34), fill=RED if p >= pct else BROWN)
    return finish(img)


def clock_ff(t, label):
    img, d = card(440, 150)
    cx, cy, r = 82 * K, 80 * K, 52 * K
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=CREAM, outline=BROWN, width=int(6 * K))
    for i in range(12):
        a = i * math.pi / 6
        d.line((cx + math.sin(a) * r * .78, cy - math.cos(a) * r * .78, cx + math.sin(a) * r * .9, cy - math.cos(a) * r * .9), fill=BROWN, width=int(3 * K))
    for spd, ln, wd in ((6.0, .75, 5), (0.5, .5, 7)):
        a = t * spd * 2 * math.pi
        d.line((cx, cy, cx + math.sin(a) * r * ln, cy - math.cos(a) * r * ln), fill=PINK if spd > 1 else BROWN, width=int(wd * K))
    d.text((158 * K, 40 * K), label, font=font(F_XB, 30), fill=BROWN)
    d.text((158 * K, 84 * K), "▶▶  x10", font=ImageFont.truetype(F_SYM, int(30 * K)), fill=PINK)
    return finish(img)


def data_popup():
    """phone-style notification: 0 MB Left"""
    img, d = card(400, 270, fill=(248, 248, 250), outline=(210, 210, 215), r=34)
    icon(d, 60 * K, 66 * K, 26 * K, "x")
    d.text((100 * K, 44 * K), "Mobile Data", font=font(F_XB, 32), fill=DARK)
    text_c(d, 210 * K, 145 * K, "0 MB Left", font(F_BLACK, 66), RED)
    d.rounded_rectangle((40 * K, 200 * K, 380 * K, 258 * K), radius=29 * K, fill=PINK)
    text_c(d, 210 * K, 229 * K, "Top up now", font(F_BLACK, 28), WHITE)
    return finish(img, op=0.45)


def wa_bubble(text):
    img, d = card(470, 220, fill=(236, 229, 221), outline=GREEN, r=28)
    d.rounded_rectangle((14 * K, 14 * K, 476 * K, 84 * K), radius=24 * K, fill=(7, 94, 84))
    d.rectangle((14 * K, 50 * K, 476 * K, 84 * K), fill=(7, 94, 84))
    d.ellipse((34 * K, 28 * K, 74 * K, 68 * K), fill=YEL)
    d.text((88 * K, 30 * K), "Bunbee.co Click & Pay", font=font(F_XB, 28), fill=WHITE)
    f = font(F_BOLD, 30)
    tw = tsize(f, text)[0]
    d.rounded_rectangle((470 * K - tw - 60 * K, 112 * K, 460 * K, 182 * K), radius=18 * K, fill=(220, 248, 198))
    d.text((470 * K - tw - 40 * K, 128 * K), text, font=f, fill=DARK)
    d.text((395 * K, 188 * K), "✓✓", font=ImageFont.truetype(F_SYM, int(22 * K)), fill=(52, 183, 241))
    return finish(img)


def proc(t, done):
    img, d = card(380, 100)
    cx, cy, r = 62 * K, 60 * K, 26 * K
    if not done:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(235, 225, 230), width=int(7 * K))
        a = (t * 400) % 360
        d.arc((cx - r, cy - r, cx + r, cy + r), a, a + 100, fill=PINK, width=int(7 * K))
        d.text((110 * K, 38 * K), "Processing...", font=font(F_XB, 34), fill=BROWN)
    else:
        icon(d, cx, cy, r + 4 * K, "check")
        d.text((110 * K, 38 * K), "Done!", font=font(F_BLACK, 36), fill=GREEN)
    return finish(img)


def calendar(text):
    img, d = card(400, 300, fill=WHITE, outline=RED, r=30)
    d.rounded_rectangle((10 * K, 10 * K, 410 * K, 100 * K), radius=30 * K, fill=RED)
    d.rectangle((10 * K, 70 * K, 410 * K, 100 * K), fill=RED)
    for x in (110, 310):
        d.rounded_rectangle(((x - 9) * K, -2 * K, (x + 9) * K, 40 * K), radius=8 * K, fill=BROWN)
    text_c(d, 210 * K, 62 * K, "DECEMBER 2026", font(F_BLACK, 36), WHITE)
    text_c(d, 210 * K, 185 * K, "1 - 12", font(F_BLACK, 110), BROWN)
    text_c(d, 210 * K, 268 * K, "LIMITED TIME", font(F_XB, 28), RED)
    return finish(img)


def scanme(t):
    img = canvas(560 * K, 270 * K)
    d = ImageDraw.Draw(img)
    bob = math.sin(t * 2 * math.pi * 1.6) * 10 * K
    cx = 280 * K
    d.polygon([(cx, 6 * K + bob), (cx - 40 * K, 56 * K + bob), (cx + 40 * K, 56 * K + bob)], fill=YEL, outline=BROWN, width=int(4 * K))
    d.rounded_rectangle((cx - 150 * K, 66 * K, cx + 150 * K, 136 * K), radius=35 * K, fill=YEL, outline=BROWN, width=int(4 * K))
    text_c(d, cx, 101 * K, "SCAN ME!", font(F_BLACK, 40), BROWN)
    d.rounded_rectangle((cx - 270 * K, 160 * K, cx + 270 * K, 240 * K), radius=40 * K, fill=GREEN)
    text_c(d, cx, 200 * K, "WhatsApp 011-7524 1819", font(F_BLACK, 36), WHITE)
    return finish(img)


def tnc():
    f = font(F_BOLD, 24)
    tw, th, _ = tsize(f, "*Terms & conditions apply")
    img = canvas(tw + 40 * K, th + 26 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=12 * K, fill=(0, 0, 0, 120))
    text_c(d, img.width / 2, img.height / 2, "*Terms & conditions apply", f, WHITE)
    return finish(img, shadow=False)


# -------------------------------------------------------- kinetic text ----
KSTYLE = {  # font, size, fill, stroke colour
    "lead": (F_XB, 46, BROWN, WHITE),
    "big": (F_BLACK, 112, BROWN, WHITE),
    "pink": (F_BLACK, 112, PINK, WHITE),
    "red": (F_BLACK, 112, RED, WHITE),
    "yellow": (F_BLACK, 112, YEL, BROWN),
}


@functools.lru_cache(None)
def kin_line(text, style, maxw):
    path, size, fill, sfill = KSTYLE[style]
    while True:
        f = font(path, size)
        tw, th, b = tsize(f, text)
        st = max(2, size * (0.075 if style != "lead" else 0.06) * K)
        if tw + 4 * st <= (maxw - 6) * K or size < 20:
            break
        size *= 0.94
    asc = size * K * (0.74 if style != "lead" else 0.76)          # cap height-ish box: consistent line rhythm
    img = canvas(tw + 4 * st, asc + 4 * st + size * 0.2 * K)
    d = ImageDraw.Draw(img)
    d.text((2 * st - b[0], 2 * st - b[1]), text, font=f, fill=fill, stroke_width=int(st), stroke_fill=sfill)
    return finish(img, blur=8, off=4, op=0.28)


def price(top, big, reveal=False, z=1.0):
    """service price card: label, 'from', big price (price can pop in later). z = size factor"""
    Z = K * z
    ft, ff, fb = font(F_BLACK, 34 * z), font(F_XB, 28 * z), font(F_BLACK, 112 * z)
    w = max(tsize(ft, top)[0], tsize(fb, big)[0]) + 90 * Z
    h = 250 * Z
    img = canvas(w + 20 * K, h + 20 * K)
    d = ImageDraw.Draw(img)
    o = 10 * K
    d.rounded_rectangle((o, o, o + w, o + h), radius=30 * Z, fill=WHITE, outline=PINK, width=int(6 * Z))
    d.rounded_rectangle((o, o, o + w, o + 70 * Z), radius=30 * Z, fill=PINK)
    d.rectangle((o, o + 40 * Z, o + w, o + 70 * Z), fill=PINK)
    text_c(d, o + w / 2, o + 35 * Z, top, ft, WHITE)
    text_c(d, o + w / 2, o + 102 * Z, "from", ff, BROWN)
    if not reveal:
        text_c(d, o + w / 2, o + 180 * Z, big, fb, PINK)
    return finish(img)


@functools.lru_cache(None)
def price_big(big, z=1.0):
    fb = font(F_BLACK, 112 * z)
    tw, th, _ = tsize(fb, big)
    img = canvas(tw + 30 * K, th + 40 * K)
    text_c(ImageDraw.Draw(img), img.width / 2, img.height / 2, big, fb, PINK, 0)
    return finish(img, shadow=False)


@functools.lru_cache(None)
def asset(name, h=None, w=None):
    im = Image.open(os.path.join(WORK, "assets", name + ".png")).convert("RGBA")
    if h:
        sc = h * S / im.height
    else:
        sc = w * S / im.width
    return im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)


@functools.lru_cache(None)
def asset_tile(name, h):
    """logo tile with a soft shadow (for the telco / utility grid)"""
    im = asset(name, h)
    b, o = int(8 * S) + 1, int(4 * S)
    out = canvas(im.width + 2 * b, im.height + 2 * b + o)
    sh = Image.new("RGBA", im.size, (40, 10, 20, 0))
    sh.putalpha(im.getchannel("A").point(lambda v: int(v * 0.35)))
    out.alpha_composite(sh, (b, b + o))
    out = out.filter(ImageFilter.GaussianBlur(b / 2))
    out.alpha_composite(im, (b, b))
    return out


@functools.lru_cache(None)
def step_chip(i, label, state):
    """state: todo | active | done"""
    f, fn = font(F_XB, 31), font(F_BLACK, 28)
    tw = tsize(f, label)[0]
    h = 72 * K
    r = 23 * K
    w = 14 * K + 2 * r + 10 * K + tw + 20 * K
    img = canvas(w + 20 * K, h + 20 * K)
    d = ImageDraw.Draw(img)
    fill, out, tc = {"todo": ((255, 255, 255, 200), (230, 190, 205), (150, 120, 110)),
                     "active": (PINK, PINK, WHITE), "done": (WHITE, GREEN, BROWN)}[state]
    d.rounded_rectangle((10 * K, 10 * K, 10 * K + w, 10 * K + h), radius=h / 2, fill=fill, outline=out, width=int(4 * K))
    cx, cy = 10 * K + 14 * K + r, 10 * K + h / 2
    if state == "done":
        icon(d, cx, cy, r, "check")
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=YEL if state == "active" else (240, 225, 230))
        text_c(d, cx, cy, str(i + 1), fn, BROWN)
    d.text((cx + r + 10 * K, cy - tsize(f, label)[1] / 2 - tsize(f, label)[2][1]), label, font=f, fill=tc)
    return finish(img, blur=6, off=3, op=0.25)


@functools.lru_cache(None)
def arrow():
    img = canvas(30 * K, 40 * K)
    text_c(ImageDraw.Draw(img), 15 * K, 20 * K, "➜", ImageFont.truetype(F_SYM, int(26 * K)), BROWN)
    return finish(img, shadow=False)


@functools.lru_cache(None)
def hl_label(text):
    f = font(F_BLACK, 28)
    tw, th, _ = tsize(f, text)
    img = canvas(tw + 40 * K, 52 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=14 * K, fill=(226, 30, 100))
    text_c(d, img.width / 2, img.height / 2, text, f, WHITE)
    return finish(img, blur=6, off=3, op=0.3)


# ------------------------------------------------------------ animation ----
def ease_back(x):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_cubic(x):
    return 1 - (1 - x) ** 3


def clamp(x):
    return max(0.0, min(1.0, x))


def anim(kind, t, d):
    """returns (scale, alpha, dx, dy, rot_extra) for local time t of an event lasting d"""
    tin, tout = 0.28, 0.22
    out = clamp((d - t) / tout)
    a_out = out
    if kind in ("pop", "chip", "word", "price", "step", "list", "wa", "card"):
        x = clamp(t / tin)
        s = 0.3 + 0.7 * ease_back(x) if x < 1 else 1.0
        return s * (0.85 + 0.15 * out), min(clamp(t / 0.12), a_out), 0, 0, 0
    if kind == "slide_r":
        x = ease_cubic(clamp(t / 0.4))
        return 1, min(x, a_out), (1 - x) * 420, 0, 0
    if kind == "slide_l":
        x = ease_cubic(clamp(t / 0.4))
        return 1, min(x, a_out), -(1 - x) * 420, 0, 0
    if kind == "slam":
        x = clamp(t / 0.16)
        s = 2.4 - 1.4 * x
        sh = (math.sin(t * 90) * 14 * (1 - clamp((t - 0.16) / 0.3))) if t > 0.16 else 0
        return s, min(x * 1.5, a_out), sh, 0, 0
    if kind == "stamp":
        x = clamp(t / 0.2)
        s = 1.8 - 0.8 * ease_cubic(x)
        return s, min(x, a_out), 0, 0, 0
    if kind == "fade":
        return 1, min(clamp(t / 0.25), a_out), 0, 0, 0
    return 1, a_out, 0, 0, 0


_lut_cache = {}
SAFE = (96, 54, 1824, 1026)   # YouTube title-safe area (5% margins) in design px
SUB_TOP = 900                 # graphics stay above this line: the bottom band is kept for subtitles


def safe_xy(img, x, y):
    """Shift a sprite's resting centre so its box (minus drop-shadow padding) stays inside SAFE."""
    pad = 10 + 1 / S
    w, h = img.width / S - 2 * pad, img.height / S - 2 * pad
    x0, y0, x1, y1 = SAFE
    x = min(max(x, x0 + w / 2), x1 - w / 2) if w < x1 - x0 else (x0 + x1) / 2
    y = min(max(y, y0 + h / 2), y1 - h / 2) if h < y1 - y0 else (y0 + y1) / 2
    return x, y


def safe_s(img, cx, cy, s):
    """limit a pop/overshoot scale so the sprite's visible box stays inside SAFE while animating"""
    pad = 10 + 1 / S
    w, h = img.width / S / 2 - pad, img.height / S / 2 - pad
    lim = min((SAFE[2] - cx) / w, (cx - SAFE[0]) / w, (SAFE[3] - cy) / h, (cy - SAFE[1]) / h)
    return min(s, max(0.5, lim))


def place(cv, img, cx, cy, s=1.0, a=1.0, rot=0.0):
    if a <= 0.01 or s <= 0.01:
        return
    if abs(s - 1) > 1e-3:
        img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 0.999:
        q = int(a * 50)
        lut = _lut_cache.setdefault(q, [int(v * q / 50) for v in range(256)])
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lut))
    x, y = int(cx * S - img.width / 2), int(cy * S - img.height / 2)
    sx, sy, dx, dy = max(0, -x), max(0, -y), max(0, x), max(0, y)
    w, h = min(img.width - sx, W - dx), min(img.height - sy, H - dy)
    if w > 0 and h > 0:
        cv.alpha_composite(img, (dx, dy), (sx, sy, sx + w, sy + h))


# ------------------------------------------------------------ subtitles ----
FIX = [("Bunbee.co Click & Pay,", "Bunbee.co Click & Pay")]


def load_subs():
    txt = open(os.path.join(HERE, "..", "transcript.srt")).read().strip().split("\n\n")
    cues = []
    for blk in txt:
        ln = blk.splitlines()
        a, b = ln[1].split(" --> ")
        tt = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:].replace(",", "."))
        cues.append((tt(a), tt(b), " ".join(ln[2:])))
    out = []
    for a, b, text in cues:
        words = text.split()
        n = max(1, math.ceil(len(text) / 44))
        target = len(text) / n
        chunks, cur = [], ""
        for i, wd in enumerate(words):
            cand = (cur + " " + wd).strip()
            # break when the balanced target is reached, or early on punctuation near it
            if cur and len(chunks) < n - 1 and (len(cand) > target + 3 or
                                                (len(cur) >= target * 0.6 and cur[-1] in ",.?!")):
                chunks.append(cur); cur = wd
            else:
                cur = cand
        chunks.append(cur)
        total = sum(len(c) for c in chunks)
        t = a
        for c in chunks:
            d = (b - a) * len(c) / total
            out.append((to_new(t), to_new(t + d), c))
            t += d
    return [(a, b, c) for a, b, c in out if b - a > 0.15]


@functools.lru_cache(None)
def sub_sprite(text):
    f = font(F_XB, 44)
    tw, th, _ = tsize(f, text)
    img = canvas(tw + 60 * K, 44 * K * 1.7)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=18 * K, fill=(20, 12, 16, 165))
    text_c(d, img.width / 2, img.height / 2, text, f, WHITE)
    return finish(img, shadow=False)


# --------------------------------------------------------------- hearts ----
@functools.lru_cache(None)
def heart(sz, col):
    img = canvas(sz * K * 1.3, sz * K * 1.3)
    d = ImageDraw.Draw(img)
    text_c(d, img.width / 2, img.height / 2, "♥", ImageFont.truetype(F_SYM, int(sz * K)), col)
    return finish(img, shadow=False)


def hearts(cv, t, d):
    import random
    rnd = random.Random(7)
    for i in range(26):
        side = i % 2
        x = rnd.uniform(130, 500) if side == 0 else rnd.uniform(1440, 1790)
        start = rnd.uniform(0, max(0.1, d - 3))
        life = rnd.uniform(3.0, 4.5)
        lt = t - start
        if 0 <= lt <= life:
            y = 990 - lt / life * 860
            a = min(1, lt / 0.4, (life - lt) / 0.8) * 0.85
            place(cv, heart(rnd.choice([34, 44, 56]), rnd.choice([PINK, (255, 120, 160), RED])),
                  x + math.sin(lt * 2 + i) * 30, y, 1, a)
        else:
            rnd.choice([1]); rnd.choice([1])


# ------------------------------------------------------------- end card ----
@functools.lru_cache(None)
def endcard_bg():
    im = Image.open(os.path.join(WORK, "plate_nologo_1080.png")).convert("RGBA")
    return im.resize((W, H), Image.LANCZOS)


def endcard(cv, t):
    """plate + Bunbee logo card + the existing WhatsApp QR (fully visible from 0.45 s to 4.45 s)"""
    cv.alpha_composite(endcard_bg())
    items = [(0.0, asset_tile("logo_card", 600), 600, 470, "pop"),
             (0.15, asset_tile("qr_card", 600), 1320, 470, "pop"),
             (0.35, _scan_tag(), 1320, 128, "pop"),
             (0.5, _wa_pill(), 1320, 860, "slide_r"),
             (0.6, title("PROMO 1 - 12 DEC 2026", small=True), 600, 860, "slide_l"),
             (0.8, chip("Facebook @bunbeedotco", "heart", 30), 600, 965, "slide_l")]
    for t0, img, x, y, kind in items:
        if t < t0:
            continue
        s, a, dx, dy, _ = anim(kind, t - t0, 99)
        x, y = safe_xy(img, x, y)
        place(cv, img, x + dx, y, s, a)
    fa = clamp((t - 4.45) / 0.55)          # fade to black for the last ~0.5 s
    if fa > 0:
        cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * fa))))


@functools.lru_cache(None)
def _scan_tag():
    f = font(F_BLACK, 34)
    t = "SCAN TO WHATSAPP US"
    tw = tsize(f, t)[0]
    img = canvas(tw + 60 * K, 70 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=35 * K, fill=YEL, outline=BROWN, width=int(4 * K))
    text_c(d, img.width / 2, img.height / 2 - 2 * K, t, f, BROWN)
    return finish(img)


@functools.lru_cache(None)
def _wa_pill():
    f = font(F_BLACK, 38)
    t = "WhatsApp 011-7524 1819"
    tw = tsize(f, t)[0]
    img = canvas(tw + 80 * K, 90 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=45 * K, fill=GREEN)
    text_c(d, img.width / 2, img.height / 2 - 2 * K, t, f, WHITE)
    return finish(img)


@functools.lru_cache(None)
def _subscribe():
    f = font(F_BLACK, 46)
    tw = tsize(f, "SUBSCRIBE")[0]
    img = canvas(tw + 150 * K, 110 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=24 * K, fill=(230, 33, 23))
    d.polygon([(40 * K, 32 * K), (40 * K, 78 * K), (80 * K, 55 * K)], fill=WHITE)
    text_c(d, img.width / 2 + 30 * K, img.height / 2 - 2 * K, "SUBSCRIBE", f, WHITE)
    return finish(img)


@functools.lru_cache(None)
def watermark():
    f = font(F_XB, 30)
    tw, th, _ = tsize(f, "DRAFT PREVIEW")
    img = canvas(tw + 40 * K, th + 30 * K)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width, img.height), radius=12 * K, fill=(0, 0, 0, 90))
    text_c(d, img.width / 2, img.height / 2, "DRAFT PREVIEW", f, (255, 255, 255, 200))
    return finish(img, shadow=False)


# ------------------------------------------------------------ the scene ----
def _vis(img):
    """visible size (design px) of a finished sprite, without its drop-shadow padding"""
    pad = 10 + 1 / S
    return img.width / S - 2 * pad, img.height / S - 2 * pad


class Ev:
    def __init__(self, e):
        self.e = e
        if e.get("new"):
            self.t0, self.t1 = ENDCARD_START + e["t0"], ENDCARD_START + e["t1"]
        else:
            self.t0, self.t1 = to_new(e["t0"]), to_new(e["t1"])
        self.sprite = None
        k = e["kind"]
        if k == "chip":
            self.sprite = chip(e["text"], e.get("icon"), e.get("size", 40), e.get("tag"))
        elif k == "headline":
            self.sprite = headline(e["lines"], e.get("size", 72), e.get("color", "white"))
        elif k == "shake_text":
            self.sprite = headline([e["text"]], e.get("size", 96), e.get("color", "red"))
        elif k == "word":
            self.sprite = word(e["text"], e.get("size", 64))
        elif k == "title":
            self.sprite = title(e["text"], e.get("small", False))
        elif k == "price":
            self.sprite = price(e["top"], e["big"], reveal=bool(e.get("reveal")), z=e.get("z", 1.0))
        elif k == "stamp":
            self.sprite = stamp(e["text"], e["sub"], e.get("small", False))
        elif k == "data_popup":
            self.sprite = data_popup()
        elif k == "wa_bubble":
            self.sprite = wa_bubble(e["text"])
        elif k == "calendar":
            self.sprite = calendar(e["text"])
        elif k == "tnc":
            self.sprite = tnc()
        elif k == "kin":
            self._build_kin()
        elif k == "stepper":
            self._build_stepper()

    # ---- kinetic text: stacked lines, each landing on its spoken word
    def _build_kin(self):
        e = self.e
        x, y, al = e["x"], e["y"], e["align"]
        maxw = min(e["maxw"], (SAFE[2] - x) if al == "l" else (x - SAFE[0]))
        x = max(x, SAFE[0]) if al == "l" else min(x, SAFE[2])
        self.lines = []
        cy = y
        for t, text, style in e["items"]:
            img = kin_line(text, style, int(maxw))
            w, h = _vis(img)
            cx = x + w / 2 if al == "l" else x - w / 2
            self.lines.append([to_new(t), img, cx, cy + h / 2, style])
            cy += h + (6 if style == "lead" else 2)
        bottom = cy
        if bottom > SUB_TOP - 20:                         # keep clear of the subtitle zone
            sh = bottom - (SUB_TOP - 20)
            for ln in self.lines:
                ln[3] -= sh
        top = self.lines[0][3] - _vis(self.lines[0][1])[1] / 2
        if top < SAFE[1]:
            for ln in self.lines:
                ln[3] += SAFE[1] - top

    def _draw_kin(self, cv, T):
        d_out = self.t1 - T
        out = clamp(d_out / 0.22)
        side = 1 if self.e["align"] == "l" else -1
        for tl0, img, cx, cy, style in self.lines:
            tl = T - tl0
            if tl < 0:
                continue
            dx = 0.0
            if style == "lead":
                x = ease_cubic(clamp(tl / 0.2))
                s, a, dy = 1.0, x, 26 * (1 - x)
            else:
                x = clamp(tl / 0.17)
                s = 1.45 - 0.45 * ease_cubic(x)
                if tl > 0.17:
                    s *= 1 + 0.035 * math.sin((tl - 0.17) * 26) * math.exp(-(tl - 0.17) * 7)
                a, dy = min(1.0, x * 2.5), 0
                if style == "red" and tl < 0.6:
                    dx += math.sin(tl * 70) * 9 * (1 - tl / 0.6)
            s *= 0.92 + 0.08 * out                         # exit: shrink + fade (never leaves the safe area)
            w, h = _vis(img)
            smax = min((SAFE[2] - cx - abs(dx)) / (w / 2), (cx - abs(dx) - SAFE[0]) / (w / 2),
                       (cy - SAFE[1]) / (h / 2), (SAFE[3] - cy) / (h / 2))
            place(cv, img, cx + dx, cy + dy, min(s, max(0.5, smax)), min(a, out))

    # ---- how-it-works stepper bar
    def _build_stepper(self):
        e = self.e
        self.chips = [[step_chip(i, l, st) for st in ("todo", "active", "done")] for i, l in enumerate(e["steps"])]
        ws = [_vis(c[0])[0] for c in self.chips]
        aw = _vis(arrow())[0]
        x0, x1 = 672, SAFE[2]
        tot = sum(ws) + aw * (len(ws) - 1) + 4 * (len(ws) - 1)
        self.sc = min(1.0, (x1 - x0) / tot)
        x = x1 - tot * self.sc
        self.pos = []
        for i, w in enumerate(ws):
            self.pos.append(x + w * self.sc / 2)
            x += w * self.sc
            if i < len(ws) - 1:
                self.pos.append(x + 2 * self.sc + aw * self.sc / 2)
                x += (aw + 4) * self.sc
        self.times = [to_new(t) for t in e["times"]]
        self.done3 = to_new(e["done3"])
        self.y = 112

    def _draw_stepper(self, cv, T):
        t = T - self.t0
        out = clamp((self.t1 - T) / 0.25)
        n = len(self.chips)
        for i in range(n):
            ti = 0.12 * i
            if t < ti:
                continue
            nxt = self.times[i + 1] if i + 1 < n else 1e9
            if i == 2:
                nxt = min(nxt, self.done3)
            st = 0 if T < self.times[i] else (1 if T < nxt else 2)
            s, a, *_ = anim("pop", t - ti, 99)
            if st == 1:
                lt = T - self.times[i]
                s *= (anim("pop", lt, 99)[0] if lt < 0.3 else 1.0) * (1 + 0.025 * math.sin(lt * 2 * math.pi * 1.2))
            place(cv, self.chips[i][st], self.pos[2 * i], self.y,
                  safe_s(self.chips[i][st], self.pos[2 * i], self.y, s * self.sc), min(a, out))
            if i < n - 1 and t > ti + 0.1:
                place(cv, arrow(), self.pos[2 * i + 1], self.y, self.sc, min(clamp((t - ti - 0.1) / 0.2), out))

    def draw(self, cv, T):
        e, k = self.e, self.e["kind"]
        t, d = T - self.t0, self.t1 - self.t0
        x, y = e.get("x", 960), e.get("y", 540)
        if k == "kin":
            return self._draw_kin(cv, T)
        if k == "stepper":
            return self._draw_stepper(cv, T)
        if self.sprite is not None:
            kind = {"headline": e.get("anim", "pop"), "stamp": "stamp", "tnc": "fade"}.get(k, "pop")
            s, a, dx, dy, _ = anim(kind, t, d)
            rot = e.get("rot", 0)
            if k == "shake_text":
                dx += math.sin(t * 61) * 12 + math.sin(t * 37) * 6
                dy += math.cos(t * 53) * 8
                rot = math.sin(t * 29) * 3
            if e.get("pulse"):
                s *= 1 + 0.05 * math.sin(t * 2 * math.pi * 2)
            if k == "data_popup" and t < 0.6:
                dx += math.sin(t * 70) * 16 * (1 - t / 0.6)
            x, y = safe_xy(self.sprite, x, y)
            place(cv, self.sprite, x + dx, y + dy, safe_s(self.sprite, x + dx, y + dy, s), a, rot)
            if k == "price" and e.get("reveal") and T >= to_new(e["reveal"]):
                lt = T - to_new(e["reveal"])
                s2 = 1.7 - 0.7 * ease_cubic(clamp(lt / 0.2))
                s2 *= 1 + 0.06 * math.sin(lt * 2 * math.pi * 1.5) * math.exp(-lt * 1.5) if lt > 0.2 else 1
                z = e.get("z", 1.0)
                place(cv, price_big(e["big"], z), x + dx, y + dy + 45 * z * s, s * s2, min(a, clamp(lt / 0.08)))
            return
        dyn = {"spinner": lambda: spinner(t, e["label"]), "progress": lambda: progress(t, e["label"], e["pct"]),
               "clock_ff": lambda: clock_ff(t, e["label"]), "scanme": lambda: scanme(t),
               "proc": lambda: proc(t, T >= to_new(e["done_at"]))}
        if k in dyn:
            s, a, *_ = anim("pop", t, d)
            img = dyn[k]()
            x, y = safe_xy(img, x, y)
            place(cv, img, x, y, safe_s(img, x, y, s), a)
        elif k in ("asset", "pulse_asset"):
            if "box" in e:
                bx0, by0, bx1, by1 = e["box"]
                img = asset(e["name"], h=by1 - by0)
                x, y = (bx0 + bx1) / 2, (by0 + by1) / 2
            else:
                img = asset_tile(e["name"], e["h"])
            s, a, *_ = anim("pop", t, d if not e.get("hold_out") else 99)
            if k == "pulse_asset":
                s, a = 1 + 0.14 * math.sin(math.pi * clamp(t / d)), 1.0
            place(cv, img, x, y, s, a)
        elif k == "highlight":
            box = e["box"]
            if e.get("layer"):
                box = layout.map_box(e["layer"], from_new(T), box)
            x0, y0, x1, y1 = box
            a = min(1, t / 0.15, (d - t) / 0.2) if not e.get("follow") else min(1, (d - t) / 0.2)
            pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2.2)
            pad = 6 + 5 * pulse
            x0, y0 = max(x0 - pad, SAFE[0]), max(y0 - pad, SAFE[1])
            x1, y1 = min(x1 + pad, SAFE[2] - 4), min(y1 + pad, SAFE[3] - 4)
            d2 = ImageDraw.Draw(cv)
            d2.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=14 * S,
                                 outline=(226, 30, 100, int(255 * a)), width=max(3, int(7 * S)))
            if e.get("label"):
                img = hl_label(e["label"])
                lw, lh = _vis(img)
                lx, ly = safe_xy(img, x0 + lw / 2, y0 - lh / 2 + 4)
                s, a2, *_ = anim("pop", t if not e.get("follow") else 9, d)
                place(cv, img, lx, ly, s, a2)
        elif k == "hearts":
            hearts(cv, t, d)
        elif k == "endcard":
            endcard(cv, t)
        elif k == "flash":
            a = clamp(1 - t / d)
            cv.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * a))))


def build():
    evs = [Ev(e) for e in events.E]
    subs = load_subs()
    return evs, subs


def frame(T, evs, subs):
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for ev in evs:
        if ev.t0 <= T < ev.t1:
            ev.draw(cv, T)
    if T < ENDCARD_START:
        for a, b, c in subs:
            if a <= T < b:
                img = sub_sprite(c)
                al = min(1, (T - a) / 0.08, (b - T) / 0.08)
                place(cv, img, 960, SAFE[3] - 8 - img.height / S / 2, 1, al)
                break
    if DRAFT:
        place(cv, watermark(), 1920 - 150, 30, 1, 1)
    return cv


if __name__ == "__main__":
    evs, subs = build()
    if "--png" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--png") + 1].split(",")]
        for T in ts:
            frame(T, evs, subs).save(os.path.join(WORK, f"ov_{T:07.2f}.png"))
        sys.exit()
    n = int(round(TOTAL_DUR * FPS))
    a = int(sys.argv[sys.argv.index("--start") + 1]) if "--start" in sys.argv else 0
    b = int(sys.argv[sys.argv.index("--end") + 1]) if "--end" in sys.argv else n
    out = sys.stdout.buffer
    for i in range(a, b):
        out.write(frame(i / FPS, evs, subs).tobytes())
        if i % 900 == 0:
            print(f"frame {i}/{n}", file=sys.stderr, flush=True)
