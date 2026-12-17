"""ARCHIVE - old photographs, newspapers and dates. The classic history-documentary look,
with film flicker, scratches and dust.

Scene types
  arc_title      newsreel title card with a deco frame                       title, kicker, date
  arc_newspaper  a newspaper spins in and lands; masthead, headline, columns  paper, date, headline, sub, photo
  arc_photo      a sepia "photograph" with a slow Ken Burns move + caption    photo, caption, place
  arc_year       years flip like a calendar, caption under each              years [{year, text, at}]
  arc_quote      a quote typed on aged paper                                 quote, who
  arc_stat       a number counts up on an old museum label                   from, to, prefix, suffix, caption

Photo presets (drawn, sepia): city, river, crowd, factory, tunnel, portrait, street, ship
"""
import math, random
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp, interp,
                         setc, shade, text, text_block, rrect, wrap, text_w, grain, vignette, fmt_num)

SEP0, SEP1, SEP2, SEP3 = '#2b2118', '#5a4632', '#9c8462', '#d9c6a0'
PAPER = '#e9dcbf'
INK = '#211a13'


# ------------------------------------------------------------ film look
def film(ctx, t, strength=1.0):
    f = int(t * 24)
    r = random.Random(f * 7919)
    # flicker
    fl = (r.random() - 0.5) * 0.08 * strength
    ctx.set_source_rgba(1, 0.95, 0.85, fl) if fl > 0 else ctx.set_source_rgba(0, 0, 0, -fl)
    ctx.paint()
    # scratches
    for _ in range(r.randint(0, 2)):
        x = r.random() * W
        ctx.set_line_width(1 + r.random() * 1.5)
        ctx.set_source_rgba(1, 0.97, 0.9, 0.18 * strength)
        ctx.move_to(x, 0); ctx.line_to(x + r.uniform(-8, 8), H); ctx.stroke()
    # dust
    for _ in range(r.randint(2, 7)):
        ctx.set_source_rgba(0.05, 0.04, 0.03, 0.5 * strength) if r.random() < 0.6 else ctx.set_source_rgba(1, 0.97, 0.9, 0.4 * strength)
        ctx.arc(r.random() * W, r.random() * H, 1 + r.random() * 3, 0, 6.283); ctx.fill()
    vignette(ctx, 0.65, (0.04, 0.03, 0.02))
    grain(ctx, 77, 0.06, t)


def dark_bg(ctx):
    g = cairo.RadialGradient(W / 2, H / 2, 100, W / 2, H / 2, W * 0.7)
    g.add_color_stop_rgb(0, 0.17, 0.13, 0.09)
    g.add_color_stop_rgb(1, 0.06, 0.045, 0.03)
    ctx.set_source(g); ctx.paint()


def paper_rect(ctx, x, y, w, h, color=PAPER, a=1.0, seed=1, shadow=True):
    if shadow:
        setc(ctx, '#000000', 0.45 * a); ctx.rectangle(x + 10, y + 14, w, h); ctx.fill()
    setc(ctx, color, a); ctx.rectangle(x, y, w, h); ctx.fill()
    # age stains
    r = random.Random(seed)
    for _ in range(7):
        cx, cy, rr = x + r.random() * w, y + r.random() * h, 40 + r.random() * 140
        g = cairo.RadialGradient(cx, cy, 0, cx, cy, rr)
        g.add_color_stop_rgba(0, 0.55, 0.42, 0.22, 0.10 * a)
        g.add_color_stop_rgba(1, 0.55, 0.42, 0.22, 0)
        ctx.set_source(g); ctx.rectangle(x, y, w, h); ctx.fill()
    # darker edges
    g = cairo.LinearGradient(x, 0, x + w, 0)
    g.add_color_stop_rgba(0, 0.4, 0.3, 0.15, 0.18 * a); g.add_color_stop_rgba(0.08, 0, 0, 0, 0)
    g.add_color_stop_rgba(0.92, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.4, 0.3, 0.15, 0.18 * a)
    ctx.set_source(g); ctx.rectangle(x, y, w, h); ctx.fill()


