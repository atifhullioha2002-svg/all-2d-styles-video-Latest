"""CASE FILE - mysteries and true crime. Cork board, polaroids, red string, typed files, stamps.

Scene types
  case_title     a manila folder slides onto the desk, case number typed, title stamped    title, case_no, kicker
  case_board     photos / notes / documents get pinned, red string joins them            items, links
  case_document  a typed document, lines type out, a stamp slams down                    heading, lines, stamp, date
  case_timeline  index cards pinned along a red line                                     events [{date, text, at}]
  case_clue      one polaroid up close, a circled detail and a handwritten note          icon, caption, note
  case_question  a typed question on a dark desk, blinking cursor                         text

Photo icons (drawn sepia silhouettes): person, ship, lighthouse, island, house, door, clock, barrel,
  boat, letter, key, map, footprints, question
"""
import math, random
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp,
                         setc, shade, text, text_block, rrect, wrap, text_w, grain, vignette)

INK = '#1c1a17'
RED = '#b3261e'
STRING = '#c0262b'
PAPER = '#efe6cf'
MANILA = '#d9b877'
NOTE = '#f6dd6b'
SEPIA_D, SEPIA_L = '#3b2c1d', '#c8b08a'
_CACHE = {}


# ------------------------------------------------------------ textures
def cork(ctx, t=0, cam=None):
    if 'cork' not in _CACHE:
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W + 400, H + 400)
        c = cairo.Context(s)
        c.set_source_rgb(0.69, 0.52, 0.32)
        c.paint()
        r = random.Random(4)
        for _ in range(26000):
            v = r.random()
            c.set_source_rgba(0.35 + v * 0.45, 0.24 + v * 0.3, 0.12 + v * 0.18, 0.55)
            x, y = r.random() * (W + 400), r.random() * (H + 400)
            c.arc(x, y, 0.8 + r.random() * 2.2, 0, 6.283)
            c.fill()
        _CACHE['cork'] = s
    ctx.save()
    if cam:
        cam(ctx)
    ctx.set_source_surface(_CACHE['cork'], -200, -200)
    ctx.paint()
    ctx.restore()


def lamp(ctx, x=W * 0.45, y=H * 0.35, strength=0.6):
    g = cairo.RadialGradient(x, y, 80, x, y, W * 0.85)
    g.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.12)
    g.add_color_stop_rgba(0.5, 0, 0, 0, 0.15)
    g.add_color_stop_rgba(1, 0, 0, 0, strength + 0.2)
    ctx.set_source(g)
    ctx.paint()


def desk(ctx, t=0):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.16, 0.11, 0.07)
    g.add_color_stop_rgb(1, 0.09, 0.06, 0.04)
    ctx.set_source(g)
    ctx.paint()
    # wood grain
    r = random.Random(9)
    ctx.set_line_width(2)
    for i in range(60):
        y = i * 19 + r.random() * 8
        ctx.set_source_rgba(0, 0, 0, 0.12 + r.random() * 0.1)
        ctx.move_to(0, y)
        for x in range(0, W + 80, 80):
            ctx.line_to(x, y + math.sin(x * 0.004 + i) * 6)
        ctx.stroke()


def tape_label(ctx, s, t, x=110, y=70):
    """Board title on a strip of paper held by tape."""
    if not s:
        return
    a = ease_out(prog(t, 0, 0.5))
    w = text_w(ctx, s.upper(), 'type', 40, 3) + 80
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.02)
    setc(ctx, '#000000', 0.3 * a); ctx.rectangle(6, 10, w, 84); ctx.fill()
    setc(ctx, '#f4eedf', a); ctx.rectangle(0, 0, w, 84); ctx.fill()
    setc(ctx, '#e8dfb0', 0.75 * a); ctx.rectangle(-18, -10, 70, 34); ctx.fill(); ctx.rectangle(w - 52, 60, 70, 34); ctx.fill()
    text(ctx, s.upper(), 40, 57, 40, 'type', INK, 'left', a, spacing=3, keep_in_frame=False)
    ctx.restore()


def finish(ctx, t):
    vignette(ctx, 0.55, (0.03, 0.02, 0.01))
    grain(ctx, 21, 0.04, t)


