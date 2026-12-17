"""ATLAS - history on maps. Parchment land, deep sea, routes, rivers, pins and battle arrows.

Every scene takes a camera `view`: [lon, lat, span]  (span = degrees of longitude across the screen).
Shared optional params on every scene:
  highlight  ["Pakistan", ...]   countries filled in colour   (highlight_color)
  labels     [{"text": "INDIA", "lon": 78, "lat": 22, "kind": "country|sea|city"}]
  view_end   [lon, lat, span]    slow drift to this view (default: gentle push-in)

Scene types
  map_title   title panel over a slowly drifting map           title, kicker
  map_fly     camera flies from one view to another            from, to, label
  map_route   a route or river draws itself, pins along it     points [{name, lon, lat}], kind route|river
  map_lines   several lines (rivers, borders, trade routes)    lines [{points, color, label, at}], legend
  map_pins    pins drop one by one                             pins [{name, lon, lat, at, note}]
  map_arrows  thick movement / battle arrows                   arrows [{path, color, label, at}]
  map_stat    big number card over a dimmed map                number, label, kicker
"""
import math
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp, interp,
                         setc, shade, text, text_block, rrect, fmt_num, text_w, grain, vignette, wrap)
from engine import geo

SEA, SEA_D = '#24495c', '#16303e'
LAND, LAND_EDGE, BORDER = '#eadfc4', '#9c8a66', '#b3a17c'
INK = '#3d3222'
ACCENT = '#d9774a'
RIVER = '#4aa3df'
PANEL = '#13222c'
GOLD = '#d8b56a'


# ------------------------------------------------------------ camera
def camera_for(S, t, default=(70, 30, 30)):
    v0 = S.get('view', list(default))
    v1 = S.get('view_end')
    if v1 is None:
        v1 = [v0[0], v0[1], v0[2] * 0.93]
    p = ease_in_out(prog(t, 0, S.D))
    lon, lat, span = geo.view_lerp(v0, v1, p)
    return geo.Camera(lon, lat, span, k=math.cos(math.radians(v1[1])))


