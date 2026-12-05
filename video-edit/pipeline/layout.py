"""Per-shot layout of the source footage (left / centre / right, zoom, dropped baked assets).

Every shot is a list of layers. A layer is a set of source regions (union of boxes, in
source 1920x1080 px; None = the whole frame) that is cut out with the difference keyer
and re-placed with an eased transform. Anything not inside a layer's regions is removed
(the clean background plate shows instead). Outside every shot the frame is untouched.

Transform of a layer at a key: (t, dx, dy, s) about the layer's anchor (ax, ay):
    x' = ax + (x - ax) * s + dx        y' = ay + (y - ay) * s + dy
Times are ORIGINAL video seconds. Between keys the values ease in-out; outside, they hold.
"""
from dataclasses import dataclass, field


@dataclass
class Layer:
    regions: list = None           # list of (x0, y0, x1, y1) or None for the whole frame
    keys: list = field(default_factory=lambda: [(0, 0, 0, 1.0)])
    anchor: tuple = (960, 1080)    # presenter layers zoom from the bottom edge so the body stays cut there
    name: str = ""
    solid: list = None             # boxes taken as fully opaque (pale tiles the keyer cannot separate from the stripes)


@dataclass
class Shot:
    t0: float
    t1: float
    layers: list
    label: str = ""


def K(*keys):
    return [tuple(k) for k in keys]


WHOLE = None
PRESENTER_E = [(700, 450, 1230, 1080), (760, 228, 1140, 450)]          # e-wallet shot: presenter only
SHOTS = [
    # 1. SKIT: footage to the LEFT, graphics on the right; light punch-in when the data runs out
    Shot(0.0, 64.6, [Layer(WHOLE, K((0.0, -240, 0, 1.0), (32.5, -240, 0, 1.0), (32.9, -240, 0, 1.08),
                                    (40.2, -240, 0, 1.08), (40.8, -240, 0, 1.0), (62.8, -240, 0, 1.0),
                                    (64.5, 0, 0, 1.0)), anchor=(960, 540), name="skit")], "Skit: footage KIRI, teks kanan; punch-in 1.08x pada '0 MB'"),
    # 2. FOUNDER INTRO: centred + slow push-in on the face, then slide LEFT for the value words
    Shot(64.6, 88.95, [Layer(WHOLE, K((66.4, 0, 0, 1.0), (80.4, 0, 0, 1.06), (81.1, -330, 0, 1.0),
                                      (87.9, -330, 0, 1.0), (88.9, 0, 0, 1.0)), name="founder")],
         "Intro founder: TENGAH, zoom perlahan 1.0→1.06x; 01:20 gelongsor ke KIRI"),
    # 3. LOGO REVEAL 88.95-99.85: untouched (centred)
    # 4. B-ROLL (typing / tablet): footage LEFT, list on the right; punch-in on "stressful"
    Shot(99.85, 137.2, [Layer(WHOLE, K((99.85, -300, 0, 1.0), (116.85, -300, 0, 1.0), (117.15, -300, 0, 1.1),
                                       (118.7, -300, 0, 1.1), (119.3, -330, 0, 1.0), (136.1, -330, 0, 1.0),
                                       (137.2, 380, 0, 1.0)), anchor=(960, 540), name="broll")],
         "B-roll: KIRI, senarai kanan; punch-in 1.1x pada 'stressful'"),
    # 5. PROMISE: presenter RIGHT, checklist left; zoom on "your time and money", back to centre for "So what"
    Shot(137.2, 158.9, [Layer(WHOLE, K((137.2, 380, 0, 1.0), (147.4, 380, 0, 1.0), (147.9, 380, 0, 1.12),
                                       (152.2, 380, 0, 1.12), (152.9, 0, 0, 1.0)), anchor=(948, 1080),
                              name="promise")], "Presenter KANAN, checklist kiri; zoom 1.12x 'time & money'; balik TENGAH 'So what'"),
    # 6. TOP-UP: drop the RM5 poster, presenter + wink emoji LEFT, our RM5 card + telco logos right
    Shot(158.9, 180.35, [Layer([(0, 0, 1172, 1080)],
                               K((158.9, 0, 0, 1.0), (159.5, -250, 0, 1.0), (179.2, -250, 0, 1.0),
                                 (180.3, 0, 0, 1.0)), name="topup")], "Top-up: poster asal dibuang, presenter KIRI; kad RM5 + logo telco kanan"),
    # 7. BILLS: drop the bill poster, keep presenter (right) + emoji; our RM10 card + TNB / Indah Water left
    Shot(185.45, 192.75, [Layer([(1100, 0, 1920, 1080), (900, 700, 1180, 1012)],
                                K((185.45, 0, 0, 1.0)), name="bills")], "Bil: poster asal dibuang, presenter KANAN; kad RM10 + TNB/Indah Water kiri"),
    # 8. E-WALLETS: keep only the presenter; logos re-pop at the same spots exactly on each spoken name
    Shot(198.25, 214.6, [Layer(PRESENTER_E, K((198.25, 0, 0, 1.0), (214.0, 0, 0, 1.0), (214.6, 0, 0, 0.92)),
                               anchor=(960, 540), name="ewallet")], "E-wallet: presenter TENGAH, logo muncul tepat ikut sebutan"),
    Shot(214.6, 216.45, [Layer(WHOLE, K((0, 0, 0, 0.92)), anchor=(960, 540), name="ewallet_wipe",
                               solid=[(1232, 466, 1569, 801), (1552, 765, 1848, 1060)])],
         "Transisi wipe: zoom out 0.92x (logo dalam kawasan selamat)"),
    # 9. HOW IT WORKS: presenter stays LEFT; the WhatsApp screen recording (its position changes between
    #    source segments) is scaled 0.8 and always re-centred at x=1370 under the stepper bar -> see HIW below
    # 10. WRAP-UP: presenter LEFT (screen dropped), SIMPLE / CONVENIENT / HASSLE-FREE right
    Shot(271.95, 275.95, [Layer([(0, 0, 700, 1080)], K((0, 0, 0, 1.0)), name="wrap")], "Rumusan: presenter KIRI, teks kanan"),
    # 11. PRICES: presenter RIGHT, RM5 / RM10 cards left; "But wait!" centred punch-in
    Shot(278.0, 298.3, [Layer(WHOLE, K((278.0, 330, 0, 1.0), (294.9, 330, 0, 1.0), (295.3, 0, 0, 1.2),
                                       (297.2, 0, 0, 1.2), (297.9, 0, 0, 1.0)), anchor=(1050, 1080), name="prices")],
         "Harga: presenter KANAN, kad harga kiri; 'But wait' punch-in 1.2x"),
    # 12. PROMO: drop the promo poster, presenter LEFT, our promo cards right
    Shot(299.55, 308.75, [Layer([(0, 0, 1040, 1080)], K((299.55, -60, 0, 1.0)), name="promo_a")], "Promo: poster asal dibuang, presenter KIRI; kad promo kanan"),
    Shot(309.95, 314.3, [Layer([(0, 0, 1040, 1080)], K((309.95, -200, 0, 1.0)), name="promo_b")], "Promo: poster asal dibuang, presenter KIRI; kad promo kanan"),
    # 13. HURRY / QR: drop the clock; presenter + QR card stay; calendar on the left
    Shot(315.5, 334.95, [Layer([(520, 0, 1840, 1080)], K((315.5, 0, 0, 1.0)), name="qr")], "Hurry: jam asal dibuang, presenter TENGAH, kalendar kiri, QR kanan"),
]


