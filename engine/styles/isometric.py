"""ISOMETRIC - miniature 3D worlds that build themselves. Cities, systems, scale.

Scene types
  iso_title      island rises out of the sky, title + kicker
  iso_city       a city grows on an island; year counter, population counter
  iso_stack      columns of blocks rise to compare numbers
  iso_port       ships sail into a port, containers stack up, counter
  iso_statement  one big sentence, a highlighted phrase, floating blocks
  iso_tower      one tower grows floor by floor next to a height ruler
"""
import math
import cairo
from engine.core import (interp, scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp,
                         setc, shade, text, text_block, rrect, fmt_num, wrap, text_w)

INK = '#1f2a44'
SKY_TOP, SKY_BOT = '#cfe9fb', '#f4fbff'
GRASS, SOIL, SOIL_D = '#8fd48a', '#8a6239', '#6b4a2b'
WATER = '#69c3e6'
ROAD = '#d9dde3'
PALETTE = ['#ff8a65', '#ffd166', '#7dd3fc', '#a78bfa', '#f472b6', '#34d399', '#fca5a5', '#93c5fd',
           '#fde68a', '#c4b5fd']
COS30 = math.cos(math.pi / 6)


# ------------------------------------------------------------ projection
class Iso:
    def __init__(self, cx, cy, s):
        self.cx, self.cy, self.s = cx, cy, s

    def p(self, x, y, z=0):
        s = self.s
        return (self.cx + (x - y) * s * COS30, self.cy + (x + y) * s * 0.5 - z * s)

    def poly(self, ctx, pts):
        ctx.move_to(*self.p(*pts[0]))
        for q in pts[1:]:
            ctx.line_to(*self.p(*q))
        ctx.close_path()

    def box(self, ctx, x, y, z, w, d, hgt, color, alpha=1.0, outline=True, top=None):
        if hgt <= 0.001:
            return
        top_c = top or shade(color, 0.25)
        left_c = color
        right_c = shade(color, -0.22)
        # front-left face (y = y+d)
        self.poly(ctx, [(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + hgt), (x, y + d, z + hgt)])
        setc(ctx, left_c, alpha); ctx.fill()
        # front-right face (x = x+w)
        self.poly(ctx, [(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + hgt), (x + w, y, z + hgt)])
        setc(ctx, right_c, alpha); ctx.fill()
        # top
        self.poly(ctx, [(x, y, z + hgt), (x + w, y, z + hgt), (x + w, y + d, z + hgt), (x, y + d, z + hgt)])
        setc(ctx, top_c, alpha); ctx.fill()
        if outline:
            ctx.set_line_width(1.2)
            setc(ctx, shade(color, -0.45), 0.35 * alpha)
            self.poly(ctx, [(x, y + d, z), (x + w, y + d, z), (x + w, y, z), (x + w, y, z + hgt),
                            (x, y, z + hgt), (x, y + d, z + hgt)])
            ctx.stroke()

    def windows(self, ctx, x, y, z, w, d, hgt, alpha=1.0, lit=0.0):
        """Rows of windows on both visible faces."""
        floors = int(hgt / 0.22)
        if floors < 1:
            return
        for f in range(floors):
            zz = z + 0.1 + f * 0.22
            if zz + 0.12 > z + hgt:
                break
            for k in range(max(1, int(w / 0.25))):
                xx = x + 0.08 + k * 0.25
                if xx + 0.12 > x + w:
                    break
                self.poly(ctx, [(xx, y + d, zz), (xx + 0.12, y + d, zz), (xx + 0.12, y + d, zz + 0.1),
                                (xx, y + d, zz + 0.1)])
                setc(ctx, '#fff6c8' if (f * 7 + k * 3) % 5 < lit * 5 else '#ffffff', 0.55 * alpha)
                ctx.fill()
            for k in range(max(1, int(d / 0.25))):
                yy = y + 0.08 + k * 0.25
                if yy + 0.12 > y + d:
                    break
                self.poly(ctx, [(x + w, yy, zz), (x + w, yy + 0.12, zz), (x + w, yy + 0.12, zz + 0.1),
                                (x + w, yy, zz + 0.1)])
                setc(ctx, '#ffffff', 0.35 * alpha)
                ctx.fill()