# ------------------------------------------------------------ objects
def pin(ctx, x, y, a=1.0, color=RED):
    setc(ctx, '#000000', 0.35 * a); ctx.arc(x + 4, y + 6, 11, 0, 6.283); ctx.fill()
    g = cairo.RadialGradient(x - 4, y - 4, 1, x, y, 12)
    g.add_color_stop_rgba(0, 1, 0.6, 0.55, a)
    g.add_color_stop_rgba(1, *[int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)], a)
    ctx.set_source(g); ctx.arc(x, y, 12, 0, 6.283); ctx.fill()


def string(ctx, p0, p1, frac, a=1.0, sag=0.12):
    if frac <= 0:
        return
    (x0, y0), (x1, y1) = p0, p1
    L = math.dist(p0, p1)
    pts = []
    n = 30
    for i in range(n + 1):
        u = i / n * frac
        x = lerp(x0, x1, u)
        y = lerp(y0, y1, u) + math.sin(u * math.pi) * L * sag
        pts.append((x, y))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, c, al in ((7, '#000000', 0.25), (4, STRING, 1.0)):
        ctx.save()
        if w == 7:
            ctx.translate(3, 5)
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(w)
        setc(ctx, c, al * a)
        ctx.stroke()
        ctx.restore()


def icon(ctx, kind, x, y, w, h, t=0):
    """Sepia silhouette illustration inside a photo window (x, y, w, h)."""
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    g = cairo.LinearGradient(x, y, x, y + h)
    g.add_color_stop_rgb(0, 0.78, 0.69, 0.54)
    g.add_color_stop_rgb(1, 0.52, 0.42, 0.30)
    ctx.set_source(g)
    ctx.paint()
    cx, cy = x + w / 2, y + h / 2
    s = min(w, h)
    setc(ctx, SEPIA_D, 0.9)
    k = kind
    if k == 'person':
        ctx.arc(cx, cy - s * 0.14, s * 0.15, 0, 6.283); ctx.fill()
        ctx.move_to(cx - s * 0.32, y + h); ctx.curve_to(cx - s * 0.3, cy + s * 0.05, cx + s * 0.3, cy + s * 0.05, cx + s * 0.32, y + h)
        ctx.close_path(); ctx.fill()
    elif k in ('ship', 'boat'):
        sea = cy + s * 0.18
        setc(ctx, '#6d5a42', 0.8); ctx.rectangle(x, sea, w, h); ctx.fill()
        setc(ctx, SEPIA_D, 0.92)
        L = s * (0.75 if k == 'ship' else 0.5)
        ctx.move_to(cx - L / 2, sea - s * 0.06); ctx.line_to(cx + L / 2, sea - s * 0.06)
        ctx.line_to(cx + L * 0.38, sea + s * 0.04); ctx.line_to(cx - L * 0.4, sea + s * 0.04); ctx.close_path(); ctx.fill()
        if k == 'ship':
            for mx in (-0.2, 0.05, 0.28):
                ctx.rectangle(cx + L * mx, sea - s * 0.5, 4, s * 0.44); ctx.fill()
                ctx.move_to(cx + L * mx + 4, sea - s * 0.46); ctx.line_to(cx + L * mx + s * 0.16, sea - s * 0.12)
                ctx.line_to(cx + L * mx + 4, sea - s * 0.12); ctx.close_path(); ctx.fill()
    elif k == 'lighthouse':
        setc(ctx, '#6d5a42', 0.8); ctx.rectangle(x, cy + s * 0.25, w, h); ctx.fill()
        setc(ctx, SEPIA_D, 0.92)
        ctx.move_to(cx - s * 0.1, cy + s * 0.28); ctx.line_to(cx - s * 0.06, cy - s * 0.25)
        ctx.line_to(cx + s * 0.06, cy - s * 0.25); ctx.line_to(cx + s * 0.1, cy + s * 0.28); ctx.close_path(); ctx.fill()
        ctx.rectangle(cx - s * 0.08, cy - s * 0.36, s * 0.16, s * 0.1); ctx.fill()
        setc(ctx, '#fff3c4', 0.5 + 0.4 * math.sin(t * 3))
        ctx.move_to(cx, cy - s * 0.31); ctx.line_to(x + w, cy - s * 0.45); ctx.line_to(x + w, cy - s * 0.2); ctx.close_path(); ctx.fill()
    elif k == 'island':
        setc(ctx, '#6d5a42', 0.8); ctx.rectangle(x, cy + s * 0.12, w, h); ctx.fill()
        setc(ctx, SEPIA_D, 0.9)
        ctx.move_to(x, cy + s * 0.14); ctx.curve_to(cx - s * 0.3, cy - s * 0.3, cx + s * 0.2, cy - s * 0.25, x + w, cy + s * 0.14)
        ctx.close_path(); ctx.fill()
    elif k == 'house':
        ctx.rectangle(cx - s * 0.25, cy - s * 0.02, s * 0.5, s * 0.35); ctx.fill()
        ctx.move_to(cx - s * 0.32, cy); ctx.line_to(cx, cy - s * 0.28); ctx.line_to(cx + s * 0.32, cy); ctx.close_path(); ctx.fill()
        setc(ctx, '#e8d9b5', 0.9); ctx.rectangle(cx - s * 0.05, cy + s * 0.13, s * 0.1, s * 0.2); ctx.fill()
    elif k == 'door':
        ctx.rectangle(cx - s * 0.2, cy - s * 0.35, s * 0.4, s * 0.75); ctx.fill()
        setc(ctx, '#e8d9b5', 0.8); ctx.arc(cx + s * 0.12, cy + s * 0.05, s * 0.025, 0, 6.283); ctx.fill()
    elif k == 'clock':
        ctx.set_line_width(s * 0.04)
        ctx.arc(cx, cy, s * 0.3, 0, 6.283); ctx.stroke()
        ctx.move_to(cx, cy); ctx.line_to(cx, cy - s * 0.2); ctx.move_to(cx, cy); ctx.line_to(cx + s * 0.14, cy + s * 0.06); ctx.stroke()
    elif k == 'barrel':
        for i, dx in enumerate((-0.22, 0.0, 0.22)):
            bx = cx + s * dx
            ctx.save(); ctx.translate(bx, cy + s * 0.08); ctx.scale(1, 1.35)
            ctx.arc(0, 0, s * 0.11, 0, 6.283); ctx.restore(); ctx.fill()
    elif k == 'letter':
        setc(ctx, '#efe3c6', 1); ctx.rectangle(cx - s * 0.3, cy - s * 0.2, s * 0.6, s * 0.4); ctx.fill()
        setc(ctx, SEPIA_D, 0.8); ctx.set_line_width(3)
        ctx.move_to(cx - s * 0.3, cy - s * 0.2); ctx.line_to(cx, cy + s * 0.03); ctx.line_to(cx + s * 0.3, cy - s * 0.2); ctx.stroke()
    elif k == 'key':
        ctx.set_line_width(s * 0.05)
        ctx.arc(cx - s * 0.18, cy, s * 0.1, 0, 6.283); ctx.stroke()
        ctx.move_to(cx - s * 0.08, cy); ctx.line_to(cx + s * 0.3, cy); ctx.line_to(cx + s * 0.3, cy + s * 0.1)
        ctx.move_to(cx + s * 0.2, cy); ctx.line_to(cx + s * 0.2, cy + s * 0.08); ctx.stroke()
    elif k == 'map':
        setc(ctx, '#e3d3ad', 1); ctx.rectangle(x + w * 0.1, y + h * 0.15, w * 0.8, h * 0.7); ctx.fill()
        setc(ctx, SEPIA_D, 0.7); ctx.set_line_width(3); ctx.set_dash([8, 6])
        ctx.move_to(x + w * 0.2, y + h * 0.7); ctx.curve_to(cx, cy + s * 0.2, cx, cy - s * 0.25, x + w * 0.78, y + h * 0.3); ctx.stroke()
        ctx.set_dash([]); setc(ctx, RED, 0.9); ctx.set_line_width(5)
        ex, ey = x + w * 0.78, y + h * 0.3
        ctx.move_to(ex - 12, ey - 12); ctx.line_to(ex + 12, ey + 12); ctx.move_to(ex + 12, ey - 12); ctx.line_to(ex - 12, ey + 12); ctx.stroke()
    elif k == 'footprints':
        for i in range(4):
            fx = cx - s * 0.25 + i * s * 0.16
            fy = cy + (s * 0.1 if i % 2 else -s * 0.05)
            ctx.save(); ctx.translate(fx, fy); ctx.scale(0.6, 1); ctx.arc(0, 0, s * 0.07, 0, 6.283); ctx.restore(); ctx.fill()
    else:  # question
        text(ctx, '?', cx, cy + s * 0.22, s * 0.7, 'news', SEPIA_D, 'center', 0.9, keep_in_frame=False)
    ctx.restore()
    # photo grain
    ctx.save(); ctx.rectangle(x, y, w, h); ctx.clip(); grain(ctx, 33, 0.07, t); ctx.restore()


