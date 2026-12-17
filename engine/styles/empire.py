"""EMPIRE - founder stories, money and business. Bold flat graphics, thick ink outlines,
hard shadows, charts that build like buildings.

Scene types
  emp_title      kicker pill + big slamming title + colour bar        title, kicker, sub
  emp_bars       bar chart; bars can be 'building' towers or blocks   title, items [{label, value, display}], bars, unit
  emp_line       line chart that draws itself, area fill, end tag     title, points [[label, value]], prefix, suffix
  emp_number     one huge counter                                     from, to, prefix, suffix, caption, kicker
  emp_versus     two cards face off                                   left {name, value, label, color}, right {...}
  emp_timeline   years pop onto a line                                events [{year, text, at}]
  emp_statement  one big sentence with a marker highlight             text, highlight, kicker
"""
import math
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp, interp,
                         setc, shade, text, text_block, rrect, fmt_num, text_w, wrap, grain)

BG = '#fbf6e9'
INK = '#1d1d1b'
GREEN, RED, YELLOW, BLUE, PURPLE, ORANGE = '#19a35b', '#ef4b3f', '#ffc93c', '#2f6fde', '#7b5cff', '#ff8a3d'
COLORS = [GREEN, BLUE, RED, YELLOW, PURPLE, ORANGE]
OUT = 4  # outline width
SH = 9   # hard shadow offset


def bg(ctx, t, dots=True):
    setc(ctx, BG)
    ctx.paint()
    if dots:
        setc(ctx, INK, 0.07)
        off = (t * 6) % 48
        for y in range(-48, H + 48, 48):
            for x in range(-48, W + 48, 48):
                ctx.rectangle(x + off, y + off * 0.5, 3, 3)
        ctx.fill()


def card(ctx, x, y, w, h, fill, a=1.0, r=18, shadow=True, outline=True):
    if a <= 0:
        return
    if shadow:
        setc(ctx, INK, a); rrect(ctx, x + SH, y + SH, w, h, r); ctx.fill()
    setc(ctx, fill, a); rrect(ctx, x, y, w, h, r); ctx.fill()
    if outline:
        ctx.set_line_width(OUT); setc(ctx, INK, a); rrect(ctx, x, y, w, h, r); ctx.stroke()


def pill(ctx, s, x, y, a=1.0, fill=YELLOW, size=28, align='left'):
    if a <= 0:
        return 0
    w = text_w(ctx, s, 'display', size, 2) + 48
    hh = size * 1.75
    if align == 'center':
        x -= w / 2
    x = clamp(x, 50, W - 50 - w)
    card(ctx, x, y, w, hh, fill, a, r=hh / 2)
    text(ctx, s, x + 24, y + hh * 0.7, size, 'display', INK, 'left', a, spacing=2)
    return w


def title_line(ctx, s, t, S, y=150):
    if s:
        a = ease_out(prog(t, 0, 0.5))
        text(ctx, s, 110, y - 20 * (1 - a), 64, 'display', INK, 'left', a, max_w=W - 220)


def deco(ctx, t, seed=0, a=1.0):
    """A few floating outlined shapes for energy."""
    shapes = [(170, 860, 'c', YELLOW, 46), (1760, 200, 's', BLUE, 40), (1690, 900, 'c', RED, 30),
              (300, 230, 's', GREEN, 28), (1810, 600, 't', PURPLE, 36)]
    for k, (x, y, kind, col, r) in enumerate(shapes[seed % 2::1]):
        aa = a * ease_back(prog(t, 0.3 + k * 0.08, 0.5))
        if aa <= 0:
            continue
        yy = y + math.sin(t * 1.2 + k) * 10
        ang = t * 0.4 + k
        ctx.save(); ctx.translate(x, yy); ctx.rotate(ang * (1 if k % 2 else -1)); ctx.scale(aa, aa)
        if kind == 'c':
            ctx.arc(0, 0, r, 0, 2 * math.pi)
        elif kind == 's':
            rrect(ctx, -r, -r, 2 * r, 2 * r, 6)
        else:
            ctx.move_to(0, -r); ctx.line_to(r * 0.9, r * 0.6); ctx.line_to(-r * 0.9, r * 0.6); ctx.close_path()
        setc(ctx, col); ctx.fill_preserve(); ctx.set_line_width(OUT); setc(ctx, INK); ctx.stroke()
        ctx.restore()


