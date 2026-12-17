from kit import *

def clip_item(c2, x, y):
    rect(c2, x - 30, y - 70, 70, 90, (190, 150, 100), r=6, shadow=False); rect(c2, x - 22, y - 60, 54, 72, 'paper', r=4, shadow=False, ow=3)
def phone_item(c2, x, y):
    rect(c2, x - 18, y - 60, 40, 72, (30, 30, 36), r=8, shadow=False); c2.drawRect(skia.Rect.MakeXYWH(x - 12, y - 52, 28, 50), P((120, 220, 255)))

CAST = {
 'biker': dict(body='blue', hat='helmet'),
 'attendant': dict(body='pump', hat='pumpcap'),
 'agent': dict(body='navy', hat='cap'),
 'inspector': dict(body='teal', glasses=True, item=clip_item, hair=(60, 40, 30)),
 'customer': dict(body='orange', hair=(50, 34, 24)),
 'kitmaker': dict(body='grey', hair=(40, 30, 20)),
 'appdev': dict(body='purple', glasses=True, hair=(30, 30, 30)),
 'owner': dict(body=(120, 84, 56), hair=(30, 24, 20)),
 'you': dict(body='green', hair=(40, 30, 20)),
}
def who(cv, name, x, y, s, t, **kw):
    a = dict(CAST[name]); a.update(kw); person(cv, x, y, s, t=t, **a)

# ---------------- shot functions: f(cv, t, d, **args) ----------------
def s_meter(cv, t, d, litre_to=1.0, rs_to=313, tapes=(), night=False):
    (bg_night(cv, t) if night else bg_day(cv, t))
    k = ease(t / max(0.1, d * 0.75))
    dispenser(cv, 960, 1000, 1.45, f'{litre_to * k:.2f}', f'{int(rs_to * k)}', t=t)
    for (s_, x, y, t0) in tapes: tape(cv, s_, x, y, k=pop(t, t0))

def s_tank(cv, t, d, level=0.7, lab='700 ml', sub='1 LITRE ke paise'):
    bg_wall(cv)
    lv = lerp(0, level, ease(t / (d * 0.6)))
    tank_cut(cv, 560, 240, 800, 560, lv, t)
    # 1 litre mark line
    y1 = 240 + 12 + (560 - 24) * (1 - 1.0)
    cv.drawLine(560, y1 + 4, 1360, y1 + 4, P('red', 255, 6))
    tape(cv, sub, 960, 200, k=pop(t, 0.2))
    tape(cv, lab, 1500, 240 + 12 + (560 - 24) * (1 - lv), size=60, rot=4, k=pop(t, d * 0.55))

def s_map4(cv, t, d, names=False, money_at=None, q=False):
    bg_flat(cv, (186, 214, 214))
    map_lahore(cv, 960, 560, 1.35)
    pts = [(-200, 120, 'Johar Town'), (250, 40, 'Lahore Cantt'), (-120, -200, 'Gulshan-e-Ravi'), (60, -60, 'Bund Road')]
    for i, (px, py, nm) in enumerate(pts):
        t0 = 0.25 + i * (d * 0.8 / 4 if names else 0.25)
        k = pop(t, t0)
        pin(cv, 960 + px * 1.35, 560 + py * 1.35, k)
        if names: tape(cv, nm, 960 + px * 1.35, 560 + py * 1.35 + 50, size=38, rot=(-4 if i % 2 else 3), k=pop(t, t0 + 0.1))
    badge(cv, 'LAHORE', 1)
    if money_at is not None:
        k = pop(t, money_at)
        if k > 0:
            with scaled(cv, 1500, 300, k) as c2:
                rect(c2, -230, -90, 460, 180, 'paper', r=20)
                text(c2, 'Rs 40 crore', 0, 25, 84, 'red', BANG)
                text(c2, '1 saal, 4 pumps', 0, 75, 36, INK, HAND)
    if q: qmark(cv, 1520, 400, 1.2, pop(t, 0.3))

def s_nocut(cv, t, d):
    bg_wall(cv)
    # pipe + scissors cross
    rect(cv, 220, 420, 620, 90, (150, 152, 162), r=40)
    text(cv, 'pipe', 530, 380, 50, INK, MARK)
    cross(cv, 530, 470, 1.0, pop(t, 0.3))
    dispenser(cv, 1400, 960, 0.9, '1.00', '313', label=False)
    cross(cv, 1400, 560, 1.2, pop(t, d * 0.5))