def polaroid(ctx, x, y, w, kind, label='', rot=0.0, a=1.0, t=0, scale=1.0):
    """Polaroid centred at x, y. Returns the pin point."""
    if a <= 0:
        return (x, y)
    h = w * 1.2
    ctx.save()
    ctx.translate(x, y); ctx.rotate(rot); ctx.scale(scale, scale)
    setc(ctx, '#000000', 0.35 * a); rrect(ctx, -w / 2 + 8, -h / 2 + 12, w, h, 3); ctx.fill()
    setc(ctx, '#f7f3ea', a); rrect(ctx, -w / 2, -h / 2, w, h, 3); ctx.fill()
    pw = w * 0.86
    ctx.push_group()
    icon(ctx, kind, -pw / 2, -h / 2 + w * 0.07, pw, pw, t)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    if label:
        text(ctx, label, 0, h / 2 - w * 0.09, w * 0.13, 'hand', INK, 'center', a, max_w=w * 0.9, keep_in_frame=False)
    ctx.restore()
    return (x + math.sin(rot) * h * 0.45, y - math.cos(rot) * h * 0.45)


def note(ctx, x, y, w, txt, rot=0.0, a=1.0, color=NOTE):
    if a <= 0:
        return (x, y)
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    setc(ctx, '#000000', 0.3 * a); ctx.rectangle(-w / 2 + 6, -w / 2 + 10, w, w); ctx.fill()
    setc(ctx, color, a); ctx.rectangle(-w / 2, -w / 2, w, w); ctx.fill()
    size = w * 0.16
    lines = wrap(ctx, txt, 'hand', size, w * 0.82)
    while len(lines) > 4 and size > 12:
        size *= 0.9
        lines = wrap(ctx, txt, 'hand', size, w * 0.82)
    y0 = -(len(lines) - 1) * size * 0.55 + size * 0.3
    for i, ln in enumerate(lines):
        text(ctx, ln, 0, y0 + i * size * 1.1, size, 'hand', INK, 'center', a, keep_in_frame=False)
    ctx.restore()
    return (x + math.sin(rot) * w * 0.42, y - math.cos(rot) * w * 0.42)


