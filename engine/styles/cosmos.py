"""COSMOS - space and astronomy. Starfields, lit planets, a rotating Earth drawn from real map data,
scale comparisons and journeys.

Scene types
  cos_title     planet rises at the bottom of a starfield, elegant title        title, kicker, planet
  cos_globe     the Earth turns; optional marker                               mark {lon, lat, label}, label
  cos_scale     bodies side by side at true relative size                      items [{name, km, kind, at}]
  cos_gap       Earth and Moon at true distance; planets slide into the gap     planets (default all 7)
  cos_distance  stars streak past while a distance counter runs                from, to, suffix, label, kind
  cos_fact      a big number glowing over a nebula                              number, caption, kicker

Planet kinds: earth, moon, mars, venus, mercury, jupiter, saturn, uranus, neptune, sun
"""
import math, random
import numpy as np
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp, interp,
                         setc, shade, text, text_block, rrect, wrap, text_w, grain, vignette, fmt_num)
from engine import geo

_C = {}
COLORS = {
    'moon': ('#b8b4ac', '#6e6a63'), 'mars': ('#d8774a', '#7a3418'), 'venus': ('#e8cf98', '#9a7a3c'),
    'mercury': ('#a9a39a', '#5e5a54'), 'jupiter': ('#d9b48a', '#8a5a3a'), 'saturn': ('#e6cf9a', '#9c7c46'),
    'uranus': ('#9fdde3', '#3f8a96'), 'neptune': ('#5a84e0', '#1f3a8a'), 'sun': ('#ffd36a', '#ff8a1f'),
    'earth': ('#3a7bd5', '#123a7a'),
}
KM = {'mercury': 4879, 'venus': 12104, 'earth': 12742, 'moon': 3474, 'mars': 6779, 'jupiter': 139820,
      'saturn': 116460, 'uranus': 50724, 'neptune': 49244, 'sun': 1392700}


# ------------------------------------------------------------ sky
def stars(ctx, t, drift=6.0, dim=1.0):
    if 'stars' not in _C:
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W * 2, H)
        c = cairo.Context(s)
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.02, 0.025, 0.06)
        g.add_color_stop_rgb(1, 0.05, 0.04, 0.1)
        c.set_source(g); c.paint()
        r = random.Random(5)
        for (cx, cy, rr, col) in ((0.3, 0.3, 700, (0.35, 0.2, 0.6)), (1.4, 0.7, 800, (0.1, 0.3, 0.55)),
                                  (0.9, 0.85, 600, (0.5, 0.15, 0.35)), (1.8, 0.2, 650, (0.15, 0.35, 0.5))):
            gg = cairo.RadialGradient(cx * W, cy * H, 0, cx * W, cy * H, rr)
            gg.add_color_stop_rgba(0, *col, 0.22); gg.add_color_stop_rgba(1, *col, 0)
            c.set_source(gg); c.paint()
        for _ in range(2600):
            x, y = r.random() * W * 2, r.random() * H
            m = r.random() ** 3
            c.set_source_rgba(0.85 + 0.15 * r.random(), 0.9, 1, 0.25 + 0.75 * m)
            c.arc(x, y, 0.5 + m * 1.8, 0, 6.283); c.fill()
        _C['stars'] = s
    off = (t * drift) % W
    ctx.set_source_surface(_C['stars'], -off, 0)
    ctx.paint_with_alpha(dim) if dim < 1 else ctx.paint()
    r = random.Random(11)
    for k in range(14):  # twinkles
        x, y = r.random() * W, r.random() * H
        a = 0.5 + 0.5 * math.sin(t * (1.5 + r.random() * 2) + k)
        g = cairo.RadialGradient(x, y, 0, x, y, 9)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.9 * a * dim); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g); ctx.arc(x, y, 9, 0, 6.283); ctx.fill()