# ------------------------------------------------------------ pieces
def sky(ctx, t=0, clouds=True):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *[int(SKY_TOP[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    g.add_color_stop_rgb(1, *[int(SKY_BOT[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    ctx.set_source(g)
    ctx.paint()
    if clouds:
        for k, (x0, y0, sc) in enumerate([(200, 170, 1.0), (1500, 120, 0.8), (980, 260, 0.6), (1750, 330, 0.5)]):
            x = (x0 + t * (14 + k * 5)) % (W + 400) - 200
            cloud(ctx, x, y0, sc)


def cloud(ctx, x, y, s):
    setc(ctx, '#ffffff', 0.85)
    for dx, dy, r in ((0, 0, 38), (42, -14, 48), (92, 0, 36), (46, 12, 40)):
        ctx.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
        ctx.fill()


def slab(ctx, iso, n, m, thick=0.9, z=0, water_ring=0, grass=GRASS):
    """Island slab of n x m tiles with grid lines."""
    if water_ring:
        r = water_ring
        iso.poly(ctx, [(-r, -r, z - 0.02), (n + r, -r, z - 0.02), (n + r, m + r, z - 0.02), (-r, m + r, z - 0.02)])
        setc(ctx, WATER, 0.9); ctx.fill()
    iso.poly(ctx, [(0, m, z), (n, m, z), (n, m, z - thick), (0, m, z - thick)])
    setc(ctx, SOIL); ctx.fill()
    iso.poly(ctx, [(n, 0, z), (n, m, z), (n, m, z - thick), (n, 0, z - thick)])
    setc(ctx, SOIL_D); ctx.fill()
    iso.poly(ctx, [(0, 0, z), (n, 0, z), (n, m, z), (0, m, z)])
    setc(ctx, grass); ctx.fill()
    ctx.set_line_width(1)
    setc(ctx, shade(grass, -0.15), 0.6)
    for i in range(1, n):
        ctx.move_to(*iso.p(i, 0, z)); ctx.line_to(*iso.p(i, m, z))
    for j in range(1, m):
        ctx.move_to(*iso.p(0, j, z)); ctx.line_to(*iso.p(n, j, z))
    ctx.stroke()


def tree(ctx, iso, x, y, z=0, s=1.0, alpha=1.0):
    bx, by = iso.p(x, y, z)
    ss = iso.s * s
    setc(ctx, '#7a5230', alpha)
    ctx.rectangle(bx - ss * 0.04, by - ss * 0.3, ss * 0.08, ss * 0.3); ctx.fill()
    setc(ctx, '#3fa45b', alpha)
    ctx.arc(bx, by - ss * 0.42, ss * 0.2, 0, 2 * math.pi); ctx.fill()
    setc(ctx, '#5cc173', alpha)
    ctx.arc(bx - ss * 0.05, by - ss * 0.47, ss * 0.11, 0, 2 * math.pi); ctx.fill()


def kicker_title(ctx, kicker, title, a, y=150, color=INK, sub=None):
    if kicker:
        text(ctx, kicker.upper(), W / 2, y - 95, 26, 'bold', '#e2574c', 'center', a, spacing=5)
    if title:
        text(ctx, title, W / 2, y + 10 * (1 - a), 84, 'heavy', color, 'center', a, max_w=1500)
    if sub:
        text(ctx, sub, W / 2, y + 70, 34, 'body', '#4a5878', 'center', a)


def label_pill(ctx, s, x, y, a=1.0, size=30, bg='#ffffff', fg=INK):
    w = text_w(ctx, s, 'bold', size) + 44
    x = clamp(x - w / 2, 60, W - 60 - w)
    setc(ctx, '#000000', 0.12 * a); rrect(ctx, x + 4, y + 6, w, size * 1.8, size); ctx.fill()
    setc(ctx, bg, a); rrect(ctx, x, y, w, size * 1.8, size); ctx.fill()
    text(ctx, s, x + 22, y + size * 1.25, size, 'bold', fg, 'left', a)


def counter_card(ctx, label, value, a, x=W - 120, y=110, align='right', size=72):
    if a <= 0:
        return
    vw = max(text_w(ctx, value, 'heavy', size), text_w(ctx, label.upper(), 'bold', 22, 3)) + 70
    x0 = x - vw if align == 'right' else x
    setc(ctx, '#000000', 0.10 * a); rrect(ctx, x0 + 6, y + 8, vw, size + 70, 22); ctx.fill()
    setc(ctx, '#ffffff', 0.95 * a); rrect(ctx, x0, y, vw, size + 70, 22); ctx.fill()
    text(ctx, label.upper(), x0 + 35, y + 42, 22, 'bold', '#e2574c', 'left', a, spacing=3)
    text(ctx, value, x0 + 35, y + 42 + size * 1.0, size, 'heavy', INK, 'left', a)


def city_layout(n, m, count, seed, reserve=()):
    """Deterministic list of building lots (x, y, w, d, height, colour, order)."""
    import random
    r = random.Random(seed)
    lots = []
    cells = [(i, j) for i in range(n) for j in range(m) if (i, j) not in reserve]
    # roads every 3rd row/column
    cells = [(i, j) for (i, j) in cells if i % 4 != 3 and j % 4 != 3]
    cx, cy = n / 2, m / 2
    cells.sort(key=lambda c: (c[0] - cx) ** 2 + (c[1] - cy) ** 2 + r.random() * 6)
    for k, (i, j) in enumerate(cells[:count]):
        centrality = 1 - math.hypot(i - cx, j - cy) / math.hypot(cx, cy)
        hgt = 0.4 + r.random() * 0.8 + centrality ** 2 * r.random() * 4.5
        lots.append((i + 0.12, j + 0.12, 0.76, 0.76, hgt, PALETTE[r.randrange(len(PALETTE))], k))
    return lots


def roads(ctx, iso, n, m, a=1.0):
    setc(ctx, ROAD, a)
    for i in range(3, n, 4):
        iso.poly(ctx, [(i, 0, 0.01), (i + 1, 0, 0.01), (i + 1, m, 0.01), (i, m, 0.01)]); ctx.fill()
    for j in range(3, m, 4):
        iso.poly(ctx, [(0, j, 0.01), (n, j, 0.01), (n, j + 1, 0.01), (0, j + 1, 0.01)]); ctx.fill()


# ------------------------------------------------------------ scenes
@scene('iso_title')
def iso_title(ctx, t, S):
    """params: title, kicker, sub"""
    sky(ctx, t)
    zoom = 1 + 0.04 * t / S.D
    iso = Iso(W / 2, 560, 70 * zoom)
    n = m = 6
    rise = ease_back(prog(t, 0.1, 1.2), 1.2)
    ctx.save()
    ctx.translate(0, (1 - rise) * 500)
    off = (n / 2, m / 2)
    iso2 = Iso(W / 2 - (off[0] - off[1]) * iso.s * COS30, 600 - (off[0] + off[1]) * iso.s * 0.5, iso.s)
    slab(iso=iso2, ctx=ctx, n=n, m=m, thick=1.2)
    # buildings pop
    lots = city_layout(n, m, 9, 3)
    lots.sort(key=lambda L: L[0] + L[1])
    for (x, y, w, d, hh, col, k) in lots:
        g = ease_back(prog(t, 0.9 + k * 0.12, 0.6))
        iso2.box(ctx, x, y, 0, w, d, hh * 0.6 * g, col)
    for k, (x, y) in enumerate([(0.5, 5.4), (5.4, 0.6), (5.5, 5.5), (0.4, 0.5), (2.9, 5.6)]):
        if t > 1.4 + k * 0.1:
            tree(ctx, iso2, x, y, s=ease_back(prog(t, 1.4 + k * 0.1, 0.5)))
    ctx.restore()
    a = ease_out(prog(t, 0.6, 0.8))
    kicker_title(ctx, S.get('kicker'), S.get('title'), a, y=200, sub=S.get('sub'))


@scene('iso_city')
def iso_city(ctx, t, S):
    """params: grid (int, default 12), from (0..1 share of lots built at start), to (share at end),
    year_from, year_to, counter {label, from, to, suffix, decimals}, label, water (bool)"""
    sky(ctx, t, clouds=True)
    n = m = S.get('grid', 12)
    total_lots = len(city_layout(n, m, 999, 11))
    a0, a1 = S.get('from', 0.05), S.get('to', 1.0)
    grow = ease_in_out(prog(t, 0.4, S.D - 1.4))
    built = lerp(a0, a1, grow) * total_lots
    zoom = 1 + 0.06 * t / S.D
    s = 860 / (n * 2 * COS30) * zoom * S.get('scale', 1.0)
    iso = Iso(W / 2 - 0, 470 - (n) * s * 0.5 + 60, s)
    iso = Iso(W / 2, H / 2 - n * s * 0.5 + 120, s)
    slab(ctx, iso, n, m, thick=0.8, water_ring=(2 if S.get('water', True) else 0))
    roads(ctx, iso, n, m)
    lots = city_layout(n, m, total_lots, 11)
    lots.sort(key=lambda L: L[0] + L[1])
    for (x, y, w, d, hh, col, k) in lots:
        g = clamp(built - k)
        if g <= 0:
            continue
        hh = hh * (0.25 + 0.75 * grow) if S.get('rise', True) else hh
        e = ease_back(g)
        iso.box(ctx, x, y, 0, w, d, hh * e, col)
        if hh * e > 0.5:
            iso.windows(ctx, x, y, 0, w, d, hh * e)
    # trees on empty lots
    for k in range(0, n * m, 7):
        i, j = (k * 5) % n, (k * 3) % m
        if i % 4 != 3 and j % 4 != 3 and k / (n * m) > built / total_lots:
            tree(ctx, iso, i + 0.5, j + 0.5, s=0.9)
    yf, yt = S.get('year_from'), S.get('year_to')
    if yf is not None:
        yr = int(round(lerp(yf, yt, grow)))
        counter_card(ctx, 'Year', str(yr), ease_out(prog(t, 0.1, 0.5)), x=110, y=90, align='left')
    c = S.get('counter')
    if c:
        v = interp(c['from'], c['to'], grow, c.get('curve', 'linear'))
        counter_card(ctx, c['label'], fmt_num(v, c.get('decimals', 0), c.get('prefix', ''), c.get('suffix', '')),
                     ease_out(prog(t, 0.2, 0.5)), x=W - 110, y=90)
    if S.get('label'):
        label_pill(ctx, S.get('label'), W / 2, H - 130, ease_out(prog(t, 0.6, 0.5)))


@scene('iso_stack')
def iso_stack(ctx, t, S):
    """params: title, items [{label, value, color?, display?, prefix?, suffix?}], unit,
    at (optional list of cue words, one per item)"""
    sky(ctx, t, clouds=False)
    items = S.get('items', [])
    k = len(items)
    vmax = max(i['value'] for i in items) or 1
    s = 58
    gap = 3.0
    # columns run along (x+, y-) which is horizontal on screen
    span = (k - 1) * gap
    n = int(math.ceil(span + 3.4))
    iso = Iso(W / 2 - (n / 2) * s * COS30 + 0.0, 0, s)
    # slab corners: x 0..n, y -n..? -> use a strip of depth 3 rotated: build with box for clean look
    base_y = 820
    iso = Iso(W / 2, base_y, s)
    # strip from (-n/2, n/2) to (n/2, -n/2), width 3
    strip = [(-n / 2 + 1.5, n / 2 + 1.5), (n / 2 + 1.5, -n / 2 + 1.5), (n / 2 - 1.5, -n / 2 - 1.5),
             (-n / 2 - 1.5, n / 2 - 1.5)]
    # soil sides
    (p0, p1, p2, p3) = strip
    iso.poly(ctx, [(p0[0], p0[1], 0), (p1[0], p1[1], 0), (p1[0], p1[1], -0.6), (p0[0], p0[1], -0.6)])
    setc(ctx, SOIL); ctx.fill()
    iso.poly(ctx, [(p1[0], p1[1], 0), (p2[0], p2[1], 0), (p2[0], p2[1], -0.6), (p1[0], p1[1], -0.6)])
    setc(ctx, SOIL_D); ctx.fill()
    iso.poly(ctx, [(q[0], q[1], 0) for q in strip])
    setc(ctx, GRASS); ctx.fill()
    max_h = 8.0
    ats = S.get('at') or []
    times = S.stagger(k, 0.4)
    for idx, it in enumerate(items):
        st = S.cue(ats[idx], times[idx]) if idx < len(ats) else times[idx]
        g = ease_out(prog(t, st, 1.4))
        hh = max(0.08, max_h * it['value'] / vmax) * g
        col = it.get('color', PALETTE[idx % len(PALETTE)])
        c = -span / 2 + idx * gap
        x, y = c - 0.7, -c - 0.7
        blocks = int(hh / 0.5)
        for b in range(blocks):
            iso.box(ctx, x, y, b * 0.5, 1.4, 1.4, 0.46, col)
        rem = hh - blocks * 0.5
        if rem > 0.02:
            iso.box(ctx, x, y, blocks * 0.5, 1.4, 1.4, rem, col)
        tx, ty = iso.p(x + 0.7, y + 0.7, hh)
        a = clamp(g * 3)
        val = it.get('display') if g > 0.98 and it.get('display') else fmt_num(
            it['value'] * g, it.get('decimals', 0), it.get('prefix', ''), it.get('suffix', S.get('unit', '')))
        text(ctx, val, tx, ty - 70, 56, 'heavy', INK, 'center', a, max_w=gap * s * 1.5)
        lx, ly = iso.p(x + 0.7, y + 0.7, 0)
        label_pill(ctx, it['label'], lx, ly + 95, clamp(prog(t, st, 0.4)), size=28)
    text(ctx, S.get('title', ''), W / 2, 130, 64, 'heavy', INK, 'center', ease_out(prog(t, 0, 0.6)))


@scene('iso_port')
def iso_port(ctx, t, S):
    """params: label, counter {label, from, to, suffix}, ships (int)"""
    sky(ctx, t, clouds=False)
    s = 58
    iso = Iso(W / 2 + 120, 210, s)
    # sea
    iso.poly(ctx, [(-14, -4, 0), (12, -4, 0), (12, 22, 0), (-14, 22, 0)])
    setc(ctx, WATER); ctx.fill()
    # wave lines
    ctx.set_line_width(2)
    for k in range(14):
        y = -3 + k * 1.7
        ph = (t * 0.4 + k * 0.37) % 1
        x0 = -12 + ((k * 3.7) % 18)
        setc(ctx, '#ffffff', 0.35 * math.sin(ph * math.pi))
        ctx.move_to(*iso.p(x0, y + ph, 0.01)); ctx.line_to(*iso.p(x0 + 1.2, y + ph, 0.01)); ctx.stroke()
    # land / dock on the right (x from 4..10)
    for (x, y, w, d, hh, c) in [(4, 0, 6, 16, 0.5, '#c9ccd3')]:
        iso.box(ctx, x, y, -0.3, w, d, hh + 0.3, c, outline=False, top='#d8dbe2')
    # cranes
    for k, y in enumerate((2, 7, 12)):
        iso.box(ctx, 4.3, y, 0.2, 0.2, 0.2, 3.2, '#e2574c')
        iso.box(ctx, 2.4, y, 3.4, 2.6, 0.2, 0.2, '#e2574c')
    # containers stacking up over time
    grow = ease_in_out(prog(t, 0.6, S.D - 1.2))
    cols = ['#e2574c', '#2b6cb0', '#f3c13a', '#1f9d55', '#7c3aed']
    slots = [(x, y, z) for z in range(4) for x in range(6, 10, 1) for y in range(1, 15, 2)]
    nshow = int(grow * len(slots))
    slots_sorted = sorted(slots[:nshow], key=lambda q: (q[0] + q[1], q[2]))
    for (x, y, z) in slots_sorted:
        iso.box(ctx, x + 0.05, y, 0.2 + z * 0.45, 0.9, 1.8, 0.42, cols[(x * 3 + y + z) % 5])
    # ships sailing in along x towards dock
    for k in range(S.get('ships', 3)):
        ph = ((t / 9.0) + k / 3) % 1
        x = lerp(-13, 0.6, ease_out(ph))
        y = 1 + k * 5
        a = clamp(ph * 6) * clamp((1 - ph) * 6)
        iso.box(ctx, x, y, -0.05, 3.6, 1.4, 0.45, '#334155', a)
        for j in range(3):
            iso.box(ctx, x + 0.3 + j * 1.0, y + 0.2, 0.4, 0.9, 1.0, 0.4, cols[(k + j) % 5], a)
        iso.box(ctx, x + 3.0, y + 0.3, 0.4, 0.45, 0.8, 0.7, '#f8fafc', a)
    c = S.get('counter')
    if c:
        v = lerp(c['from'], c['to'], grow)
        counter_card(ctx, c['label'], fmt_num(v, c.get('decimals', 0), c.get('prefix', ''), c.get('suffix', '')),
                     ease_out(prog(t, 0.2, 0.5)), x=110, y=90, align='left')
    if S.get('label'):
        label_pill(ctx, S.get('label'), W / 2, H - 130, ease_out(prog(t, 0.5, 0.5)))


@scene('iso_statement')
def iso_statement(ctx, t, S):
    """params: text, highlight (phrase inside text), kicker"""
    sky(ctx, t, clouds=False)
    # floating cubes
    iso = Iso(0, 0, 40)
    for k in range(9):
        bx = 160 + (k * 233) % 1650
        by = 160 + (k * 397) % 760
        bob = math.sin(t * 1.3 + k) * 10
        a = 0.85 * ease_out(prog(t, 0.1 + k * 0.05, 0.6))
        ctx.save(); ctx.translate(bx, by + bob)
        Iso(0, 0, 26 + (k % 3) * 10).box(ctx, 0, 0, 0, 1, 1, 1, PALETTE[k % len(PALETTE)], a)
        ctx.restore()
    # card
    a = ease_out(prog(t, 0.2, 0.6))
    cw, ch = 1400, 420
    x0, y0 = (W - cw) / 2, (H - ch) / 2 + 30 * (1 - a)
    setc(ctx, '#000000', 0.08 * a); rrect(ctx, x0 + 10, y0 + 14, cw, ch, 36); ctx.fill()
    setc(ctx, '#ffffff', 0.97 * a); rrect(ctx, x0, y0, cw, ch, 36); ctx.fill()
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, y0 + 80, 26, 'bold', '#e2574c', 'center', a, spacing=5)
    txt = S.get('text', '')
    hl = S.get('highlight', '')
    size = 64
    lines = wrap(ctx, txt, 'heavy', size, cw - 160)
    while len(lines) > 3:
        size *= 0.9
        lines = wrap(ctx, txt, 'heavy', size, cw - 160)
    y = y0 + ch / 2 - (len(lines) - 1) * size * 0.6 + size * 0.4 + 20
    hp = ease_out(prog(t, S.cue(hl.split()[0] if hl else None, 1.0), 0.6))
    for i, ln in enumerate(lines):
        lw = text_w(ctx, ln, 'heavy', size)
        lx = W / 2 - lw / 2
        if hl and hl.lower() in ' '.join(lines).lower():
            for word in hl.split():
                idx = ln.lower().find(word.lower())
                if idx >= 0:
                    pre = text_w(ctx, ln[:idx], 'heavy', size)
                    ww = text_w(ctx, ln[idx:idx + len(word)], 'heavy', size)
                    setc(ctx, '#ffd166', a)
                    ctx.rectangle(lx + pre - 6, y + i * size * 1.2 - size * 0.8, (ww + 12) * hp, size * 0.95)
                    ctx.fill()
        text(ctx, ln, W / 2, y + i * size * 1.2, size, 'heavy', INK, 'center', a, max_w=cw - 120)


@scene('iso_tower')
def iso_tower(ctx, t, S):
    """params: title, height (metres), label, compare [{label, height}] smaller things beside it"""
    sky(ctx, t)
    hmax = S.get('height', 828)
    comps = S.get('compare', [])
    items = [{'label': c['label'], 'height': c['height'], 'color': PALETTE[(i + 3) % 10]}
             for i, c in enumerate(comps)] + [{'label': S.get('label', ''), 'height': hmax, 'color': '#93c5fd'}]
    k = len(items)
    s = 44
    gap = 4.2
    span = (k - 1) * gap
    iso = Iso(W / 2 + 120, 930, s)
    n = span + 4
    strip = [(-n / 2 + 2, n / 2 + 2), (n / 2 + 2, -n / 2 + 2), (n / 2 - 2, -n / 2 - 2), (-n / 2 - 2, n / 2 - 2)]
    p0, p1, p2, p3 = strip
    iso.poly(ctx, [(p0[0], p0[1], 0), (p1[0], p1[1], 0), (p1[0], p1[1], -0.5), (p0[0], p0[1], -0.5)])
    setc(ctx, SOIL); ctx.fill()
    iso.poly(ctx, [(p1[0], p1[1], 0), (p2[0], p2[1], 0), (p2[0], p2[1], -0.5), (p1[0], p1[1], -0.5)])
    setc(ctx, SOIL_D); ctx.fill()
    iso.poly(ctx, [(q[0], q[1], 0) for q in strip]); setc(ctx, GRASS); ctx.fill()
    scale = 16.0 / hmax
    for i, it in enumerate(items):
        last = i == k - 1
        g = ease_in_out(prog(t, 0.8, S.D * 0.6)) if last else ease_out(prog(t, 0.2 + i * 0.3, 1.0))
        hh = it['height'] * scale * g
        c = -span / 2 + i * gap
        tiers = 4 if last else 1
        seg = hh / tiers
        for j in range(tiers):
            w = (1.8 if last else 1.6) - j * 0.36
            x, y = c - w / 2, -c - w / 2
            iso.box(ctx, x, y, j * seg, w, w, seg, it['color'])
            iso.windows(ctx, x, y, j * seg, w, w, seg)
        if last and hh > 0.5:  # spire
            sx, sy = iso.p(c, -c, hh)
            ctx.set_line_width(4); setc(ctx, '#64748b')
            ctx.move_to(sx, sy); ctx.line_to(sx, sy - 40 * g); ctx.stroke()
        tx, ty = iso.p(c, -c, hh)
        val = f"{int(round(it['height'] * g))} m"
        text(ctx, val, tx, ty - 60, 44, 'heavy', INK, 'center', clamp(g * 4), max_w=320)
        bx, by = iso.p(c, -c, 0)
        label_pill(ctx, it['label'], bx, by + 70, ease_out(prog(t, 0.3 + i * 0.3, 0.5)), size=26)
    if S.get('title'):
        text_block(ctx, S.get('title'), 110, 160, 64, 'heavy', INK, 'left', ease_out(prog(t, 0, 0.6)),
                   max_w=620, max_lines=3)