# ------------------------------------------------------------ base map
def draw_map(ctx, cam, t=0, highlight=(), hl_color=ACCENT, hl_alpha=1.0, dim=0.0, borders=True):
    # sea
    g = cairo.RadialGradient(W / 2, H / 2, 200, W / 2, H / 2, W * 0.75)
    g.add_color_stop_rgb(0, *[int(SEA[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    g.add_color_stop_rgb(1, *[int(SEA_D[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    ctx.set_source(g)
    ctx.paint()
    lon0, lon1, lat0, lat1 = cam.bounds(0.2)
    # graticule
    step = 5 if cam.span < 60 else 15
    ctx.save()
    ctx.set_line_width(1)
    setc(ctx, '#ffffff', 0.06)
    for lon in range(int(lon0 // step * step), int(lon1) + step, step):
        x, _ = cam.xy(lon, 0)
        ctx.move_to(x, 0); ctx.line_to(x, H)
    for lat in range(int(lat0 // step * step), int(lat1) + step, step):
        _, y = cam.xy(0, lat)
        ctx.move_to(0, y); ctx.line_to(W, y)
    ctx.stroke()
    ctx.restore()
    _, flat = geo.world()
    visible = [f for f in flat if f[3] >= lon0 and f[2] <= lon1 and f[5] >= lat0 and f[4] <= lat1]
    px = 1 / cam.sc

    def path(rings):
        for r in rings:
            xs = r[:, 0] * cam.k
            ys = -r[:, 1]
            ctx.move_to(xs[0], ys[0])
            for x, y in zip(xs[1:], ys[1:]):
                ctx.line_to(x, y)
            ctx.close_path()

    ctx.save()
    cam.apply(ctx)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    # soft shadow under the land (gives the paper-cut relief)
    ctx.save()
    ctx.translate(4 * px, 7 * px)
    for f in visible:
        path(f[1])
    setc(ctx, '#000000', 0.28)
    ctx.fill()
    ctx.restore()
    for f in visible:
        path(f[1])
    setc(ctx, LAND)
    ctx.fill_preserve()
    ctx.set_line_width(1.6 * px)
    setc(ctx, LAND_EDGE, 0.9)
    ctx.stroke()
    hl = set(geo.ALIASES.get(h, h) for h in highlight)
    if hl and hl_alpha > 0:
        for f in visible:
            if f[0] in hl:
                path(f[1])
        setc(ctx, hl_color, 0.85 * hl_alpha)
        ctx.fill_preserve()
        ctx.set_line_width(2.5 * px)
        setc(ctx, shade(hl_color, -0.35), hl_alpha)
        ctx.stroke()
    if borders:
        ctx.set_line_width(1.0 * px)
        ctx.set_dash([5 * px, 4 * px])
        setc(ctx, BORDER, 0.9)
        for f in visible:
            path(f[1])
        ctx.stroke()
        ctx.set_dash([])
    ctx.restore()
    if dim:
        ctx.set_source_rgba(0.05, 0.08, 0.1, dim)
        ctx.paint()


def finish(ctx, t):
    vignette(ctx, 0.5, (0.04, 0.07, 0.09))
    grain(ctx, 3, 0.035, t)


def labels(ctx, cam, S, t, a=1.0):
    for k, L in enumerate(S.get('labels', [])):
        x, y = cam.xy(L['lon'], L['lat'])
        aa = a * ease_out(prog(t, S.cue(L.get('at'), 0.4 + k * 0.15), 0.6))
        kind = L.get('kind', 'country')
        if kind == 'sea':
            text(ctx, L['text'], x, y, L.get('size', 30), 'serif_i', '#cfe3ea', 'center', aa * 0.85, spacing=2)
        elif kind == 'city':
            dot(ctx, x, y, aa)
            text(ctx, L['text'], x + 16, y + 8, L.get('size', 26), 'serif_b', INK, 'left', aa)
        else:
            text(ctx, L['text'].upper(), x, y, L.get('size', 30), 'serif_b', '#6b5a3e', 'center', aa * 0.9,
                 spacing=6)


def hl_label(ctx, cam, name, a, text_override=None, size=40):
    if a <= 0:
        return
    lon, lat = geo.centroid(name)
    x, y = cam.xy(lon, lat)
    s = (text_override or name).upper()
    text(ctx, s, x + 2, y + 3, size, 'serif_b', '#000000', 'center', a * 0.3, spacing=6)
    text(ctx, s, x, y, size, 'serif_b', '#ffffff', 'center', a, spacing=6)


def dot(ctx, x, y, a=1.0, r=8, color=ACCENT):
    setc(ctx, '#ffffff', a); ctx.arc(x, y, r + 3, 0, 2 * math.pi); ctx.fill()
    setc(ctx, color, a); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def tag(ctx, s, x, y, a=1.0, size=28, anchor='left'):
    """Dark label tag with gold text, kept inside the frame."""
    if a <= 0:
        return
    w = text_w(ctx, s, 'serif_b', size) + 34
    hh = size * 1.6
    x0 = x + 18 if anchor == 'left' else x - w - 18
    x0 = clamp(x0, 40, W - 40 - w)
    y0 = clamp(y - hh / 2, 40, H - 40 - hh)
    setc(ctx, '#000000', 0.3 * a); rrect(ctx, x0 + 3, y0 + 5, w, hh, 6); ctx.fill()
    setc(ctx, PANEL, 0.92 * a); rrect(ctx, x0, y0, w, hh, 6); ctx.fill()
    ctx.set_line_width(1.5); setc(ctx, GOLD, 0.8 * a); rrect(ctx, x0 + 4, y0 + 4, w - 8, hh - 8, 4); ctx.stroke()
    text(ctx, s, x0 + 17, y0 + hh * 0.68, size, 'serif_b', '#f3e6c4', 'left', a, keep_in_frame=False)


def panel(ctx, kicker, title, a, x=110, y=None, w=None, size=72, sub=None):
    """Title panel bottom-left, like an old map cartouche."""
    if a <= 0:
        return
    lines = wrap(ctx, title, 'serif_b', size, 1100)
    while len(lines) > 2:
        size *= 0.9
        lines = wrap(ctx, title, 'serif_b', size, 1100)
    tw = max(text_w(ctx, ln, 'serif_b', size) for ln in lines)
    w = w or tw + 120
    hgt = 90 + len(lines) * size * 1.12 + (50 if sub else 0)
    y = y if y is not None else H - 110 - hgt
    off = (1 - a) * 30
    setc(ctx, '#000000', 0.35 * a); rrect(ctx, x + 6, y + 10 + off, w, hgt, 8); ctx.fill()
    setc(ctx, PANEL, 0.94 * a); rrect(ctx, x, y + off, w, hgt, 8); ctx.fill()
    ctx.set_line_width(2); setc(ctx, GOLD, 0.85 * a); rrect(ctx, x + 10, y + 10 + off, w - 20, hgt - 20, 5); ctx.stroke()
    if kicker:
        text(ctx, kicker.upper(), x + 60, y + 62 + off, 24, 'bold', GOLD, 'left', a, spacing=5)
    for i, ln in enumerate(lines):
        text(ctx, ln, x + 60, y + 72 + off + (i + 1) * size * 1.05, size, 'serif_b', '#f6ecd2', 'left', a)
    if sub:
        text(ctx, sub, x + 60, y + hgt - 40 + off, 30, 'serif_i', '#cdbf9c', 'left', a)


def smooth(pts, n=10):
    """Catmull-Rom spline through screen points."""
    if len(pts) < 3:
        return pts
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            u = k / n
            u2, u3 = u * u, u * u * u
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def partial(pts, frac):
    """First `frac` of a polyline by length; returns (points, end_point, end_angle)."""
    if frac <= 0 or len(pts) < 2:
        return [pts[0]], pts[0], 0
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg)
    want = total * min(frac, 1)
    out = [pts[0]]
    acc = 0
    for i, L in enumerate(seg):
        if acc + L >= want:
            u = (want - acc) / L if L else 0
            p = (lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u))
            out.append(p)
            ang = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
            return out, p, ang
        out.append(pts[i + 1])
        acc += L
    ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    return out, pts[-1], ang


def draw_line(ctx, pts, frac, color, kind='route', width=7, a=1.0):
    if frac <= 0:
        return None
    sp = smooth(pts)
    part, end, ang = partial(sp, frac)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    def stroke(w, c, al, dash=None):
        ctx.move_to(*part[0])
        for p in part[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(w)
        if dash:
            ctx.set_dash(dash)
        setc(ctx, c, al)
        ctx.stroke()
        ctx.set_dash([])

    if kind == 'river':
        stroke(width * 2.6, color, 0.18 * a)
        stroke(width + 3, '#ffffff', 0.5 * a)
        stroke(width, color, a)
    else:
        stroke(width + 5, '#000000', 0.25 * a)
        stroke(width, color, a, [width * 2.2, width * 1.4])
        if frac < 1 or kind == 'route':
            # arrow head
            L = width * 3.2
            ctx.move_to(end[0] + math.cos(ang) * L * 0.6, end[1] + math.sin(ang) * L * 0.6)
            ctx.line_to(end[0] + math.cos(ang + 2.5) * L, end[1] + math.sin(ang + 2.5) * L)
            ctx.line_to(end[0] + math.cos(ang - 2.5) * L, end[1] + math.sin(ang - 2.5) * L)
            ctx.close_path()
            setc(ctx, color, a)
            ctx.fill()
    ctx.restore()
    return end


def arrow(ctx, pts, frac, color, width=34, a=1.0, label=None):
    """Thick tapered movement arrow (battle-map style)."""
    if frac <= 0:
        return
    sp = smooth(pts, 14)
    part, end, ang = partial(sp, frac)
    if len(part) < 2:
        return
    n = len(part)
    left, right = [], []
    for i, p in enumerate(part):
        q = part[min(i + 1, n - 1)] if i < n - 1 else part[i]
        o = part[max(i - 1, 0)]
        dx, dy = (q[0] - o[0]), (q[1] - o[1])
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = width * (0.45 + 0.55 * i / max(1, n - 1)) / 2
        left.append((p[0] + nx * w, p[1] + ny * w))
        right.append((p[0] - nx * w, p[1] - ny * w))
    head = width * 1.1
    tip = (end[0] + math.cos(ang) * head, end[1] + math.sin(ang) * head)
    hl = (end[0] + math.cos(ang + math.pi / 2) * head * 0.95, end[1] + math.sin(ang + math.pi / 2) * head * 0.95)
    hr = (end[0] + math.cos(ang - math.pi / 2) * head * 0.95, end[1] + math.sin(ang - math.pi / 2) * head * 0.95)
    for off, col, al in ((6, '#000000', 0.3), (0, color, 0.92)):
        ctx.save()
        ctx.translate(off * 0.5, off)
        ctx.move_to(*left[0])
        for p in left[1:]:
            ctx.line_to(*p)
        ctx.line_to(*hl); ctx.line_to(*tip); ctx.line_to(*hr)
        for p in reversed(right):
            ctx.line_to(*p)
        ctx.close_path()
        setc(ctx, col, al * a)
        ctx.fill_preserve() if off == 0 else ctx.fill()
        if off == 0:
            ctx.set_line_width(2.5); setc(ctx, shade(color, -0.45), a); ctx.stroke()
        ctx.restore()
    if label and frac > 0.6:
        tag(ctx, label, tip[0], tip[1], a * clamp((frac - 0.6) * 4), 26)


# ------------------------------------------------------------ scenes
def _hl(S, t):
    return ease_out(prog(t, S.cue(S.get('highlight_at'), 0.5), 0.8))


@scene('map_title')
def map_title(ctx, t, S):
    """params: view, view_end, title, kicker, sub, highlight, labels"""
    cam = camera_for(S, t)
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), _hl(S, t))
    labels(ctx, cam, S, t)
    finish(ctx, t)
    panel(ctx, S.get('kicker'), S.get('title', ''), ease_out(prog(t, 0.4, 0.8)), sub=S.get('sub'))


@scene('map_fly')
def map_fly(ctx, t, S):
    """params: from [lon,lat,span], to [lon,lat,span], highlight, label (text on the highlighted country),
    tag {text, lon, lat}"""
    a, b = S.get('from'), S.get('to')
    p = ease_in_out(prog(t, 0.2, max(1.5, S.D * 0.55)))
    lon, lat, span = geo.view_lerp(a, b, p)
    cam = geo.Camera(lon, lat, span, k=math.cos(math.radians(b[1])))
    ha = ease_out(prog(t, 0.2 + max(1.5, S.D * 0.55) * 0.7, 0.8))
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), ha)
    labels(ctx, cam, S, t)
    hs = S.get('highlight', [])
    if hs and S.get('label', True):
        hl_label(ctx, cam, hs[0], ha, S.get('label') if isinstance(S.get('label'), str) else None)
    tg = S.get('tag')
    if tg:
        x, y = cam.xy(tg['lon'], tg['lat'])
        dot(ctx, x, y, ha)
        tag(ctx, tg['text'], x, y, ha)
    finish(ctx, t)


@scene('map_route')
def map_route(ctx, t, S):
    """params: points [{name?, lon, lat}], kind route|river, color, view (auto-fits if missing),
    draw_start, draw_end (seconds; default spread over the narration), highlight, labels, width"""
    pts = S.get('points', [])
    if 'view' not in S.p:
        S.p['view'] = geo.fit([(q['lon'], q['lat']) for q in pts], pad=0.18)
    cam = camera_for(S, t)
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), _hl(S, t))
    labels(ctx, cam, S, t)
    scr = [cam.xy(q['lon'], q['lat']) for q in pts]
    t0 = S.get('draw_start', 0.4)
    t1 = S.get('draw_end', S.lead + S.audio * 0.9)
    frac = ease_in_out(prog(t, t0, t1 - t0))
    kind = S.get('kind', 'route')
    color = S.get('color', RIVER if kind == 'river' else ACCENT)
    end = draw_line(ctx, scr, frac, color, kind, S.get('width', 9 if kind == 'river' else 7))
    # pins at named points once the line reaches them
    seglen = [0]
    for i in range(1, len(scr)):
        seglen.append(seglen[-1] + math.dist(scr[i - 1], scr[i]))
    tot = seglen[-1] or 1
    for i, q in enumerate(pts):
        if not q.get('name'):
            continue
        reach = seglen[i] / tot
        a = ease_out(clamp((frac - reach) * 8 + (1 if frac >= 0.999 and reach >= 0.999 else 0)))
        if frac >= reach - 1e-6:
            dot(ctx, *scr[i], a, color=color if kind != 'river' else '#1d4e89')
            tag(ctx, q['name'], scr[i][0], scr[i][1], a, 26, q.get('anchor', 'left'))
    if end and frac < 1:
        r = 12 + 3 * math.sin(t * 8)
        setc(ctx, '#ffffff', 0.9); ctx.arc(end[0], end[1], r * 0.55, 0, 2 * math.pi); ctx.fill()
    finish(ctx, t)
    if S.get('title'):
        panel(ctx, S.get('kicker'), S.get('title'), ease_out(prog(t, 0.2, 0.6)), x=80, y=70, size=44)


@scene('map_lines')
def map_lines(ctx, t, S):
    """params: view, lines [{points [[lon,lat],...], color, label, at, kind}], legend [{text, color}], title"""
    cam = camera_for(S, t)
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), _hl(S, t))
    labels(ctx, cam, S, t)
    lines = S.get('lines', [])
    times = S.stagger(len(lines), 0.4, S.lead + S.audio * 0.75)
    for i, L in enumerate(lines):
        st = S.cue(L.get('at'), times[i])
        frac = ease_in_out(prog(t, st, max(0.5, min(L.get('dur', 1.6), S.D - st - 0.25))))
        scr = [cam.xy(lo, la) for lo, la in L['points']]
        draw_line(ctx, scr, frac, L.get('color', RIVER), L.get('kind', 'river'), L.get('width', 8))
        if L.get('label') and frac > 0.5:
            lp = L.get('label_at', len(scr) // 2)
            x, y = scr[min(lp, len(scr) - 1)]
            tag(ctx, L['label'], x, y, clamp((frac - 0.5) * 3), 24, L.get('anchor', 'left'))
    finish(ctx, t)
    lg = S.get('legend', [])
    if lg:
        a = ease_out(prog(t, S.cue(S.get('legend_at'), 0.6), 0.6))
        w = max(text_w(ctx, it['text'], 'serif_b', 30) for it in lg) + 130
        hgt = 50 + 58 * len(lg)
        x0, y0 = W - 80 - w, H - 80 - hgt
        setc(ctx, PANEL, 0.92 * a); rrect(ctx, x0, y0, w, hgt, 8); ctx.fill()
        ctx.set_line_width(2); setc(ctx, GOLD, 0.8 * a); rrect(ctx, x0 + 8, y0 + 8, w - 16, hgt - 16, 5); ctx.stroke()
        for i, it in enumerate(lg):
            yy = y0 + 55 + i * 58
            setc(ctx, it['color'], a); rrect(ctx, x0 + 35, yy - 22, 50, 26, 5); ctx.fill()
            text(ctx, it['text'], x0 + 105, yy, 30, 'serif_b', '#f3e6c4', 'left', a)
    if S.get('title'):
        panel(ctx, S.get('kicker'), S.get('title'), ease_out(prog(t, 0.2, 0.6)), x=80, y=70, size=44)


@scene('map_pins')
def map_pins(ctx, t, S):
    """params: view, pins [{name, lon, lat, at, note, anchor}], highlight, labels, title"""
    cam = camera_for(S, t)
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), _hl(S, t))
    labels(ctx, cam, S, t)
    pins = S.get('pins', [])
    times = S.stagger(len(pins), 0.5)
    for i, pn in enumerate(pins):
        st = S.cue(pn.get('at'), times[i])
        g = prog(t, st, 0.6)
        if g <= 0:
            continue
        x, y = cam.xy(pn['lon'], pn['lat'])
        drop = (1 - ease_back(g)) * -60
        # ripple
        rp = prog(t, st + 0.3, 1.2)
        if 0 < rp < 1:
            ctx.set_line_width(3); setc(ctx, ACCENT, 1 - rp)
            ctx.arc(x, y, 10 + rp * 50, 0, 2 * math.pi); ctx.stroke()
        # pin shape
        ctx.save(); ctx.translate(x, y + drop)
        setc(ctx, '#000000', 0.25); ctx.arc(3, 4, 8, 0, 2 * math.pi); ctx.fill()
        ctx.move_to(0, 0); ctx.line_to(-15, -34); ctx.arc(0, -42, 17, math.pi * 0.85, math.pi * 0.15)
        ctx.close_path(); setc(ctx, ACCENT); ctx.fill_preserve()
        ctx.set_line_width(2.5); setc(ctx, '#7a3418'); ctx.stroke()
        setc(ctx, '#ffffff'); ctx.arc(0, -42, 6.5, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        a = ease_out(prog(t, st + 0.2, 0.5))
        lab = pn['name'] + (f"  ·  {pn['note']}" if pn.get('note') else '')
        tag(ctx, lab, x, y - 42, a, 28, pn.get('anchor', 'left'))
    finish(ctx, t)
    if S.get('title'):
        panel(ctx, S.get('kicker'), S.get('title'), ease_out(prog(t, 0.2, 0.6)), x=80, y=70, size=44)


@scene('map_arrows')
def map_arrows(ctx, t, S):
    """params: view, arrows [{path [[lon,lat],...], color, label, at, dur, width}], highlight, labels, title"""
    cam = camera_for(S, t)
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), _hl(S, t))
    labels(ctx, cam, S, t)
    arrs = S.get('arrows', [])
    times = S.stagger(len(arrs), 0.4, S.lead + S.audio * 0.7)
    for i, A in enumerate(arrs):
        st = S.cue(A.get('at'), times[i])
        frac = ease_in_out(prog(t, st, max(0.5, min(A.get('dur', 1.8), S.D - st - 0.25))))
        scr = [cam.xy(lo, la) for lo, la in A['path']]
        arrow(ctx, scr, frac, A.get('color', '#c0392b'), A.get('width', 34), 1.0, A.get('label'))
    finish(ctx, t)
    if S.get('title'):
        panel(ctx, S.get('kicker'), S.get('title'), ease_out(prog(t, 0.2, 0.6)), x=80, y=70, size=44)


@scene('map_stat')
def map_stat(ctx, t, S):
    """params: view, number (text or value), from/to (animated counter), prefix, suffix, label, kicker,
    highlight"""
    cam = camera_for(S, t)
    draw_map(ctx, cam, t, S.get('highlight', []), S.get('highlight_color', ACCENT), 1.0,
             dim=0.45 * ease_out(prog(t, 0.1, 0.6)))
    finish(ctx, t)
    a = ease_out(prog(t, 0.3, 0.7))
    if 'to' in S.p:
        g = ease_out(prog(t, 0.4, max(1.0, S.audio * 0.6)))
        num = fmt_num(interp(S.get('from', 0), S.get('to'), g, S.get('curve', 'linear')), S.get('decimals', 0),
                      S.get('prefix', ''), S.get('suffix', ''))
    else:
        num = str(S.get('number', ''))
    cw, ch = 1180, 470
    x0, y0 = (W - cw) / 2, (H - ch) / 2 + 30 * (1 - a)
    setc(ctx, '#000000', 0.35 * a); rrect(ctx, x0 + 8, y0 + 12, cw, ch, 10); ctx.fill()
    setc(ctx, PANEL, 0.95 * a); rrect(ctx, x0, y0, cw, ch, 10); ctx.fill()
    ctx.set_line_width(2.5); setc(ctx, GOLD, 0.85 * a); rrect(ctx, x0 + 14, y0 + 14, cw - 28, ch - 28, 6); ctx.stroke()
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, y0 + 95, 26, 'bold', GOLD, 'center', a, spacing=6)
    text(ctx, num, W / 2, y0 + 260, 170, 'serif_b', '#f6ecd2', 'center', a, max_w=cw - 120)
    text_block(ctx, S.get('label', ''), W / 2, y0 + 355, 38, 'serif_i', '#d9ccaa', 'center', a,
               max_w=cw - 160, max_lines=2)

