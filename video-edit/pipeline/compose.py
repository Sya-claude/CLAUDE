"""Re-lay out a base frame according to layout.py (keyer + clean plate + affine per layer)."""
import numpy as np
import cv2
import layout
from keyer import matte, plate

_masks = {}
_logo = {}


def logo(w, h):
    """corner logo (premultiplied rgb, alpha) at output scale -- always re-applied on top, as in the source"""
    if (w, h) not in _logo:
        import os
        from timeline import WORK
        im = cv2.cvtColor(cv2.imread(os.path.join(WORK, "logo_rgba.png"), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
        q = w / 1920.0
        im = cv2.resize(im, (int(round(im.shape[1] * q)), int(round(im.shape[0] * q))), interpolation=cv2.INTER_AREA)
        a = im[..., 3:4].astype(np.float32) / 255
        _logo[(w, h)] = (im[..., :3].astype(np.float32) * a, a)
    return _logo[(w, h)]


def region_mask(regions, w, h):
    key = (tuple(regions) if regions else None, w, h)
    if key not in _masks:
        q = w / 1920.0
        m = np.zeros((h, w), np.float32)
        if regions is None:
            m[:] = 1
        else:
            for x0, y0, x1, y1 in regions:
                m[int(y0 * q):int(np.ceil(y1 * q)), int(x0 * q):int(np.ceil(x1 * q))] = 1
            m = cv2.GaussianBlur(m, (0, 0), 2.0 * q + 0.5)    # feather region seams a touch
            m = np.maximum(m, 0)
        _masks[key] = m
    return _masks[key]


def compose(fr, t):
    """fr: HxWx3 uint8 (RGB) base frame at original time t. Returns the re-laid-out frame."""
    xfs = layout.transforms(t)
    if xfs is None:
        return fr
    h, w = fr.shape[:2]
    q = w / 1920.0
    if all(L.regions is None and abs(s - 1) < 1e-4 and abs(tx) < 0.05 and abs(ty) < 0.05 for L, (s, tx, ty) in xfs):
        return fr
    a = matte(fr)
    lr, la = logo(w, h)                       # the corner logo is re-applied on top: never carry a (moved) copy
    lh, lw = la.shape[:2]
    a[:lh, :lw] *= 1 - np.clip(cv2.dilate(la[..., 0], np.ones((5, 5), np.uint8)) * 3, 0, 1)
    out = plate(w, h).astype(np.float32)
    frf = fr.astype(np.float32)
    for L, (s, tx, ty) in xfs:
        al = a * region_mask(L.regions, w, h)
        if L.solid:
            al = np.maximum(al, region_mask(L.solid, w, h))
        rgba = np.dstack([frf * al[..., None], al])            # premultiplied
        if abs(s - 1) > 1e-4 or abs(tx) > 0.05 or abs(ty) > 0.05:
            M = np.float32([[s, 0, tx * q], [0, s, ty * q]])
            rgba = cv2.warpAffine(rgba, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                  borderValue=0)
        out = out * (1 - rgba[..., 3:4]) + rgba[..., :3]
    out[:lh, :lw] = out[:lh, :lw] * (1 - la) + lr
    return np.clip(out, 0, 255).astype(np.uint8)
