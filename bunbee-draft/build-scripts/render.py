import sys, math, json, subprocess, ast, bisect
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/tmp/claude-0/s/317227149756/scratchpad/build')
from timeline import *

W, H = 1920, 1080
MX, MY = 96, 54
CARD_TOP, CARD_BOT = 54, 868
YEL, PINK, DARK, CREAM, WHITE = (255, 210, 63), (236, 74, 139), (23, 19, 12), (255, 246, 220), (255, 255, 255)
SRC = f'{S}/src/v.mp4'
FONT = lambda w, s: ImageFont.truetype(f'{S}/fonts/Poppins-{w}.ttf', s)

ARGS = dict(a.split('=') for a in sys.argv[1:])
SCALE = float(ARGS.get('scale', 1))           # 0.5 for fast previews
ONLY = [float(x) for x in ARGS['only'].split(',')] if 'only' in ARGS else None
OUT = ARGS.get('out', f'{S}/build/video.mp4')

# ---------------- source bbox data (2 fps) ----------------
BB = []
for l in open(f'{S}/bbox.txt'):
    t, r = l.split(' ', 1)
    BB.append((float(t), ast.literal_eval(r)))

def bbox_at(t, run=0, minw=300):
    i = min(int(round(t * 2)), len(BB) - 1)
    rs = [r for r in BB[i][1] if r[1] - r[0] >= minw] or BB[i][1]
    rs = sorted(rs, key=lambda r: r[0])
    if not rs:
        return None
    return rs[min(run, len(rs) - 1)]

def smooth_bbox(t, run=0, minw=300):
    # average over +-0.5s to avoid jitter
    xs = [bbox_at(t + d, run, minw) for d in (-0.5, 0, 0.5)]
    xs = [x for x in xs if x]
    return (sum(x[0] for x in xs) / len(xs), sum(x[1] for x in xs) / len(xs))

# ---------------- graphics helpers (PIL -> RGBA numpy) ----------------
def to_np(im):
    return np.asarray(im.convert('RGBA')).copy()

def shadowed(im, off=(0, 8), blur=14, alpha=150):
    pad = blur * 2 + max(abs(off[0]), abs(off[1]))
    w, h = im.size
    out = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(a)
    out.alpha_composite(sh, (pad + off[0], pad + off[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad))
    return out

def text_im(s, size, fill=YEL, w=800, stroke=0):
    f = FONT(w, size)
    l, t, r, b = f.getbbox(s, stroke_width=stroke)
    im = Image.new('RGBA', (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=DARK)
    return shadowed(im, (0, 5), 8, 170)

def lines_im(lines, size, fill=YEL, w=800, gap=0.12, align='left'):
    ims = [text_im(s, size, fill, w) for s in lines]
    ww = max(i.width for i in ims); hh = sum(i.height for i in ims) - int(size * 0.35) * (len(ims) - 1)
    out = Image.new('RGBA', (ww, hh), (0, 0, 0, 0)); y = 0
    for i in ims:
        x = 0 if align == 'left' else (ww - i.width) // 2 if align == 'center' else ww - i.width
        out.alpha_composite(i, (x, y)); y += i.height - int(size * 0.35)
    return out

def pill_im(s, size=40, fg=DARK, bg=YEL, w=700, pad=(30, 14)):
    f = FONT(w, size)
    l, t, r, b = f.getbbox(s)
    tw, th = r - l, size
    im = Image.new('RGBA', (tw + 2 * pad[0], th + 2 * pad[1]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), im.height // 2, fill=bg)
    d.text((pad[0] - l, pad[1] + (th - (b - t)) / 2 - t), s, font=f, fill=fg)
    return shadowed(im, (0, 6), 10, 140)

def price_card(title, big, w=700, bg=CREAM):
    im = Image.new('RGBA', (w, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 329), 36, fill=bg, outline=YEL, width=6)
    f1, f2 = FONT(800, 54), FONT(800, 170)
    d.text((w / 2, 34), title, font=f1, fill=DARK, anchor='mt')
    d.text((w / 2, 300), big, font=f2, fill=PINK, anchor='ms')
    return shadowed(im)

def off_card(big, small, w=860):
    im = Image.new('RGBA', (w, 250), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 249), 32, fill=YEL)
    d.text((40, 22), big, font=FONT(800, 128), fill=DARK)
    d.text((44, 178), small, font=FONT(700, 48), fill=PINK)
    return shadowed(im)

def popup_0mb():
    im = Image.new('RGBA', (600, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 599, 399), 36, fill=WHITE)
    d.ellipse((253, 34, 347, 128), fill=PINK)
    d.text((300, 81), '!', font=FONT(800, 66), fill=WHITE, anchor='mm')
    d.text((300, 205), '0 MB Left', font=FONT(800, 92), fill=DARK, anchor='mm')
    d.text((300, 300), 'Mobile data used up', font=FONT(600, 38), fill=(110, 100, 90), anchor='mm')
    d.rounded_rectangle((60, 340, 540, 352), 6, fill=(235, 230, 220))
    return shadowed(im)

def check_row(s, size=44):
    t = text_im(s, size, w=700)
    im = Image.new('RGBA', (t.width + 80, max(t.height, 70)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y0 = (im.height - 50) // 2
    d.rounded_rectangle((4, y0, 54, y0 + 50), 10, outline=YEL, width=6)
    im.alpha_composite(t, (70, (im.height - t.height) // 2))
    return im

def x_row(s, size=68):
    t = text_im(s, size)
    im = Image.new('RGBA', (t.width + 100, t.height), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = t.height // 2; r = 22
    d.line((14, c - r, 14 + 2 * r, c + r), fill=PINK, width=12); d.line((14, c + r, 14 + 2 * r, c - r), fill=PINK, width=12)
    im.alpha_composite(t, (90, 0))
    return im

def lower_third():
    im = Image.new('RGBA', (900, 236), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 880, 120), 22, fill=YEL)
    d.text((36, 60), 'Siti Nursyahirah', font=FONT(800, 66), fill=DARK, anchor='lm')
    d.rounded_rectangle((0, 126, 880, 226), 20, fill=PINK)
    d.text((36, 176), 'Founder, Bunbee.co Click & Pay', font=FONT(700, 42), fill=WHITE, anchor='lm')
    return shadowed(im)

def feedback_card(path, w=660):
    c = Image.open(path).convert('RGBA')
    h = int(c.height * w / c.width); c = c.resize((w, h), Image.LANCZOS)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 24, fill=255)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); im.paste(c, (0, 0), m)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), 24, outline=YEL, width=4)
    return shadowed(im, (0, 6), 10, 150)

def bee_im(w=300):
    k = 4; Wd, Hd = 320 * k, 280 * k
    im = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    O = DARK; lw = 7 * k
    # wings (behind body)
    for box in ((95, 8, 185, 110), (160, 0, 260, 100)):
        d.ellipse([v * k for v in box], fill=(235, 248, 255, 235), outline=O, width=lw)
    # stinger
    d.polygon([(28 * k, 170 * k), (60 * k, 155 * k), (60 * k, 188 * k)], fill=O)
    # body
    bx0, by0, bx1, by1 = 50 * k, 95 * k, 250 * k, 255 * k
    body = Image.new('L', (Wd, Hd), 0); ImageDraw.Draw(body).ellipse((bx0, by0, bx1, by1), fill=255)
    fill = Image.new('RGBA', (Wd, Hd), YEL + (255,)); im.paste(fill, (0, 0), body)
    stripes = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0)); sd = ImageDraw.Draw(stripes)
    for x in (95, 140, 185):
        sd.rounded_rectangle((x * k, 80 * k, (x + 22) * k, 270 * k), 8 * k, fill=O + (255,))
    sm = Image.new('L', (Wd, Hd), 0); sm.paste(body, (0, 0)); im.paste(stripes, (0, 0), Image.fromarray(np.minimum(np.asarray(body), np.asarray(stripes.split()[3]))))
    d.ellipse((bx0, by0, bx1, by1), outline=O, width=lw)
    # head
    hx0, hy0, hx1, hy1 = 200 * k, 90 * k, 312 * k, 200 * k
    d.ellipse((hx0, hy0, hx1, hy1), fill=YEL, outline=O, width=lw)
    # antennae
    d.line((240 * k, 95 * k, 225 * k, 45 * k), fill=O, width=lw); d.ellipse((212 * k, 32 * k, 236 * k, 56 * k), fill=O)
    d.line((275 * k, 95 * k, 290 * k, 45 * k), fill=O, width=lw); d.ellipse((280 * k, 32 * k, 304 * k, 56 * k), fill=O)
    # face
    for ex in (238, 275):
        d.ellipse(((ex - 9) * k, 128 * k, (ex + 9) * k, 150 * k), fill=O)
        d.ellipse(((ex - 3) * k, 131 * k, (ex + 3) * k, 138 * k), fill=WHITE)
    d.ellipse((216 * k, 152 * k, 236 * k, 166 * k), fill=(246, 150, 170)); d.ellipse((280 * k, 152 * k, 300 * k, 166 * k), fill=(246, 150, 170))
    d.arc((240 * k, 145 * k, 272 * k, 175 * k), 20, 160, fill=O, width=5 * k)
    im = im.resize((w, int(w * Hd / Wd)), Image.LANCZOS)
    return shadowed(im, (0, 8), 12, 160)