def document(ctx, x, y, w, h, heading, lines, a=1.0, rot=0.0, typed=1.0, date=''):
    if a <= 0:
        return (x, y)
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    setc(ctx, '#000000', 0.35 * a); ctx.rectangle(-w / 2 + 8, -h / 2 + 12, w, h); ctx.fill()
    setc(ctx, PAPER, a); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.fill()
    setc(ctx, '#c9bc9c', 0.5 * a); ctx.set_line_width(1)
    for i in range(int(h / 34)):
        yy = -h / 2 + 110 + i * 34
        if yy > h / 2 - 20:
            break
        ctx.move_to(-w / 2 + 30, yy + 6); ctx.line_to(w / 2 - 30, yy + 6)
    ctx.stroke()
    size = min(46, w / 16)
    text(ctx, heading.upper(), -w / 2 + 40, -h / 2 + 62, size, 'type', INK, 'left', a, max_w=w - 80, keep_in_frame=False)
    if date:
        text(ctx, date, w / 2 - 40, -h / 2 + 62, size * 0.7, 'type', '#5a5040', 'right', a, keep_in_frame=False)
    total = sum(len(l) for l in lines) or 1
    shown = int(total * typed)
    yy = -h / 2 + 120
    fs = size * 0.78
    for ln in lines:
        for sub in wrap(ctx, ln, 'type', fs, w - 90):
            if shown <= 0:
                break
            part = sub[:shown]
            text(ctx, part, -w / 2 + 40, yy, fs, 'type', '#2a2620', 'left', a, keep_in_frame=False)
            shown -= len(sub)
            yy += fs * 1.5
        yy += fs * 0.4
        shown -= 1
    ctx.restore()
    return (x, y - h / 2 + 18)


