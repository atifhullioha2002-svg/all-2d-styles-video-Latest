"""WAR FRONT - drawn newsreel scenes of war: tank columns, bomber raids, burning cities,
beach landings. Monochrome sepia with film flicker. Mix with atlas / archive scenes.

Scene types (all take: kicker, caption, date, still_at)
  war_tanks    a column of tanks rolls across a burning landscape        dir (1 or -1), snow
  war_planes   bombers cross a night sky, searchlights and flak            count
  war_ruins    a ruined city in smoke, falling snow or embers              snow
  war_landing  landing craft run in to a beach under fire                  -
"""
import math, random
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, lerp, setc, text, text_block, text_w)
from engine.styles.archive import film

DARK = (0.10, 0.08, 0.06)


def _rgb(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def sky(ctx, top, bot, horizon=H):
    g = cairo.LinearGradient(0, 0, 0, horizon)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bot)
    ctx.set_source(g); ctx.paint()


def glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 6.283); ctx.fill()


def hills(ctx, base, amp, col, seed, shift=0.0, a=1.0):
    r = random.Random(seed)
    ph = [r.random() * 6 for _ in range(3)]
    ctx.move_to(-10, H + 10)
    for x in range(-10, W + 30, 20):
        X = x + shift
        y = base - amp * (0.5 * math.sin(X / 310 + ph[0]) + 0.3 * math.sin(X / 130 + ph[1]) + 0.2 * math.sin(X / 57 + ph[2]))
        ctx.line_to(x, y)
    ctx.line_to(W + 30, H + 10); ctx.close_path()
    _rgb(ctx, col, a); ctx.fill()


def smoke(ctx, x, y, t, seed, scale=1.0, col=(0.16, 0.13, 0.10), a=0.55, rise=60):
    r = random.Random(seed)
    for k in range(14):
        life = (t * 0.25 + k / 14) % 1.0
        px = x + (r.random() - 0.5) * 40 * scale + life * 160 * scale
        py = y - life * rise * 6 * scale
        rr = (30 + life * 120) * scale
        g = cairo.RadialGradient(px, py, 0, px, py, rr)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], a * (1 - life))
        g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(g); ctx.arc(px, py, rr, 0, 6.283); ctx.fill()


def fire(ctx, x, y, t, seed, s=1.0):
    r = random.Random(seed)
    fl = 0.75 + 0.25 * math.sin(t * 17 + seed) * math.sin(t * 7.3 + seed * 2)
    glow(ctx, x, y, 160 * s, (1.0, 0.55, 0.2), 0.45 * fl)
    for k in range(6):
        hgt = (40 + r.random() * 50) * s * fl
        w = (14 + r.random() * 16) * s
        cx = x + (r.random() - 0.5) * 60 * s
        ctx.move_to(cx - w, y)
        ctx.curve_to(cx - w, y - hgt * 0.5, cx + math.sin(t * 9 + k) * 6, y - hgt * 0.8, cx, y - hgt)
        ctx.curve_to(cx + w * 0.3, y - hgt * 0.6, cx + w, y - hgt * 0.4, cx + w, y)
        ctx.close_path()
        ctx.set_source_rgba(1.0, 0.72 - k * 0.04, 0.3, 0.55)
        ctx.fill()


def tank(ctx, x, y, s, t, d=1, col=DARK):
    ctx.save(); ctx.translate(x, y); ctx.scale(s * d, s)
    _rgb(ctx, col)
    # tracks
    ctx.move_to(-120, 0); ctx.line_to(120, 0); ctx.curve_to(140, 0, 145, -30, 128, -38)
    ctx.line_to(-128, -38); ctx.curve_to(-145, -30, -140, 0, -120, 0); ctx.fill()
    # hull
    ctx.move_to(-130, -36); ctx.line_to(135, -36); ctx.line_to(110, -72); ctx.line_to(-118, -72); ctx.close_path(); ctx.fill()
    # turret
    ctx.move_to(-55, -70); ctx.line_to(45, -70); ctx.line_to(35, -110); ctx.line_to(-45, -110); ctx.close_path(); ctx.fill()
    ctx.rectangle(-30, -122, 26, 14); ctx.fill()
    # barrel
    ctx.rectangle(40, -96, 120, 10); ctx.fill(); ctx.rectangle(152, -99, 16, 16); ctx.fill()
    # wheels
    ctx.set_source_rgba(0.35, 0.3, 0.24, 0.6)
    for k in range(7):
        wx = -100 + k * 33
        ctx.arc(wx, -18, 13, 0, 6.283); ctx.fill()
    # track tread animation
    ctx.set_source_rgba(0.3, 0.26, 0.2, 0.7); ctx.set_line_width(3)
    off = (t * 60 * d) % 20
    for k in range(13):
        tx = -120 + k * 20 + off
        if -125 < tx < 125:
            ctx.move_to(tx, -2); ctx.line_to(tx, -8); ctx.stroke()
    ctx.restore()