# ------------------------------------------------------------ scenes
@scene('emp_title')
def emp_title(ctx, t, S):
    """params: title, kicker, sub, color"""
    bg(ctx, t)
    deco(ctx, t)
    col = S.get('color', GREEN)
    pill(ctx, (S.get('kicker') or '').upper(), W / 2, 250, ease_back(prog(t, 0.1, 0.5)), YELLOW, 28, 'center')
    title = S.get('title', '')
    size = 120
    lines = wrap(ctx, title.upper(), 'display', size, 1500)
    while len(lines) > 3:
        size *= 0.9
        lines = wrap(ctx, title.upper(), 'display', size, 1500)
    y0 = 420 + size * 0.8 - (len(lines) - 1) * size * 0.5
    for i, ln in enumerate(lines):
        g = prog(t, 0.35 + i * 0.22, 0.45)
        if g <= 0:
            continue
        sc = 1.6 - 0.6 * ease_out(g)
        ctx.save()
        ctx.translate(W / 2, y0 + i * size * 1.05)
        ctx.scale(sc, sc)
        text(ctx, ln, 6, 6, size, 'display', INK, 'center', clamp(g * 2), max_w=1500, keep_in_frame=False)
        text(ctx, ln, 0, 0, size, 'display', col if i == len(lines) - 1 else INK, 'center', clamp(g * 2),
             max_w=1500, keep_in_frame=False)
        ctx.restore()
    bw = 520 * ease_out(prog(t, 0.9, 0.6))
    yb = y0 + (len(lines) - 1) * size * 1.05 + 60
    if bw > 0:
        card(ctx, W / 2 - bw / 2, yb, bw, 26, col, 1, r=13)
    if S.get('sub'):
        text(ctx, S.get('sub'), W / 2, yb + 110, 40, 'bold', '#55524a', 'center', ease_out(prog(t, 1.1, 0.5)))


@scene('emp_bars')
def emp_bars(ctx, t, S):
    """params: title, items [{label, value, display?, color?, at?}], bars building|block, prefix, suffix,
    flag (index of bar that gets a flag; default the tallest)"""
    bg(ctx, t)
    title_line(ctx, S.get('title'), t, S)
    items = S.get('items', [])
    k = len(items)
    vmax = max(i['value'] for i in items) or 1
    base_y = H - 170
    top = 330
    area_w = min(1500, 330 * k)
    x0 = (W - area_w) / 2
    bw = min(220, area_w / k * 0.55)
    # baseline
    ctx.set_line_width(OUT); setc(ctx, INK)
    ctx.move_to(x0 - 40, base_y); ctx.line_to(x0 + area_w + 40, base_y); ctx.stroke()
    times = S.stagger(k, 0.5)
    flag_i = S.get('flag', max(range(k), key=lambda i: items[i]['value']))
    style = S.get('bars', 'building')
    for i, it in enumerate(items):
        st = S.cue(it.get('at'), times[i])
        g = ease_out(prog(t, st, 1.1))
        full = (base_y - top) * it['value'] / vmax
        hh = max(6, full) * g if g > 0 else 0
        cx = x0 + area_w / k * (i + 0.5)
        col = it.get('color', COLORS[i % len(COLORS)] if style != 'building' else (GREEN if i == flag_i else '#8fd3ae'))
        if hh > 0:
            card(ctx, cx - bw / 2, base_y - hh, bw, hh, col, 1, r=8)
            if style == 'building' and hh > 40:
                setc(ctx, '#ffffff', 0.85)
                rows = int((hh - 30) / 34)
                for r in range(rows):
                    for c in range(3):
                        wx = cx - bw / 2 + 22 + c * (bw - 44) / 3 + 4
                        wy = base_y - hh + 22 + r * 34
                        ctx.rectangle(wx, wy, (bw - 44) / 3 - 12, 14)
                ctx.fill()
        a = clamp(g * 3)
        val = it.get('display') if (g > 0.98 and it.get('display')) else fmt_num(
            it['value'] * g, it.get('decimals', S.get('decimals', 0)), S.get('prefix', ''), S.get('suffix', ''))
        text(ctx, val, cx, base_y - hh - 26, 54, 'display', INK, 'center', a, max_w=area_w / k)
        text(ctx, str(it['label']), cx, base_y + 62, 38, 'display', '#55524a', 'center', clamp(prog(t, st, 0.3)),
             max_w=area_w / k)
        if i == flag_i and g > 0.9:
            fa = ease_back(prog(t, st + 1.0, 0.5))
            fx, fy = cx, base_y - hh - 95
            ctx.set_line_width(4); setc(ctx, INK, fa)
            ctx.move_to(fx + bw / 2 - 20, fy + 20); ctx.line_to(fx + bw / 2 - 20, fy - 60 * fa); ctx.stroke()
            ctx.move_to(fx + bw / 2 - 20, fy - 60 * fa); ctx.line_to(fx + bw / 2 + 30, fy - 45 * fa)
            ctx.line_to(fx + bw / 2 - 20, fy - 30 * fa); ctx.close_path(); setc(ctx, RED, fa); ctx.fill()