# ------------------------------------------------------------ drawn photographs
def photo(ctx, kind, x, y, w, h, t=0, seed=3):
    r = random.Random(seed)
    ctx.save(); ctx.rectangle(x, y, w, h); ctx.clip()
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, 0.84, 0.77, 0.63)
    g.add_color_stop_rgb(1, 0.62, 0.53, 0.39)
    ctx.set_source(g); ctx.paint()
    hz = y + h * 0.58  # horizon

    def col(c, a=1.0):
        setc(ctx, c, a)

    if kind in ('city', 'river', 'street'):
        # far skyline
        for layer, (c, base, hmax, a) in enumerate(((SEP2, hz, 0.07, 0.55), (SEP1, hz + h * 0.04, 0.09, 0.85))):
            xx = x
            while xx < x + w:
                bw = w * (0.03 + r.random() * 0.05)
                bh = h * (0.05 + r.random() * hmax)
                if r.random() < 0.07:  # church spire
                    setc(ctx, c, a)
                    ctx.rectangle(xx + bw * 0.3, base - bh - h * 0.12, bw * 0.4, h * 0.12); ctx.fill()
                    ctx.move_to(xx + bw * 0.3, base - bh - h * 0.12); ctx.line_to(xx + bw * 0.5, base - bh - h * 0.24)
                    ctx.line_to(xx + bw * 0.7, base - bh - h * 0.12); ctx.close_path(); ctx.fill()
                col(c, a); ctx.rectangle(xx, base - bh, bw, bh + h); ctx.fill()
                if r.random() < 0.25:  # chimney + smoke
                    cxh = xx + bw * 0.5
                    ctx.rectangle(cxh - 4, base - bh - h * 0.06, 8, h * 0.06); ctx.fill()
                    for k in range(5):
                        sx = cxh + k * 14 + math.sin(t + k) * 6
                        sy = base - bh - h * 0.08 - k * 22
                        col(SEP3, 0.25 - k * 0.04); ctx.arc(sx, sy, 14 + k * 6, 0, 6.283); ctx.fill()
                    col(c, a)
                if r.random() < 0.1:  # dome
                    ctx.arc(xx + bw / 2, base - bh, bw * 0.6, math.pi, 0); ctx.fill()
                    ctx.rectangle(xx + bw / 2 - 3, base - bh - bw * 0.6 - 24, 6, 24); ctx.fill()
                xx += bw + r.random() * 6
        if kind == 'river':
            col('#7a6650', 1); ctx.rectangle(x, hz + h * 0.04, w, h); ctx.fill()
            # bridge arches
            col(SEP0, 0.9)
            by = hz + h * 0.02
            ctx.rectangle(x, by - 18, w, 26); ctx.fill()
            for k in range(7):
                ax = x + w * (k + 0.5) / 7
                ctx.rectangle(ax - 14, by, 28, h * 0.12); ctx.fill()
            # reflections
            ctx.set_line_width(2)
            for k in range(40):
                yy = hz + h * 0.1 + r.random() * h * 0.3
                xx = x + r.random() * w
                col(SEP3, 0.25); ctx.move_to(xx, yy); ctx.line_to(xx + 40 + r.random() * 60, yy); ctx.stroke()
            # boats
            for k in range(3):
                bx = x + w * (0.2 + k * 0.3) + math.sin(t * 0.5 + k) * 10
                byy = hz + h * (0.22 + k * 0.06)
                col(SEP0, 0.85)
                ctx.move_to(bx - 60, byy); ctx.line_to(bx + 60, byy); ctx.line_to(bx + 44, byy + 18); ctx.line_to(bx - 46, byy + 18); ctx.close_path(); ctx.fill()
                ctx.rectangle(bx - 3, byy - 70, 6, 70); ctx.fill()
        else:
            col(SEP1, 1); ctx.rectangle(x, hz + h * 0.04, w, h); ctx.fill()
            if kind == 'street':
                for k in range(9):
                    px = x + w * (0.08 + k * 0.1) + r.random() * 20
                    person(ctx, px, y + h * 0.95, h * (0.18 + r.random() * 0.06), SEP0)
    elif kind == 'crowd':
        col(SEP2, 0.6); ctx.rectangle(x, y, w, h * 0.45); ctx.fill()
        for row in range(6):
            yy = y + h * (0.45 + row * 0.11)
            sc = 0.5 + row * 0.18
            n = int(w / (34 * sc))
            for k in range(n):
                px = x + (k + r.random() * 0.6) * 34 * sc
                person(ctx, px, yy + 60 * sc, 70 * sc, [SEP2, SEP1, SEP1, SEP0, SEP0, SEP0][row])
    elif kind == 'factory':
        col(SEP1, 0.9); ctx.rectangle(x, hz, w, h); ctx.fill()
        for k in range(4):
            fx = x + w * (0.1 + k * 0.22)
            col(SEP0, 0.95); ctx.rectangle(fx, hz - h * 0.25, w * 0.16, h * 0.3); ctx.fill()
            for j in range(3):  # saw-tooth roof
                ctx.move_to(fx + j * w * 0.053, hz - h * 0.25); ctx.line_to(fx + (j + 1) * w * 0.053, hz - h * 0.32)
                ctx.line_to(fx + (j + 1) * w * 0.053, hz - h * 0.25); ctx.close_path(); ctx.fill()
            cx = fx + w * 0.12
            ctx.rectangle(cx, hz - h * 0.55, 16, h * 0.3); ctx.fill()
            for s in range(7):
                col(SEP3, 0.3 - s * 0.035)
                ctx.arc(cx + 8 + s * 24 + math.sin(t * 0.8 + s) * 8, hz - h * 0.6 - s * 26, 18 + s * 7, 0, 6.283); ctx.fill()
    elif kind == 'tunnel':
        col(SEP0, 1); ctx.paint()
        cx, cy = x + w / 2, y + h * 0.52
        for k in range(12, 0, -1):
            s = 0.08 + k * 0.075
            aw, ah = w * s, h * s * 1.1
            c = [SEP1, SEP2][k % 2]
            col(c, 0.95)
            ctx.move_to(cx - aw / 2, cy + ah * 0.5)
            ctx.line_to(cx - aw / 2, cy - ah * 0.05)
            ctx.arc(cx, cy - ah * 0.05, aw / 2, math.pi, 0)
            ctx.line_to(cx + aw / 2, cy + ah * 0.5)
            ctx.close_path(); ctx.fill()
            # brick lines
            setc(ctx, SEP0, 0.25); ctx.set_line_width(1.5)
            ctx.arc(cx, cy - ah * 0.05, aw / 2 - 6, math.pi, 0); ctx.stroke()
        # water channel + light at the end
        g2 = cairo.RadialGradient(cx, cy, 2, cx, cy, w * 0.08)
        g2.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.9); g2.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
        ctx.set_source(g2); ctx.paint()
        person(ctx, cx - w * 0.12, cy + h * 0.38, h * 0.3, SEP0)
    elif kind == 'portrait':
        col(SEP2, 1); ctx.paint()
        cx, hh = x + w / 2, h
        col(SEP0, 0.95)
        # shoulders / coat
        ctx.move_to(cx - hh * 0.42, y + h)
        ctx.curve_to(cx - hh * 0.4, y + h * 0.66, cx - hh * 0.2, y + h * 0.6, cx - hh * 0.08, y + h * 0.58)
        ctx.line_to(cx + hh * 0.08, y + h * 0.58)
        ctx.curve_to(cx + hh * 0.2, y + h * 0.6, cx + hh * 0.4, y + h * 0.66, cx + hh * 0.42, y + h)
        ctx.close_path(); ctx.fill()
        # neck + head
        ctx.rectangle(cx - hh * 0.05, y + h * 0.5, hh * 0.1, hh * 0.1); ctx.fill()
        ctx.save(); ctx.translate(cx, y + h * 0.4); ctx.scale(0.8, 1); ctx.arc(0, 0, hh * 0.13, 0, 6.283); ctx.restore(); ctx.fill()
        # collar + lapels
        col(SEP3, 0.9)
        ctx.move_to(cx - hh * 0.06, y + h * 0.58); ctx.line_to(cx, y + h * 0.7); ctx.line_to(cx + hh * 0.06, y + h * 0.58); ctx.close_path(); ctx.fill()
        col(SEP1, 0.9); ctx.set_line_width(3)
        ctx.move_to(cx - hh * 0.07, y + h * 0.6); ctx.line_to(cx - hh * 0.02, y + h * 0.85)
        ctx.move_to(cx + hh * 0.07, y + h * 0.6); ctx.line_to(cx + hh * 0.02, y + h * 0.85); ctx.stroke()
        # moustache
        col(SEP0, 1)
        ctx.save(); ctx.translate(cx, y + h * 0.46); ctx.scale(1.6, 0.6); ctx.arc(0, 0, hh * 0.04, 0, 6.283); ctx.restore(); ctx.fill()
        g2 = cairo.RadialGradient(x + w / 2, y + h / 2, h * 0.3, x + w / 2, y + h / 2, h * 0.75)
        g2.add_color_stop_rgba(0, 0, 0, 0, 0); g2.add_color_stop_rgba(1, 0.9, 0.84, 0.7, 0.95)
        ctx.set_source(g2); ctx.paint()
    elif kind == 'ship':
        col('#7a6650', 1); ctx.rectangle(x, hz, w, h); ctx.fill()
        sx = x + w * 0.5 + math.sin(t * 0.3) * 10
        col(SEP0, 0.95)
        ctx.move_to(sx - w * 0.32, hz - h * 0.02); ctx.line_to(sx + w * 0.32, hz - h * 0.02)
        ctx.line_to(sx + w * 0.27, hz + h * 0.08); ctx.line_to(sx - w * 0.3, hz + h * 0.08); ctx.close_path(); ctx.fill()
        ctx.rectangle(sx - w * 0.2, hz - h * 0.1, w * 0.36, h * 0.08); ctx.fill()
        for k in range(3):
            ctx.rectangle(sx - w * 0.12 + k * w * 0.1, hz - h * 0.25, w * 0.04, h * 0.15); ctx.fill()
        for k in range(6):
            col(SEP3, 0.3 - k * 0.04)
            ctx.arc(sx - w * 0.1 + k * 30 + math.sin(t + k) * 6, hz - h * 0.3 - k * 24, 20 + k * 8, 0, 6.283); ctx.fill()
    # photo grading
    g3 = cairo.RadialGradient(x + w / 2, y + h / 2, min(w, h) * 0.3, x + w / 2, y + h / 2, max(w, h) * 0.75)
    g3.add_color_stop_rgba(0, 0, 0, 0, 0); g3.add_color_stop_rgba(1, 0.15, 0.1, 0.05, 0.55)
    ctx.set_source(g3); ctx.paint()
    grain(ctx, 41, 0.09, t)
    ctx.restore()