def social_icon(kind, s=76):
    ss = 4; S_ = s * ss
    im = Image.new('RGBA', (S_, S_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == 'ig':
        g = Image.new('RGBA', (S_, S_)); gd = ImageDraw.Draw(g)
        for y in range(S_):
            u = y / S_
            c = tuple(int(a + (b - a) * u) for a, b in zip((131, 58, 180), (253, 185, 75)))
            gd.line((0, y, S_, y), fill=c + (255,))
        m = Image.new('L', (S_, S_), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, S_ - 1, S_ - 1), int(S_ * 0.26), fill=255)
        im.paste(g, (0, 0), m)
        w = int(S_ * 0.075)
        d.rounded_rectangle((S_ * 0.2, S_ * 0.2, S_ * 0.8, S_ * 0.8), int(S_ * 0.17), outline=WHITE, width=w)
        d.ellipse((S_ * 0.35, S_ * 0.35, S_ * 0.65, S_ * 0.65), outline=WHITE, width=w)
        d.ellipse((S_ * 0.66, S_ * 0.27, S_ * 0.74, S_ * 0.35), fill=WHITE)
    elif kind == 'tt':
        d.rounded_rectangle((0, 0, S_ - 1, S_ - 1), int(S_ * 0.26), fill=(10, 10, 10))
        def note(dx, dy, col):
            w = int(S_ * 0.1)
            x = S_ * 0.52 + dx; y0 = S_ * 0.2 + dy; y1 = S_ * 0.66 + dy
            d.rectangle((x, y0, x + w, y1), fill=col)
            r = S_ * 0.15
            d.ellipse((x + w - 2 * r - w * 0.2 - r * 0.6, y1 - r * 0.9, x + w - w * 0.2 - r * 0.6 + 2, y1 + r * 1.1), outline=col, width=w)
            d.arc((x, y0 - S_ * 0.02, x + S_ * 0.26, y0 + S_ * 0.2), 180, 270, fill=col, width=w)
        note(-S_ * 0.025, -S_ * 0.025, (37, 244, 238)); note(S_ * 0.025, S_ * 0.025, (254, 44, 85)); note(0, 0, WHITE)
    else:
        d.ellipse((0, 0, S_ - 1, S_ - 1), fill=(24, 119, 242))
        f = FONT(800, int(S_ * 0.78))
        d.text((S_ * 0.55, S_ * 0.56), 'f', font=f, fill=WHITE, anchor='mm')
    return im.resize((s, s), Image.LANCZOS)

def social_row(kind, label, size=46):
    ic = social_icon(kind, 76)
    t = text_im(label, size, WHITE, 700)
    w = 76 + 22 + t.width
    im = Image.new('RGBA', (max(w, 660), 92), (0, 0, 0, 0))
    x0 = (im.width - w) // 2
    im.alpha_composite(ic, (x0, 8)); im.alpha_composite(t, (x0 + 98, (92 - t.height) // 2))
    return im

def stepper_im(active):
    steps = ['WhatsApp Us', 'Confirm & Pay', 'We Process It', 'Get Your Receipt']
    f = FONT(700, 34); x = 0; parts = []
    for i, s in enumerate(steps):
        label = f'{i + 1}  {s}'
        tw = int(f.getlength(label)); parts.append((x, tw, label, i)); x += tw + 48 + (64 if i < 3 else 0)
    im = Image.new('RGBA', (x, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x0, tw, label, i in parts:
        on, done = i == active, i < active
        bg = YEL if on else ((122, 100, 38) if done else (52, 43, 26))
        fg = DARK if (on or done) else (205, 195, 165)
        d.rounded_rectangle((x0, 2, x0 + tw + 48, 66), 32, fill=bg)
        d.text((x0 + 24, 34), label, font=f, fill=fg, anchor='lm')
        if i < 3:
            ax = x0 + tw + 48 + 20
            d.polygon([(ax, 22), (ax + 22, 34), (ax, 46)], fill=YEL if done or on else (120, 100, 50))
    return im

def src_crop(t, box):
    cap = cv2.VideoCapture(SRC); cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read(); cap.release()
    fr = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(fr[box[1]:box[3], box[0]:box[2]])

def logo_tile(t, box, h=120, blackfix=False):
    c = src_crop(t, box).convert('RGBA')
    if blackfix:
        a = np.asarray(c).copy(); lum = a[..., :3].max(2)
        a[lum < 60, :3] = 255
        c = Image.fromarray(a)
    w = int(c.width * h / c.height)
    c = c.resize((w, h), Image.LANCZOS)
    pad = 16
    im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 22, fill=WHITE)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 14, fill=255)
    im.paste(c, (pad, pad), m)
    return shadowed(im, (0, 6), 10, 140)

def plain_crop(t, box, h):
    c = src_crop(t, box).convert('RGBA')
    w = int(c.width * h / c.height)
    return shadowed(c.resize((w, h), Image.LANCZOS), (0, 6), 10, 140)

def keyed_logo(h):
    c = src_crop(214, (55, 10, 645, 215))
    a = np.asarray(c.convert('RGBA')).copy()
    lum = a[..., :3].astype(int).max(2)
    a[..., 3] = np.clip((lum - 18) * 6, 0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    w = int(im.width * h / im.height)
    return im.resize((w, h), Image.LANCZOS)

def sub_im(text):
    f = FONT(600, 44)
    words = text.split()
    lines = [text]
    if f.getlength(text) > 1500:
        best = None
        for k in range(1, len(words)):
            a, b = ' '.join(words[:k]), ' '.join(words[k:])
            cost = abs(f.getlength(a) - f.getlength(b))
            if a[-1] in ',.?!:' : cost -= 120
            if best is None or cost < best[0]: best = (cost, [a, b])
        lines = best[1]
    lh = 60
    wmax = max(f.getlength(l) for l in lines)
    im = Image.new('RGBA', (int(wmax) + 56, len(lines) * lh + 22), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 14, fill=(0, 0, 0, 150))
    for i, l in enumerate(lines):
        d.text((im.width / 2, 12 + i * lh), l, font=f, fill=WHITE, anchor='ma')
    return to_np(im)

# ---------------- background ----------------
def make_bg():
    im = Image.new('RGB', (W, H), DARK); d = ImageDraw.Draw(im)
    r = 46
    for row in range(-1, 16):
        for col in range(-1, 26):
            cx = col * r * 1.74 + (row % 2) * r * 0.87; cy = row * r * 1.5
            pts = [(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            d.polygon(pts, outline=(42, 34, 18), width=2)
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.35 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    return np.clip(a * vig[..., None], 0, 255).astype(np.uint8)

# ---------------- shot list (source times) ----------------
# crop: (x0,y0,x1,y1) fixed, or ('follow', run, y0, y1, minw) or ('center', run, width, y0, y1)
# pos: 'L','C','R' or ('rect', x, y, w, h) ; zoom: list of (src_t, z) ; focus (fx, fy); jc: alternate punch-in on jump cuts
SHOTS = [
 dict(a=0, b=3.5, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='C', focus=(0.6, 0.4))]),
 dict(a=3.5, b=8.3, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='C', zoom=[(3.5, 1.0), (8.3, 1.06)], focus=(0.6, 0.4))]),
 dict(a=8.3, b=28.9, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='L', zoom=[(12.2, 1.0), (12.4, 1.1), (16.0, 1.1), (16.1, 1.0), (19.8, 1.0), (20.1, 1.25), (28.9, 1.25)], focus=(0.72, 0.35))]),
 dict(a=28.9, b=35.4, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='L', zoom=[(28.9, 1.15), (31.0, 1.15), (31.2, 1.3)], focus=(0.72, 0.35))]),
 dict(a=35.4, b=50.9, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='L', zoom=[(35.4, 1.08)], focus=(0.65, 0.4))]),
 dict(a=50.9, b=64.0, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='C', zoom=[(50.9, 1.0), (55.7, 1.0), (62.7, 1.2)], focus=(0.6, 0.4))]),
 dict(a=64.0, b=75.45, cards=[dict(crop=(560, 70, 1360, 1080), pos='C', jc=True)]),
 dict(a=75.45, b=78.35, cards=[]),
 dict(a=78.35, b=88.6, cards=[dict(crop=(560, 70, 1360, 1080), pos='R', jc=True)]),
 dict(a=93.3, b=99.2, cards=[dict(crop=(656, 60, 1264, 860), pos=('rectC', None, 60, None, 680), border=False)]),
 dict(a=99.2, b=137.0, cards=[dict(crop=('follow', 0, 200, 1080, 300), pos='R', focus=(0.6, 0.4), zoom=[(99.2, 1.0), (117.0, 1.0), (117.4, 1.12), (119.0, 1.12), (119.1, 1.0)])]),
 dict(a=137.0, b=152.5, cards=[dict(crop=(640, 70, 1250, 1080), pos='R', jc=True)]),
 dict(a=152.5, b=156.0, cards=[dict(crop=(640, 70, 1250, 1080), pos='C', zoom=[(152.5, 1.1)])]),
 dict(a=156.0, b=180.5, cards=[dict(crop=(420, 70, 925, 1080), pos='L', jc=True, zoom=[(161.8, 1.0), (162.1, 1.1), (164.2, 1.1), (164.4, 1.0)])]),
 dict(a=180.5, b=185.5, cards=[dict(crop=('center', 0, 600, 70, 1080), pos='R')]),
 dict(a=185.5, b=192.6, cards=[dict(crop=(1170, 70, 1745, 1080), pos='R', jc=True)]),
 dict(a=192.6, b=199.5, cards=[dict(crop=('center', -1, 600, 70, 1080), pos='C')]),
 dict(a=199.5, b=216.5, cards=[dict(crop=(764, 234, 1138, 1080), pos='C', jc=True)]),
 dict(a=216.5, b=272.3, cards=[dict(crop=('face', 0.8, 700, 0.40, 'howto'), pos=('rect', MX, 150, None, 720), key='pres', mask='shot'),
                               dict(crop=('shot',), pos=('rectR', None, 150, None, 720), border=WHITE, key='shot', enter=True)]),
 dict(a=272.3, b=277.8, cards=[dict(crop=('face', 0.8, 700, 0.40, 'howto'), pos=('rectC', None, CARD_TOP, None, CARD_BOT - CARD_TOP), key='pres', mask='shot', zoom=[(272.3, 1.0), (276.6, 1.12)], focus=(0.5, 0.4))]),
 dict(a=277.8, b=298.2, cards=[dict(crop=(640, 70, 1460, 1080), pos='C', jc=True, zoom=[(292.9, 1.0), (293.05, 1.22), (294.3, 1.22), (294.6, 1.0)], focus=(0.5, 0.25))]),
 dict(a=298.2, b=314.2, cards=[dict(crop=(280, 200, 930, 1080), pos='L', jc=True)]),
 dict(a=314.2, b=338.5, cards=[dict(crop=(600, 70, 1235, 1080), pos='L', jc=True, zoom=[(314.2, 1.0), (315.6, 1.0), (315.9, 1.1), (318.0, 1.1), (318.3, 1.0)])]),
 dict(a=338.5, b=400, cards=[dict(crop=('face', 0.75, 880, 0.36, 'close'), pos=('rectR', None, CARD_TOP, None, CARD_BOT - CARD_TOP), key='close', mask='close')]),
]
SHOT_STARTS = [s['a'] for s in SHOTS]