def plane(ctx, x, y, s, col=DARK, d=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s * d, s); _rgb(ctx, col)
    ctx.save(); ctx.scale(1, 0.16); ctx.arc(0, 0, 110, 0, 6.283); ctx.restore(); ctx.fill()
    ctx.move_to(-10, -4); ctx.line_to(20, -4); ctx.line_to(-30, -150); ctx.line_to(-55, -150); ctx.close_path(); ctx.fill()
    ctx.move_to(-10, 4); ctx.line_to(20, 4); ctx.line_to(-30, 150); ctx.line_to(-55, 150); ctx.close_path(); ctx.fill()
    ctx.move_to(-85, -3); ctx.line_to(-100, -50); ctx.line_to(-115, -50); ctx.line_to(-108, 3); ctx.close_path(); ctx.fill()
    ctx.move_to(-95, 0); ctx.line_to(-120, 40); ctx.line_to(-128, 40); ctx.line_to(-110, 0); ctx.close_path(); ctx.fill()
    for ey in (-60, -105, 60, 105):
        ctx.save(); ctx.translate(0 + abs(ey) * -0.18, ey); ctx.scale(1, 0.4); ctx.arc(0, 0, 18, 0, 6.283); ctx.restore(); ctx.fill()
    ctx.restore()


def lower_third(ctx, t, S):
    a = ease_out(prog(t, 0.4, 0.6))
    if a <= 0:
        return
    g = cairo.LinearGradient(0, H - 300, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.8 * a)
    ctx.set_source(g); ctx.rectangle(0, H - 300, W, 300); ctx.fill()
    x = 130
    if S.get('kicker'):
        w = text_w(ctx, S.get('kicker').upper(), 'cond', 28, 6)
        setc(ctx, '#8b2b1f', a); ctx.rectangle(x, H - 205, w + 30, 46); ctx.fill()
        text(ctx, S.get('kicker').upper(), x + 18, H - 171, 28, 'cond', '#f1e6cc', 'left', a, spacing=6)
    if S.get('caption'):
        text_block(ctx, S.get('caption'), x, H - 100, 50, 'news', '#f1e6cc', 'left', a, max_w=W - 2 * x, max_lines=1)
    if S.get('date'):
        da = ease_out(prog(t, 0.2, 0.5))
        text(ctx, S.get('date').upper(), W - 110, 110, 30, 'cond', '#f1e6cc', 'right', da * 0.9, spacing=8)


def finish(ctx, t, S, tone=(0.55, 0.42, 0.25)):
    # sepia wash + film
    ctx.set_source_rgba(tone[0], tone[1], tone[2], 0.12); ctx.set_operator(cairo.OPERATOR_OVERLAY)
    ctx.paint(); ctx.set_operator(cairo.OPERATOR_OVER)
    lower_third(ctx, t, S)
    film(ctx, t, 0.9)


def push(ctx, t, S, amt=0.06):
    k = 1 + amt * clamp(t / max(S.D, 0.1))
    ctx.translate(W / 2, H / 2); ctx.scale(k, k); ctx.translate(-W / 2, -H / 2)


def flakes(ctx, t, seed, n=160, col=(0.95, 0.92, 0.86), a=0.7, speed=90, size=3):
    r = random.Random(seed)
    for _ in range(n):
        x0, y0, sp, sz = r.random() * W, r.random() * H, 0.6 + r.random() * 0.8, 1 + r.random() * size
        y = (y0 + t * speed * sp) % (H + 20) - 10
        x = (x0 + math.sin(t * 0.8 + y0) * 25 + t * 20 * sp) % W
        ctx.set_source_rgba(col[0], col[1], col[2], a * (0.5 + 0.5 * sp / 1.4))
        ctx.arc(x, y, sz, 0, 6.283); ctx.fill()


