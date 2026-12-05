"""All motion-graphic and SFX cues, in the style of the reference edit: short kinetic text beside the
speaker, each word landing on the moment it is spoken, plus cards / logos / screen highlights.

Times are ORIGINAL-video seconds (word times come from the transcript, ../words.json) unless the event has
new=True (end card). Coordinates are 1920x1080 design px. Footage placement per shot lives in layout.py;
text sits on the side the footage was moved away from.
"""
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_WORDS = json.load(open(os.path.join(_HERE, "..", "words.json")))


def W(word, near):
    """start time of the spoken `word` closest to `near` (within 2.5 s)"""
    word = word.lower()
    best = None
    for a, b, t in _WORDS:
        if word in t.lower() and abs(a - near) < 2.5 and (best is None or abs(a - near) < abs(best - near)):
            best = a
    if best is None:
        raise KeyError(f"{word} @ {near}")
    return best


E = []


def ev(kind, t0, t1, **p):
    E.append(dict(kind=kind, t0=t0, t1=t1, **p))


def kin(t1, x, y, items, align="l", maxw=640, sfx=True):
    """kinetic text block. items: (time, text, style); style in lead | big | pink | red | yellow"""
    ev("kin", items[0][0], t1, x=x, y=y, items=items, align=align, maxw=maxw, sfx=sfx)


R = "r"      # block on the right of the frame (left-aligned text starting at x)
L = "l"

# 1. SKIT (footage moved LEFT -> text on the right) ---------------------------------------------
kin(7.9, 1290, 300, [(W("finally", 0), "FINALLY...", "lead"), (W("time", 2.1), "SOME TIME", "big"),
                     (W("assignment", 3.6), "FOR MY ASSIGNMENT", "lead")], maxw=530)
ev("spinner", W("internet", 10.4), 16.0, x=1490, y=330, label="Loading...")
kin(13.9, 1290, 470, [(W("why", 9.5), "WHY SO", "lead"), (W("slow", 11.0), "SLOW?!", "red")], maxw=530)
ev("progress", W("still", 17.6), 19.8, x=1500, y=360, label="Still loading", pct=99)
ev("clock_ff", W("waiting", 22.8), 28.2, x=1520, y=330, label="Waiting... forever")
kin(28.2, 1290, 500, [(W("nothing", 25.6), "NOTHING IS", "lead"), (W("happening", 26.8), "HAPPENING", "big")],
    maxw=530)
ev("data_popup", W("data", 33.0) - 0.15, 35.3, x=1610, y=470)
kin(40.5, 1420, 300, [(W("why", 35.4), "WHY DOES THIS", "lead"), (W("always", 36.7), "ALWAYS", "pink"),
                      (W("happen", 37.0), "HAPPEN?!", "big")], maxw=400)
ev("chip", W("assignment", 41.4), 50.6, x=1400, y=330, text="Assignment", icon="x")
ev("chip", W("message", 43.1), 50.6, x=1400, y=440, text="Messages", icon="x")
ev("chip", W("electric", 48.8), 50.6, x=1400, y=550, text="Electric bill", icon="x", tag="UNPAID")
kin(56.4, 1150, 300, [(W("don't", 51.2), "I DON'T WANT TO", "lead"), (W("go", 51.9), "GO OUT", "big"),
                      (W("purchase", 53.3), "JUST TO TOP-UP", "pink"), (W("pay", 54.7), "OR PAY BILLS", "pink")],
    maxw=660)
kin(63.0, 1150, 300, [(W("there", 57.1), "IS THERE A", "lead"), (W("simpler", 58.1), "SIMPLER", "big"),
                      (W("more", 60.1), "& MORE", "lead"), (W("convenient", 60.8), "CONVENIENT", "pink"),
                      (W("way", 61.4), "WAY?", "big")], maxw=660)

# 2. FOUNDER INTRO (centred; source already has the name lower third + stickers) -----------------
#    after the slide LEFT at 80.4-81.1 the value words go on the right
kin(84.9, 1010, 280, [(W("easier", 80.8), "EASIER", "big"), (W("convenient", 82.1), "MORE CONVENIENT", "pink"),
                      (W("affordable", 83.3), "AFFORDABLE", "big")], maxw=800)
kin(88.6, 1010, 330, [(W("especially", 85.2), "ESPECIALLY FOR", "lead"), (W("students", 85.8), "STUDENTS", "pink"),
                      (W("busy", 87.5), "& BUSY PEOPLE", "big")], maxw=800)

