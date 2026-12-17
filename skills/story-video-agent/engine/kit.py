# Paper-cutout 2D kit (flat colours, thick ink outline, offset paper shadow), skia-python.
# Written for this project in the style of the 2D Story Video skill (original kit by aivxer not available here).
import skia, math, random

W, H = 1920, 1080
INK = (29, 29, 43)
import os
FONTS = os.environ.get('VID_FONTS', os.path.expanduser('~/vid/fonts')) + '/'
_tf = {}
def tf(name):
    if name not in _tf:
        _tf[name] = skia.Typeface.MakeFromFile(FONTS + name)
    return _tf[name]
HAND = 'Kalam-Bold.ttf'; MARK = 'PermanentMarker-Regular.ttf'; BANG = 'Bangers-Regular.ttf'; BRUSH = 'CaveatBrush-Regular.ttf'; PH = 'PatrickHand-Regular.ttf'

C = dict(sky=(214, 236, 240), sky2=(246, 232, 205), ground=(196, 178, 150), road=(120, 118, 128),
         cream=(250, 243, 225), red=(226, 76, 64), red2=(190, 52, 44), yellow=(250, 204, 72), tape=(247, 214, 110),
         green=(96, 178, 110), teal=(54, 160, 160), blue=(70, 120, 200), navy=(34, 44, 78), night=(26, 32, 58),
         skin=(240, 200, 160), skin2=(200, 150, 110), grey=(150, 152, 162), lgrey=(214, 216, 222), white=(255, 255, 255),
         orange=(240, 140, 60), purple=(120, 90, 170), brown=(140, 96, 64), lime=(170, 230, 90), black=(0, 0, 0),
         pump=(232, 70, 60), pumpw=(245, 245, 240), board=(40, 62, 54), paper=(252, 250, 242), money=(120, 190, 120))

def col(c, a=255):
    if isinstance(c, str): c = C[c]
    return skia.Color(c[0], c[1], c[2], a)

def P(c, a=255, stroke=0, cap=True):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        if cap: p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p

OUT = 6  # outline width
SH = (0, 9)  # paper shadow offset

def _shape(cv, drawfn, fill, outline=True, shadow=True, a=255, ow=OUT):
    if shadow:
        cv.save(); cv.translate(*SH); drawfn(P((0, 0, 0), int(45 * a / 255))); cv.restore()
    drawfn(P(fill, a))
    if outline: drawfn(P(INK, a, ow))

def rect(cv, x, y, w, h, fill, r=14, **k):
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    _shape(cv, lambda p: cv.drawRRect(rr, p), fill, **k)

def circle(cv, x, y, r, fill, **k):
    _shape(cv, lambda p: cv.drawCircle(x, y, r, p), fill, **k)

def poly(cv, pts, fill, close=True, **k):
    path = skia.Path(); path.moveTo(*pts[0])
    for q in pts[1:]: path.lineTo(*q)
    if close: path.close()
    _shape(cv, lambda p: cv.drawPath(path, p), fill, **k)

def line(cv, x1, y1, x2, y2, c=INK, w=OUT, a=255):
    cv.drawLine(x1, y1, x2, y2, P(c, a, w))

def text(cv, s, x, y, size, c=INK, font=HAND, align='c', a=255, outline=0, oc=INK):
    f = skia.Font(tf(font), size)
    wd = f.measureText(s)
    if align == 'c': x -= wd / 2
    elif align == 'r': x -= wd
    if outline: cv.drawString(s, x, y, f, P(oc, a, outline))
    cv.drawString(s, x, y, f, P(c, a))
    return wd

def twidth(s, size, font=HAND):
    return skia.Font(tf(font), size).measureText(s)

# ---------- easing ----------
def clamp(v, a=0., b=1.): return max(a, min(b, v))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def back(t):
    t = clamp(t); s = 1.9
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
def pop(t, t0, dur=0.32):
    """scale 0..1 with overshoot, starting at t0"""
    if t < t0: return 0.
    return back((t - t0) / dur)
def lerp(a, b, k): return a + (b - a) * k