def person(ctx, x, foot, hh, c, hat=False):
    setc(ctx, c, 0.95)
    ctx.arc(x, foot - hh * 0.86, hh * 0.1, 0, 6.283); ctx.fill()
    if hat:
        ctx.rectangle(x - hh * 0.12, foot - hh * 0.98, hh * 0.24, hh * 0.06); ctx.fill()
        ctx.rectangle(x - hh * 0.08, foot - hh * 1.1, hh * 0.16, hh * 0.13); ctx.fill()
    ctx.move_to(x - hh * 0.17, foot - hh * 0.75)
    ctx.line_to(x + hh * 0.17, foot - hh * 0.75)
    ctx.line_to(x + hh * 0.2, foot - hh * 0.3)
    ctx.line_to(x + hh * 0.1, foot); ctx.line_to(x - hh * 0.1, foot)
    ctx.line_to(x - hh * 0.2, foot - hh * 0.3); ctx.close_path(); ctx.fill()


def deco_frame(ctx, x, y, w, h, color='#c9a96a', a=1.0):
    ctx.set_line_width(3); setc(ctx, color, a)
    ctx.rectangle(x, y, w, h); ctx.stroke()
    ctx.set_line_width(1.5)
    ctx.rectangle(x + 14, y + 14, w - 28, h - 28); ctx.stroke()
    for (cx, cy, sx, sy) in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
        ctx.move_to(cx + sx * 30, cy + sy * 30); ctx.line_to(cx + sx * 60, cy + sy * 30)
        ctx.move_to(cx + sx * 30, cy + sy * 30); ctx.line_to(cx + sx * 30, cy + sy * 60)
        ctx.stroke()
        setc(ctx, color, a); ctx.arc(cx + sx * 30, cy + sy * 30, 5, 0, 6.283); ctx.fill()


