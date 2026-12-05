"""Shared timeline: EDL mapping, word lookup, subtitle cues, graphic/SFX cue times."""
import json, re, difflib, ast

S = '/tmp/claude-0/s/317227149756/scratchpad'
FPS = 30
EDL = json.load(open(f'{S}/build/edl.json'))
SEGS = EDL['segs']
BODY_LEN = EDL['len']
END_CARD = 5.0
HOLD = 3.2          # freeze on the closing card so the social list stays up ~4.5 s
TOTAL = BODY_LEN + HOLD + END_CARD

def s2o(t):
    """source time -> output time (times inside removed gaps snap to the next kept frame)."""
    for s in SEGS:
        if t < s['src_in']:
            return s['out_in']
        if t < s['src_out']:
            return s['out_in'] + (t - s['src_in'])
    return BODY_LEN

def o2s(T):
    for s in SEGS:
        if T < s['out_in'] + (s['src_out'] - s['src_in']):
            return s['src_in'] + (T - s['out_in']), s
    return None, None

TR = json.load(open(f'{S}/transcript_en.json'))
WORDS = []
for i, seg in enumerate(TR):
    for a, b, w in seg['words']:
        WORDS.append({'s': a, 'e': b, 'w': re.sub(r"[^a-z0-9]", '', w.lower()), 'seg': i})

def wt(word, near, end=False):
    word = word.lower()
    best = min((x for x in WORDS if word in x['w']), key=lambda x: abs(x['s'] - near))
    if abs(best['s'] - near) > 6:
        raise ValueError(f'word {word} near {near} found at {best["s"]}')
    return best['e'] if end else best['s']

# ---------------- subtitles ----------------
GROUPS = [
 ([0], "Finally, I have some time to complete my assignment."),
 ([1], "Hopefully, I can finish everything tonight."),
 ([2], "Wait, why is my internet so slow?"),
 ([3], "Come on, please work!"),
 ([4], "Seriously? Still loading?"),
 ([5], "Oh my god, I have been waiting for so long, | but nothing is happening."),
 ([6], "Oh no, I think I have run out of mobile data."),
 ([7], "Why does this always happen | when I have so many things to do?"),
 ([8], "I have an assignment to submit, messages to reply to, | and I just remembered that I haven't paid my electric bill either."),
 ([9], "I don't want to go out just to buy a top-up | or pay my bills."),
 ([10], "Is there a simpler and more convenient way | to do everything?"),
 ([11, 12], "Hello everyone, my name is Siti Nursyahirah | and I am the founder of Bunbee.co Click & Pay."),
 ([13], "We are a business that provides | mobile top-up and bill payment services."),
 ([14, 15], "Our goal is to make everyday payments easier, | more convenient and affordable for everyone, | especially students and busy individuals."),
 ([17], "Your bills, your top-up, made easy with Bunbee.co."),
 ([18], "Life can get pretty busy, | especially when you are a student."),
 ([19], "Between attending classes, completing assignments | and managing daily expenses,"),
 ([20], "even simple tasks like buying mobile top-ups | or paying bills can become stressful."),
 ([21], "Imagine being able to manage these payments | without leaving your home."),
 ([22], "No travelling, no waiting in long queues | and no need to carry cash."),
 ([23], "All you need is your smartphone | and a simple WhatsApp message."),
 ([24, 25, 26], "At Bunbee.co Click & Pay, we believe that every customer deserves | friendly service, transparent pricing | and a convenient payment experience, | because we understand that your time and money are very valuable."),
 ([27], "So, what services do we offer?"),
 ([28, 29], "At Bunbee.co Click & Pay, you can purchase mobile top-ups | starting from as low as RM5."),
 ([30, 31, 32, 33, 34, 35, 36], "We support various telecommunications providers, | including Celcom, Digi, U Mobile, | Tune Talk, Unifi and Yes."),
 ([37, 38, 39], "Besides mobile top-ups, we also offer bill payment services, | including TNB electricity bills and Indah Water bills, | with a minimum payment of only RM10."),
 ([40, 41, 42], "And when it comes to payment, we have got you covered. | We accept DuitNow QR and various e-wallets, | including Touch 'n Go eWallet, Setel, | GrabPay, ShopeePay and Boost."),
 ([43], "Simply choose the payment method | that works best for you."),
 ([44], "Now, let me show you | how easy it is to use our service."),
 ([45], "First, contact us through WhatsApp | and tell us which service you need."),
 ([46, 47], "For mobile top-ups, simply provide your mobile number, | telecommunications provider and preferred top-up amount."),
 ([48], "For bill payment, just provide your bill details."),
 ([49], "Next, confirm your order and make your payment | using your preferred payment method."),
 ([50], "Once we receive your payment, | we will process your transaction."),
 ([51, 52], "We will carefully check your details before completing the transaction | to ensure that your payment is processed correctly."),
 ([53, 54], "Once your transaction is successful, | we will send you a confirmation receipt through WhatsApp. | And that's it: simple, convenient and hassle-free."),
 ([55], "Hi guys, looking for affordable mobile top-ups | and convenient bill payment services?"),
 ([56, 57, 58, 59, 60], "At Bunbee.co Click & Pay, mobile top-ups start from only RM5 | and bill payments from RM10. | But wait, we have something for you! | Enjoy RM1 off your mobile top-up | and RM3 off your bill payment | with our special December promotion. | Why pay more when you can save with Bunbee.co? | But hurry up, this promotion is only available for a limited time, | from 1st to 12th December 2026."),
 ([61], "Do not miss this opportunity, | contact us through WhatsApp and enjoy your savings today."),
 ([62], "Terms and conditions apply."),
 ([63], "Your trust and satisfaction mean everything to us."),
 ([64], "Every successful transaction motivates us | to serve you better."),
 ([65], "Thank you for trusting | and supporting our small business."),
]