class scaled:
    def __init__(s, cv, x, y, k, rot=0): s.cv, s.x, s.y, s.k, s.r = cv, x, y, k, rot
    def __enter__(s):
        s.cv.save(); s.cv.translate(s.x, s.y); s.cv.rotate(s.r); s.cv.scale(s.k, s.k); return s.cv
    def __exit__(s, *a): s.cv.restore()

# ---------- backgrounds ----------
def bg_day(cv, t=0):
    cv.drawRect(skia.Rect.MakeWH(W, H), P('sky'))
    # soft sun + clouds drift
    cv.drawCircle(1600, 200, 90, P((255, 236, 170)))
    for i, (cx, cy, s) in enumerate([(300, 180, 1.0), (900, 120, 0.8), (1350, 260, 0.7)]):
        x = (cx + t * 18 * (i + 1)) % (W + 400) - 200
        for dx, dy, r in [(0, 0, 50), (50, -20, 60), (110, 0, 48)]:
            cv.drawCircle(x + dx * s, cy + dy * s, r * s, P((255, 255, 255), 230))
    cv.drawRect(skia.Rect.MakeXYWH(0, 780, W, 300), P('ground'))
    cv.drawRect(skia.Rect.MakeXYWH(0, 780, W, 8), P(INK, 60))

def bg_wall(cv, c=(244, 236, 220)):
    cv.drawRect(skia.Rect.MakeWH(W, H), P(c))
    cv.drawRect(skia.Rect.MakeXYWH(0, 820, W, 260), P((214, 196, 170)))
    cv.drawRect(skia.Rect.MakeXYWH(0, 816, W, 8), P(INK, 70))

def bg_night(cv, t=0, lamp_x=960):
    cv.drawRect(skia.Rect.MakeWH(W, H), P('night'))
    random.seed(3)
    for i in range(60):
        x, y = random.random() * W, random.random() * 520
        a = int(120 + 100 * math.sin(t * 2 + i))
        cv.drawCircle(x, y, 2.2, P((255, 255, 230), max(40, a)))
    cv.drawRect(skia.Rect.MakeXYWH(0, 800, W, 280), P((40, 44, 66)))
    # lamp cone
    path = skia.Path(); path.moveTo(lamp_x - 40, 120); path.lineTo(lamp_x + 40, 120); path.lineTo(lamp_x + 480, 1080); path.lineTo(lamp_x - 480, 1080); path.close()
    cv.drawPath(path, P((255, 230, 150), 34))
    line(cv, lamp_x, 0, lamp_x, 100, INK, 5)
    poly(cv, [(lamp_x - 60, 130), (lamp_x + 60, 130), (lamp_x + 30, 95), (lamp_x - 30, 95)], (70, 70, 80), shadow=False)
    cv.drawCircle(lamp_x, 132, 14, P((255, 240, 180)))

def bg_board(cv):
    cv.drawRect(skia.Rect.MakeWH(W, H), P((92, 70, 52)))
    rect(cv, 120, 90, W - 240, H - 220, 'board', r=10, shadow=False, ow=14)
    for i in range(30):
        random.seed(i); x = random.random() * (W - 300) + 150; y = random.random() * 700 + 120
        cv.drawLine(x, y, x + 40, y + 6, P((255, 255, 255), 14, 3))

def bg_flat(cv, c):
    cv.drawRect(skia.Rect.MakeWH(W, H), P(c))

def vignette(cv, k=0.40):
    shader = skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), 1150,
             [skia.Color(0, 0, 0, 0), skia.Color(0, 0, 0, 0), skia.Color(0, 0, 0, int(255 * k))], [0, 0.55, 1])
    p = skia.Paint(Shader=shader); cv.drawRect(skia.Rect.MakeWH(W, H), p)