def finish(ctx, t):
    vignette(ctx, 0.45, (0, 0, 0.02))
    grain(ctx, 55, 0.025, t)


# ------------------------------------------------------------ bodies
def light(ctx, x, y, r, strength=0.85):
    """Day/night shading: light from the upper left."""
    g = cairo.RadialGradient(x - r * 0.45, y - r * 0.45, r * 0.1, x + r * 0.2, y + r * 0.2, r * 1.35)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.12)
    g.add_color_stop_rgba(0.45, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(0.8, 0, 0, 0.02, 0.55 * strength)
    g.add_color_stop_rgba(1, 0, 0, 0.02, 0.92 * strength)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 6.283); ctx.fill()


def glow(ctx, x, y, r, col=(0.45, 0.7, 1.0), a=0.5, width=0.18):
    g = cairo.RadialGradient(x, y, r * 0.98, x, y, r * (1 + width))
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(x, y, r * (1 + width), 0, 6.283); ctx.fill()


def earth_globe(ctx, x, y, r, lon0=0.0, lat0=15.0, mark=None, a=1.0):
    c, flat = geo.world('110m')
    glow(ctx, x, y, r, (0.35, 0.6, 1.0), 0.55 * a, 0.12)
    ctx.save(); ctx.arc(x, y, r, 0, 6.283); ctx.clip()
    g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r)
    g.add_color_stop_rgb(0, 0.2, 0.5, 0.85); g.add_color_stop_rgb(1, 0.06, 0.2, 0.45)
    ctx.set_source(g); ctx.paint_with_alpha(a)
    l0, p0 = math.radians(lon0), math.radians(lat0)
    sp, cp = math.sin(p0), math.cos(p0)
    setc(ctx, '#6fae5c', a)
    for (name, polys, *_rest) in flat:
        for ring in polys[:1]:
            lam = np.radians(ring[:, 0]) - l0
            phi = np.radians(ring[:, 1])
            cosc = sp * np.sin(phi) + cp * np.cos(phi) * np.cos(lam)
            if (cosc <= 0).all():
                continue
            px = np.cos(phi) * np.sin(lam)
            py = cp * np.sin(phi) - sp * np.cos(phi) * np.cos(lam)
            hidden = cosc <= 0
            if hidden.any():
                n = np.hypot(px, py) + 1e-9
                px = np.where(hidden, px / n, px)
                py = np.where(hidden, py / n, py)
            X, Y = x + px * r, y - py * r
            ctx.move_to(X[0], Y[0])
            for i in range(1, len(X)):
                ctx.line_to(X[i], Y[i])
            ctx.close_path()
    ctx.fill()
    # soft clouds
    rr = random.Random(2)
    for k in range(10):
        ang = rr.random() * 6.283 + math.radians(lon0) * 0.6
        cx = x + math.cos(ang) * r * rr.uniform(0.1, 0.8)
        cy = y + rr.uniform(-0.6, 0.6) * r
        gg = cairo.RadialGradient(cx, cy, 0, cx, cy, r * 0.22)
        gg.add_color_stop_rgba(0, 1, 1, 1, 0.28 * a); gg.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(gg); ctx.paint()
    light(ctx, x, y, r)
    if mark:
        lam, phi = math.radians(mark['lon']) - l0, math.radians(mark['lat'])
        cosc = sp * math.sin(phi) + cp * math.cos(phi) * math.cos(lam)
        if cosc > 0.1:
            mx = x + r * math.cos(phi) * math.sin(lam)
            my = y - r * (cp * math.sin(phi) - sp * math.cos(phi) * math.cos(lam))
            mark['_xy'] = (mx, my)
    ctx.restore()