@scene('war_tanks')
def war_tanks(ctx, t, S):
    d = S.get('dir', 1)
    snow = S.get('snow', False)
    ctx.save(); push(ctx, t, S)
    if snow:
        sky(ctx, (0.55, 0.53, 0.5), (0.78, 0.75, 0.7), H * 0.6)
    else:
        sky(ctx, (0.30, 0.24, 0.18), (0.80, 0.60, 0.38), H * 0.62)
        glow(ctx, W * 0.72, H * 0.52, 420, (1, 0.75, 0.45), 0.35)
    hills(ctx, H * 0.60, 70, (0.42, 0.36, 0.3) if not snow else (0.62, 0.6, 0.57), 3, t * 8 * d)
    for k, fx in enumerate((0.15, 0.55, 0.85)):
        smoke(ctx, W * fx, H * 0.6, t, 11 + k, 1.2, a=0.45)
        if not snow:
            fire(ctx, W * fx, H * 0.6, t, 5 + k, 0.5)
    # distant flashes
    r = random.Random(int(t * 2.5))
    if r.random() < 0.5:
        glow(ctx, r.random() * W, H * 0.58, 120, (1, 0.85, 0.6), 0.5 * (1 - (t * 2.5 % 1)))
    hills(ctx, H * 0.72, 40, (0.30, 0.25, 0.2) if not snow else (0.82, 0.8, 0.76), 7, t * 30 * d)
    # far column
    for k in range(5):
        x = ((k * 330 + t * 55) % (W + 600)) - 300
        tank(ctx, x if d > 0 else W - x, H * 0.73, 0.42, t, d, (0.22, 0.18, 0.15))
    hills(ctx, H * 0.86, 25, (0.17, 0.14, 0.11) if not snow else (0.9, 0.88, 0.85), 9, t * 90 * d)
    # near column with dust
    for k in range(3):
        x = ((k * 760 + t * 140) % (W + 900)) - 450
        X = x if d > 0 else W - x
        smoke(ctx, X - 170 * d, H * 0.9, t, 30 + k, 0.8, col=(0.5, 0.42, 0.33) if not snow else (0.9, 0.9, 0.9), a=0.4, rise=15)
        tank(ctx, X, H * 0.88 + math.sin(t * 9 + k) * 2, 1.15, t, d)
    if snow:
        flakes(ctx, t, 4)
    ctx.restore()
    finish(ctx, t, S, (0.5, 0.5, 0.5) if snow else (0.55, 0.42, 0.25))


@scene('war_planes')
def war_planes(ctx, t, S):
    ctx.save(); push(ctx, t, S, 0.04)
    sky(ctx, (0.05, 0.05, 0.07), (0.20, 0.17, 0.15), H)
    r = random.Random(2)
    for _ in range(120):
        ctx.set_source_rgba(1, 1, 0.95, 0.3 + r.random() * 0.4)
        ctx.arc(r.random() * W, r.random() * H * 0.6, r.random() * 1.6, 0, 6.283); ctx.fill()
    # searchlights
    for k, (bx, sp) in enumerate(((0.18, 0.35), (0.5, -0.27), (0.82, 0.22))):
        ang = -math.pi / 2 + 0.55 * math.sin(t * sp + k * 2)
        ex, ey = bx * W + math.cos(ang) * 1600, H * 0.85 + math.sin(ang) * 1600
        g = cairo.LinearGradient(bx * W, H * 0.85, ex, ey)
        g.add_color_stop_rgba(0, 1, 0.97, 0.85, 0.35); g.add_color_stop_rgba(1, 1, 0.97, 0.85, 0)
        ctx.set_source(g)
        px, py = -math.sin(ang), math.cos(ang)
        ctx.move_to(bx * W - px * 8, H * 0.85 - py * 8); ctx.line_to(ex - px * 90, ey - py * 90)
        ctx.line_to(ex + px * 90, ey + py * 90); ctx.line_to(bx * W + px * 8, H * 0.85 + py * 8); ctx.fill()
    # bombers in formation
    n = S.get('count', 9)
    for k in range(n):
        row, col = k // 3, k % 3
        x = -150 + t * 110 + col * 300 + row * 140
        y = 170 + row * 160 + col * 45
        x = x % (W + 800) - 300
        plane(ctx, x, y, 0.75 - row * 0.1, (0.04, 0.04, 0.05))
    # flak
    for k in range(10):
        r2 = random.Random(int(t * 1.6) * 31 + k)
        life = (t * 1.6) % 1.0
        fx, fy = r2.random() * W, 120 + r2.random() * 500
        if r2.random() < 0.6:
            glow(ctx, fx, fy, 30 + life * 40, (1, 0.8, 0.5), 0.8 * (1 - life))
            ctx.set_source_rgba(0.25, 0.22, 0.2, 0.5 * life); ctx.arc(fx, fy, 20 + life * 50, 0, 6.283); ctx.fill()
    # burning city skyline
    for k in range(4):
        glow(ctx, W * (0.15 + k * 0.24), H * 0.88, 300, (1, 0.5, 0.2), 0.35)
    r = random.Random(8)
    x = -20
    _rgb(ctx, (0.03, 0.03, 0.03))
    while x < W + 20:
        w = 40 + r.random() * 90; h = 60 + r.random() * 170
        ctx.rectangle(x, H - h, w, h); ctx.fill()
        if r.random() < 0.3:
            ctx.rectangle(x + w * 0.4, H - h - 50, 10, 50); ctx.fill()
        x += w
    ctx.restore()
    finish(ctx, t, S, (0.4, 0.38, 0.36))