# ---------- text in scene ----------
def tape(cv, s, x, y, size=46, rot=-3, k=1.0, c='tape'):
    if k <= 0.01: return
    wd = twidth(s, size, MARK) + 50; ht = size * 1.45
    with scaled(cv, x, y, k, rot) as c2:
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-wd / 2, -ht / 2, wd, ht), 4, 4)
        c2.save(); c2.translate(4, 7); c2.drawRRect(rr, P((0, 0, 0), 50)); c2.restore()
        c2.drawRRect(rr, P(c))
        for ex in (-wd / 2, wd / 2):  # torn ends
            for j in range(6):
                c2.drawCircle(ex, -ht / 2 + ht * (j + .5) / 6, 4, P(c))
        text(c2, s, 0, size * 0.36, size, INK, MARK)

def badge(cv, s, k=1.0, x=190, y=120, size=54):
    if k <= 0.01: return
    wd = twidth(s, size, HAND) + 60
    with scaled(cv, x, y, k) as c2:
        rect(c2, 0, 0, wd, size * 1.6, (28, 30, 44), r=22, shadow=True, outline=False)
        text(c2, s, wd / 2, size * 1.15, size, 'yellow', HAND)

def plaque(cv, s, x, y, k=1.0, size=40):
    if k <= 0.01: return
    wd = twidth(s, size, PH) + 60
    with scaled(cv, x, y, k) as c2:
        rect(c2, -wd / 2, -size * 0.8, wd, size * 1.6, (200, 160, 70), r=8)
        text(c2, s, 0, size * 0.32, size, (60, 40, 10), PH)

def bubble(cv, s, x, y, k=1.0, size=44, tail=(-60, 90), maxw=620):
    if k <= 0.01: return
    words = s.split(); lines = []; cur = ''
    for w_ in words:
        if twidth(cur + ' ' + w_, size, HAND) > maxw and cur: lines.append(cur); cur = w_
        else: cur = (cur + ' ' + w_).strip()
    lines.append(cur)
    wd = max(twidth(l, size, HAND) for l in lines) + 70; ht = len(lines) * size * 1.25 + 50
    with scaled(cv, x, y, k) as c2:
        def d(p):
            path = skia.Path(); path.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-wd / 2, -ht / 2, wd, ht), 40, 40))
            tp = skia.Path(); tp.moveTo(-30, ht / 2 - 4); tp.lineTo(30, ht / 2 - 4); tp.lineTo(tail[0], ht / 2 + tail[1] * 0.6); tp.close()
            path = skia.Op(path, tp, skia.PathOp.kUnion_PathOp)
            c2.drawPath(path, p)
        _shape(c2, d, 'white')
        for i, l in enumerate(lines):
            text(c2, l, 0, -ht / 2 + 38 + size * 0.85 + i * size * 1.25, size, INK, HAND)