# ------------------------------------------------------------ scenes
@scene('arc_title')
def arc_title(ctx, t, S):
    """params: title, kicker, date"""
    setc(ctx, '#0d0b09'); ctx.paint()
    g = cairo.RadialGradient(W / 2, H / 2, 50, W / 2, H / 2, W * 0.6)
    g.add_color_stop_rgba(0, 0.3, 0.25, 0.18, 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.paint()
    a = ease_out(prog(t, 0.2, 0.8))
    deco_frame(ctx, 220, 160, W - 440, H - 320, '#c9a96a', a)
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, 330, 30, 'cond', '#c9a96a', 'center', a, spacing=12)
    title = S.get('title', '').upper()
    size = 120
    lines = wrap(ctx, title, 'cond', size, W - 640)
    while len(lines) > 3:
        size *= 0.9
        lines = wrap(ctx, title, 'cond', size, W - 640)
    y0 = H / 2 + size * 0.35 - (len(lines) - 1) * size * 0.55
    ta = ease_out(prog(t, 0.7, 0.8))
    for i, ln in enumerate(lines):
        text(ctx, ln, W / 2, y0 + i * size * 1.1, size, 'cond', '#efe3c6', 'center', ta, max_w=W - 600)
    if S.get('date'):
        text(ctx, S.get('date'), W / 2, H - 300, 40, 'news_i', '#c9a96a', 'center', ease_out(prog(t, 1.2, 0.6)))
    film(ctx, t, 1.2)