def shot_at(t):
    i = bisect.bisect_right(SHOT_STARTS, t) - 1
    return max(i, 0)

def interp(keys, t, default=1.0):
    if not keys: return default
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6); u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]

# ---------------- per-frame tracking (face + WhatsApp screenshot bounds) ----------------
TRK = json.load(open(f'{S}/build/track.json'))
def _prep_face(recs):
    n = len(recs); t0 = recs[0]['t']
    raw = [r.get('face') for r in recs]
    idx = [i for i in range(n) if raw[i]]
    cx = np.interp(range(n), idx, [raw[i][0] for i in idx]); cy = np.interp(range(n), idx, [raw[i][1] for i in idx])
    # split at hard cuts (big jumps), then smooth inside each piece
    cuts = [0] + [i for i in range(1, n) if abs(cx[i] - cx[i - 1]) > 40 or abs(cy[i] - cy[i - 1]) > 50] + [n]
    ox, oy = cx.copy(), cy.copy()
    for a, b in zip(cuts, cuts[1:]):
        for i in range(a, b):
            lo, hi = max(a, i - 6), min(b, i + 7)
            ox[i] = np.median(cx[lo:hi]) * 0.5 + np.mean(cx[lo:hi]) * 0.5
            oy[i] = np.median(cy[lo:hi]) * 0.5 + np.mean(cy[lo:hi]) * 0.5
    return t0, ox, oy