# ---------- characters ----------
def person(cv, x, y, s=1.0, body='blue', skin='skin', hat=None, talk=0.0, t=0.0, arms=(15, 15), legs=0.0,
           glasses=False, face=1, hair=None, mood='n', item=None, k=1.0):
    """x,y = feet centre. Round head, pill body, stick limbs."""
    if k <= 0.01: return
    with scaled(cv, x, y, s * k) as c2:
        bob = math.sin(t * 2.4) * 3
        # legs
        lp = math.sin(legs) * 22
        line(c2, -22, -120, -22 - lp, 0, INK, 12); line(c2, 22, -120, 22 + lp, 0, INK, 12)
        for sx in (-1, 1):
            c2.drawOval(skia.Rect.MakeXYWH(sx * 22 + (sx * lp) - 22 + sx * 8, -12, 44, 18), P(INK))
        # body pill
        rect(c2, -55, -300 + bob, 110, 200, body, r=50)
        # arms
        for sx, ang in ((-1, arms[0]), (1, arms[1])):
            ax, ay = sx * 50, -260 + bob
            a = math.radians(ang)  # 0 = hanging down, 90 = straight out sideways, 160 = up
            ex, ey = ax + sx * math.sin(a) * 115, ay + math.cos(a) * 115
            line(c2, ax, ay, ex, ey, INK, 11)
            c2.drawCircle(ex, ey, 14, P(skin)); c2.drawCircle(ex, ey, 14, P(INK, 255, 4))
            if item and sx > 0: item(c2, ex, ey)
        # head
        hy = -380 + bob
        circle(c2, 0, hy, 85, skin)
        if hair: poly(c2, [(-82, hy - 20), (-60, hy - 80), (0, hy - 96), (60, hy - 80), (82, hy - 20), (50, hy - 55), (-50, hy - 55)], hair, shadow=False)
        if hat == 'cap':
            poly(c2, [(-84, hy - 30), (-70, hy - 85), (0, hy - 100), (70, hy - 85), (84, hy - 30)], C['navy'], shadow=False)
            rect(c2, 20, hy - 42, 110, 22, C['navy'], r=10, shadow=False)
        elif hat == 'helmet':
            poly(c2, [(-90, hy - 10), (-80, hy - 75), (0, hy - 105), (80, hy - 75), (90, hy - 10)], C['red'], shadow=False)
        elif hat == 'pumpcap':
            poly(c2, [(-84, hy - 30), (-70, hy - 85), (0, hy - 100), (70, hy - 85), (84, hy - 30)], C['pump'], shadow=False)
            rect(c2, -130, hy - 42, 110, 22, C['pump'], r=10, shadow=False)
        # eyes (blink)
        blink = (t % 2.3) < 0.12
        for ex in (-30 * face, 30 * face):
            if blink: line(c2, ex - 10, hy - 5, ex + 10, hy - 5, INK, 5)
            else: c2.drawCircle(ex + 6 * face, hy - 5, 9, P(INK))
        if mood == 'worried':
            line(c2, -45, hy - 35, -15, hy - 28, INK, 5); line(c2, 45, hy - 35, 15, hy - 28, INK, 5)
        if mood == 'smug':
            line(c2, -45, hy - 28, -15, hy - 34, INK, 5); line(c2, 45, hy - 28, 15, hy - 34, INK, 5)
        if glasses:
            for ex in (-30, 30): c2.drawCircle(ex, hy - 5, 22, P(INK, 255, 5))
            line(c2, -8, hy - 5, 8, hy - 5, INK, 5)
        # mouth
        op = 0
        if talk > 0:
            ph = int(t * 10) // 1  # held ~3 frames
            op = [0.2, 0.9, 0.5, 1.0, 0.3, 0.7][ph % 6] * talk
        if op > 0.15:
            c2.drawOval(skia.Rect.MakeXYWH(-16, hy + 28, 32, 10 + 26 * op), P((120, 30, 40)))
            c2.drawOval(skia.Rect.MakeXYWH(-16, hy + 28, 32, 10 + 26 * op), P(INK, 255, 4))
        else:
            path = skia.Path(); path.moveTo(-22, hy + 34)
            if mood == 'worried': path.quadTo(0, hy + 22, 22, hy + 34)
            else: path.quadTo(0, hy + 52, 22, hy + 34)
            c2.drawPath(path, P(INK, 255, 5))

# ---------- props ----------
def digital(cv, s, x, y, size, c=(255, 80, 60)):
    text(cv, s, x, y, size, c, BANG, 'r')

def dispenser(cv, x, y, s=1.0, litre='1.00', rs='313', xray=0.0, t=0.0, label=True, glow=None):
    """x,y = base centre; ~ 300 wide, 620 tall at s=1"""
    with scaled(cv, x, y, s) as c2:
        rect(c2, -170, -640, 340, 640, 'pump', r=26)
        rect(c2, -150, -610, 300, 230, (30, 34, 40), r=16)
        if glow: c2.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-150, -610, 300, 230), 16, 16), P(glow, 90))
        text(c2, 'LITRE', -130, -560, 30, (170, 170, 180), PH, 'l')
        digital(c2, litre, 130, -480, 86)
        text(c2, 'RUPAY', -130, -440, 30, (170, 170, 180), PH, 'l')
        digital(c2, rs, 130, -395, 56, (255, 200, 80))
        rect(c2, -150, -350, 300, 300, 'pumpw', r=14)
        if label: text(c2, 'PETROL', 0, -280, 52, 'pump', BANG)
        # hose + nozzle
        path = skia.Path(); path.moveTo(170, -330); path.cubicTo(260, -300, 260, -120, 200, -60)
        c2.drawPath(path, P(INK, 255, 16))
        rect(c2, 170, -360, 60, 90, (60, 60, 70), r=10)
        if xray > 0:
            a = int(230 * xray)
            c2.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-150, -350, 300, 300), 14, 14), P((20, 60, 90), a))
            # motor (flows) and counter (counts)
            if xray > 0.5:
                aa = int(255 * (xray - 0.5) * 2)
                rect(c2, -130, -320, 110, 110, (80, 200, 230), r=10, a=aa, shadow=False)
                text(c2, 'FLOW', -75, -255, 28, INK, PH, a=aa)
                rect(c2, 20, -320, 110, 110, (250, 220, 90), r=10, a=aa, shadow=False)
                text(c2, 'COUNT', 75, -255, 28, INK, PH, a=aa)
                for i in range(4):
                    ph = (t * 1.2 + i / 4) % 1
                    c2.drawCircle(-75, -190 + ph * 120, 9, P((80, 200, 230), aa))