@scene('arc_newspaper')
def arc_newspaper(ctx, t, S):
    """params: paper (masthead), date, price, headline, sub, photo (preset), spin (bool, default true)"""
    dark_bg(ctx)
    p = ease_out(prog(t, 0.0, 1.2))
    spin = S.get('spin', True)
    ang = (1 - p) * (4 * math.pi if spin else 0.2) - 0.03
    sc = lerp(0.05, 1.0, p) * lerp(1.0, 1.06, prog(t, 1.2, S.D))
    pw, ph = 1300, 960
    ctx.save(); ctx.translate(W / 2, H / 2 + 40); ctx.rotate(ang); ctx.scale(sc, sc)
    x0, y0 = -pw / 2, -ph / 2
    paper_rect(ctx, x0, y0, pw, ph, '#e6dcc3', 1, seed=5)
    text(ctx, S.get('paper', 'THE DAILY RECORD'), 0, y0 + 120, 104, 'news', INK, 'center', 1, max_w=pw - 120,
         keep_in_frame=False)
    setc(ctx, INK); ctx.rectangle(x0 + 50, y0 + 150, pw - 100, 3); ctx.fill()
    ctx.rectangle(x0 + 50, y0 + 196, pw - 100, 1.5); ctx.fill()
    text(ctx, S.get('date', ''), x0 + 60, y0 + 184, 24, 'news_i', INK, 'left', 1, keep_in_frame=False)
    text(ctx, S.get('price', 'ONE PENNY'), x0 + pw - 60, y0 + 184, 22, 'cond', INK, 'right', 1, keep_in_frame=False)
    hl = S.get('headline', '').upper()
    size = 92
    lines = wrap(ctx, hl, 'news', size, pw - 120)
    while len(lines) > 2:
        size *= 0.9
        lines = wrap(ctx, hl, 'news', size, pw - 120)
    yy = y0 + 200 + size
    for ln in lines:
        text(ctx, ln, 0, yy, size, 'news', INK, 'center', 1, keep_in_frame=False)
        yy += size * 1.02
    if S.get('sub'):
        text(ctx, S.get('sub'), 0, yy + 10, 34, 'news_i', '#3a3026', 'center', 1, max_w=pw - 140, keep_in_frame=False)
        yy += 50
    setc(ctx, INK); ctx.rectangle(x0 + 50, yy, pw - 100, 2); ctx.fill()
    # body: photo + columns of text lines
    top = yy + 24
    r = random.Random(8)
    if S.get('photo'):
        photo(ctx, S.get('photo'), x0 + 60, top, pw * 0.5, ph - (top - y0) - 60, t)
        cx0 = x0 + 60 + pw * 0.5 + 30
    else:
        cx0 = x0 + 60
    ncol = 2 if S.get('photo') else 4
    cw = (x0 + pw - 60 - cx0 - (ncol - 1) * 24) / ncol
    for c in range(ncol):
        cx = cx0 + c * (cw + 24)
        ly = top + 10
        while ly < y0 + ph - 60:
            lw = cw * (0.75 + r.random() * 0.25) if r.random() < 0.15 else cw
            setc(ctx, '#3a3026', 0.55); ctx.rectangle(cx, ly, lw, 7); ctx.fill()
            ly += 17
            if r.random() < 0.06:
                ly += 14
    ctx.restore()
    film(ctx, t)


