"""All motion-graphic and SFX cues. Times are ORIGINAL-video seconds unless the
event has new=True (end card). Coordinates are in 1920x1080 design space.

Screen zones (from layout survey of the source):
  - top-left 0..640 x 0..200 is the existing Bunbee corner logo -> keep clear
  - person usually centred; existing posters/screenshots mostly on the right
"""

# ---- graphic events -------------------------------------------------------
# kind, t0, t1, params
E = []


def ev(kind, t0, t1, **p):
    E.append(dict(kind=kind, t0=t0, t1=t1, **p))


# 1. SKIT ------------------------------------------------------------------
ev("headline", 0.3, 4.6, x=1620, y=420, lines=["WHEN YOUR DATA", "RUNS OUT AT THE", "WORST TIME..."], size=58, anim="slide_r")
ev("spinner", 8.4, 15.6, x=1640, y=430, label="Loading...")
ev("shake_text", 11.0, 13.4, x=300, y=520, text="SLOW...", size=110, color="red")
ev("progress", 16.1, 19.8, x=1640, y=470, label="Still loading", pct=99)
ev("clock_ff", 20.0, 27.8, x=1640, y=440, label="Waiting... forever")
ev("data_popup", 32.6, 40.6, x=600, y=560)
ev("chip", 41.44, 50.9, x=300, y=330, text="Assignment", icon="x")
ev("chip", 43.08, 50.9, x=300, y=440, text="Messages", icon="x")
ev("chip", 48.80, 50.9, x=300, y=550, text="Electric bill", icon="x", tag="OVERDUE")
ev("chip", 51.6, 56.5, x=1630, y=430, text="Go out just to pay?", icon="x", size=40)
ev("headline", 56.9, 62.9, x=1620, y=440, lines=["IS THERE AN", "EASIER WAY?"], size=78, anim="pop", color="pink")

# 2. FOUNDER INTRO ----------------------------------------------------------
ev("chip", 75.96, 80.6, x=1620, y=380, text="Mobile top-up", icon="phone")
ev("chip", 77.34, 80.6, x=1620, y=490, text="Bill payment", icon="bill")
ev("word", 80.82, 85.6, x=1620, y=330, text="EASIER", size=72)
ev("word", 82.14, 85.6, x=1620, y=430, text="MORE CONVENIENT", size=56)
ev("word", 83.32, 85.6, x=1620, y=525, text="AFFORDABLE", size=72)
ev("chip", 85.82, 88.6, x=1620, y=400, text="Students", icon="star")
ev("chip", 86.4, 88.6, x=1620, y=510, text="Busy individuals", icon="star")

# 3. PROBLEM & VALUE ----------------------------------------------------------
ev("chip", 107.06, 116.8, x=230, y=330, text="Classes", icon="dot", size=36)
ev("chip", 108.44, 116.8, x=230, y=430, text="Assignments", icon="dot", size=36)
ev("chip", 110.50, 116.8, x=230, y=530, text="Daily expenses", icon="dot", size=36)
ev("shake_text", 117.0, 119.6, x=1730, y=480, text="STRESS!", size=96, color="red")
ev("chip", 125.56, 131.0, x=1630, y=330, text="No travelling", icon="x")
ev("chip", 126.76, 131.0, x=1630, y=440, text="No long queues", icon="x")
ev("chip", 129.48, 131.0, x=1630, y=550, text="No cash needed", icon="x")
ev("wa_bubble", 132.4, 136.6, x=1630, y=440, text="Hi Bunbee! Nak top-up :)")
ev("chip", 141.46, 147.4, x=300, y=330, text="Friendly service", icon="check", size=36)
ev("chip", 143.18, 147.4, x=300, y=430, text="Transparent pricing", icon="check", size=36)
ev("chip", 145.16, 147.4, x=300, y=530, text="Convenient payment", icon="check", size=36)
ev("chip", 149.4, 152.5, x=1630, y=440, text="Your time & money matter", icon="star", size=36)
ev("title", 152.62, 155.6, x=1590, y=440, text="OUR SERVICES")

# 4. SERVICES -----------------------------------------------------------------
ev("price", 158.88, 163.3, x=330, y=420, top="Top-up from", big="RM5")
for i, (t, name) in enumerate([(168.76, "Celcom"), (170.70, "Digi"), (171.78, "U Mobile"),
                               (172.94, "Tune Talk"), (174.92, "Unifi"), (177.68, "Yes")]):
    ev("chip", t, 180.0, x=250, y=300 + i * 92, text=name, icon="phone", size=34)
# bill poster (baked in, left) already shows the logos -> pulse-highlight them as they are spoken
ev("highlight", 184.96, 187.2, box=(352, 812, 596, 904))      # TNB tile
ev("highlight", 187.28, 190.6, box=(610, 812, 878, 904))      # Indah Water tile
ev("highlight", 190.70, 192.8, box=(530, 455, 880, 640))      # RM10
ev("chip", 196.1, 198.9, x=1650, y=430, text="We've got you covered!", icon="check", size=34)