def stamp(ctx, word, x, y, g, size=110, color=RED, rot=-0.16):
    """g = progress 0..1 of the stamp slam."""
    if g <= 0:
        return
    sc = 1 + 1.4 * (1 - ease_out(g))
    a = clamp(g * 3)
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(sc, sc)
    tw = text_w(ctx, word, 'cond', size) + 60
    ctx.set_line_width(8); setc(ctx, color, 0.85 * a)
    rrect(ctx, -tw / 2, -size * 0.85, tw, size * 1.15, 10); ctx.stroke()
    text(ctx, word, 0, size * 0.18, size, 'cond', color, 'center', 0.85 * a, keep_in_frame=False)
    ctx.restore()


# ------------------------------------------------------------ scenes
@scene('case_title')
def case_title(ctx, t, S):
    """params: title, case_no, kicker, stamp (default 'UNSOLVED')"""
    desk(ctx, t)
    g = ease_out(prog(t, 0.1, 0.9))
    x, y = W / 2, H / 2 + 40 + (1 - g) * 700
    fw, fh = 1180, 700
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.03 * (1 - g) - 0.015)
    setc(ctx, '#000000', 0.45); rrect(ctx, -fw / 2 + 14, -fh / 2 + 22, fw, fh, 10); ctx.fill()
    # tab
    setc(ctx, shade(MANILA, -0.06)); rrect(ctx, -fw / 2 + 60, -fh / 2 - 46, 360, 80, 12); ctx.fill()
    setc(ctx, MANILA); rrect(ctx, -fw / 2, -fh / 2, fw, fh, 10); ctx.fill()
    setc(ctx, shade(MANILA, -0.15), 0.6); ctx.set_line_width(3)
    ctx.move_to(-fw / 2 + 30, -fh / 2 + 120); ctx.line_to(fw / 2 - 30, -fh / 2 + 120); ctx.stroke()
    n = S.get('case_no', 'CASE FILE')
    typed = clamp((t - 0.9) / 1.0)
    text(ctx, n[:int(len(n) * typed)], -fw / 2 + 80, -fh / 2 - 2, 30, 'type', INK, 'left', 1, keep_in_frame=False)
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), -fw / 2 + 70, -fh / 2 + 85, 26, 'type', '#5a4a2a', 'left',
             ease_out(prog(t, 1.0, 0.5)), spacing=3, keep_in_frame=False)
    title = S.get('title', '')
    size = 96
    lines = wrap(ctx, title.upper(), 'cond', size, fw - 160)
    while len(lines) > 3:
        size *= 0.9
        lines = wrap(ctx, title.upper(), 'cond', size, fw - 160)
    ta = ease_out(prog(t, 1.3, 0.6))
    for i, ln in enumerate(lines):
        text(ctx, ln, 0, -40 + (i - (len(lines) - 1) / 2) * size * 1.08 + size * 0.35, size, 'cond', INK,
             'center', ta, keep_in_frame=False)
    ctx.restore()
    stamp(ctx, S.get('stamp', 'UNSOLVED'), W / 2 + 330, H / 2 + 250, prog(t, 2.2, 0.35), 90)
    lamp(ctx)
    finish(ctx, t)


def _layout_cam(S, t):
    z0, z1 = S.get('zoom', [1.0, 1.08])
    z = lerp(z0, z1, ease_in_out(prog(t, 0, S.D)))
    def cam(c):
        c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    return cam