@scene('emp_line')
def emp_line(ctx, t, S):
    """params: title, points [[label, value], ...], prefix, suffix, decimals, color,
    notes [{at_label, text}] callouts"""
    bg(ctx, t)
    title_line(ctx, S.get('title'), t, S)
    pts = S.get('points', [])
    n = len(pts)
    col = S.get('color', GREEN)
    L, R, T, B = 200, W - 260, 300, H - 190
    vmax = max(v for _, v in pts) * 1.1
    xy = [(L + (R - L) * i / (n - 1), B - (B - T) * v / vmax) for i, (_, v) in enumerate(pts)]
    # axes + gridlines
    ctx.set_line_width(2); setc(ctx, INK, 0.12)
    for k in range(1, 5):
        y = B - (B - T) * k / 4
        ctx.move_to(L, y); ctx.line_to(R, y)
    ctx.stroke()
    ctx.set_line_width(OUT); setc(ctx, INK)
    ctx.move_to(L, T - 30); ctx.line_to(L, B); ctx.line_to(R + 30, B); ctx.stroke()
    for k in range(1, 5):
        v = vmax * k / 4
        text(ctx, fmt_num(v, S.get('axis_decimals', 0), S.get('prefix', ''), S.get('suffix', '')), L - 20,
             B - (B - T) * k / 4 + 10, 26, 'bold', '#77746a', 'right', 1.0)
    every = max(1, n // 7)
    for i, (lab, _) in enumerate(pts):
        if i % every == 0 or i == n - 1:
            text(ctx, str(lab), xy[i][0], B + 48, 28, 'bold', '#55524a', 'center', 1.0)
    g = ease_in_out(prog(t, 0.5, max(1.5, S.audio * 0.8)))
    seg = g * (n - 1)
    j = int(seg)
    u = seg - j
    path = xy[:j + 1]
    if j < n - 1:
        path = path + [(lerp(xy[j][0], xy[j + 1][0], u), lerp(xy[j][1], xy[j + 1][1], u))]
    if len(path) > 1:
        ctx.move_to(path[0][0], B)
        for p in path:
            ctx.line_to(*p)
        ctx.line_to(path[-1][0], B); ctx.close_path()
        setc(ctx, col, 0.18); ctx.fill()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(*path[0])
        for p in path[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(14); setc(ctx, INK); ctx.stroke_preserve()
        ctx.set_line_width(8); setc(ctx, col); ctx.stroke()
        ex, ey = path[-1]
        r = 16 + 3 * math.sin(t * 6)
        setc(ctx, col); ctx.arc(ex, ey, r, 0, 2 * math.pi); ctx.fill_preserve()
        ctx.set_line_width(OUT); setc(ctx, INK); ctx.stroke()
        v = lerp(pts[j][1], pts[min(j + 1, n - 1)][1], u if j < n - 1 else 0)
        lab = fmt_num(v, S.get('decimals', 0), S.get('prefix', ''), S.get('suffix', ''))
        tw = text_w(ctx, lab, 'display', 40) + 40
        bx = clamp(ex - tw / 2, 60, W - 60 - tw)
        by = clamp(ey - 110, 200, H - 200)
        card(ctx, bx, by, tw, 64, YELLOW, 1, r=12)
        text(ctx, lab, bx + 20, by + 46, 40, 'display', INK, 'left', 1.0, keep_in_frame=False)
    for nt in S.get('notes', []):
        idx = [str(p[0]) for p in pts].index(str(nt['at_label']))
        if seg >= idx:
            a = ease_back(prog(seg, idx, 0.6))
            x, y = xy[idx]
            pill(ctx, nt['text'], x - 40, y - 130 if y > T + 160 else y + 50, a, '#ffffff', 24)


@scene('emp_number')
def emp_number(ctx, t, S):
    """params: from, to, prefix, suffix, decimals, curve, caption, kicker, color, display (final text)"""
    bg(ctx, t)
    deco(ctx, t, 1)
    if S.get('kicker'):
        pill(ctx, S.get('kicker').upper(), W / 2, 230, ease_back(prog(t, 0.1, 0.5)), YELLOW, 28, 'center')
    g = ease_out(prog(t, 0.4, max(1.2, S.audio * 0.6)))
    v = interp(S.get('from', 0), S.get('to', 0), g, S.get('curve', 'linear'))
    s = S.get('display') if (g > 0.99 and S.get('display')) else fmt_num(v, S.get('decimals', 0),
                                                                           S.get('prefix', ''), S.get('suffix', ''))
    pop = 1 + 0.06 * math.sin(clamp((g - 0.95) * 20) * math.pi)
    ctx.save(); ctx.translate(W / 2, 600); ctx.scale(pop, pop)
    text(ctx, s, 8, 8, 230, 'display', INK, 'center', 1.0, max_w=1600, keep_in_frame=False)
    text(ctx, s, 0, 0, 230, 'display', S.get('color', GREEN), 'center', 1.0, max_w=1600, keep_in_frame=False)
    ctx.restore()
    text_block(ctx, S.get('caption', ''), W / 2, 760, 46, 'bold', '#55524a', 'center',
               ease_out(prog(t, 0.8, 0.5)), max_w=1300, max_lines=2)


@scene('emp_versus')
def emp_versus(ctx, t, S):
    """params: left {name, value, label, color}, right {...}, title"""
    bg(ctx, t)
    title_line(ctx, S.get('title'), t, S, y=140)
    cw, ch = 680, 560
    for side, k in (('left', 0), ('right', 1)):
        d = S.get(side, {})
        st = S.cue(d.get('at'), 0.3 + k * 0.9)
        g = ease_out(prog(t, st, 0.6))
        if g <= 0:
            continue
        x = (W / 2 - cw - 70) if k == 0 else (W / 2 + 70)
        x += (-1 if k == 0 else 1) * (1 - g) * 500
        y = 260
        col = d.get('color', BLUE if k == 0 else RED)
        card(ctx, x, y, cw, ch, '#ffffff', g)
        card(ctx, x, y, cw, 130, col, g, shadow=False)
        text(ctx, d.get('name', '').upper(), x + cw / 2, y + 88, 58, 'display', '#ffffff', 'center', g, max_w=cw - 60)
        text(ctx, d.get('value', ''), x + cw / 2, y + 330, 120, 'display', INK, 'center', g, max_w=cw - 60)
        text_block(ctx, d.get('label', ''), x + cw / 2, y + 430, 36, 'bold', '#55524a', 'center', g,
                   max_w=cw - 80, max_lines=2)
    va = ease_back(prog(t, S.cue(S.get('right', {}).get('at'), 1.2) + 0.3, 0.5))
    if va > 0:
        ctx.save(); ctx.translate(W / 2, 540); ctx.scale(va, va); ctx.rotate(-0.12)
        setc(ctx, INK); ctx.arc(8, 8, 78, 0, 2 * math.pi); ctx.fill()
        setc(ctx, YELLOW); ctx.arc(0, 0, 78, 0, 2 * math.pi); ctx.fill_preserve()
        ctx.set_line_width(OUT); setc(ctx, INK); ctx.stroke()
        text(ctx, 'VS', 0, 22, 64, 'display', INK, 'center', 1.0, keep_in_frame=False)
        ctx.restore()


@scene('emp_timeline')
def emp_timeline(ctx, t, S):
    """params: title, events [{year, text, at, color}]"""
    bg(ctx, t)
    title_line(ctx, S.get('title'), t, S)
    ev = S.get('events', [])
    n = len(ev)
    y = 600
    L, R = 170, W - 170
    g = ease_in_out(prog(t, 0.2, 0.9))
    ctx.set_line_width(10); setc(ctx, INK); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(L, y); ctx.line_to(lerp(L, R, g), y); ctx.stroke()
    times = S.stagger(n, 0.6)
    cw = min(360, (R - L) / n - 30)
    for i, e in enumerate(ev):
        st = S.cue(e.get('at', str(e['year'])), times[i])
        a = ease_back(prog(t, st, 0.5))
        if a <= 0:
            continue
        x = L + (R - L) * (i + 0.5) / n
        col = e.get('color', COLORS[i % len(COLORS)])
        ctx.save(); ctx.translate(x, y); ctx.scale(a, a)
        setc(ctx, col); ctx.arc(0, 0, 26, 0, 2 * math.pi); ctx.fill_preserve()
        ctx.set_line_width(OUT); setc(ctx, INK); ctx.stroke()
        ctx.restore()
        up = i % 2 == 0
        cy = y - 290 if up else y + 70
        ch = 220
        ctx.set_line_width(4); setc(ctx, INK, a)
        ctx.move_to(x, y + (-30 if up else 30)); ctx.line_to(x, cy + (ch if up else 0)); ctx.stroke()
        card(ctx, x - cw / 2, cy, cw, ch, '#ffffff', clamp(a))
        text(ctx, str(e['year']), x, cy + 78, 64, 'display', col if col != YELLOW else ORANGE, 'center', clamp(a),
             max_w=cw - 30)
        text_block(ctx, e.get('text', ''), x, cy + 130, 30, 'bold', INK, 'center', clamp(a), max_w=cw - 40,
                   max_lines=3)


@scene('emp_statement')
def emp_statement(ctx, t, S):
    """params: text, highlight, kicker, color"""
    bg(ctx, t)
    deco(ctx, t, 1, 0.9)
    if S.get('kicker'):
        pill(ctx, S.get('kicker').upper(), W / 2, 200, ease_back(prog(t, 0.1, 0.5)), YELLOW, 28, 'center')
    txt = S.get('text', '')
    hl = (S.get('highlight') or '').lower()
    size = 96
    lines = wrap(ctx, txt.upper(), 'display', size, 1500)
    while len(lines) > 4:
        size *= 0.9
        lines = wrap(ctx, txt.upper(), 'display', size, 1500)
    y0 = H / 2 + size * 0.35 - (len(lines) - 1) * size * 0.58 + 40
    hp = ease_out(prog(t, S.cue(hl.split()[0] if hl else None, 1.2), 0.5))
    col = S.get('color', YELLOW)
    for i, ln in enumerate(lines):
        a = ease_out(prog(t, 0.3 + i * 0.25, 0.5))
        lw = text_w(ctx, ln, 'display', size)
        lx = W / 2 - lw / 2
        yy = y0 + i * size * 1.16
        if hl:
            for word in hl.upper().split():
                idx = ln.find(word)
                if idx >= 0:
                    pre = text_w(ctx, ln[:idx], 'display', size)
                    ww = text_w(ctx, word, 'display', size)
                    setc(ctx, col, a)
                    ctx.save(); ctx.translate(lx + pre - 10, yy - size * 0.82); ctx.rotate(-0.015)
                    ctx.rectangle(0, 0, (ww + 20) * hp, size * 0.98); ctx.fill(); ctx.restore()
        text(ctx, ln, W / 2, yy + 8 * (1 - a), size, 'display', INK, 'center', a, max_w=1600)