# (t0, t1, split x between presenter and screen, screen centre x in the source)
HIW = [(216.45, 223.0, 850, 1320), (223.0, 229.5, 848, 1244), (229.5, 241.3, 740, 1150),
       (241.3, 245.2, 722, 1182), (245.2, 264.3, 718, 1144), (264.3, 271.95, 702, 1116)]
HIW_S, HIW_CX, HIW_TOP = 0.8, 1370, 190
for _t0, _t1, _sx, _cx in HIW:
    SHOTS.append(Shot(_t0, _t1, [Layer([(0, 150, _sx, 1080)], K((0, 0, 0, 1.0)), name="hiw_presenter"),
                                 Layer([(_sx, 0, 1800, 1080)], K((0, HIW_CX - _cx, HIW_TOP - 30, HIW_S)),
                                       anchor=(_cx, 30), name="screen")], "how-it-works"))
SHOTS.sort(key=lambda sh: sh.t0)


def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _interp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = _ease((t - a[0]) / max(1e-6, b[0] - a[0]))
            return tuple(p + (q - p) * u for p, q in zip(a[1:], b[1:]))
    return keys[-1][1:]


def shot_at(t):
    for sh in SHOTS:
        if sh.t0 <= t < sh.t1:
            return sh
    return None


def transforms(t):
    """[(layer, (s, tx, ty))] where x' = s*x + tx, y' = s*y + ty; None if the frame is untouched."""
    sh = shot_at(t)
    if sh is None:
        return None
    out = []
    for L in sh.layers:
        dx, dy, s = _interp(L.keys, t)
        ax, ay = L.anchor
        out.append((L, (s, ax * (1 - s) + dx, ay * (1 - s) + dy)))
    return out


def layer_xf(name, t):
    """Transform of a named layer at orig time t (identity if not active) -> (s, tx, ty)."""
    for L, xf in (transforms(t) or []):
        if L.name == name:
            return xf
    return (1.0, 0.0, 0.0)


def map_box(name, t, box):
    s, tx, ty = layer_xf(name, t)
    x0, y0, x1, y1 = box
    return (x0 * s + tx, y0 * s + ty, x1 * s + tx, y1 * s + ty)