@scene('case_board')
def case_board(ctx, t, S):
    """params: items [{kind: photo|note|doc, icon, label, text, x, y (0..1 of screen), rot, at}],
    links [[i, j, at?], ...], title (handwritten at top), zoom [from, to]"""
    cam = _layout_cam(S, t)
    cork(ctx, t, cam)
    ctx.save(); cam(ctx)
    items = S.get('items', [])
    times = S.stagger(len(items), 0.3, S.lead + S.audio * 0.75)
    pins = []
    for i, it in enumerate(items):
        st = S.cue(it.get('at'), times[i])
        g = ease_back(prog(t, st, 0.45))
        x, y = it.get('x', 0.5) * W, it.get('y', 0.5) * H
        rot = it.get('rot', S.rnd.uniform(-0.08, 0.08))
        kind = it.get('kind', 'photo')
        a = clamp(prog(t, st, 0.25))
        sc = 0.7 + 0.3 * g if g > 0 else 0
        if a <= 0:
            pins.append(None); continue
        ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.translate(-x, -y)
        if kind == 'note':
            p = note(ctx, x, y, it.get('w', 230), it.get('text', ''), rot, a)
        elif kind == 'doc':
            p = document(ctx, x, y, it.get('w', 380), it.get('h', 300), it.get('label', 'REPORT'),
                         it.get('lines', []), a, rot, 1.0, it.get('date', ''))
        else:
            p = polaroid(ctx, x, y, it.get('w', 250), it.get('icon', 'person'), it.get('label', ''), rot, a, t)
        ctx.restore()
        pins.append(p)
    for lk in S.get('links', []):
        i, j = lk[0], lk[1]
        if pins[i] is None or pins[j] is None:
            continue
        st = S.cue(lk[2] if len(lk) > 2 else None, max(times[i], times[j]) + 0.4)
        string(ctx, pins[i], pins[j], ease_in_out(prog(t, st, 0.7)))
    for p in pins:
        if p:
            pin(ctx, *p)
    ctx.restore()
    lamp(ctx, strength=0.45)
    tape_label(ctx, S.get('title'), t)
    finish(ctx, t)


@scene('case_document')
def case_document(ctx, t, S):
    """params: heading, lines [..], date, stamp, stamp_at, photo {icon, label} (clipped to the corner)"""
    desk(ctx, t)
    g = ease_out(prog(t, 0.0, 0.6))
    x, y = W / 2 - 40, H / 2 + 30 + (1 - g) * 300
    typed = clamp((t - 0.6) / max(1.0, S.lead + S.audio * 0.85 - 0.6))
    document(ctx, x, y, 1120, 860, S.get('heading', 'REPORT'), S.get('lines', []), g, -0.012, typed,
             S.get('date', ''))
    ph = S.get('photo')
    if ph:
        polaroid(ctx, x + 560, y + 120, 300, ph.get('icon', 'person'), ph.get('label', ''), 0.1,
                 ease_out(prog(t, 0.4, 0.5)), t)
        ctx.set_line_width(5); setc(ctx, '#9aa0a6')
        rrect(ctx, x + 520, y - 90, 34, 110, 17); ctx.stroke()
    if S.get('stamp'):
        st = S.cue(S.get('stamp_at'), S.lead + S.audio * 0.7)
        stamp(ctx, S.get('stamp'), x + 250, y + 260, prog(t, st, 0.3), 100)
    lamp(ctx)
    finish(ctx, t)


