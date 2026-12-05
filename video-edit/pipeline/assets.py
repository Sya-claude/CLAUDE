"""Cut reusable assets out of the source video (full resolution).

- e-wallet logos (keyed off the pink background with the difference keyer)
- telco / utility logo tiles from the baked posters (rectangular crops)
- WhatsApp QR card, Bunbee logo-reveal card (for the end card)
outputs: $WORK/assets/*.png (RGBA)
"""
import os, subprocess
import numpy as np
import cv2
from timeline import SRC, WORK
from keyer import matte

OUT = os.path.join(WORK, "assets")
os.makedirs(OUT, exist_ok=True)

# name: (src time, box x0,y0,x1,y1 in source px, mode)  mode: key = keyed cut-out, rect = rounded rect crop
ASSETS = {
    "ew_setel": (210.6, (1057, 22, 1522, 232), "key"),
    "ew_grabpay": (210.6, (1147, 262, 1878, 450), "key"),
    "ew_shopeepay": (210.6, (1232, 466, 1569, 801), "rect"),
    "ew_boost": (210.6, (1552, 765, 1848, 1060), "rect"),
    "ew_tng": (210.6, (544, 226, 761, 446), "key"),
    "ew_duitnow": (210.6, (253, 395, 542, 707), "key"),
    "ew_mae": (210.6, (73, 733, 356, 1015), "key"),
    "tc_celcomdigi": (170, (1227, 675, 1418, 747), "rect"),
    "tc_umobile": (170, (1422, 675, 1568, 747), "rect"),
    "tc_tunetalk": (170, (1578, 675, 1695, 747), "rect"),
    "tc_unifi": (170, (1282, 765, 1470, 840), "rect"),
    "tc_yes": (170, (1490, 765, 1643, 840), "rect"),
    "ut_tnb": (189, (355, 817, 597, 900), "rect"),
    "ut_indahwater": (189, (612, 817, 852, 900), "rect"),
    "qr_card": (325, (1227, 78, 1823, 750), "rect"),
    "logo_card": (96.2, (672, 90, 1248, 830), "rect"),
}


def grab(t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", SRC, "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)


def rounded_alpha(w, h, r):
    a = np.zeros((h, w), np.uint8)
    cv2.rectangle(a, (r, 0), (w - 1 - r, h - 1), 255, -1)
    cv2.rectangle(a, (0, r), (w - 1, h - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)):
        cv2.circle(a, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return a


def main():
    cache = {}
    for name, (t, (x0, y0, x1, y1), mode) in ASSETS.items():
        if t not in cache:
            fr = grab(t)
            cache[t] = (fr, matte(fr))
        fr, al = cache[t]
        rgb = fr[y0:y1, x0:x1]
        if mode == "key":
            a = (al[y0:y1, x0:x1] * 255).astype(np.uint8)
        else:
            a = rounded_alpha(x1 - x0, y1 - y0, max(4, min(x1 - x0, y1 - y0) // 10))
        img = np.dstack([rgb, a])
        cv2.imwrite(os.path.join(OUT, name + ".png"), cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA))
    print("wrote", len(ASSETS), "assets to", OUT)


if __name__ == "__main__":
    main()