def _prep_shot(recs):
    n = len(recs); t0 = recs[0]['t']
    b = []; last = None
    for r in recs:
        if r.get('shot'): last = r['shot']
        b.append(last)
    b = [x or next(y for y in b if y) for x in b]
    a = np.array(b, np.float32)
    out = a.copy()
    for i in range(n):
        out[i] = np.median(a[max(0, i - 2):i + 3], axis=0)
    return t0, out
FACE = {k: _prep_face(v) for k, v in TRK.items()}
SHOTB = _prep_shot(TRK['howto'])
def face_at(name, t):
    t0, ox, oy = FACE[name]; i = int(np.clip(round((t - t0) * FPS), 0, len(ox) - 1))
    return ox[i], oy[i]
def shot_bounds(t):
    t0, a = SHOTB; i = int(np.clip(round((t - t0) * FPS), 0, len(a) - 1))
    return a[i]
HLT = json.load(open(f'{S}/build/hltrack.json'))['track']
HL_WIN = [('A', 223.16, 229.32), ('B', 229.5, 238.45), ('C', 244.43, 252.36), ('D', 252.36, 263.9), ('E', 265.9, 269.12), ('F', 269.12, 272.3)]
def hl_at(k, t):
    tr = HLT[k]
    i = min(range(len(tr)), key=lambda j: abs(tr[j][0] - t))
    if abs(tr[i][0] - t) > 0.05: return None
    return tr[i][1], tr[i][2]