# 3. PROBLEM & VALUE (b-roll LEFT) ------------------------------------------------------------------
kin(105.7, 1290, 300, [(W("life", 100.0), "LIFE GETS", "lead"), (W("busy", 102.3), "BUSY", "big"),
                       (W("especially", 102.7), "ESPECIALLY FOR", "lead"), (W("student", 104.6), "STUDENTS", "pink")],
    maxw=530)
ev("chip", W("classes", 107.1), 116.8, x=1530, y=330, text="Classes", icon="dot")
ev("chip", W("assignments", 108.4), 116.8, x=1530, y=440, text="Assignments", icon="dot")
ev("chip", W("expenses", 110.5), 116.8, x=1530, y=550, text="Daily expenses", icon="dot")
ev("shake_text", W("stressful", 117.0), 119.6, x=1530, y=470, text="STRESSFUL!", size=96, color="red")
kin(125.2, 1000, 300, [(W("imagine", 119.7), "MANAGE PAYMENTS", "lead"), (W("without", 122.3), "WITHOUT LEAVING", "lead"),
                       (W("home", 124.0), "HOME", "big")], maxw=820)
ev("chip", W("traveling", 125.6), 131.0, x=1330, y=330, text="No travelling", icon="x")
ev("chip", W("waiting", 126.8), 131.0, x=1330, y=440, text="No long queues", icon="x")
ev("chip", W("cash", 129.5), 131.0, x=1330, y=550, text="No cash needed", icon="x")
kin(136.0, 1000, 280, [(W("smartphone", 132.6), "JUST YOUR PHONE", "lead"), (W("whatsapp", 134.5), "+ WHATSAPP", "big")],
    maxw=820)
ev("wa_bubble", W("whatsapp", 134.5) + 0.3, 136.6, x=1360, y=560, text="Hi Bunbee! Nak top-up :)")

# 4. PROMISE (presenter RIGHT -> checklist left) --------------------------------------------------------
ev("chip", W("friendly", 141.5), 147.4, x=470, y=330, text="Friendly service", icon="check")
ev("chip", W("transparent", 143.2), 147.4, x=470, y=440, text="Transparent pricing", icon="check")
ev("chip", W("convenient", 145.2), 147.4, x=470, y=550, text="Convenient payment", icon="check")
kin(152.4, 900, 300, [(W("time", 149.8), "YOUR TIME", "big"), (W("money", 150.5), "& MONEY", "pink"),
                      (W("valuable", 151.6), "MATTER", "big")], align=R, maxw=760)
kin(155.7, 1300, 320, [(W("so", 152.6), "SO, WHAT DO", "lead"), (W("offer", 154.5), "WE OFFER?", "big")], maxw=520)

# 5. SERVICES ------------------------------------------------------------------------------------------------
# top-up (poster dropped, presenter LEFT): our card + telco logos as each is named
ev("price", W("mobile", 158.5), 180.0, x=1480, y=330, top="MOBILE TOP-UP", big="RM5", reveal=W("5", 162.0), z=1.35)
for i, (name, word, near) in enumerate([("tc_celcomdigi", "saracong", 168.8), ("tc_umobile", "u", 171.8),
                                        ("tc_tunetalk", "tuntok", 172.9), ("tc_unifi", "unify", 174.9),
                                        ("tc_yes", "yes", 177.7)]):
    x, y = [(1282, 640), (1535, 640), (1737, 640), (1380, 770), (1620, 770)][i]
    ev("asset", W(word, near), 180.0, name=name, x=x, y=y, h=100, sfx="pop")
ev("pulse_asset", W("vg", 170.7), 171.4, name="tc_celcomdigi", x=1282, y=640, h=100)      # "Digi" -> same tile
# bills (poster dropped, presenter RIGHT): card + utility logos on the left
ev("price", W("bill", 182.9), 192.75, x=490, y=420, top="BILL PAYMENT", big="RM10", reveal=W("10", 190.7), z=1.35)
ev("asset", W("tmp", 185.0), 192.75, name="ut_tnb", x=330, y=730, h=112, sfx="pop")
ev("asset", W("innovative", 187.3), 192.75, name="ut_indahwater", x=660, y=730, h=112, sfx="pop")
kin(198.2, 600, 300, [(W("payment", 195.5), "PAYMENT?", "lead"), (W("got", 196.85), "WE'VE GOT", "big"),
                      (W("covered", 197.35), "YOU COVERED", "pink")], align=R, maxw=520)