def body(ctx, kind, x, y, r, t=0, a=1.0, lon0=0.0):
    if r < 0.6:
        setc(ctx, COLORS.get(kind, ('#cccccc',))[0], a); ctx.arc(x, y, max(r, 0.8), 0, 6.283); ctx.fill()
        return
    if kind == 'earth':
        earth_globe(ctx, x, y, r, lon0, 15, None, a)
        return
    c0, c1 = COLORS.get(kind, ('#cccccc', '#666666'))
    if kind == 'sun':
        for k, (rr, al) in enumerate(((2.2, 0.08), (1.6, 0.15), (1.25, 0.3))):
            g = cairo.RadialGradient(x, y, r * 0.9, x, y, r * rr)
            g.add_color_stop_rgba(0, 1, 0.75, 0.3, al * a); g.add_color_stop_rgba(1, 1, 0.5, 0.1, 0)
            ctx.set_source(g); ctx.arc(x, y, r * rr, 0, 6.283); ctx.fill()
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 1, 0.97, 0.8, a); g.add_color_stop_rgba(1, 1, 0.6, 0.15, a)
        ctx.set_source(g); ctx.arc(x, y, r, 0, 6.283); ctx.fill()
        return
    rings = kind == 'saturn'
    if kind == 'saturn_noring':
        kind = 'saturn'
    c0, c1 = COLORS.get(kind, ('#cccccc', '#666666'))
    if rings:
        ring(ctx, x, y, r, back=True, a=a)
    g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r)
    g.add_color_stop_rgba(0, *[int(c0[i:i + 2], 16) / 255 for i in (1, 3, 5)], a)
    g.add_color_stop_rgba(1, *[int(c1[i:i + 2], 16) / 255 for i in (1, 3, 5)], a)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 6.283); ctx.fill()
    ctx.save(); ctx.arc(x, y, r, 0, 6.283); ctx.clip()
    rr = random.Random(hash(kind) % 1000)
    if kind in ('jupiter', 'saturn'):
        for k in range(14):
            yy = y - r + (k + rr.random()) * 2 * r / 14
            setc(ctx, c1 if k % 2 else shade(c0, 0.15), 0.35 * a)
            ctx.rectangle(x - r, yy, 2 * r, r * rr.uniform(0.04, 0.12)); ctx.fill()
        if kind == 'jupiter':
            setc(ctx, '#b5523a', 0.7 * a)
            ctx.save(); ctx.translate(x + r * 0.3 + math.sin(t * 0.2) * r * 0.05, y + r * 0.35); ctx.scale(1.6, 1)
            ctx.arc(0, 0, r * 0.09, 0, 6.283); ctx.restore(); ctx.fill()
    elif kind in ('moon', 'mercury'):
        for k in range(26):
            cx, cy = x + rr.uniform(-1, 1) * r, y + rr.uniform(-1, 1) * r
            cr = r * rr.uniform(0.03, 0.13)
            setc(ctx, c1, 0.35 * a); ctx.arc(cx, cy, cr, 0, 6.283); ctx.fill()
            setc(ctx, shade(c0, 0.2), 0.25 * a); ctx.arc(cx - cr * 0.2, cy - cr * 0.2, cr * 0.75, 0, 6.283); ctx.fill()
        if kind == 'moon':
            for (mx, my, mr) in ((-0.25, -0.2, 0.28), (0.2, -0.05, 0.2), (0.05, 0.3, 0.16)):
                setc(ctx, '#7d7870', 0.45 * a); ctx.arc(x + mx * r, y + my * r, mr * r, 0, 6.283); ctx.fill()
    elif kind == 'mars':
        for k in range(8):
            setc(ctx, '#7a3418', 0.3 * a)
            ctx.arc(x + rr.uniform(-0.8, 0.8) * r, y + rr.uniform(-0.6, 0.6) * r, r * rr.uniform(0.1, 0.25), 0, 6.283); ctx.fill()
    ctx.restore()
    light(ctx, x, y, r)
    if rings:
        ring(ctx, x, y, r, back=False, a=a)
    if kind in ('venus', 'uranus', 'neptune'):
        glow(ctx, x, y, r, (0.7, 0.8, 1.0), 0.25 * a, 0.08)