# 5. HOW IT WORKS (screenshots on the right, person on the left) -----------------
ev("title", 217.6, 222.9, x=330, y=285, text="HOW IT WORKS", small=True)
ev("step", 223.13, 232.2, y=268, n=1, caption="WhatsApp us")
ev("step", 232.29, 238.5, y=268, n=1, caption="Number + telco + amount", swap=True)
ev("step", 238.57, 243.7, y=268, n=1, caption="Bills: send bill details", swap=True)
ev("step", 243.87, 250.0, y=268, n=2, caption="Confirm & pay")
ev("step", 250.17, 264.8, y=268, n=3, caption="We process it")
ev("proc", 250.6, 264.8, x=250, y=372, done_at=259.7)
ev("step", 264.97, 272.0, y=268, n=4, caption="Receipt via WhatsApp")
ev("word", 274.43, 276.0, x=1630, y=330, text="SIMPLE", size=72)
ev("word", 275.43, 276.0, x=1630, y=430, text="CONVENIENT", size=64)
ev("word", 276.27, 278.2, x=1630, y=530, text="HASSLE-FREE", size=64)

# 6. CTA + PROMO ------------------------------------------------------------------
ev("price", 289.49, 294.9, x=290, y=360, top="Top-up from", big="RM5")
ev("price", 292.45, 294.9, x=290, y=620, top="Bills from", big="RM10")
ev("headline", 295.3, 298.2, x=290, y=470, lines=["BUT", "WAIT!"], size=120, anim="slam", color="pink")
# promo poster (baked in, right) shows the offers -> highlight them + small stamps in the free strip
ev("highlight", 299.63, 303.2, box=(1108, 566, 1384, 650))   # RM1.00 OFF
ev("stamp", 299.63, 309.4, x=1790, y=520, text="RM1", sub="OFF top-up", rot=-8, small=True)
ev("highlight", 303.31, 307.4, box=(1380, 566, 1650, 650))   # RM3.00 OFF
ev("stamp", 303.31, 309.4, x=1790, y=760, text="RM3", sub="OFF bills", rot=6, small=True)
ev("highlight", 307.55, 310.6, box=(1120, 200, 1460, 425))   # PROMO DISEMBER + dates
ev("headline", 314.97, 319.6, x=300, y=330, lines=["HURRY UP!"], size=72, anim="pop", color="red", pulse=True)
ev("calendar", 319.89, 327.6, x=300, y=390, text="1 - 12 DEC 2026")
ev("scanme", 329.15, 334.9, x=1530, y=770)
ev("tnc", 334.19, 338.4, x=960, y=900)

# 7. CLOSING ----------------------------------------------------------------------
ev("hearts", 339.2, 353.8, x=960, y=0)
ev("headline", 348.13, 353.8, x=1640, y=260, lines=["THANK YOU!"], size=72, anim="pop", color="pink")

# end card (NEW timeline, relative to end-card start)
ev("endcard", 0.0, 5.0, new=True)

# ---- SFX cues (orig time) ----------------------------------------------------
S = [
    ("typing", 0.2), ("glitch", 11.0), ("ticktock", 20.0), ("buzzer", 32.9),
    ("pop", 41.44), ("pop", 43.08), ("uhoh", 48.80), ("whoosh", 56.7),
    ("pop", 75.96), ("pop", 77.34), ("pop", 80.82), ("pop", 82.14), ("pop", 83.32),
    ("pop", 85.82), ("pop", 86.4), ("riser", 87.6), ("chime", 90.3),
    ("pop", 107.06), ("pop", 108.44), ("pop", 110.50), ("thud", 117.0),
    ("ding", 125.56), ("ding", 126.76), ("ding", 129.48), ("msg", 132.6),
    ("ding", 141.46), ("ding", 143.18), ("ding", 145.16), ("whoosh", 152.4),
    ("cash", 158.88),
    ("pop", 168.76), ("pop", 170.70), ("pop", 171.78), ("pop", 172.94), ("pop", 174.92), ("pop", 177.68),
    ("pop", 184.96), ("pop", 187.28), ("cash", 190.70),
    # e-wallet logos baked into the source: SFX follow when each logo APPEARS on screen
    ("pop", 199.5), ("pop", 200.0), ("pop", 205.5), ("pop", 206.5), ("pop", 208.0), ("pop", 208.5), ("pop", 209.5),
    ("whoosh", 217.6), ("pop", 223.13), ("pop", 243.87), ("pop", 250.17), ("ding", 259.7), ("msg", 269.65),
    ("pop", 274.43), ("pop", 275.43), ("pop", 276.27),
    ("pop", 289.49), ("pop", 292.45), ("scratch", 295.25), ("cash", 299.63), ("cash", 303.31),
    ("whoosh", 307.4), ("ticktock", 315.0), ("pop", 319.89), ("pop", 329.4),
    ("chime", 348.13),
]
S_NEW = [("chime", "END+0.2")]  # end card

# BGM cues (orig time): skit mood -> main theme; break for "But wait!"
BGM = dict(skit_end=63.0, main_start=64.6, logo=(87.8, 96.8), stop=295.2, resume=297.6)