def chip(cv, x, y, s=1.0, rot=0, blink=0.0, c=(40, 120, 70)):
    with scaled(cv, x, y, s, rot) as c2:
        for i in range(5):
            line(c2, -70 + i * 35, -60, -70 + i * 35, -78, (200, 200, 200), 8)
            line(c2, -70 + i * 35, 60, -70 + i * 35, 78, (200, 200, 200), 8)
        rect(c2, -95, -60, 190, 120, c, r=12)
        rect(c2, -40, -30, 80, 60, (30, 30, 34), r=6, shadow=False)
        a = int(255 * (0.5 + 0.5 * math.sin(blink * 8)))
        c2.drawCircle(70, -38, 9, P((255, 60, 60), a))

def phone(cv, x, y, s=1.0, rot=0, screen=None, t=0.0):
    with scaled(cv, x, y, s, rot) as c2:
        rect(c2, -130, -250, 260, 500, (30, 30, 36), r=36)
        c2.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-112, -215, 224, 430), 18, 18), P((240, 244, 250)))
        if screen: screen(c2, t)

def tank_cut(cv, x, y, w, h, level, t=0, label=None, fuel=(250, 170, 60)):
    rect(cv, x, y, w, h, (200, 205, 215), r=40)
    lh = (h - 24) * clamp(level)
    if lh > 2:
        cv.save(); cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 12, y + 12, w - 24, h - 24), 30, 30))
        path = skia.Path(); top = y + h - 12 - lh
        path.moveTo(x, top)
        for i in range(21):
            xx = x + w * i / 20; path.lineTo(xx, top + math.sin(t * 4 + i * 0.7) * 6)
        path.lineTo(x + w, y + h); path.lineTo(x, y + h); path.close()
        cv.drawPath(path, P(fuel)); cv.restore()
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 40, 40), P(INK, 255, OUT))

def jug(cv, x, y, s, level, lab, fuel=(250, 170, 60)):
    with scaled(cv, x, y, s) as c2:
        tank_cut(c2, -110, -300, 220, 300, level, label=None, fuel=fuel)
        text(c2, lab, 0, 70, 54, INK, MARK)

def coin(cv, x, y, r=34):
    circle(cv, x, y, r, (250, 200, 70)); text(cv, 'Rs', x, y + r * 0.35, r * 0.9, (150, 100, 20), BANG)

def note(cv, x, y, s=1.0, rot=0):
    with scaled(cv, x, y, s, rot) as c2:
        rect(c2, -90, -45, 180, 90, 'money', r=8)
        c2.drawCircle(0, 0, 26, P((90, 150, 90))); text(c2, '5000', 0, 12, 30, INK, BANG)

def calendar(cv, x, y, s, day, month, year, flip=0.0):
    with scaled(cv, x, y, s) as c2:
        rect(c2, -220, -260, 440, 520, 'paper', r=18)
        rect(c2, -220, -260, 440, 120, 'red', r=18)
        text(c2, f'{month} {year}', 0, -180, 58, 'white', BANG)
        text(c2, str(day), 0, 150, 260, INK, BANG)
        if flip > 0:
            k = 1 - flip
            c2.save(); c2.translate(0, -140); c2.scale(1, max(0.02, k))
            rect(c2, -220, 0, 440, 400, (240, 236, 226), r=10, shadow=False)
            c2.restore()
        for i in range(4): c2.drawCircle(-150 + i * 100, -260, 14, P(INK))