def ring(ctx, x, y, r, back, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.25); ctx.scale(1, 0.28)
    ctx.new_path()
    if back:
        ctx.arc(0, 0, r * 2.2, math.pi, 2 * math.pi)
    else:
        ctx.arc(0, 0, r * 2.2, 0, math.pi)
    ctx.restore()
    ctx.set_line_width(r * 0.22)
    setc(ctx, '#d9c393', 0.75 * a); ctx.stroke()


def label(ctx, s, x, y, a=1.0, size=34, sub=None, align='center'):
    text(ctx, s.upper(), x, y, size, 'cond', '#eef3ff', align, a, spacing=4)
    if sub:
        text(ctx, sub, x, y + size * 1.2, size * 0.75, 'body', '#9fb2d6', align, a)


def heading(ctx, s, t, a_start=0.0):
    if s:
        text(ctx, s, W / 2, 130, 56, 'serif', '#eef3ff', 'center', ease_out(prog(t, a_start, 0.7)), max_w=1600)


# ------------------------------------------------------------ scenes
@scene('cos_title')
def cos_title(ctx, t, S):
    """params: title, kicker, planet (earth|moon|mars|...)"""
    stars(ctx, t)
    kind = S.get('planet', 'earth')
    rise = ease_out(prog(t, 0.0, S.D))
    r = 900
    y = H + r - 260 - rise * 90
    body(ctx, kind, W / 2, y, r, t, 1.0, lon0=40 + t * 2)
    if kind == 'earth':
        glow(ctx, W / 2, y, r, (0.4, 0.65, 1), 0.6, 0.05)
    a = ease_out(prog(t, 0.4, 1.0))
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, 250, 26, 'cond', '#9fb2d6', 'center', a, spacing=12)
    title = S.get('title', '')
    size = 92
    lines = wrap(ctx, title, 'serif', size, 1500)
    while len(lines) > 2:
        size *= 0.9
        lines = wrap(ctx, title, 'serif', size, 1500)
    for i, ln in enumerate(lines):
        text(ctx, ln, W / 2, 380 + i * size * 1.15 + (1 - a) * 20, size, 'serif', '#ffffff', 'center', a)
    finish(ctx, t)


@scene('cos_globe')
def cos_globe(ctx, t, S):
    """params: lon (start), spin (deg/s), lat, mark {lon, lat, label}, label (big text), sub"""
    stars(ctx, t, 3)
    r = 400 * lerp(0.96, 1.04, ease_in_out(prog(t, 0, S.D)))
    lon0 = S.get('lon', 20) + t * S.get('spin', 6)
    mark = dict(S.get('mark')) if S.get('mark') else None
    x = W * 0.38 if S.get('label') else W / 2
    earth_globe(ctx, x, H / 2 + 20, r, lon0, S.get('lat', 15), mark)
    if mark and mark.get('_xy'):
        mx, my = mark['_xy']
        a = ease_out(prog(t, S.cue(mark.get('at'), 0.8), 0.5))
        pulse = (t * 1.2) % 1
        ctx.set_line_width(3); setc(ctx, '#ffd36a', (1 - pulse) * a)
        ctx.arc(mx, my, 8 + pulse * 34, 0, 6.283); ctx.stroke()
        setc(ctx, '#ffd36a', a); ctx.arc(mx, my, 8, 0, 6.283); ctx.fill()
        ctx.set_line_width(2); ctx.move_to(mx + 10, my - 10); ctx.line_to(mx + 90, my - 90); ctx.stroke()
        text(ctx, mark.get('label', '').upper(), mx + 100, my - 96, 30, 'cond', '#ffd36a', 'left', a, spacing=3)
    if S.get('label'):
        a = ease_out(prog(t, 0.5, 0.7))
        text_block(ctx, S.get('label'), W * 0.66, H / 2 - 40, 76, 'serif', '#ffffff', 'left', a, max_w=560, max_lines=3)
        if S.get('sub'):
            text_block(ctx, S.get('sub'), W * 0.66, H / 2 + 140, 40, 'body', '#9fb2d6', 'left', a, max_w=560, max_lines=3)
    finish(ctx, t)