# e-wallets: baked logos are removed (layout) and re-popped exactly on each name, at the source arrangement
# scaled 0.92 about the centre (= inside the 5% safe area). From 214.6 the whole source frame is shown at the
# same 0.92 scale (layout.py), so the baked logos take over seamlessly for the hand-wipe transition.
EW_S = 0.92


def _ew(box):
    x0, y0, x1, y1 = box
    return (960 + (x0 - 960) * EW_S, 540 + (y0 - 540) * EW_S, 960 + (x1 - 960) * EW_S, 540 + (y1 - 540) * EW_S)


for name, box, word, near in [("ew_duitnow", (253, 395, 542, 707), "qrp", 199.1), ("ew_mae", (73, 733, 356, 1015), "duino", 200.3),
                              ("ew_tng", (544, 226, 761, 446), "touchangle", 203.6), ("ew_setel", (1057, 22, 1522, 232), "settle", 206.2),
                              ("ew_grabpay", (1147, 262, 1878, 450), "greatpay", 207.0),
                              ("ew_shopeepay", (1232, 466, 1569, 801), "shopeepay", 208.1),
                              ("ew_boost", (1552, 765, 1848, 1060), "boost", 209.1)]:
    ev("asset", W(word, near), 214.6, name=name, box=_ew(box), sfx="pop", hold_out=True)

# 6. HOW IT WORKS (presenter LEFT, WhatsApp screen right, stepper on top) ------------------------------------
STEPS = ["WhatsApp Us", "Confirm & Pay", "We Process It", "Get Your Receipt"]
STEP_T = [W("whatsapp", 225.5) - 0.1, W("confirm", 243.9), W("receive", 250.2), W("successful", 265.6) - 0.4]
ev("stepper", W("now", 217.4), 272.0, steps=STEPS, times=STEP_T, done3=259.7)
ev("title", W("show", 219.0), 222.3, x=1370, y=560, text="HOW IT WORKS")
ev("highlight", W("provide", 232.3), 236.4, box=(1118, 132, 1496, 216), layer="screen", label="Telco + number + amount")
ev("highlight", 246.9, 249.35, box=(795, 556, 1430, 604), layer="screen", label="Amount to pay")
ev("highlight", 249.35, 250.1, box=(795, 470, 1430, 520), layer="screen", label="Amount to pay", follow=True)
ev("highlight", W("receive", 250.2), 259.0, box=(795, 820, 1335, 910), layer="screen", label="Payment received")
ev("highlight", 266.0, 269.5, box=(765, 165, 1115, 785), layer="screen", label="Your receipt")
ev("highlight", 269.6, 271.9, box=(765, 795, 1290, 885), layer="screen", label="Done!")

# 7. WRAP-UP (presenter LEFT) --------------------------------------------------------------------------------
kin(277.9, 820, 280, [(W("that's", 272.8), "AND THAT'S IT!", "lead"), (W("simple", 274.4), "SIMPLE.", "big"),
                      (W("convenient", 275.4), "CONVENIENT.", "pink"), (W("hassle", 276.3), "HASSLE-FREE.", "big")],
    maxw=900)

# 8. CTA + PROMO (presenter RIGHT -> cards left) --------------------------------------------------------------
kin(285.4, 900, 300, [(W("looking", 279.8), "LOOKING FOR", "lead"), (W("affordable", 280.75), "AFFORDABLE", "big"),
                      (W("topups", 281.9), "TOP-UPS", "pink"), (W("bill", 283.2), "& BILL PAYMENTS?", "lead")],
    align=R, maxw=780)
ev("price", W("5", 289.5) - 0.3, 294.9, x=480, y=385, top="MOBILE TOP-UP", big="RM5", sfx="chime_s", z=1.2)
ev("price", W("10", 292.45) - 0.3, 294.9, x=480, y=725, top="BILL PAYMENT", big="RM10", sfx="chime_s", z=1.2)
kin(298.3, 640, 300, [(W("but", 295.1), "BUT", "lead"), (W("wait", 295.47), "WAIT!", "red")], align=R, maxw=520,
    sfx=False)