def van(cv, x, y, s=1.0, label='NCCIA'):
    with scaled(cv, x, y, s) as c2:
        rect(c2, -260, -220, 520, 180, 'white', r=30)
        rect(c2, 120, -200, 110, 80, (170, 210, 235), r=12)
        rect(c2, -260, -110, 520, 26, 'navy', r=0, shadow=False)
        text(c2, label, -60, -135, 56, 'navy', BANG)
        for wx in (-150, 150):
            circle(c2, wx, -30, 48, (40, 40, 46)); c2.drawCircle(wx, -30, 18, P((180, 180, 190)))

def sealed(cv, x, y, w, k=1.0, rot=-8, s='SEALED'):
    if k <= 0.01: return
    with scaled(cv, x, y, k, rot) as c2:
        rect(c2, -w / 2, -40, w, 80, (250, 220, 60), r=4)
        for i in range(int(w // 80)):
            poly(c2, [(-w / 2 + i * 80, -40), (-w / 2 + i * 80 + 40, -40), (-w / 2 + i * 80, 40)], (30, 30, 30), shadow=False, outline=False)
        rect(c2, -150, -32, 300, 64, (250, 220, 60), r=4, shadow=False, outline=False)
        text(c2, s, 0, 20, 56, INK, BANG)

def stamp(cv, s, x, y, k, rot=-12, c='red'):
    if k <= 0.01: return
    with scaled(cv, x, y, 1 + (1 - min(k, 1)) * 1.4, rot) as c2:
        a = int(255 * clamp(k))
        wd = twidth(s, 90, BANG) + 60
        c2.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-wd / 2, -70, wd, 130), 14, 14), P(c, a, 10))
        text(c2, s, 0, 30, 90, c, BANG, a=a)

def check(cv, x, y, s, k=1.0, c='green'):
    if k <= 0.01: return
    with scaled(cv, x, y, s * k) as c2:
        path = skia.Path(); path.moveTo(-60, 0); path.lineTo(-15, 50); path.lineTo(70, -60)
        c2.drawPath(path, P(INK, 255, 34)); c2.drawPath(path, P(c, 255, 20))

def cross(cv, x, y, s, k=1.0):
    if k <= 0.01: return
    with scaled(cv, x, y, s * k) as c2:
        for a, b in (((-60, -60), (60, 60)), ((60, -60), (-60, 60))):
            c2.drawLine(*a, *b, P(INK, 255, 34)); c2.drawLine(*a, *b, P('red', 255, 20))

def qmark(cv, x, y, s=1.0, k=1.0, c='red', rot=8):
    if k <= 0.01: return
    with scaled(cv, x, y, s * k, rot) as c2:
        text(c2, '?', 0, 90, 260, c, BANG, outline=14)

def arrow(cv, x1, y1, x2, y2, c=INK, w=14, prog=1.0):
    x2 = lerp(x1, x2, prog); y2 = lerp(y1, y2, prog)
    cv.drawLine(x1, y1, x2, y2, P(c, 255, w))
    a = math.atan2(y2 - y1, x2 - x1)
    for d in (2.5, -2.5):
        cv.drawLine(x2, y2, x2 + math.cos(a + d) * 40, y2 + math.sin(a + d) * 40, P(c, 255, w))