@scene('cos_scale')
def cos_scale(ctx, t, S):
    """params: title, items [{name, km (diameter), kind, at}]  - drawn at true relative size"""
    stars(ctx, t, 2)
    items = S.get('items', [])
    kmax = max(i['km'] for i in items)
    total = sum(i['km'] for i in items)
    gap = 140
    avail = W - 360 - gap * (len(items) - 1)
    scale = min(avail / total, 560 / kmax)
    xs, x = [], (W - (total * scale + gap * (len(items) - 1))) / 2
    for it in items:
        d = it['km'] * scale
        xs.append(x + d / 2)
        x += d + gap
    cy = H / 2 + 40
    times = S.stagger(len(items), 0.3, S.lead + S.audio * 0.6)
    for i, it in enumerate(items):
        st = S.cue(it.get('at'), times[i])
        g = ease_back(prog(t, st, 0.7))
        if g <= 0:
            continue
        r = it['km'] * scale / 2 * g
        body(ctx, it.get('kind', it['name'].lower()), xs[i], cy, r, t, clamp(g), lon0=t * 8)
        a = ease_out(prog(t, st + 0.3, 0.5))
        label(ctx, it['name'], xs[i], cy + max(r, 30) + 70, a, 36, f"{it['km']:,} km wide")
    heading(ctx, S.get('title'), t)
    finish(ctx, t)


@scene('cos_gap')
def cos_gap(ctx, t, S):
    """params: distance (km, default 384400), planets [names] (default the 7 others), title"""
    stars(ctx, t, 1.5)
    dist = S.get('distance', 384400)
    names = S.get('planets', ['jupiter', 'saturn', 'uranus', 'neptune', 'earth', 'venus', 'mars', 'mercury'])
    names = [n for n in names if n != 'earth']
    L, R = 160, W - 160
    span = KM['earth'] / 2 + dist + KM['moon'] / 2
    sc = (R - L) / span
    cy = H / 2 + 60
    ex = L + KM['earth'] / 2 * sc
    mx = ex + dist * sc
    body(ctx, 'earth', ex, cy, KM['earth'] / 2 * sc, t, 1, lon0=t * 10)
    body(ctx, 'moon', mx, cy, KM['moon'] / 2 * sc, t)
    a0 = ease_out(prog(t, 0.2, 0.6))
    # distance bar
    ctx.set_line_width(2); setc(ctx, '#9fb2d6', 0.7 * a0)
    yb = cy + max(KM[n] for n in names) * sc / 2 + 70 if names else cy + 200
    ctx.move_to(ex, yb); ctx.line_to(mx, yb); ctx.stroke()
    for xx in (ex, mx):
        ctx.move_to(xx, yb - 12); ctx.line_to(xx, yb + 12); ctx.stroke()
    text(ctx, f'{dist:,} km', (ex + mx) / 2, yb + 50, 34, 'cond', '#eef3ff', 'center', a0, spacing=3)
    label(ctx, 'Earth', ex, yb + 50, a0, 30, align='left')
    label(ctx, 'Moon', mx, yb + 50, a0, 30, align='right')
    # planets slide in
    x = ex + KM['earth'] / 2 * sc
    st0 = S.cue(S.get('at'), 0.8)
    end = S.lead + S.audio * 0.85
    for k, n in enumerate(names):
        d = KM[n] * sc
        st = st0 + (end - st0) * k / max(1, len(names))
        g = ease_out(prog(t, st, 0.8))
        if g > 0:
            px = lerp(W + 400, x + d / 2, g)
            body(ctx, 'saturn_noring' if n == 'saturn' else n, px, cy, d / 2, t, 1)
            if d > 30:
                label(ctx, n, px, cy - d / 2 - 30, clamp(g * 2) * (1 if d > 90 else 0.9), 24 if d > 90 else 18)
        x += d
    heading(ctx, S.get('title'), t)
    finish(ctx, t)