def s_kitphone(cv, t, d):
    bg_wall(cv, (236, 238, 244))
    chip(cv, 700, 520, 1.6 * pop(t, 0.15), blink=t)
    tape(cv, 'digital kit', 700, 760, k=pop(t, 0.35))
    phone(cv, 1250, 540, 0.95 * pop(t, d * 0.5), rot=6, screen=app_screen, t=t)
    tape(cv, 'mobile app', 1250, 860, k=pop(t, d * 0.5 + 0.2))

def app_screen(c2, t, pct=None, title='Home Load'):
    rect(c2, -112, -215, 224, 90, (230, 70, 60), r=18, shadow=False, outline=False)
    text(c2, title, 0, -155, 40, 'white', BANG)
    text(c2, 'level', 0, -40, 34, INK, HAND)
    v = pct if pct is not None else 0.1 + 0.2 * (0.5 + 0.5 * math.sin(t * 2))
    rect(c2, -90, 10, 180, 26, (210, 210, 220), r=13, shadow=False, ow=4)
    c2.drawCircle(-90 + 180 * v / 0.4, 23, 26, P('red')); c2.drawCircle(-90 + 180 * v / 0.4, 23, 26, P(INK, 255, 4))
    text(c2, f'-{int(round(v * 100))}%', 0, 130, 70, 'red', BANG)

def s_title(cv, t, d):
    bg_night(cv, t, 960)
    dispenser(cv, 960, 1000, 1.0, '1.00', '313', glow=(255, 80, 60) if (t % 1.2) < 0.6 else None)
    plaque(cv, 'Pakistan ka sab se khamosh scam', 960, 220, pop(t, 0.2), 54)
    vignette(cv, 0.46)

def s_queue(cv, t, d):
    bg_day(cv, t)
    dispenser(cv, 360, 960, 0.85, f'{(t * 0.9) % 9:.2f}', '...', label=False)
    for i in range(4):
        x = 760 + i * 300 - (ease(t / d) * 120)
        if i % 2: bike(cv, x, 990, 0.6)
        else: car(cv, x + 40, 990, 0.55, ['blue', 'green', 'orange'][i % 3])
    calendar(cv, 1650, 300, 0.42, 'HAR', 'ROZ', '', 0)

def s_calendar(cv, t, d):
    bg_wall(cv)
    fl = (t * 4) % 1 if t < d * 0.55 else 0
    day = 28 if t >= d * 0.55 else 20 + int(t * 4) % 8
    calendar(cv, 960, 520, 1.25, day, 'NOV', '2026', fl)

def s_raid(cv, t, d):
    bg_night(cv, t, 1500)
    van(cv, 380, 980, 1.0)
    for i in range(4):
        x = 700 + i * 230 + ease(t / d) * 160
        who(cv, 'agent', x, 1000, 0.62, t + i, legs=t * 6 + i, arms=(25, 25))
        text(cv, 'NCCIA', x, 1000 - 0.62 * 200, 30, 'yellow', BANG)
    badge(cv, '4 TEAMEIN', pop(t, 0.4))

def s_seal(cv, t, d, n1=4, l1='pumps seal', n2=14, l2='giraftaar'):
    bg_day(cv, t)
    for i in range(3):
        dispenser(cv, 420 + i * 360, 980, 0.75, '0.00', '0', label=False)
    sealed(cv, 780, 640, 1300, pop(t, 0.2))
    badge(cv, f'{n1} {l1}', pop(t, 0.35))
    k = pop(t, d * 0.45)
    if k > 0:
        with scaled(cv, 1620, 330, k) as c2:
            rect(c2, -170, -120, 340, 240, 'paper', r=20)
            text(c2, str(n2), 0, 40, 140, 'red', BANG)
            text(c2, l2, 0, 100, 40, INK, HAND)