@scene('case_timeline')
def case_timeline(ctx, t, S):
    """params: events [{date, text, at}], title"""
    cork(ctx, t)
    ev = S.get('events', [])
    n = len(ev)
    L, R, y = 160, W - 160, H / 2 + 20
    lg = ease_in_out(prog(t, 0.1, 0.9))
    string(ctx, (L, y), (lerp(L, R, lg), y), 1.0, sag=0.0)
    times = S.stagger(n, 0.5)
    cw = min(330, (R - L) / n - 24)
    for i, e in enumerate(ev):
        st = S.cue(e.get('at', e.get('date')), times[i])
        g = ease_back(prog(t, st, 0.45))
        if g <= 0:
            continue
        x = L + (R - L) * (i + 0.5) / n
        up = i % 2 == 0
        cy = y - 190 if up else y + 190
        rot = (-0.04 if up else 0.035) * (1 if i % 3 else -1)
        ctx.save(); ctx.translate(x, cy); ctx.rotate(rot); ctx.scale(g, g)
        ch = 230
        setc(ctx, '#000000', 0.3); ctx.rectangle(-cw / 2 + 6, -ch / 2 + 10, cw, ch); ctx.fill()
        setc(ctx, '#fbf8f0'); ctx.rectangle(-cw / 2, -ch / 2, cw, ch); ctx.fill()
        setc(ctx, RED, 0.7); ctx.set_line_width(2); ctx.move_to(-cw / 2, -ch / 2 + 62); ctx.line_to(cw / 2, -ch / 2 + 62); ctx.stroke()
        text(ctx, str(e.get('date', '')), 0, -ch / 2 + 46, 34, 'type', RED, 'center', 1, max_w=cw - 30, keep_in_frame=False)
        lines = wrap(ctx, e.get('text', ''), 'hand', 34, cw - 36)[:4]
        for k, ln in enumerate(lines):
            text(ctx, ln, 0, -ch / 2 + 108 + k * 38, 34, 'hand', INK, 'center', 1, keep_in_frame=False)
        ctx.restore()
        pin(ctx, x, cy - 105 * g if up else cy - 105 * g)
        string(ctx, (x, y), (x, cy - 100 if not up else cy + 100), g, sag=0)
    lamp(ctx, strength=0.4)
    tape_label(ctx, S.get('title'), t)
    finish(ctx, t)


@scene('case_clue')
def case_clue(ctx, t, S):
    """params: icon, caption (on the polaroid), note (handwritten beside it), circle [x, y] in 0..1 of photo"""
    desk(ctx, t)
    z = lerp(1.0, 1.12, ease_in_out(prog(t, 0, S.D)))
    ctx.save(); ctx.translate(W * 0.4, H / 2); ctx.scale(z, z)
    a = ease_out(prog(t, 0.1, 0.6))
    w = 560
    polaroid(ctx, 0, 0, w, S.get('icon', 'question'), S.get('caption', ''), -0.03, a, t)
    c = S.get('circle')
    if c:
        cg = ease_in_out(prog(t, S.cue(S.get('circle_at'), 1.2), 0.8))
        cx = -w * 0.43 + c[0] * w * 0.86
        cy = -w * 0.6 + w * 0.07 + c[1] * w * 0.86
        ctx.set_line_width(7); setc(ctx, RED, 0.9)
        ctx.new_path()
        ctx.arc(cx, cy, 70, -1.2, -1.2 + cg * 6.6)
        ctx.stroke()
    pin(ctx, 0, -w * 0.58)
    ctx.restore()
    if S.get('note'):
        note(ctx, W * 0.76, H * 0.52, 420, S.get('note'), 0.05, ease_back(prog(t, S.cue(S.get('note_at'), 1.0), 0.5)))
    lamp(ctx, W * 0.4, H * 0.4)
    finish(ctx, t)


@scene('case_question')
def case_question(ctx, t, S):
    """params: text, kicker"""
    setc(ctx, '#0c0a08'); ctx.paint()
    lamp(ctx, W / 2, H / 2, 0.5)
    txt = S.get('text', '')
    typed = clamp((t - 0.4) / max(1.0, S.audio * 0.8))
    size = 70
    lines = wrap(ctx, txt, 'type', size, 1500)
    while len(lines) > 4:
        size *= 0.9
        lines = wrap(ctx, txt, 'type', size, 1500)
    shown = int(len(txt) * typed)
    y0 = H / 2 - (len(lines) - 1) * size * 0.65 + size * 0.3
    last = (W / 2, y0)
    for i, ln in enumerate(lines):
        part = ln[:max(0, shown)]
        shown -= len(ln) + 1
        if part:
            lw = text_w(ctx, ln, 'type', size)
            x0 = W / 2 - lw / 2
            text(ctx, part, x0, y0 + i * size * 1.3, size, 'type', '#efe6cf', 'left', 1, keep_in_frame=False)
            last = (x0 + text_w(ctx, part, 'type', size) + 8, y0 + i * size * 1.3)
    if int(t * 2) % 2 == 0:
        setc(ctx, '#efe6cf'); ctx.rectangle(last[0], last[1] - size * 0.8, size * 0.45, size * 0.9); ctx.fill()
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, 200, 40, 'type', '#d23a30', 'center', ease_out(prog(t, 0.2, 0.5)), spacing=8)
    finish(ctx, t)