def gauge(cv, x, y, r, val, label='FUEL'):
    circle(cv, x, y, r, (40, 42, 50))
    for i in range(9):
        a = math.radians(210 - i * 30)
        line(cv, x + math.cos(a) * r * 0.75, y - math.sin(a) * r * 0.75, x + math.cos(a) * r * 0.9, y - math.sin(a) * r * 0.9, 'white', 6)
    text(cv, 'E', x - r * 0.55, y + r * 0.45, r * 0.25, 'red', BANG); text(cv, 'F', x + r * 0.55, y + r * 0.45, r * 0.25, 'white', BANG)
    a = math.radians(210 - 240 * clamp(val))
    line(cv, x, y, x + math.cos(a) * r * 0.7, y - math.sin(a) * r * 0.7, (255, 90, 60), 12)
    cv.drawCircle(x, y, 16, P('white'))
    text(cv, label, x, y + r * 0.7, r * 0.18, (200, 200, 210), PH)

def bike(cv, x, y, s=1.0):
    with scaled(cv, x, y, s) as c2:
        for wx in (-170, 170):
            circle(c2, wx, -70, 70, (40, 40, 46)); c2.drawCircle(wx, -70, 26, P((190, 190, 200)))
        poly(c2, [(-170, -70), (-60, -170), (90, -170), (170, -70), (60, -100), (-60, -100)], 'red')
        rect(c2, -90, -215, 150, 50, (40, 40, 46), r=20)
        line(c2, 120, -170, 150, -260, INK, 10); line(c2, 120, -260, 190, -260, INK, 10)

def car(cv, x, y, s=1.0, c='blue'):
    with scaled(cv, x, y, s) as c2:
        poly(c2, [(-250, -60), (-240, -150), (-130, -160), (-80, -240), (110, -240), (170, -160), (250, -140), (250, -60)], c)
        rect(c2, -60, -225, 80, 60, (190, 225, 245), r=8, shadow=False); rect(c2, 40, -225, 70, 60, (190, 225, 245), r=8, shadow=False)
        for wx in (-150, 150):
            circle(c2, wx, -50, 52, (40, 40, 46)); c2.drawCircle(wx, -50, 18, P((190, 190, 200)))

def map_lahore(cv, x, y, s=1.0, outline_pts=None):
    with scaled(cv, x, y, s) as c2:
        pts = [(-380, -200), (-200, -300), (60, -290), (300, -220), (390, -40), (330, 200), (100, 300), (-180, 280), (-360, 140), (-420, -40)]
        poly(c2, pts, (230, 222, 196))
        path = skia.Path(); path.moveTo(-420, -120); path.cubicTo(-200, -60, -100, -260, 120, -300)
        c2.drawPath(path, P((110, 170, 220), 255, 26))  # river Ravi
        for i in range(6):
            c2.drawLine(-380 + i * 140, -260, -340 + i * 140, 280, P((200, 190, 160), 255, 6))
            c2.drawLine(-400, -200 + i * 90, 380, -180 + i * 90, P((200, 190, 160), 255, 6))

def pin(cv, x, y, k=1.0, c='red'):
    if k <= 0.01: return
    with scaled(cv, x, y, k) as c2:
        poly(c2, [(0, 0), (-34, -60), (34, -60)], c)
        circle(c2, 0, -78, 40, c); c2.drawCircle(0, -78, 15, P('white'))

PK = [(61.6,25.2),(66.5,25.4),(67.5,24.0),(68.8,23.7),(71.1,24.4),(70.0,25.7),(70.5,26.8),(72.2,28.0),(73.5,29.9),(74.5,31.1),(75.3,32.3),(74.6,33.0),(74.0,34.0),(77.0,35.5),(75.5,36.8),(73.5,36.9),(71.5,36.5),(71.1,35.2),(70.0,34.0),(69.5,33.0),(69.3,31.9),(67.7,31.3),(66.4,29.9),(63.5,29.5),(61.5,29.6),(62.8,28.3),(63.2,26.7),(61.8,26.2)]
def pk_xy(lon, lat, x=960, y=560, s=1.15):
    return x + (lon - 69.3) * 55 * s, y - (lat - 30.3) * 62 * s
def pakistan(cv, x=960, y=560, s=1.15, c=(212, 226, 196)):
    pts = [pk_xy(lo, la, x, y, s) for lo, la in PK]
    poly(cv, pts, c)
    path = skia.Path(); path.moveTo(*pts[0])
    for q in pts[1:]: path.lineTo(*q)
    path.close(); return path