@scene('war_ruins')
def war_ruins(ctx, t, S):
    snow = S.get('snow', False)
    ctx.save(); push(ctx, t, S, 0.07)
    sky(ctx, (0.42, 0.40, 0.38) if snow else (0.28, 0.2, 0.14), (0.7, 0.66, 0.6) if snow else (0.75, 0.48, 0.28), H * 0.75)
    for k, fx in enumerate((0.2, 0.45, 0.7, 0.9)):
        smoke(ctx, W * fx, H * 0.65, t, 40 + k, 1.6, col=(0.12, 0.1, 0.09), a=0.55)
    # ruined buildings: two layers
    for layer, (base, colr, sd, sc) in enumerate(((H * 0.72, (0.28, 0.24, 0.21), 12, 0.7), (H * 0.95, (0.1, 0.085, 0.07), 21, 1.0))):
        r = random.Random(sd)
        x = -40
        while x < W + 40:
            w = (120 + r.random() * 160) * sc; h = (180 + r.random() * 320) * sc
            top = base - h
            _rgb(ctx, colr)
            # jagged broken top
            ctx.move_to(x, base); ctx.line_to(x, top + r.random() * 60)
            steps = 5
            for s in range(1, steps + 1):
                ctx.line_to(x + w * s / steps, top + r.random() * h * 0.45)
            ctx.line_to(x + w, base); ctx.close_path(); ctx.fill()
            # empty windows
            ctx.set_source_rgba(0.85, 0.55, 0.3, 0.35 if not snow else 0.18)
            for wy in range(int(top + 60 * sc), int(base - 30), int(55 * sc)):
                for wx in range(int(x + 18 * sc), int(x + w - 25 * sc), int(40 * sc)):
                    if r.random() < 0.55 and wy > top + h * 0.45:
                        ctx.rectangle(wx, wy, 16 * sc, 26 * sc); ctx.fill()
            x += w + r.random() * 30
        if layer == 0 and not snow:
            for k, fx in enumerate((0.3, 0.62, 0.84)):
                fire(ctx, W * fx, H * 0.72, t, 60 + k, 0.8)
    # rubble
    r = random.Random(5)
    _rgb(ctx, (0.06, 0.05, 0.04))
    for _ in range(40):
        cx, cy, rr = r.random() * W, H - r.random() * 50, 10 + r.random() * 40
        ctx.move_to(cx - rr, H); ctx.line_to(cx - rr * 0.3, cy - rr * 0.6); ctx.line_to(cx + rr * 0.5, cy - rr * 0.3); ctx.line_to(cx + rr, H); ctx.fill()
    if snow:
        flakes(ctx, t, 9, 220)
    else:
        flakes(ctx, t, 9, 70, (1, 0.6, 0.25), 0.8, -70, 2)
    ctx.restore()
    finish(ctx, t, S, (0.5, 0.48, 0.46) if snow else (0.55, 0.42, 0.25))