def norm(w):
    w = w.lower().replace('rm', '')
    return re.sub(r"[^a-z0-9]", '', w)

def build_cues():
    cues = []
    for segs, text in GROUPS:
        ws = [x for x in WORDS if x['seg'] in segs]
        chunks = [c.strip() for c in text.split('|')]
        toks = []  # (chunk index, token)
        for ci, c in enumerate(chunks):
            for t in c.split():
                toks.append((ci, t))
        a = [norm(t) for _, t in toks]
        b = [x['w'] for x in ws]
        times = [None] * len(toks)
        ends = [None] * len(toks)
        for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            for k in range(blk.size):
                times[blk.a + k] = ws[blk.b + k]['s']
                ends[blk.a + k] = ws[blk.b + k]['e']
        g0, g1 = ws[0]['s'], ws[-1]['e']
        # interpolate gaps
        n = len(toks)
        for i in range(n):
            if times[i] is None:
                p = next((j for j in range(i - 1, -1, -1) if times[j] is not None), None)
                q = next((j for j in range(i + 1, n) if times[j] is not None), None)
                tp = ends[p] if p is not None else g0
                tq = times[q] if q is not None else g1
                ip = p if p is not None else -1
                iq = q if q is not None else n
                times[i] = tp + (tq - tp) * (i - ip) / (iq - ip)
                ends[i] = times[i]
        for ci, c in enumerate(chunks):
            idx = [i for i, (k, _) in enumerate(toks) if k == ci]
            st = times[idx[0]]
            en = max(e for e in ends[idx[0]:idx[-1] + 1] if e is not None)
            cues.append({'text': c, 'src_s': st, 'src_e': en})
    out = []
    for c in cues:
        a, b = s2o(c['src_s']), s2o(c['src_e'])
        if b - a < 0.2:
            continue  # inside removed section
        out.append({'text': c['text'], 's': a, 'e': b + 0.25})
    for i in range(len(out) - 1):  # no overlaps, hold short cues
        out[i]['e'] = min(max(out[i]['e'], out[i]['s'] + 1.0), out[i + 1]['s'] - 0.03)
    return out

if __name__ == '__main__':
    cues = build_cues()
    for c in cues:
        print(f"{c['s']:7.2f} {c['e']:7.2f} {c['text']}")
    print('cues', len(cues), 'total', TOTAL)