# promo poster dropped, presenter LEFT -> our promo cards right (values / dates / terms as in the original poster)
ev("stamp", W("1", 299.63), 308.9, x=1420, y=330, text="RM1 OFF", sub="Mobile Top-Up", sfx="chime_s")
ev("stamp", W("3", 303.31), 308.9, x=1420, y=590, text="RM3 OFF", sub="Bill Payment", sfx="chime_s")
ev("title", W("december", 307.55), 308.9, x=1420, y=150, text="DECEMBER PROMO", small=True, sfx="whoosh_s")
ev("chip", W("december", 307.55) + 0.25, 308.9, x=1420, y=800, text="1-12 Dec 2026 · First 10 customers", icon="star",
   size=32)
kin(314.4, 1050, 300, [(W("why", 310.0), "WHY PAY MORE?", "lead"), (W("save", 311.8), "SAVE", "big"),
                       (W("bebe", 312.5), "WITH BUNBEE.CO", "pink")], maxw=760)
ev("headline", W("hurry", 315.0), 319.6, x=300, y=330, lines=["HURRY UP!"], size=72, anim="pop", color="red",
   pulse=True)
ev("calendar", W("1st", 319.9), 327.6, x=300, y=430, text="1 - 12 DEC 2026")
ev("highlight", W("contact", 329.15), 334.9, box=(1227, 78, 1823, 750), layer="qr")
ev("scanme", W("contact", 329.15), 334.9, x=1525, y=830)
kin(329.0, 300, 320, [(W("miss", 326.6), "DON'T MISS", "lead"), (W("opportunities", 327.75), "OUT!", "red")],
    align=L, maxw=380)
ev("tnc", W("terms", 334.19), 338.4, x=960, y=880)

# 9. CLOSING ------------------------------------------------------------------------------------------------
ev("hearts", 339.2, 353.8, x=960, y=0)
ev("headline", W("thank", 348.13), 353.8, x=1610, y=300, lines=["THANK", "YOU!"], size=80, anim="pop", color="pink")

# end card (NEW timeline, relative to end-card start): logo + existing WhatsApp QR on screen >= 4 s
ev("endcard", 0.0, 5.0, new=True)

# ---- SFX cues (orig time); kin words / cards with sfx= add their own -----------------------------------------
S = [
    ("typing", 0.2), ("glitch", W("internet", 10.4)), ("glitch", W("slow", 11.0)), ("glitch", W("loading", 18.0)),
    ("ticktock", W("waiting", 22.8)), ("notif", W("data", 33.0) - 0.15),
    ("pop", W("assignment", 41.4)), ("pop", W("message", 43.1)), ("uhoh", W("electric", 48.8)),
    ("riser", 87.4), ("chime", 90.0),
    ("pop", W("classes", 107.1)), ("pop", W("assignments", 108.4)), ("pop", W("expenses", 110.5)),
    ("thud", W("stressful", 117.0)),
    ("ding", W("traveling", 125.6)), ("ding", W("waiting", 126.8)), ("ding", W("cash", 129.5)), ("msg", 134.9),
    ("ding", W("friendly", 141.5)), ("ding", W("transparent", 143.2)), ("ding", W("convenient", 145.2)),
    ("whoosh", 152.4),
    ("chime_s", W("5", 162.0)), ("chime_s", W("10", 190.7)),
    ("whoosh", W("now", 217.4)), ("ding", 259.7), ("msg", W("successful", 265.6)),
    ("scratch", 295.0), ("ticktock", W("hurry", 315.0)), ("pop", W("1st", 319.9)), ("chime_s", W("contact", 329.15)),
    ("chime", W("thank", 348.13)),
]
S_NEW = [("chime", "END+0.25")]  # end card

# BGM cues (orig time): skit mood -> upbeat main theme at the business intro; break for "But wait!"
BGM = dict(skit_end=63.2, main_start=64.6, logo=(87.8, 99.0), stop=295.0, resume=W("wait", 295.47) + 1.9)


def sfx_cues():
    """all SFX: explicit list + per-event / per-kinetic-word cues"""
    out = list(S)
    for e in E:
        if e.get("new"):
            continue
        if e["kind"] == "kin" and e.get("sfx"):
            for t, text, style in e["items"]:
                out.append(("swish" if style != "lead" else "tick", t))
        elif e.get("sfx"):
            out.append((e["sfx"], e["t0"]))
    for i, t in enumerate(STEP_T):
        out.append(("pop", t))
    return sorted(out, key=lambda c: c[1])