@scene('war_landing')
def war_landing(ctx, t, S):
    ctx.save(); push(ctx, t, S, 0.05)
    hz = H * 0.40
    sky(ctx, (0.48, 0.48, 0.48), (0.74, 0.72, 0.68), hz)
    # bluffs behind the beach, with shell bursts
    hills(ctx, hz, 55, (0.27, 0.25, 0.22), 14)
    for k in range(4):
        smoke(ctx, W * (0.15 + k * 0.24), hz - 20, t, 70 + k, 1.1, a=0.45)
    for k in range(3):
        r2 = random.Random(int(t * 1.5) * 17 + k)
        life = (t * 1.5) % 1
        glow(ctx, r2.random() * W, hz - 30 - r2.random() * 40, 70, (1, 0.8, 0.5), 0.8 * (1 - life))
    # beach band
    _rgb(ctx, (0.62, 0.57, 0.47)); ctx.rectangle(0, hz - 4, W, 46); ctx.fill()
    # beach obstacles
    _rgb(ctx, (0.15, 0.14, 0.13)); ctx.set_line_width(4)
    for k in range(22):
        x = 40 + k * 88 + (k % 3) * 11
        y = hz + 34
        ctx.move_to(x - 12, y); ctx.line_to(x + 12, y - 22); ctx.stroke()
        ctx.move_to(x + 12, y); ctx.line_to(x - 12, y - 22); ctx.stroke()
    # sea
    sz = hz + 42
    g = cairo.LinearGradient(0, sz, 0, H)
    g.add_color_stop_rgb(0, 0.46, 0.47, 0.47); g.add_color_stop_rgb(1, 0.2, 0.21, 0.21)
    ctx.set_source(g); ctx.rectangle(0, sz, W, H - sz); ctx.fill()
    for row in range(16):
        y = sz + 6 + row ** 1.55 * 9
        ctx.set_source_rgba(0.88, 0.88, 0.85, 0.12 + row * 0.01); ctx.set_line_width(1 + row * 0.25)
        for x in range(-40, W + 40, 80 + row * 8):
            xx = x + math.sin(t * 1.4 + row * 1.7 + x) * 20
            ctx.move_to(xx, y); ctx.line_to(xx + 30 + row * 4, y); ctx.stroke()
    # shell splashes
    for k in range(4):
        r2 = random.Random(int(t * 1.2) * 13 + k)
        life = (t * 1.2) % 1
        sx, sy = r2.random() * W, sz + 60 + r2.random() * (H - sz - 120)
        hh = (60 + (sy - sz) * 0.5) * math.sin(life * 3.14)
        ctx.set_source_rgba(0.92, 0.92, 0.9, 0.7 * (1 - life))
        ctx.move_to(sx - 25, sy); ctx.curve_to(sx - 15, sy - hh, sx + 15, sy - hh, sx + 25, sy); ctx.fill()
    # landing craft heading for the beach (seen from behind), far ones first
    p0 = clamp(t / max(S.D, 1))
    boats = []
    for k in range(7):
        lane = 0.08 + k * 0.14
        depth = clamp(1 - (p0 * 0.45 + (k % 3) * 0.18))  # 1 = near camera, 0 = at beach
        boats.append((depth, lane, k))
    for depth, lane, k in sorted(boats):
        y = lerp(sz + 50, H + 40, depth)
        s = lerp(0.25, 1.3, depth)
        x = W * lane + math.sin(t + k) * 6
        bob = math.sin(t * 2.2 + k) * 4 * s
        ctx.save(); ctx.translate(x, y + bob); ctx.scale(s, s)
        ctx.set_source_rgba(0.9, 0.9, 0.88, 0.45)
        ctx.move_to(-70, 10); ctx.line_to(-110, 60); ctx.line_to(110, 60); ctx.line_to(70, 10); ctx.fill()
        _rgb(ctx, (0.13, 0.13, 0.13))
        ctx.move_to(-80, 10); ctx.line_to(-75, -70); ctx.line_to(75, -70); ctx.line_to(80, 10); ctx.close_path(); ctx.fill()
        _rgb(ctx, (0.22, 0.22, 0.21)); ctx.rectangle(-60, -100, 120, 32); ctx.fill()
        _rgb(ctx, (0.08, 0.08, 0.08))
        for hx in range(-45, 50, 22):
            ctx.arc(hx, -76, 9, 3.14, 6.283); ctx.fill()
        ctx.restore()
    ctx.restore()
    finish(ctx, t, S, (0.5, 0.5, 0.5))