def s_evidence(cv, t, d):
    bg_wall(cv)
    rect(cv, 160, 640, 1600, 60, (150, 104, 70), r=8)
    n1 = min(10, int(clamp(t / (d * 0.35)) * 10 + 0.001))
    for i in range(n1):
        chip(cv, 300 + (i % 5) * 150, 470 + (i // 5) * 130, 0.55, rot=(i * 7) % 15 - 7)
    n2 = min(14, int(clamp((t - d * 0.4) / (d * 0.3)) * 14 + 0.001))
    for i in range(n2):
        phone(cv, 1130 + (i % 7) * 85, 470 + (i // 7) * 170, 0.28, rot=(i * 11) % 20 - 10)
    tape(cv, f'{n1} kits', 640, 820, k=pop(t, 0.2))
    tape(cv, f'{n2} phones', 1380, 820, rot=3, k=pop(t, d * 0.4))

def s_qkit(cv, t, d):
    bg_wall(cv, (236, 238, 244))
    chip(cv, 960, 560, 2.0, blink=t)
    qmark(cv, 1340, 420, 1.0, pop(t, 0.3))

def s_xray(cv, t, d, stage=1):
    bg_wall(cv, (230, 236, 244))
    xr = 1.0 if stage > 1 else ease(t / (d * 0.6))
    dispenser(cv, 960, 1030, 1.5, '1.00', '313', xray=xr, t=t, label=False)
    if stage == 1: tape(cv, 'andar se computer', 1500, 300, k=pop(t, d * 0.5))
    if stage >= 3:
        k = 1 if stage > 3 else ease((t - 0.2) / 0.8)
        cx = lerp(1700, 960, k)
        chip(cv, cx, 1030 - 1.5 * 270, 0.7, blink=t, c=(200, 40, 40))
        if stage == 3: tape(cv, 'beech mein kit', 1500, 260, k=pop(t, 1.0))
    if stage == 4:
        for i in range(5):
            ph = (t * 1.5 + i / 5) % 1
            x = lerp(960 - 1.5 * 75, 960 + 1.5 * 75, ph)
            cv.drawCircle(x, 1030 - 1.5 * 250, 16, P('red' if ph > 0.5 else (80, 200, 230)))
        tape(cv, 'signal badla', 1500, 260, k=pop(t, 0.3))

def s_split(cv, t, d, meter='1.00', level=0.7):
    bg_wall(cv)
    dispenser(cv, 520, 1000, 1.05, meter, '313', label=False)
    tape(cv, 'meter: 1 litre', 520, 220, k=pop(t, 0.2))
    tank_cut(cv, 1100, 330, 560, 520, level * ease(t / (d * 0.5)), t)
    tape(cv, 'tanki: kam', 1380, 260, rot=4, k=pop(t, d * 0.45))

def s_percent(cv, t, d):
    bg_board(cv)
    text(cv, 'kitna kam?', 960, 260, 90, 'white', BRUSH)
    k = ease(t / (d * 0.7))
    rect(cv, 360, 460, 1200, 140, (70, 90, 80), r=20, shadow=False, ow=6)
    v = lerp(0.10, 0.30, k)
    rect(cv, 360 + 1200 * (1 - v), 460, 1200 * v, 140, 'red', r=20, shadow=False)
    text(cv, f'{int(round(v * 100))}%', 960, 760, 160, 'yellow', BANG)

def s_jugs(cv, t, d):
    bg_wall(cv)
    jug(cv, 640, 780, 1.4, 1.0, '1 litre (paise)')
    jug(cv, 1280, 780, 1.4 * pop(t, 0.5), 0.7 * ease((t - 0.6) / 1.0), '700 ml (mila)')

def s_think(cv, t, d):
    bg_wall(cv)
    who(cv, 'you', 820, 1000, 1.0, t, arms=(15, 150), mood='worried')
    qmark(cv, 1200, 380, 1.1, pop(t, 0.4))

def s_eye(cv, t, d):
    bg_day(cv, t)
    car(cv, 700, 990, 1.2, 'blue')
    circle(cv, 1450, 400, 150, 'white')
    cv.drawCircle(1450, 400, 55, P(INK))
    cross(cv, 1450, 400, 1.6, pop(t, 0.5))

def s_nozzle(cv, t, d):
    bg_flat(cv, (22, 24, 34))
    tank_cut(cv, 420, 360, 1080, 520, 0.25 + 0.15 * ease(t / d), t, fuel=(120, 90, 50))
    line(cv, 960, 0, 960, 420, INK, 40); rect(cv, 900, 360, 120, 120, (60, 60, 70), r=14)
    for i in range(6):
        ph = (t * 2 + i / 6) % 1
        cv.drawCircle(960, 480 + ph * 300, 12, P((250, 170, 60)))
    tape(cv, 'band tanki', 1500, 300, k=pop(t, 0.6))
    vignette(cv, 0.6)

def s_gauge(cv, t, d, tag=None):
    bg_flat(cv, (60, 64, 80))
    v = 0.30 + 0.05 * ease(t / d)
    gauge(cv, 960, 560, 330, v)
    if tag: tape(cv, tag, 1500, 300, k=pop(t, 0.4))

def s_meterthief(cv, t, d):
    bg_night(cv, t, 700)
    dispenser(cv, 700, 1000, 1.1, '1.00', '313', label=False)
    # shadow hand with phone
    k = ease((t - 0.6) / 0.8)
    x = lerp(2100, 1350, k)
    rect(cv, x, 520, 700, 70, (20, 20, 28), r=35, shadow=False, outline=False)
    phone(cv, x - 20, 520, 0.5, rot=-10, screen=lambda c2, tt: app_screen(c2, tt, 0.3), t=t)
    tape(cv, 'meter = chor ke qabze mein', 760, 200, k=pop(t, d * 0.45))

def s_milk(cv, t, d):
    bg_wall(cv)
    jug(cv, 600, 780, 1.3, 0.8, 'doodh: dikhta hai', fuel=(250, 250, 250))
    check(cv, 600, 280, 1.0, pop(t, 0.4))
    dispenser(cv, 1350, 1000, 0.95, '1.00', '313', label=False)
    qmark(cv, 1600, 300, 0.8, pop(t, d * 0.55))

def s_phone(cv, t, d, pct=None, tapes=()):
    bg_wall(cv, (236, 238, 244))
    phone(cv, 960, 560, 1.45 * pop(t, 0.1), screen=lambda c2, tt: app_screen(c2, tt, pct if pct is not None else lerp(0.0, 0.3, ease(t / d))), t=t)
    for (s_, x, y, t0) in tapes: tape(cv, s_, x, y, k=pop(t, t0))

def s_attendant_phone(cv, t, d):
    bg_day(cv, t)
    dispenser(cv, 1350, 990, 1.0, '1.00', '313', label=False)
    who(cv, 'attendant', 700, 1000, 0.95, t, arms=(15, 100), item=phone_item)
    phone(cv, 1700, 380, 0.55, rot=8, screen=lambda c2, tt: app_screen(c2, tt, lerp(0, 0.3, ease(t / d))), t=t)

def s_arrest(cv, t, d):
    bg_wall(cv)
    names = [('appdev', 'app developer'), ('appdev', 'app developer'), ('kitmaker', 'kit banane wala')]
    for i, (nm, lab) in enumerate(names):
        t0 = 0.2 + i * (d * 0.6 / 3)
        who(cv, nm, 520 + i * 440, 980, 0.8 * pop(t, t0), t + i, arms=(10, 10))
        tape(cv, lab, 520 + i * 440, 620, size=36, rot=(-3 + i * 3), k=pop(t, t0 + 0.15))
    tape(cv, 'ilzaam (NCCIA)', 960, 150, size=44, k=pop(t, 0.5))

def s_chain(cv, t, d, hi=-1, red_last=False):
    bg_wall(cv, (238, 240, 236))
    names = [('kitmaker', 'kit wala'), ('appdev', 'app wale'), ('owner', 'pump malik'), ('you', 'aap')]
    for i, (nm, lab) in enumerate(names):
        x = 300 + i * 440
        s = 0.82 * (1.12 if i == hi else 1.0)
        a = 1.0 if (hi < 0 or i == hi) else 0.5
        who(cv, nm, x, 960, s, t + i, mood=('worried' if nm == 'you' else 'smug' if i == hi else 'n'))
        tape(cv, lab, x, 330, size=44, rot=(i % 2) * 4 - 2, k=1.0)
        if i < 3: arrow(cv, x + 120, 680, x + 310, 680, INK, 10)
        if a < 1: cv.drawRect(skia.Rect.MakeXYWH(x - 170, 380, 340, 600), P((238, 240, 236), 130))
    if hi == 2:
        for i in range(5):
            ph = (t * 1.3 + i / 5) % 1
            note(cv, lerp(1620, 1180, ph), 520 - math.sin(ph * 3.14) * 140, 0.5, rot=ph * 90)
    if hi == 3: tape(cv, 'poora paisa, adhoora petrol', 1380, 200, size=40, k=pop(t, 0.4))
    if red_last:
        k = pop(t, d * 0.5)
        if k > 0:
            with scaled(cv, 1620, 210, k) as c2:
                text(c2, 'NUQSAAN', 0, 0, 90, 'red', BANG, outline=10)

def s_skit(cv, t, d, talk=None, bubble_txt=None, bx=0, stop=False):
    bg_day(cv, t)
    dispenser(cv, 1000, 980, 0.95, '...', '...', label=False)
    xb = 560 if not stop else lerp(-200, 560, ease(t / (d * 0.8)))
    bike(cv, xb, 1000, 0.75)
    who(cv, 'biker', xb - 30, 900, 0.8, t, talk=1.0 if talk == 'biker' else 0, mood='worried', arms=(30, 60))
    who(cv, 'attendant', 1350, 1000, 0.85, t, talk=1.0 if talk == 'att' else 0, mood='smug' if talk == 'att' else 'n', arms=(15, 50))
    if bubble_txt: bubble(cv, bubble_txt, bx, 260, pop(t, 0.15), 44, tail=(-60 if bx > 900 else 60, 90))

def s_meterfull(cv, t, d):
    s_split(cv, t, d)
    stamp(cv, 'TANKI NAHI', 1380, 520, pop(t, d * 0.55))

def s_sub(cv, t, d):
    bg_wall(cv, (246, 236, 236))
    who(cv, 'you', 700, 1000, 0.95, t, arms=(15, 150))
    k = pop(t, 0.3)
    with scaled(cv, 1300, 480, k, -4) as c2:
        rect(c2, -280, -90, 560, 180, 'red', r=30)
        text(c2, 'SUBSCRIBE', 0, 30, 90, 'white', BANG)
    # bell
    if k > 0:
        with scaled(cv, 1660, 280, pop(t, 0.8), math.sin(t * 12) * 12) as c2:
            poly(c2, [(-60, 50), (-50, -30), (0, -70), (50, -30), (60, 50)], 'yellow'); c2.drawCircle(0, 62, 14, P(INK))

def s_card(cv, t, d, s1='', s2='', accent=None):
    bg_flat(cv, (0, 0, 0))
    full = (s1 + ' ' + s2).strip()
    words = full.split()
    n = int(clamp(t / max(0.4, d * 0.55)) * len(words) + 0.999) if t > 0.05 else 0
    shown = words[:n]
    lines, cur = [], []
    for w_ in shown:
        if twidth(' '.join(cur + [w_]), 118, BRUSH) > 1450: lines.append(cur); cur = [w_]
        else: cur.append(w_)
    if cur: lines.append(cur)
    y0 = 540 - (len(lines) - 1) * 75
    for i, l in enumerate(lines):
        x = 960 - twidth(' '.join(l), 118, BRUSH) / 2
        for w_ in l:
            ww = twidth(w_ + ' ', 118, BRUSH)
            text(cv, w_, x, y0 + i * 150, 118, 'lime' if accent and accent.lower() in w_.lower() else 'white', BRUSH, 'l')
            x += ww

def s_coins(cv, t, d):
    bg_wall(cv)
    n = int(clamp(t / (d * 0.7)) * 30)
    for i in range(n):
        random.seed(i)
        coin(cv, 760 + (i % 8) * 56 + random.random() * 10, 860 - (i // 8) * 50, 40)
    tape(cv, 'Rs 40 crore', 960, 300, size=70, k=pop(t, 0.2))
    qmark(cv, 1500, 450, 0.9, pop(t, d * 0.5))

def s_pocket(cv, t, d):
    bg_wall(cv)
    who(cv, 'you', 700, 1000, 1.0, t, mood='worried', arms=(15, 15))
    for i in range(6):
        ph = (t * 0.9 + i / 6) % 1
        note(cv, lerp(760, 1600, ph), 620 - math.sin(ph * 3.14) * 300, 0.55, rot=ph * 200)
    dispenser(cv, 1650, 1000, 0.7, '1.00', '313', label=False)

def s_priceboard(cv, t, d):
    bg_day(cv, t)
    line(cv, 960, 1000, 960, 620, INK, 20)
    rect(cv, 610, 200, 700, 440, (30, 34, 40), r=24)
    text(cv, 'PETROL', 960, 300, 70, 'white', BANG)
    v = int(313 * ease(t / (d * 0.6)))
    text(cv, f'Rs {v}', 960, 470, 150, (255, 200, 80), BANG)
    text(cv, 'per litre', 960, 570, 50, (200, 200, 210), HAND)

def s_calc(cv, t, d, rows):
    bg_board(cv)
    for i, (s_, t0, c) in enumerate(rows):
        if t >= t0:
            n = int(clamp((t - t0) / 0.6) * len(s_) + 0.999)
            text(cv, s_[:n], 960, 330 + i * 190, 110, c, BRUSH)

def s_riders(cv, t, d):
    bg_day(cv, t)
    labs = ['rickshaw', 'taxi', 'delivery']
    for i in range(3):
        x = 380 + i * 580
        if i == 1: car(cv, x, 990, 0.7, 'yellow')
        else: bike(cv, x, 990, 0.7)
        tape(cv, labs[i], x, 560, size=46, rot=(i - 1) * 3, k=pop(t, 0.2 + i * 0.4))
    badge(cv, 'din mein 2 baar  x  30 din', pop(t, d * 0.55), x=540, y=80)

def s_hisaab(cv, t, d):
    bg_wall(cv)
    items = ['4 pumps', '1 saal', 'Rs 40 crore']
    for i, s_ in enumerate(items):
        k = pop(t, 0.2 + i * d * 0.25)
        if k > 0:
            with scaled(cv, 420 + i * 540, 540, k, (i - 1) * 3) as c2:
                rect(c2, -220, -140, 440, 280, 'paper', r=24)
                text(c2, s_, 0, 30, 80, 'red' if i == 2 else INK, BANG)

def s_pkmap(cv, t, d, red=False, stream=False, isb=False, lahore=False):
    bg_flat(cv, (186, 214, 214))
    path = pakistan(cv)
    random.seed(7); pts = []
    while len(pts) < 170:
        lo, la = random.uniform(61.5, 77), random.uniform(23.7, 36.9)
        x, y = pk_xy(lo, la)
        if path.contains(x, y): pts.append((x, y))
    n = int(clamp(t / (d * 0.6)) * len(pts)) if not (isb or lahore) else 0
    for i, (x, y) in enumerate(pts[:n]):
        c = 'red' if (red and i % 7 == 0 and t > d * 0.35) else (60, 90, 70)
        cv.drawCircle(x, y, 8, P(c))
    if stream:
        for i in range(8):
            ph = (t * 0.8 + i / 8) % 1
            coin(cv, lerp(1350, 1700, ph), lerp(760, 300, ph), 28)
    lx, ly = pk_xy(74.35, 31.55)
    if lahore or isb:
        pin(cv, lx, ly, 1.0 if isb else pop(t, 0.2)); tape(cv, 'Lahore', lx + 130, ly - 40, size=40, k=1.0 if isb else pop(t, 0.35))
    if isb:
        ix, iy = pk_xy(73.05, 33.7)
        pin(cv, ix, iy, pop(t, 0.3), 'navy')
        tape(cv, 'Islamabad', ix - 170, iy - 60, size=40, rot=3, k=pop(t, 0.5))
        badge(cv, 'teen hafte pehle', pop(t, d * 0.5))
        chip(cv, 1560, 820, 0.8 * pop(t, d * 0.6), blink=t)
        tape(cv, 'electronic devices', 1560, 680, size=38, k=pop(t, d * 0.65))
    if not (isb or lahore): badge(cv, 'hazaron pumps', pop(t, 0.3))

def s_inspect(cv, t, d, hide=False):
    bg_day(cv, t)
    dispenser(cv, 1250, 990, 1.0, '5.00', '1565', label=False)
    who(cv, 'inspector', 650, 1000, 0.95, t, arms=(15, 60))
    # 5 litre measure can
    rect(cv, 900, 800, 150, 190, (210, 210, 200), r=12)
    text(cv, '5 L', 975, 920, 54, INK, BANG)
    if hide:
        k = ease(t / (d * 0.5))
        chip(cv, lerp(1250, 1250, k), 990 - 470, 0.5 * (1 - k) + 0.01, blink=t)
        check(cv, 1250, 380, 1.2, pop(t, d * 0.55))
        tape(cv, 'routine check: pass', 1500, 200, size=40, k=pop(t, d * 0.6))
    else:
        tape(cv, 'naap check', 650, 300, k=pop(t, 0.4))

def s_bigcheck(cv, t, d):
    bg_wall(cv)
    with scaled(cv, 960, 540, 1.0) as c2:
        rect(c2, -280, -380, 560, 760, (190, 150, 100), r=24)
        rect(c2, -240, -320, 480, 660, 'paper', r=12)
        for i in range(4):
            line(c2, -170, -200 + i * 130, 170, -200 + i * 130, (200, 200, 200), 8)
            check(c2, -200, -205 + i * 130, 0.4, pop(t, 0.2 + i * 0.25))
    stamp(cv, 'OK', 1350, 760, pop(t, d * 0.6), c='green')

def s_twoface(cv, t, d):
    bg_flat(cv, (60, 64, 80))
    cv.drawRect(skia.Rect.MakeXYWH(0, 0, 960, 1080), P((236, 238, 232)))
    dispenser(cv, 480, 980, 1.0, '1.00', '313', label=False)
    tape(cv, 'kaghaz par: imaandaar', 480, 200, size=42, k=pop(t, 0.2))
    check(cv, 760, 400, 0.8, pop(t, 0.4))
    dispenser(cv, 1440, 980, 1.0, '1.00', '313', label=False, glow=(255, 40, 40))
    tape(cv, 'tanki ke liye: chor', 1440, 200, size=42, rot=3, k=pop(t, d * 0.5))
    cross(cv, 1720, 400, 0.8, pop(t, d * 0.6))

def s_skit2(cv, t, d, talk=None, bubble_txt=None, bx=960, odo=False, both=False):
    bg_day(cv, t)
    car(cv, 1500, 1000, 0.9, 'blue')
    who(cv, 'customer', 620, 1000, 0.95, t, talk=1.0 if talk == 'cust' else 0, mood='worried', arms=(15, 70))
    who(cv, 'inspector', 1060, 1000, 0.95, t, talk=1.0 if talk == 'insp' else 0, face=-1, arms=(15, 60))
    if bubble_txt: bubble(cv, bubble_txt, bx, 240, pop(t, 0.15), 42, tail=(60 if bx < 900 else -60, 90))
    if odo:
        k = pop(t, d * 0.45)
        if k > 0:
            with scaled(cv, 1550, 560, k) as c2:
                rect(c2, -200, -80, 400, 160, (30, 30, 36), r=20)
                text(c2, '400 > 300 km', 0, 25, 64, (255, 200, 80), BANG)
    if both: qmark(cv, 840, 220, 1.0, pop(t, d * 0.4))

def s_sealisb(cv, t, d):
    s_seal(cv, t, d, 6, 'pumps seal', '40+', 'nozzles band')

def s_remote(cv, t, d):
    bg_wall(cv, (236, 238, 244))
    with scaled(cv, 560, 560, pop(t, 0.2)) as c2:
        rect(c2, -90, -220, 180, 440, (50, 50, 60), r=40)
        for i in range(3):
            c2.drawCircle(0, -120 + i * 110, 34, P(['red', 'yellow', 'green'][i]))
    chip(cv, 960, 560, 1.1 * pop(t, d * 0.3), blink=t)
    for i in range(3):
        ph = (t * 1.2 + i / 3) % 1
        cv.drawCircle(lerp(660, 860, ph), 560, 10 + ph * 20, P((255, 255, 255), int(200 * (1 - ph)), 6))
    jug(cv, 1480, 820, 1.1 * pop(t, d * 0.5), 0.75, '- 200/300 ml')
    tape(cv, 'FIA case', 960, 180, k=pop(t, 0.4))
    tape(cv, 'remote', 560, 850, size=40, k=pop(t, 0.5))

def s_evolve(cv, t, d, stage=0):
    bg_wall(cv)
    # finger -> laptop
    with scaled(cv, 520, 560, 1.0) as c2:
        circle(c2, 0, 0, 120, 'skin'); rect(c2, -30, -260, 60, 200, 'skin', r=30)
        text(c2, 'ungli', 0, 230, 54, INK, MARK)
    arrow(cv, 760, 560, 1120, 560, INK, 14, ease(t / (d * 0.5)) if stage == 0 else 1)
    k = pop(t, d * 0.5) if stage == 0 else 1
    if k > 0:
        with scaled(cv, 1420, 560, k) as c2:
            rect(c2, -250, -170, 500, 320, (40, 44, 56), r=20)
            for i in range(6):
                c2.drawRect(skia.Rect.MakeXYWH(-210, -130 + i * 45, 120 + (i * 73) % 220, 18), P((100, 220, 140)))
            rect(c2, -300, 150, 600, 50, (180, 182, 190), r=10)
            text(c2, 'software', 0, 290, 54, INK, MARK)
    if stage == 1: cross(cv, 520, 560, 1.0, pop(t, 0.3))
    if stage == 2:
        who(cv, 'inspector', 960, 1000, 0.7, t, arms=(15, 80))
        tape(cv, 'technology chahiye', 960, 160, k=pop(t, 0.3))

def s_tip(cv, t, d, n, title, kind):
    bg_wall(cv, (240, 244, 236))
    badge(cv, f'{n}', 1, x=80, y=60, size=80)
    tape(cv, title, 960, 170, size=52, k=pop(t, 0.15))
    if kind == 'zero':
        dispenser(cv, 960, 1040, 1.15, '0.00', '0', label=False)
        check(cv, 1300, 420, 1.0, pop(t, d * 0.5))
    elif kind == 'km':
        car(cv, 620, 900, 0.9, 'blue')
        with scaled(cv, 1350, 560, pop(t, d * 0.3), 4) as c2:
            rect(c2, -230, -280, 460, 560, 'paper', r=14)
            for i, s_ in enumerate(['tanki 1: 400 km', 'tanki 2: 395 km', 'tanki 3: 300 km !']):
                text(c2, s_, 0, -150 + i * 140, 50, 'red' if i == 2 else INK, HAND)
    else:
        with scaled(cv, 960, 600, pop(t, 0.3), -3) as c2:
            rect(c2, -300, -330, 600, 660, 'paper', r=14)
            text(c2, 'SHIKAYAT', 0, -220, 70, 'red', BANG)
            for i in range(5): line(c2, -220, -120 + i * 80, 220, -120 + i * 80, (200, 200, 200), 7)
            text(c2, 'District Admin / OGRA', 0, 280, 40, INK, HAND)

def s_letter(cv, t, d):
    bg_wall(cv)
    with scaled(cv, 960, 560, 1.0, -2) as c2:
        rect(c2, -360, -400, 720, 800, 'paper', r=14)
        text(c2, 'NCCIA  >  OGRA', 0, -300, 60, 'navy', BANG)
        for i in range(6): line(c2, -280, -200 + i * 80, 280, -200 + i * 80, (200, 200, 200), 7)
        text(c2, '4 pumps: license suspend?', 0, 320, 44, INK, HAND)
    stamp(cv, 'SUSPEND?', 1350, 760, pop(t, d * 0.5))

def s_nightphone(cv, t, d):
    bg_night(cv, t, 600)
    dispenser(cv, 600, 1000, 1.0, '1.00', '313', label=False)
    phone(cv, 1350, 560, 1.0, rot=-6, screen=lambda c2, tt: app_screen(c2, tt), t=t)
    cv.drawCircle(1350, 560, 360, P((120, 200, 255), int(30 + 20 * math.sin(t * 4))))
    vignette(cv, 0.5)

def s_end(cv, t, d):
    bg_night(cv, t, 960)
    dispenser(cv, 960, 1000, 1.25, '1.00', '313')
    k = pop(t, d * 0.4)
    if k > 0:
        cv.drawCircle(960, 1000 - 1.25 * 500, 190 * k, P('red', 255, 12))
    qmark(cv, 1450, 380, 1.0, pop(t, d * 0.6))
    vignette(cv, 0.5)

def s_outro(cv, t, d):
    bg_flat(cv, (24, 30, 52))
    random.seed(5)
    for i in range(50):
        cv.drawCircle(random.random() * W, random.random() * H, 2.5, P((255, 255, 230), int(100 + 80 * math.sin(t * 2 + i))))
    k = pop(t, 0.1)
    if k > 0:
        with scaled(cv, 960, 300, k) as c2:
            text(c2, 'Is tarah ki aur sab baatein jaanne ke liye', 0, 0, 66, 'white', HAND)
    k = pop(t, 0.7)
    if k > 0:
        with scaled(cv, 960, 500, k, -2) as c2:
            rect(c2, -560, -100, 1120, 200, 'paper', r=26)
            text(c2, 'THE UNTOLD PAKISTAN', 0, 42, 118, 'red', BANG)
    k = pop(t, 1.5)
    if k > 0:
        with scaled(cv, 960, 760, k * (1 + 0.04 * math.sin(t * 6))) as c2:
            rect(c2, -330, -85, 660, 170, 'red', r=40)
            text(c2, 'SUBSCRIBE KAREIN', 0, 32, 92, 'white', BANG)
        with scaled(cv, 1420, 700, pop(t, 1.9), math.sin(t * 12) * 14) as c2:
            poly(c2, [(-60, 50), (-50, -30), (0, -70), (50, -30), (60, 50)], 'yellow'); c2.drawCircle(0, 62, 14, P(INK))
    who(cv, 'you', 320, 990, 0.72 * pop(t, 0.4), t, arms=(15, 150))