def crop_box(card, t):
    c = card['crop']
    if c[0] == 'face':
        _, asp, ch, fy, name = c
        if name == "howto" and 222.38 < t < 223.17: t = 223.25
        cx, cy = face_at(name, t)
        cw = ch * asp
        y0 = min(max(cy - fy * ch, 0), 1080 - ch)
        return (cx - cw / 2, y0, cx + cw / 2, y0 + ch)
    if c[0] == 'shot':
        x0, y0, x1, y1 = shot_bounds(t)
        asp = 0.8; bw, bh = x1 - x0, y1 - y0
        if bw / bh < asp: bw = bh * asp
        else: bh = bw / asp
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        return (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
    if c[0] == 'follow':
        _, run, y0, y1, minw = c
        x0, x1 = smooth_bbox(t, run, minw)
        if run == 1 and len(BB[min(int(t * 2), len(BB) - 1)][1]) < 2:
            x0, x1 = smooth_bbox(t, 0, minw)
        return (x0, y0, x1, y1)
    if c[0] == 'center':
        _, run, w, y0, y1 = c
        rs = BB[min(int(round(t * 2)), len(BB) - 1)][1]
        r = max(rs, key=lambda r: r[1] - r[0]) if run == -1 else bbox_at(t, run)
        cx = (r[0] + r[1]) / 2
        return (cx - w / 2, y0, cx + w / 2, y1)
    return c

def target_rect(card, box):
    bw, bh = box[2] - box[0], box[3] - box[1]
    asp = bw / bh
    pos = card['pos']
    if isinstance(pos, tuple):
        kind, x, y, w, h = pos
        w = int(asp * h)
        if kind == 'rectR': x = W - MX - w
        if kind == 'rectC': x = (W - w) / 2
        return [x, y, w, h]
    h = CARD_BOT - CARD_TOP
    maxw = 1728 if pos == 'C' else 1000
    w = asp * h
    if w > maxw: w = maxw; h = w / asp
    x = (W - w) / 2 if pos == 'C' else MX if pos == 'L' else W - MX - w
    return [x, CARD_TOP, w, h]

# ---------------- card compositing ----------------
def rr_mask(w, h, r, ss=2):
    m = np.zeros((h * ss, w * ss), np.uint8); r *= ss
    cv2.rectangle(m, (r, 0), (w * ss - 1 - r, h * ss - 1), 255, -1)
    cv2.rectangle(m, (0, r), (w * ss - 1, h * ss - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w * ss - 1 - r, r), (r, h * ss - 1 - r), (w * ss - 1 - r, h * ss - 1 - r)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def blend(dst, src_rgb, alpha, x, y):
    h, w = alpha.shape
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0: return
    sa = alpha[y0 - y:y1 - y, x0 - x:x1 - x][..., None]
    ss = src_rgb[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    dst[y0:y1, x0:x1] = (ss * sa + d * (1 - sa)).astype(np.uint8)

def draw_card(canvas, frame, rect, box, zoom=1.0, focus=(0.5, 0.35), border=YEL):
    x, y, w, h = [int(round(v)) for v in rect]
    if w < 20 or h < 20: return None
    bx0, by0, bx1, by1 = box
    bh = by1 - by0
    bcx = (bx0 + bx1) / 2
    cw = w / h * bh                     # crop width matching the rect aspect
    ch = bh
    cw /= zoom; ch /= zoom
    fx = bx0 + (bx1 - bx0) * focus[0]; fy = by0 + bh * focus[1]
    cx = bcx + (fx - bcx) * (1 - 1 / zoom) if zoom > 1 else bcx
    cy = by0 + bh / 2 + (fy - (by0 + bh / 2)) * (1 - 1 / zoom) if zoom > 1 else by0 + bh / 2
    sx0, sy0 = cx - cw / 2, cy - ch / 2
    M = np.float32([[cw / w, 0, sx0], [0, ch / h, sy0]])
    img = cv2.warpAffine(frame, M, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    # shadow
    sm = rr_mask(max(w // 4, 2), max(h // 4, 2), 8)
    sm = cv2.GaussianBlur(sm, (0, 0), 4)
    sm = cv2.resize(sm, (w, h)) * 0.6
    blend(canvas, np.zeros((h, w, 3), np.uint8), sm, x + 10, y + 16)
    m = rr_mask(w, h, 28)
    blend(canvas, img, m, x, y)
    if border:
        inner = np.zeros_like(m); bw = 5
        inner[bw:-bw, bw:-bw] = rr_mask(w - 2 * bw, h - 2 * bw, 24)
        ring = np.clip(m - inner, 0, 1)
        blend(canvas, np.full((h, w, 3), border, np.uint8), ring, x, y)
    # mapping source -> screen for highlights
    return (sx0, sy0, cw / w, ch / h, x, y)

# ---------------- overlay elements ----------------
EL = []   # dict(t0,t1 (out times), im (RGBA np), cx, cy, anim)

def add(src_t0, src_t1, im, cx, cy, anim='pop', out_t=False, delay=0.0):
    t0 = (src_t0 if out_t else s2o(src_t0)) + delay
    t1 = src_t1 if out_t else s2o(src_t1)
    if isinstance(im, Image.Image): im = to_np(im)
    EL.append(dict(t0=t0, t1=t1, im=im, cx=cx, cy=cy, anim=anim))

def ease_out_back(u):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

def el_state(e, T):
    if T < e['t0'] or T > e['t1'] + 0.25: return None
    u_in = (T - e['t0']) / 0.3
    u_out = (T - e['t1']) / 0.22
    a, s, dx, dy = 1.0, 1.0, 0, 0
    if u_in < 1:
        a = min(1, u_in * 2)
        if e['anim'] == 'pop': s = 0.55 + 0.45 * ease_out_back(max(u_in, 0))
        elif e['anim'] == 'slideL': dx = -120 * (1 - ease_out_back(u_in))
        elif e['anim'] == 'slideR': dx = 120 * (1 - ease_out_back(u_in))
        elif e['anim'] == 'slideU': dy = 80 * (1 - ease_out_back(u_in))
        elif e['anim'] == 'fade': pass
    if e['anim'] == 'bob':
        if u_in < 1: s = 0.55 + 0.45 * ease_out_back(max(u_in, 0))
        dy = 7 * math.sin(T * 3.2); dx = 4 * math.sin(T * 1.7)
    if e['anim'] == 'shake' and u_in < 2:
        dx = 14 * math.sin(T * 70) * max(0, 1 - u_in / 2); s = 0.6 + 0.4 * ease_out_back(min(u_in, 1))
    if u_out > 0:
        a *= max(0, 1 - u_out); s *= 1 - 0.1 * min(u_out, 1)
    return a, s, dx, dy

def draw_el(canvas, im, cx, cy, a=1.0, s=1.0):
    if s != 1.0:
        nw, nh = max(int(im.shape[1] * s), 2), max(int(im.shape[0] * s), 2)
        im = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_LINEAR)
    h, w = im.shape[:2]
    x, y = int(cx - w / 2), int(cy - h / 2)
    blend(canvas, im[..., :3], im[..., 3].astype(np.float32) / 255 * a, x, y)

# ----- build all graphics -----
CLX = (MX + (W - MX - int(0.75 * (CARD_BOT - CARD_TOP)))) // 2   # centre of free area left of the closing card
RX = 1435   # centre of right-hand free area (card on the left)
LX = 520    # centre of left-hand free area (card on the right)

def build_elements():
    # skit
    add(wt('slow', 10.5), wt('god', 20), text_im('Loading…', 64), RX, 560, 'fade')
    add(wt('loading', 17.5), wt('god', 20), text_im('Why so slow?!', 56, CREAM, 700), RX, 650, 'shake')
    add(wt('run', 31), 35.3, popup_0mb(), RX, 430, 'shake')
    for i, (w_, near, s) in enumerate([('assignment', 42, 'Assignment to submit'), ('message', 44, 'Messages to reply'), ('electric', 48, 'Electric bill unpaid')]):
        add(wt(w_, near), 50.8, check_row(s), RX, 300 + i * 140, 'slideR')
    add(wt('simpler', 57.5), 63.4, lines_im(['Is there a', 'simpler way?'], 84), 300, 440, 'pop')
    # founder
    add(wt('name', 68.0), 75.4, lower_third(), 960 + 40, 685, 'slideL')
    add(75.5, 78.3, lines_im(['Mobile Top-Up', '+ Bill Payment'], 120, align='center'), 960, 420, 'pop')
    add(78.4, 88.5, lines_im(['Mobile Top-Up', '+ Bill Payment'], 80), LX, 230, 'slideL')
    for i, (w_, near) in enumerate([('easier', 80.5), ('convenient', 82), ('affordable', 83.3), ('students', 85.5)]):
        add(wt(w_, near), 88.5, pill_im(['Easier', 'Convenient', 'Affordable', 'Students & busy people'][i], 46), LX, 420 + i * 105, 'pop')
    # logo tagline
    add(93.9, 99.0, text_im('Your bills, your top-up, made easy.', 54), 960, 820, 'slideU')
    # busy life
    add(wt('busy', 101.5), 119.3, lines_im(['Student life', 'is busy'], 76), LX, 230, 'slideL')
    for i, (w_, near, s) in enumerate([('classes', 107.5, 'Classes'), ('assignments', 108.8, 'Assignments'), ('expenses', 110.8, 'Daily expenses')]):
        add(wt(w_, near), 119.3, pill_im(s, 46), LX, 410 + i * 105, 'pop')
    add(wt('stressful', 117.0), 119.3, pill_im('Stressful!', 52, WHITE, PINK, 800), LX, 740, 'shake')
    add(wt('without', 121.5), 125.2, lines_im(['Without leaving', 'your home'], 76), LX, 400, 'pop')
    for i, (w_, near, s) in enumerate([('travelling', 125.6, 'No travelling'), ('queues', 127.5, 'No queues'), ('cash', 129.5, 'No cash')]):
        add(wt(w_, near), 135.8, x_row(s), LX - 60, 230 + i * 130, 'slideL')
    add(wt('whatsapp', 133.5), 135.8, pill_im('Just your phone + WhatsApp', 42), LX, 660, 'pop')
    # values
    for i, (w_, near, s) in enumerate([('friendly', 141.5, 'Friendly service'), ('transparent', 142.9, 'Transparent pricing'), ('convenient', 144.6, 'Convenient payments')]):
        add(wt(w_, near), 152.4, pill_im(s, 48), LX, 300 + i * 120, 'pop')
    add(wt('time', 149.5), 152.4, text_im('Your time & money matter', 46, CREAM, 700), LX, 680, 'fade')
    add(wt('service', 153.5), 156.0, lines_im(['Our', 'services'], 80), 420, 420, 'slideL')
    # top-up
    add(wt('ringgit', 162.8) - 0.1, 180.4, price_card('Top-Up from', 'RM5'), RX, 330, 'pop')
    tel = [('saracom', 168.7, (1228, 675, 1412, 748), (RX - 200, 610)), ('digi', 170.8, None, None),
           ('mobile', 171.9, (1422, 675, 1568, 748), (RX + 175, 610)), ('toontalk', 173.0, (1578, 675, 1697, 748), (RX - 230, 750)),
           ('uni5', 174.9, (1281, 763, 1470, 840), (RX + 10, 750)), ('yes', 177.4, (1488, 763, 1643, 840), (RX + 245, 750))]
    for w_, near, box, pos in tel:
        if box is None: continue
        add(wt(w_, near), 180.4, logo_tile(175, box, 92), pos[0], pos[1], 'pop')
    # bills
    add(wt('bill', 182.6), 191.6, price_card('Bill Payments from', 'RM10', 760), LX, 280, 'pop')
    for i, (w_, near, s, p) in enumerate([('tmb', 184.8, 'TNB', (LX - 230, 560)), ('innovative', 186.5, 'Indah Water', (LX + 40, 560)), ('innovative', 186.9, 'Internet', (LX - 150, 670)), ('innovative', 187.3, 'Phone', (LX + 120, 670))]):
        add(wt(w_, near) + (0.0 if i < 2 else 0.25 * i), 191.6, pill_im(s, 42), p[0], p[1], 'pop')
    # payments
    pay = [('qrp', 196.5, (300, 395, 540, 650), True, (330, 250)), ('qrp', 197.0, (75, 735, 355, 1015), False, (330, 560)),
           ('touch', 203.0, (540, 225, 765, 448), False, (560, 385)),
           ('settle', 205.0, (1055, 22, 1525, 232), False, (1400, 210)), ('grab', 206.0, (1145, 262, 1875, 448), True, (1440, 380)),
           ('shopee', 207.3, (1232, 465, 1570, 802), False, (1330, 560)), ('boost', 209.0, (1550, 763, 1848, 1062), False, (1600, 560))]
    for w_, near, box, bf, pos in pay:
        add(wt(w_, near), 215.8, logo_tile(214, box, 120 if box[2] - box[0] < 400 else 92, bf), pos[0], pos[1], 'pop')
    add(wt('qrp', 196.5), 215.8, text_im('DuitNow QR', 36, CREAM, 700), 330, 362, 'fade')
    # how it works
    add(wt('show', 219.5), 222.9, lines_im(['How it', 'works'], 84, align='center'), 960, 470, 'pop')
    st = [(223.0, 0), (wt('confirm', 243.5), 1), (wt('process', 252.5), 2), (wt('confirmation', 268.5), 3)]
    for i, (t0, k) in enumerate(st):
        t1 = st[i + 1][0] if i < 3 else 272.2
        add(t0, t1, stepper_im(k), 960, MY + 36, 'fade' if i else 'slideU')
    mid = 960
    side = [(wt('first', 223.2), 229.6, ['Tell us the', 'service you need']),
            (wt('mobile', 231.0), 238.5, ['Mobile no.', 'Telco', 'Amount']),
            (wt('bill', 239.5), 242.2, ['Your bill', 'details']),
            (wt('confirm', 243.5), 249.6, ['Confirm', '& pay']),
            (wt('process', 252.5), 254.9, ['We process', 'it']),
            (wt('carefully', 256.0), 264.9, ['Checked', 'carefully']),
            (265.9, 269.0, ['Transaction', 'successful']),
            (wt('confirmation', 268.5), 272.2, ['Receipt via', 'WhatsApp'])]
    for t0, t1, ls in side:
        add(t0, t1, lines_im(ls, 60, align='center'), mid, 470, 'pop')
    for i, (w_, near, s) in enumerate([('simple', 273.0, 'Simple'), ('common', 274.0, 'Convenient'), ('free', 275.5, 'Hassle-free')]):
        add(wt(w_, near), 276.7, text_im(s, 70), [330, 1590, 330][i], [330, 330, 560][i], 'pop')
    # promo intro
    add(wt('affordable', 280.0), 284.9, pill_im('Affordable', 46), LX - 60, 380, 'pop')
    add(wt('common', 282.3), 284.9, pill_im('Convenient', 46), W - LX + 60, 380, 'pop')
    add(wt('five', 289.5), 294.5, lines_im(['Top-Up', 'from RM5'], 72, align='center'), 330, 420, 'pop')
    add(wt('10', 292.5), 294.5, lines_im(['Bills', 'from RM10'], 72, align='center'), W - 330, 420, 'pop')
    add(wt('wait', 293.3), 296.5, pill_im('But wait…', 58, WHITE, PINK, 800), 960, 150, 'shake')
    # promo
    add(wt('one', 299.0), 314.1, off_card('RM1 OFF', 'Top-Up'), 1380, 300, 'pop')
    add(wt('three', 303.2), 314.1, off_card('RM3 OFF', 'Bill Payment'), 1380, 580, 'pop')
    add(wt('december', 307.0), 314.1, pill_im('December Promo', 44, WHITE, PINK, 800), 1380, 130, 'pop')
    add(wt('save', 312.4), 314.1, text_im('Save with Bunbee.co', 50, CREAM, 700), 1380, 790, 'fade')
    add(wt('winter', 318.5), 335.1, pill_im('First 10 customers only', 46, WHITE, PINK, 800), 1290, 420, 'pop')
    add(wt('winter', 318.5) + 0.5, 335.1, pill_im('Service charge RM0.00', 46), 1290, 530, 'pop')
    add(wt('1st', 320.0), 335.1, text_im('1 – 12 Dec 2026', 104), 1290, 250, 'pop')
    add(wt('whatsapp', 329.5), 335.1, pill_im('WhatsApp 011-7524 1819', 46, WHITE, (37, 170, 86), 800), 1290, 670, 'slideU')
    add(wt('terms', 334.2), 336.7, text_im('Terms & conditions apply.', 44, CREAM, 600), 1290, 800, 'fade')
    # bee sticker covering the tablet / chest area in the promo shot
    add(300.6, 308.0, bee_im(330), 215, 745, 'bob', out_t=True)
    # closing: title left, single presenter card right, then socials after the last line
    t_end = BODY_LEN + HOLD
    add(wt('trust', 339.8), t_end, lines_im(['Thank you', 'for your trust'], 88, align='center'), CLX, 205, 'pop', out_t=False)
    EL[-1]['t1'] = t_end
    t_soc = s2o(wt('business', 351.8, end=True)) + 0.15
    # customer feedback (customer messages only) under the title, until the social list comes in
    fa, fb = feedback_card(f'{S}/fb/fbA.png'), feedback_card(f'{S}/fb/fbB.png')
    add(wt('satisfaction', 339.9), t_soc - 0.1, pill_im('Customer feedback', 34, DARK, YEL, 700), CLX, 352, 'pop', delay=0.0)
    EL[-1]['t1'] = t_soc - 0.1
    y = 392
    for k, (im, w_, near) in enumerate([(fa, 'satisfaction', 339.9), (fb, 'successful', 343.8)]):
        add(wt(w_, near) + 0.2, 0, im, CLX, y + im.height / 2 - 26, 'slideL')
        EL[-1]['t1'] = t_soc - 0.1
        y += im.height - 52 + 12
    add(t_soc, t_end, text_im('Follow Bunbee.co', 58, CREAM, 800), CLX, 420, 'slideU', out_t=True)
    for i, (kind, label) in enumerate([('ig', 'Instagram — bunbee.co'), ('tt', 'TikTok — bunbee.co'), ('fb', 'Facebook — bunbeedotco')]):
        add(t_soc + 0.35 + 0.3 * i, t_end, social_row(kind, label), CLX, 530 + i * 104, 'slideL', out_t=True)

def end_card(canvas, u):
    # u: seconds into end card
    pass

def depink(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, sat = hsv[..., 0], hsv[..., 1]
    purple = ((h >= 115) & (h < 158)).astype(np.float32)
    pink = ((h >= 158) | (h <= 3)).astype(np.float32)
    m = cv2.GaussianBlur(np.clip(purple + pink, 0, 1), (0, 0), 2)
    w_p = cv2.GaussianBlur(purple, (0, 0), 2)
    nh = np.where(m > 0.01, 18.0, h)
    nsat = sat * (1 - 0.75 * w_p) * (1 - 0.35 * (m - w_p).clip(0, 1))
    hsv[..., 0] = np.where(m > 0.5, nh, h); hsv[..., 1] = sat * (1 - m) + nsat * m
    return cv2.cvtColor(hsv.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)

def draw_hl(canvas, p0, p1, a):
    x0, y0 = int(round(p0[0])), int(round(p0[1])); x1, y1 = int(round(p1[0])), int(round(p1[1]))
    w, h = x1 - x0, y1 - y0
    if w < 12 or h < 12 or a <= 0: return
    r = min(14, h // 3)
    m = rr_mask(w, h, r)
    inner = np.zeros_like(m); bw = 5
    inner[bw:-bw, bw:-bw] = rr_mask(w - 2 * bw, h - 2 * bw, max(r - bw, 2))
    ring = np.clip(m - inner, 0, 1)
    blend(canvas, np.full((h, w, 3), YEL, np.uint8), inner * 0.13 * a, x0, y0)
    blend(canvas, np.full((h, w, 3), YEL, np.uint8), ring * a, x0, y0)

def _logo_mask():
    cap = cv2.VideoCapture(SRC); cap.set(cv2.CAP_PROP_POS_MSEC, 340000); ok, fr = cap.read(); cap.release()
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)[0:215, 0:648]
    m = (g > 14).astype(np.uint8) * 255
    return cv2.dilate(m, np.ones((7, 7), np.uint8))

def main():
    global LOGO_MASK, PRES_FILL, LOGO_FEATHER
    LOGO_MASK = _logo_mask()
    LOGO_FEATHER = cv2.GaussianBlur(cv2.dilate(LOGO_MASK, np.ones((9, 9), np.uint8)).astype(np.float32) / 255, (0, 0), 3)
    _raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '223.25', '-i', SRC, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    PRES_FILL = np.frombuffer(_raw, np.uint8).reshape(1080, 1920, 3).copy(); PRES_FILL[0:215, 0:648] = 0
    build_elements()
    cues = build_cues()
    subs = [(c['s'], c['e'], sub_im(c['text'])) for c in cues]
    bg = make_bg()
    bug = to_np(keyed_logo(92))
    spin = []
    for k in range(12):
        im = Image.new('RGBA', (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for j in range(12):
            a = math.radians((j + k) * 30)
            al = int(40 + 215 * j / 11)
            d.line((150 + 60 * math.cos(a), 150 + 60 * math.sin(a), 150 + 120 * math.cos(a), 150 + 120 * math.sin(a)), fill=(255, 210, 63, al), width=18)
        spin.append(to_np(im))
    spin_t0, spin_t1 = s2o(wt('slow', 10.5)), s2o(wt('god', 20))
    # end card assets
    qr = Image.open(f'{S}/qr.png').crop((96, 160, 645, 740)).convert('RGBA')
    qr = qr.resize((int(qr.width * 1.12), int(qr.height * 1.12)), Image.LANCZOS)
    logo_big = src_crop(98.0, (656, 100, 1264, 800)).convert('RGBA')
    logo_big = logo_big.resize((int(logo_big.width * 0.95), int(logo_big.height * 0.95)), Image.LANCZOS)
    m = Image.new('L', logo_big.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, logo_big.width - 1, logo_big.height - 1), 30, fill=255)
    logo_big.putalpha(m)
    endc = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    endc.alpha_composite(shadowed(logo_big), (MX + 40, 70))
    endc.alpha_composite(shadowed(qr), (W - MX - qr.width - 70, (H - qr.height) // 2 - 40))
    t1 = text_im('Scan to WhatsApp us', 56); endc.alpha_composite(t1, (W - MX - qr.width // 2 - 70 - t1.width // 2, (H + qr.height) // 2 - 10))
    t2 = text_im('011-7524 1819', 48, CREAM, 700); endc.alpha_composite(t2, (MX + 40 + logo_big.width // 2 - t2.width // 2, 70 + logo_big.height + 40))
    endc = to_np(endc)

    nframes = int(TOTAL * FPS)
    frames_to_do = range(nframes)
    if ONLY:
        frames_to_do = [int(t * FPS) for t in ONLY]
    if 'range' in ARGS:
        ra, rb = [float(x) for x in ARGS['range'].split(',')]
        frames_to_do = range(int(ra * FPS), int(rb * FPS))
    ow, oh = int(W * SCALE), int(H * SCALE)
    if ONLY:
        enc = None
    else:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{ow}x{oh}', '-r', str(FPS), '-i', '-',
                                '-c:v', 'libx264', '-preset', ARGS.get('preset', 'medium'), '-crf', ARGS.get('crf', '18') if SCALE == 1 else '24', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(SRC)
    cur_idx, cur_frame = -1, None
    frozen = None
    rects = {}
    prev_seg_i = None
    for fi in frames_to_do:
        T = fi / FPS
        canvas = bg.copy()
        if T < BODY_LEN + HOLD:
            hold_u = 0.0
            if T < BODY_LEN:
                st, seg = o2s(T)
            else:
                seg = SEGS[-1]; st = seg['src_out'] - 2.0 / FPS; hold_u = (T - BODY_LEN) / HOLD
            seg_i = SEGS.index(seg)
            vt = st
            if 276.0 <= st < 277.8: vt = 275.9
            want = int(round(vt * FPS))
            if ONLY or want < cur_idx:
                cap.set(cv2.CAP_PROP_POS_FRAMES, want); cur_idx = want - 1
            while cur_idx < want:
                ok, fr = cap.read(); cur_idx += 1
                if not ok: break
                cur_frame = fr
            frame = cv2.cvtColor(cur_frame, cv2.COLOR_BGR2RGB)
            shot = SHOTS[shot_at(st)]
            if 343.2 <= st < 348.65:
                # old logo overlaps the hijab here: rebuild it by mirroring the other side of the head
                frame = frame.copy(); fcx = face_at('close', st)[0]
                xs = (2 * fcx - np.arange(648)).astype(int)
                ok_ = (xs >= 0) & (xs < 1920)
                mir = np.zeros((215, 648, 3), np.uint8); mir[:, ok_] = frame[0:215, xs[ok_]]
                fm = LOGO_FEATHER[..., None]
                frame[0:215, 0:648] = (mir * fm + frame[0:215, 0:648] * (1 - fm)).astype(np.uint8)
                # soften the seam under the patch: blend rows 195-240 towards a vertical blur
                band = frame[180:250, 0:700].astype(np.float32); bl = cv2.GaussianBlur(band, (1, 0), sigmaX=0.1, sigmaY=9)
                wv = np.clip(1 - np.abs(np.arange(180, 250) - 212) / 30, 0, 1)[:, None, None] * (np.arange(700) < 660)[None, :, None]
                frame[180:250, 0:700] = (bl * wv + band * (1 - wv)).astype(np.uint8)
            elif 64 <= st < 93.3 or 137 <= st:
                frame = frame.copy(); frame[0:215, 0:648] = 0
            if 326.0 <= st < 336.8:
                # tablet screen throws a pink/purple cast on the sweater: neutralise it below the face
                frame = frame.copy(); frame[450:1080, 560:1280] = depink(frame[450:1080, 560:1280])
            if not (93.3 <= st < 99.3 or 216.5 <= st < 272.3 or st >= 338.5):
                draw_el(canvas, bug, W - MX - bug.shape[1] / 2, MY + bug.shape[0] / 2 - 6, 0.92)
            jc_flag = seg_i % 2 == 1
            maps = {}
            for ci, card in enumerate(shot['cards']):
                box = crop_box(card, st)
                tr = target_rect(card, box)
                key = card.get('key', ci)
                if key in rects and not ONLY:
                    cr = rects[key]
                    cr = [c + (t - c) * 0.28 for c, t in zip(cr, tr)]
                elif card.get('enter') and not ONLY:
                    cr = [tr[0] + 420, tr[1], tr[2], tr[3]]
                else:
                    cr = tr
                rects[key] = cr
                z = interp(card.get('zoom'), st)
                if card.get('jc') and jc_flag: z *= 1.07
                if hold_u: z *= 1 + 0.035 * hold_u
                fsrc = frame
                mk = card.get('mask')
                if mk == 'shot':
                    if 222.38 < st < 223.17:
                        fsrc = PRES_FILL
                    fsrc = fsrc.copy(); fsrc[:, max(0, int(shot_bounds(st)[0]) - 4):] = 0
                elif mk == 'close' and st < 343.3:
                    fsrc = frame.copy(); fsrc[:, :650] = 0
                elif card['crop'][0] == 'shot':
                    x0, y0, x1, y1 = [int(v) for v in shot_bounds(st)]
                    fsrc = np.zeros_like(frame); fsrc[y0:y1, x0:x1] = frame[y0:y1, x0:x1]
                mp = draw_card(canvas, fsrc, cr, box, z, card.get('focus', (0.5, 0.3)), card.get('border', YEL))
                maps[key] = (mp, cr)
            for k in list(rects):
                if k not in [c.get('key', i) for i, c in enumerate(shot['cards'])]: del rects[k]
            # highlights: tracked per frame on the screenshot, mapped through the same transform as the card
            if 'shot' in maps and maps['shot'][0]:
                (sx0, sy0, kx, ky, x, y), cr = maps['shot']
                bx0, by0, bx1, by1 = shot_bounds(st)
                for k, h0, h1 in HL_WIN:
                    if not (h0 <= st < h1): continue
                    r = hl_at(k, st)
                    if not r or r[0] < 0.7: continue
                    a_ = min(1, (st - h0) / 0.2, (h1 - st) / 0.15)
                    hx0, hy0, hx1, hy1 = r[1]
                    hx0, hx1 = max(hx0 - 6, bx0 + 4), min(hx1 + 6, bx1 - 4)
                    hy0, hy1 = max(hy0 - 6, by0 + 95), min(hy1 + 6, by1 - 60)
                    if hy1 - hy0 < 30: continue
                    p0 = (x + (hx0 - sx0) / kx, y + (hy0 - sy0) / ky)
                    p1 = (x + (hx1 - sx0) / kx, y + (hy1 - sy0) / ky)
                    p0 = (max(p0[0], cr[0] + 8), max(p0[1], cr[1] + 8)); p1 = (min(p1[0], cr[0] + cr[2] - 8), min(p1[1], cr[1] + cr[3] - 8))
                    draw_hl(canvas, p0, p1, a_)
            # spinner
            if spin_t0 <= T <= spin_t1 + 0.2:
                a = min(1, (T - spin_t0) / 0.2) * (1 - max(0, (T - spin_t1) / 0.2))
                draw_el(canvas, spin[int(T * 14) % 12], RX, 340, a)
        else:
            u = T - BODY_LEN - HOLD
            a = min(1, u / 0.4) * (1 - max(0, (u - (END_CARD - 0.5)) / 0.5))
            draw_el(canvas, endc, W / 2, H / 2, a)
        for e in EL:
            stt = el_state(e, T)
            if stt:
                a, s, dx, dy = stt
                draw_el(canvas, e['im'], e['cx'] + dx, e['cy'] + dy, a, s)
        for s0, s1, im in subs:
            if s0 <= T <= s1:
                a = min(1, (T - s0) / 0.1, (s1 - T) / 0.1)
                draw_el(canvas, im, W / 2, H - MY - im.shape[0] / 2 - 6, a)
                break
        if SCALE != 1:
            canvas = cv2.resize(canvas, (ow, oh), interpolation=cv2.INTER_AREA)
        if ONLY:
            Image.fromarray(canvas).save(f'{S}/build/qa/f_{T:07.2f}.jpg', quality=85)
        else:
            enc.stdin.write(canvas.tobytes())
            if fi % 300 == 0: print(f'{T:6.1f}s / {TOTAL:.1f}', flush=True)
    if enc:
        enc.stdin.close(); enc.wait()
    print('done')

if __name__ == '__main__':
    main()