@scene('arc_photo')
def arc_photo(ctx, t, S):
    """params: photo (preset), caption, place, kb [x0, y0, x1, y1] zoom-centre drift in 0..1"""
    dark_bg(ctx)
    a = ease_out(prog(t, 0.0, 0.6))
    fw, fh = 1380, 860
    x0, y0 = (W - fw) / 2, (H - fh) / 2 - 40
    # mount
    paper_rect(ctx, x0 - 34, y0 - 34, fw + 68, fh + 140, '#e9dfc8', a, seed=11)
    ctx.save(); ctx.rectangle(x0, y0, fw, fh); ctx.clip()
    z = lerp(1.0, 1.18, ease_in_out(prog(t, 0, S.D)))
    kb = S.get('kb', [0.5, 0.5, 0.55, 0.45])
    cx = lerp(kb[0], kb[2], ease_in_out(prog(t, 0, S.D))) * fw
    cy = lerp(kb[1], kb[3], ease_in_out(prog(t, 0, S.D))) * fh
    ctx.translate(x0 + cx, y0 + cy); ctx.scale(z, z); ctx.translate(-x0 - cx, -y0 - cy)
    ctx.push_group()
    photo(ctx, S.get('photo', 'city'), x0, y0, fw, fh, t, seed=S.index + 3)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    ctx.restore()
    ca = ease_out(prog(t, 0.6, 0.6))
    text(ctx, S.get('caption', ''), W / 2, y0 + fh + 70, 40, 'news_i', INK, 'center', ca, max_w=fw - 80)
    if S.get('place'):
        text(ctx, S.get('place').upper(), x0 + fw - 20, y0 + fh + 72, 22, 'cond', '#5a4632', 'right', ca, spacing=4)
    film(ctx, t)