@scene('cos_distance')
def cos_distance(ctx, t, S):
    """params: from, to, suffix (default ' km'), label, kind (target body seen ahead), curve"""
    setc(ctx, '#03040a'); ctx.paint()
    g = ease_in_out(prog(t, 0.3, max(1.5, S.audio * 0.85)))
    speed = math.sin(g * math.pi) * 1.0 + 0.05
    r = random.Random(3)
    cx, cy = W / 2, H / 2
    for k in range(260):
        ang = r.random() * 6.283
        base = r.random()
        z = (base + t * (0.15 + speed * 0.9)) % 1
        d0 = 40 + z ** 2 * W * 0.8
        d1 = 40 + max(0, z - 0.02 - speed * 0.06) ** 2 * W * 0.8
        ctx.set_line_width(1 + z * 2.5)
        setc(ctx, '#dfe8ff', 0.25 + z * 0.75)
        ctx.move_to(cx + math.cos(ang) * d1, cy + math.sin(ang) * d1)
        ctx.line_to(cx + math.cos(ang) * d0, cy + math.sin(ang) * d0); ctx.stroke()
    kind = S.get('kind', 'moon')
    body(ctx, kind, cx, cy, 20 + 160 * g ** 2, t)
    v = interp(S.get('from', 0), S.get('to', 384400), g, S.get('curve', 'linear'))
    a = ease_out(prog(t, 0.1, 0.5))
    setc(ctx, '#000000', 0.5 * a); rrect(ctx, W / 2 - 430, H - 300, 860, 200, 24); ctx.fill()
    ctx.set_line_width(2); setc(ctx, '#9fb2d6', 0.5 * a); rrect(ctx, W / 2 - 430, H - 300, 860, 200, 24); ctx.stroke()
    text(ctx, (S.get('label') or 'Distance').upper(), W / 2, H - 245, 26, 'cond', '#9fb2d6', 'center', a, spacing=8)
    text(ctx, fmt_num(v, 0, S.get('prefix', ''), S.get('suffix', ' km')), W / 2, H - 140, 96, 'cond', '#ffffff',
         'center', a)
    finish(ctx, t)


@scene('cos_fact')
def cos_fact(ctx, t, S):
    """params: number (text), caption, kicker, planet (optional small body beside), from/to for a counter"""
    stars(ctx, t, 4)
    a = ease_out(prog(t, 0.2, 0.8))
    if 'to' in S.p:
        g = ease_out(prog(t, 0.3, max(1.0, S.audio * 0.6)))
        num = fmt_num(interp(S.get('from', 0), S.get('to'), g), S.get('decimals', 0), S.get('prefix', ''),
                      S.get('suffix', ''))
    else:
        num = str(S.get('number', ''))
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, 330, 28, 'cond', '#9fb2d6', 'center', a, spacing=12)
    g2 = cairo.RadialGradient(W / 2, 520, 0, W / 2, 520, 600)
    g2.add_color_stop_rgba(0, 0.4, 0.55, 1, 0.18 * a); g2.add_color_stop_rgba(1, 0.4, 0.55, 1, 0)
    ctx.set_source(g2); ctx.paint()
    text(ctx, num, W / 2, 600 + (1 - a) * 20, 220, 'serif', '#ffffff', 'center', a, max_w=1600)
    text_block(ctx, S.get('caption', ''), W / 2, 730, 46, 'body', '#c9d6f2', 'center',
               ease_out(prog(t, 0.6, 0.6)), max_w=1300, max_lines=2)
    finish(ctx, t)

