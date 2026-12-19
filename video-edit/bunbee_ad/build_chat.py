"""Turn the WhatsApp screen recording into one edited, scrollable chat image.

usage: python3 build_chat.py <frames_dir> <offsets.npy> <out_dir>
  frames_dir   recording frames at 24 fps (f001.png ...), 1280x2772
  offsets.npy  per-frame scroll offset (content y shift), from tracking
Writes chat_doc.png (chat body), chat_header.png, chat_input.png.

Edits (all in chat-image coordinates):
  * customer phone number, contact name/avatar, DuitNow QR + account holder name: pixelated + blurred
  * the customer's forwarded bank receipt is removed and replaced by a drawn card that is
    clearly labelled as a sample ("Contoh resit"); it is not a bank document
"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FR, OFF, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)

TOP, BOT = 300, 2580          # chat area inside a frame
fs = sorted(glob.glob(os.path.join(FR, "*.png")))
off = np.load(OFF)
mn = off.min()
Hd = int(off.max() - mn) + BOT
vel = [abs(off[min(i + 1, len(off) - 1)] - off[max(i - 1, 0)]) for i in range(len(off))]
doc = Image.new("RGB", (1280, Hd), "black")
for i in sorted(range(len(fs)), key=lambda i: -vel[i]):          # sharpest frames last
    doc.paste(Image.open(fs[i]).convert("RGB").crop((0, TOP, 1280, BOT)), (0, int(off[i] - mn) + TOP))
doc = doc.crop((0, TOP, 1280, Hd))


def repaint_from_one_frame(y0, y1):
    """re-fill a band from the single sharpest frame that shows all of it (removes stitch seams)."""
    best = None
    for i, f in enumerate(fs):
        top = int(off[i] - mn)                     # doc y of frame row TOP
        if top <= y0 and top + (BOT - TOP) >= y1 and (best is None or vel[i] < vel[best]):
            best = i
    if best is None:
        return
    top = int(off[best] - mn)
    band = Image.open(fs[best]).convert("RGB").crop((0, TOP + y0 - top, 1280, TOP + y1 - top))
    doc.paste(band, (0, y0))


repaint_from_one_frame(2760, 3860)                 # QR card


def hide(im, box, k=28):
    reg = im.crop(box)
    small = reg.resize((max(1, reg.width // k), max(1, reg.height // k)), Image.BILINEAR)
    reg = small.resize(reg.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(14))
    im.paste(reg, box[:2])


hide(doc, (175, 2048, 472, 2132))          # customer phone number
hide(doc, (400, 2945, 1130, 3765))         # DuitNow QR + account holder name

# ---- sample receipt replacing the forwarded bank receipt
FD = "/usr/share/fonts/opentype/inter/"
f_lbl = ImageFont.truetype(FD + "Inter-SemiBold.otf", 30)
f_ok = ImageFont.truetype(FD + "Inter-SemiBold.otf", 34)
f_amt = ImageFont.truetype(FD + "InterDisplay-Bold.otf", 88)
f_row = ImageFont.truetype(FD + "Inter-Regular.otf", 28)
f_rowb = ImageFont.truetype(FD + "Inter-SemiBold.otf", 28)
f_note = ImageFont.truetype(FD + "Inter-Medium.otf", 24)
f_time = ImageFont.truetype(FD + "Inter-Regular.otf", 26)

x0, y0, x1, y1 = 40, 3975, 600, 5228
bg = doc.crop((x0 - 30, y0, x0 - 5, y1)).resize((x1 - x0, y1 - y0))   # wallpaper strip to the left
doc.paste(bg.filter(ImageFilter.GaussianBlur(20)), (x0, y0))
d = ImageDraw.Draw(doc)
bx0, by0, bx1, by1 = x0 + 14, y0 + 20, x1 - 10, y1 - 10
d.rounded_rectangle((bx0, by0, bx1, by1), 26, fill=(32, 44, 51))              # incoming bubble
cx0, cy0, cx1, cy1 = bx0 + 14, by0 + 14, bx1 - 14, by1 - 64
d.rounded_rectangle((cx0, cy0, cx1, cy1), 18, fill=(255, 255, 255))
mid = (cx0 + cx1) / 2
# label: sample only
lw = f_lbl.getlength("CONTOH RESIT") + 48
d.rounded_rectangle((mid - lw / 2, cy0 + 40, mid + lw / 2, cy0 + 96), 28, fill=(255, 95, 162))
d.text((mid, cy0 + 68), "CONTOH RESIT", font=f_lbl, fill=(255, 255, 255), anchor="mm")
# success tick
ty = cy0 + 380
d.ellipse((mid - 62, ty - 62, mid + 62, ty + 62), fill=(40, 170, 110))
d.line((mid - 30, ty + 2, mid - 8, ty + 26, mid + 34, ty - 24), fill=(255, 255, 255), width=14, joint="curve")
d.text((mid, ty + 110), "Bayaran berjaya", font=f_ok, fill=(30, 30, 36), anchor="mm")
d.text((mid, ty + 200), "Jumlah", font=f_row, fill=(120, 120, 130), anchor="mm")
d.text((mid, ty + 285), "RM10.00", font=f_amt, fill=(20, 20, 26), anchor="mm")
ry = ty + 380
d.line((cx0 + 34, ry, cx1 - 34, ry), fill=(225, 225, 232), width=2)
for k, (a, b) in enumerate([("Kaedah", "DuitNow QR"), ("Untuk", "Top-up Yes")]):
    yy = ry + 50 + k * 60
    d.text((cx0 + 34, yy), a, font=f_row, fill=(120, 120, 130), anchor="lm")
    d.text((cx1 - 34, yy), b, font=f_rowb, fill=(30, 30, 36), anchor="rm")
d.text((mid, cy1 - 50), "Untuk ilustrasi sahaja", font=f_note, fill=(160, 160, 170), anchor="mm")
d.text((bx1 - 24, by1 - 30), "21:00", font=f_time, fill=(170, 185, 192), anchor="rm")

doc.save(os.path.join(OUT, "chat_doc.png"))

# ---- fixed header (contact name + avatar hidden) and input bar
first = Image.open(fs[-1]).convert("RGB")
head = first.crop((0, 120, 1280, TOP + 40))
hide(head, (120, 20, 620, head.height - 10), 20)
head.save(os.path.join(OUT, "chat_header.png"))
first.crop((0, 2560, 1280, 2772)).save(os.path.join(OUT, "chat_input.png"))
print("chat_doc", doc.size)