@scene('arc_year')
def arc_year(ctx, t, S):
    """params: years [{year, text, at}], kicker"""
    dark_bg(ctx)
    ys = S.get('years', [])
    times = S.stagger(len(ys), 0.3, S.lead + S.audio * 0.7)
    cur = 0
    for i, y in enumerate(ys):
        if t >= S.cue(y.get('at', str(y['year'])), times[i]):
            cur = i
    st = S.cue(ys[cur].get('at', str(ys[cur]['year'])), times[cur]) if ys else 0
    flip = ease_out(prog(t, st, 0.45))
    cw, ch = 760, 560
    x0, y0 = (W - cw) / 2, 170
    paper_rect(ctx, x0, y0, cw, ch, '#efe5cc', 1, seed=2)
    setc(ctx, '#8b2b1f'); ctx.rectangle(x0, y0, cw, 110); ctx.fill()
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, y0 + 72, 40, 'cond', '#efe5cc', 'center', 1, spacing=10)
    for k in range(6):  # rings
        setc(ctx, '#3a3026'); ctx.arc(x0 + 110 + k * 108, y0 + 8, 12, 0, 6.283); ctx.fill()
    if ys:
        yr = str(ys[cur]['year'])
        ctx.save(); ctx.translate(W / 2, y0 + 110); ctx.scale(1, max(0.02, flip)); ctx.translate(-W / 2, -(y0 + 110))
        text(ctx, yr, W / 2, y0 + 420, 300, 'news', INK, 'center', 1, max_w=cw - 60)
        ctx.restore()
        text_block(ctx, ys[cur].get('text', ''), W / 2, y0 + ch + 110, 50, 'news_i', '#efe3c6', 'center',
                   ease_out(prog(t, st + 0.2, 0.5)), max_w=1400, max_lines=2)
    film(ctx, t)


@scene('arc_quote')
def arc_quote(ctx, t, S):
    """params: quote, who"""
    dark_bg(ctx)
    a = ease_out(prog(t, 0.0, 0.7))
    cw, ch = 1400, 700
    x0, y0 = (W - cw) / 2, (H - ch) / 2
    paper_rect(ctx, x0, y0 + (1 - a) * 40, cw, ch, PAPER, a, seed=13)
    text(ctx, '“', x0 + 90, y0 + 230, 260, 'news', '#8b2b1f', 'left', a * 0.8, keep_in_frame=False)
    q = S.get('quote', '')
    typed = clamp((t - 0.5) / max(1.0, S.audio * 0.75))
    size = 64
    lines = wrap(ctx, q, 'news_i', size, cw - 320)
    while len(lines) > 5:
        size *= 0.9
        lines = wrap(ctx, q, 'news_i', size, cw - 320)
    shown = int(len(q) * typed)
    yy = y0 + 230
    for ln in lines:
        part = ln[:max(0, shown)]
        shown -= len(ln) + 1
        text(ctx, part, x0 + 220, yy, size, 'news_i', INK, 'left', a, keep_in_frame=False)
        yy += size * 1.3
    if S.get('who'):
        text(ctx, '— ' + S.get('who'), x0 + cw - 120, y0 + ch - 80, 38, 'cond', '#5a4632', 'right',
             ease_out(prog(t, S.audio * 0.6, 0.6)), spacing=2)
    film(ctx, t)


@scene('arc_stat')
def arc_stat(ctx, t, S):
    """params: from, to, prefix, suffix, decimals, display, caption, kicker"""
    dark_bg(ctx)
    a = ease_out(prog(t, 0.0, 0.6))
    cw, ch = 1240, 620
    x0, y0 = (W - cw) / 2, (H - ch) / 2
    paper_rect(ctx, x0, y0, cw, ch, '#efe5cc', a, seed=17)
    deco_frame(ctx, x0 + 30, y0 + 30, cw - 60, ch - 60, '#5a4632', a)
    if S.get('kicker'):
        text(ctx, S.get('kicker').upper(), W / 2, y0 + 130, 34, 'cond', '#8b2b1f', 'center', a, spacing=8)
    g = ease_out(prog(t, 0.4, max(1.2, S.audio * 0.6)))
    v = interp(S.get('from', 0), S.get('to', 0), g, S.get('curve', 'linear'))
    s = S.get('display') if (g > 0.99 and S.get('display')) else fmt_num(v, S.get('decimals', 0), S.get('prefix', ''),
                                                                           S.get('suffix', ''))
    text(ctx, s, W / 2, y0 + 360, 200, 'news', INK, 'center', a, max_w=cw - 200)
    text_block(ctx, S.get('caption', ''), W / 2, y0 + 460, 42, 'news_i', '#3a3026', 'center',
               ease_out(prog(t, 0.8, 0.6)), max_w=cw - 220, max_lines=2)
    film(ctx, t)

