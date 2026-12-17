"""TOON CAST - a recurring cartoon cast that explains anything. Flat colours, thick outlines,
full-body characters with poses, blinking, talking mouths and props.

Cast: ali (orange shirt, glasses), zoya (teal top, ponytail), dodo (small round yellow bird)

Scene types
  toon_title   cast pops in, title on a rounded banner                 title, kicker, cast, bg
  toon_talk    characters act; optional speech bubble                  cast [{who, x, pose, bubble, face}], bg, prop
  toon_steps   a chain of props with arrows and labels                 items [{prop, label, at}], host, title
  toon_board   a character presents a board: big text + lines          who, heading, big, lines, bg
  toon_reveal  big text pops, the cast cheers, confetti                text, sub, cast

Poses: idle, wave, point, think, cheer, shrug, cry, walk, talk
Faces: happy, sad, surprised, neutral
Backgrounds: park, kitchen, room, city, classroom
Props: onion, onion_cut, gas, eye, tear, fridge, knife, lightbulb, question, clock, globe, coin, heart, book
"""
import math, random
import cairo
from engine.core import (scene, W, H, clamp, prog, ease_out, ease_in_out, ease_back, lerp,
                         setc, shade, text, text_block, rrect, wrap, text_w, grain)

OUT = '#2b2b3a'
LW = 6

CAST = {
    'ali': dict(skin='#f1c39a', hair='#2b2118', shirt='#ff8a3d', pants='#2f4a7a', shoes='#3a2f2a', height=1.0,
                glasses=True, style='short', name='Ali'),
    'zoya': dict(skin='#c98e64', hair='#3a2416', shirt='#1fb5a8', pants='#6a4bc4', shoes='#2b2b3a', height=1.04,
                 glasses=False, style='pony', name='Zoya'),
    'dodo': dict(body='#ffd23f', belly='#fff1b0', beak='#ff8a3d', height=0.5, name='Dodo'),
}


# ------------------------------------------------------------ primitives
def capsule(ctx, x0, y0, x1, y1, w, color):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1)
    ctx.set_line_width(w + LW * 1.6); setc(ctx, OUT); ctx.stroke()
    ctx.move_to(x0, y0); ctx.line_to(x1, y1)
    ctx.set_line_width(w); setc(ctx, color); ctx.stroke()


def blob(ctx, color, outline=True, lw=LW):
    setc(ctx, color); ctx.fill_preserve()
    if outline:
        ctx.set_line_width(lw); setc(ctx, OUT); ctx.stroke()
    else:
        ctx.new_path()


def circle(ctx, x, y, r, color, outline=True):
    ctx.new_path(); ctx.arc(x, y, r, 0, 6.283); blob(ctx, color, outline)


# ------------------------------------------------------------ poses
def pose_angles(pose, t, phase=0.0):
    """Returns (back_shoulder, back_elbow, front_shoulder, front_elbow, leg_swing, bob, tilt).
    Angles in radians from straight down; positive = towards facing direction / up."""
    s = math.sin(t * 2.2 + phase)
    if pose == 'wave':
        return (-0.15, -0.1, 2.6, 0.5 + 0.45 * math.sin(t * 9), 0, s * 3, 0.05)
    if pose == 'point':
        return (-0.12, -0.1, 1.55, 0.05, 0, s * 2, 0.04)
    if pose == 'think':
        return (-0.2, -0.15, 0.6, 2.3, 0, s * 1.5, -0.12)
    if pose == 'cheer':
        j = abs(math.sin(t * 6 + phase))
        return (-2.6, -0.3, 2.6, 0.3, 0, -j * 26, 0)
    if pose == 'shrug':
        return (-0.5, -1.4, 0.5, 1.4, 0, s * 2, 0.1)
    if pose == 'cry':
        return (1.0, 2.0, 1.0, 2.05, 0, s * 3 + math.sin(t * 14) * 2, 0.08)
    if pose == 'walk':
        w = math.sin(t * 7 + phase)
        return (-0.5 * w, 0.2, 0.5 * w, 0.2, w * 0.45, -abs(w) * 6, 0)
    if pose == 'talk':
        return (-0.15, -0.1, 0.5 + 0.25 * math.sin(t * 3 + phase), 1.2 + 0.3 * math.sin(t * 4), 0, s * 2, 0.03 * s)
    return (-0.12 - 0.03 * s, -0.1, 0.12 - 0.03 * s, 0.1, 0, s * 2, 0)  # idle


def human(ctx, who, x, foot, size, pose='idle', t=0.0, facing=1, face='happy', mouth=0.0, phase=0.0,
          tears=False, a=1.0):
    c = CAST[who]
    s = size * c['height']
    bs, be, fs, fe, leg, bob, tilt = pose_angles(pose, t, phase)
    if a < 1:
        ctx.push_group()
    ctx.save()
    ctx.translate(x, foot + bob)
    ctx.scale(facing, 1)
    hip_y = -s * 0.33
    sh_y = -s * 0.62
    limb = s * 0.085
    # back leg / front leg
    for k, sw in ((0, -leg), (1, leg)):
        hx = (-0.05 if k == 0 else 0.05) * s
        fx = hx + math.sin(sw) * s * 0.3
        fy = hip_y + math.cos(sw) * s * 0.3
        capsule(ctx, hx, hip_y, fx, fy - s * 0.02, limb * 1.1, c['pants'])
        ctx.new_path(); ctx.save(); ctx.translate(fx + s * 0.03, fy); ctx.scale(1.5, 1); ctx.arc(0, 0, s * 0.038, math.pi, 0)
        ctx.restore(); ctx.close_path(); blob(ctx, c['shoes'])

    def arm(sa, ea, front):
        ox = (0.12 if front else -0.12) * s
        ex = ox + math.sin(sa) * s * 0.16
        ey = sh_y + math.cos(sa) * s * 0.16
        hx = ex + math.sin(sa + ea) * s * 0.15
        hy = ey + math.cos(sa + ea) * s * 0.15
        capsule(ctx, ox, sh_y + s * 0.02, ex, ey, limb, c['shirt'])
        capsule(ctx, ex, ey, hx, hy, limb * 0.85, c['skin'])
        circle(ctx, hx, hy, s * 0.045, c['skin'])

    # back arm first
    arm(bs, be, False)
    # torso
    ctx.new_path()
    rrect(ctx, -s * 0.15, sh_y - s * 0.02, s * 0.3, hip_y - sh_y + s * 0.06, s * 0.08)
    blob(ctx, c['shirt'])
    # collar
    setc(ctx, shade(c['shirt'], -0.18)); ctx.new_path()
    ctx.move_to(-s * 0.05, sh_y - s * 0.015); ctx.line_to(0, sh_y + s * 0.04); ctx.line_to(s * 0.05, sh_y - s * 0.015)
    ctx.close_path(); ctx.fill()
    # head
    hy = -s * 0.8
    ctx.save(); ctx.translate(0, hy); ctx.rotate(tilt)
    hr = s * 0.135
    if c['style'] == 'pony':
        ctx.new_path(); ctx.save(); ctx.translate(-hr * 1.05, -hr * 0.1); ctx.rotate(0.5 + 0.1 * math.sin(t * 3))
        ctx.scale(0.5, 1); ctx.arc(0, hr * 0.5, hr * 0.7, 0, 6.283); ctx.restore(); blob(ctx, c['hair'])
    capsule(ctx, 0, hr * 0.6, 0, hr * 1.2, s * 0.06, c['skin'])  # neck
    circle(ctx, 0, 0, hr, c['skin'])
    circle(ctx, -hr * 0.98, hr * 0.05, hr * 0.2, c['skin'])  # ear
    # hair cap
    ctx.new_path()
    ctx.arc(0, 0, hr * 1.02, math.pi * 1.02, math.pi * 1.98)
    if c['style'] == 'short':
        ctx.curve_to(hr * 0.7, -hr * 0.35, hr * 0.2, -hr * 0.6, -hr * 0.3, -hr * 0.45)
        ctx.curve_to(-hr * 0.7, -hr * 0.3, -hr * 0.9, 0, -hr * 1.0, hr * 0.1)
    else:
        ctx.curve_to(hr * 0.9, -hr * 0.2, hr * 0.3, -hr * 0.75, -hr * 0.1, -hr * 0.55)
        ctx.curve_to(-hr * 0.6, -hr * 0.3, -hr * 0.9, hr * 0.2, -hr * 1.02, hr * 0.35)
    ctx.close_path(); blob(ctx, c['hair'])
    # face
    blink = (t * 0.7 + phase) % 3.2 < 0.12
    for ex in (hr * 0.22, hr * 0.62):
        ey = -hr * 0.05
        if blink:
            ctx.set_line_width(4); setc(ctx, OUT); ctx.new_path()
            ctx.move_to(ex - hr * 0.1, ey); ctx.line_to(ex + hr * 0.1, ey); ctx.stroke()
        else:
            er = hr * (0.17 if face == 'surprised' else 0.14)
            circle(ctx, ex, ey, er, '#ffffff', outline=True)
            circle(ctx, ex + hr * 0.04, ey + hr * 0.02, er * 0.5, OUT, outline=False)
            circle(ctx, ex + hr * 0.06, ey - hr * 0.01, er * 0.17, '#ffffff', outline=False)
        if face == 'sad':
            ctx.set_line_width(4); setc(ctx, OUT); ctx.new_path()
            ctx.move_to(ex - hr * 0.14, ey - hr * 0.3); ctx.line_to(ex + hr * 0.12, ey - hr * 0.22); ctx.stroke()
    if c.get('glasses'):
        ctx.set_line_width(4); setc(ctx, OUT); ctx.new_path()
        for ex in (hr * 0.22, hr * 0.62):
            ctx.new_sub_path(); ctx.arc(ex, -hr * 0.05, hr * 0.21, 0, 6.283)
        ctx.move_to(hr * 0.43, -hr * 0.07); ctx.line_to(hr * 0.41, -hr * 0.07)
        ctx.move_to(hr * 0.01, -hr * 0.06); ctx.line_to(-hr * 0.6, -hr * 0.1)
        ctx.stroke()
    # cheeks
    setc(ctx, '#ff7a7a', 0.35); ctx.new_path(); ctx.arc(hr * 0.75, hr * 0.32, hr * 0.12, 0, 6.283); ctx.fill()
    # mouth
    mx, my = hr * 0.45, hr * 0.45
    ctx.new_path()
    if mouth > 0.05 or face == 'surprised':
        m = max(mouth, 0.6 if face == 'surprised' else 0)
        ctx.save(); ctx.translate(mx, my); ctx.scale(1, 0.4 + m * 0.8); ctx.arc(0, 0, hr * 0.16, 0, 6.283); ctx.restore()
        blob(ctx, '#7a2a2a', lw=4)
    else:
        ctx.set_line_width(5); setc(ctx, OUT)
        if face == 'sad':
            ctx.arc(mx, my + hr * 0.15, hr * 0.18, math.pi * 1.2, math.pi * 1.8)
        else:
            ctx.arc(mx, my - hr * 0.1, hr * 0.2, math.pi * 0.15, math.pi * 0.85)
        ctx.stroke()
    if tears:
        for k, ex in enumerate((hr * 0.22, hr * 0.62)):
            ph = (t * 1.4 + k * 0.5) % 1
            ty = hr * 0.1 + ph * hr * 0.9
            setc(ctx, '#5ec8ff', 1 - ph); ctx.new_path()
            ctx.move_to(ex, ty - hr * 0.12); ctx.curve_to(ex + hr * 0.08, ty, ex + hr * 0.06, ty + hr * 0.08, ex, ty + hr * 0.08)
            ctx.curve_to(ex - hr * 0.06, ty + hr * 0.08, ex - hr * 0.08, ty, ex, ty - hr * 0.12); ctx.fill()
    ctx.restore()  # head
    arm(fs, fe, True)
    ctx.restore()
    if a < 1:
        ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    return (x, foot - s * 0.97)


def dodo(ctx, x, foot, size, pose='idle', t=0.0, facing=1, face='happy', mouth=0.0, phase=0.0, a=1.0, **_):
    c = CAST['dodo']
    s = size * c['height']
    hop = -abs(math.sin(t * 6 + phase)) * s * 0.25 if pose in ('cheer', 'walk') else math.sin(t * 2.5 + phase) * 3
    flap = math.sin(t * (14 if pose in ('cheer', 'wave') else 3) + phase) * (0.6 if pose in ('cheer', 'wave') else 0.15)
    if a < 1:
        ctx.push_group()
    ctx.save(); ctx.translate(x, foot + hop); ctx.scale(facing, 1)
    for fx in (-0.18, 0.12):
        ctx.set_line_width(7); setc(ctx, '#ff8a3d'); ctx.new_path()
        ctx.move_to(fx * s, -s * 0.12); ctx.line_to(fx * s, 0); ctx.line_to(fx * s + s * 0.1, 0); ctx.stroke()
    ctx.new_path(); ctx.save(); ctx.translate(0, -s * 0.55); ctx.scale(1, 1.08); ctx.arc(0, 0, s * 0.45, 0, 6.283); ctx.restore()
    blob(ctx, c['body'])
    ctx.new_path(); ctx.save(); ctx.translate(s * 0.08, -s * 0.38); ctx.scale(0.9, 0.7); ctx.arc(0, 0, s * 0.28, 0, 6.283); ctx.restore()
    setc(ctx, c['belly']); ctx.fill()
    for side, ang in ((-1, -flap), (1, flap)):
        ctx.save(); ctx.translate(side * s * 0.4, -s * 0.55); ctx.rotate(side * (0.4 + ang))
        ctx.new_path(); ctx.save(); ctx.scale(0.45, 1); ctx.arc(0, s * 0.12, s * 0.17, 0, 6.283); ctx.restore()
        blob(ctx, shade(c['body'], -0.12)); ctx.restore()
    blink = (t * 0.8 + phase) % 2.7 < 0.12
    for ex in (-s * 0.06, s * 0.2):
        if blink:
            ctx.set_line_width(4); setc(ctx, OUT); ctx.new_path(); ctx.move_to(ex - 8, -s * 0.72); ctx.line_to(ex + 8, -s * 0.72); ctx.stroke()
        else:
            circle(ctx, ex, -s * 0.72, s * 0.11, '#ffffff')
            circle(ctx, ex + s * 0.03, -s * 0.71, s * 0.055, OUT, False)
    ctx.new_path()
    op = s * 0.06 * max(mouth, 0.3 if face == 'surprised' else 0)
    ctx.move_to(s * 0.06, -s * 0.6 - op); ctx.line_to(s * 0.38, -s * 0.56); ctx.line_to(s * 0.06, -s * 0.5 + op); ctx.close_path()
    blob(ctx, c['beak'], lw=4)
    ctx.restore()
    if a < 1:
        ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    return (x, foot - s * 1.05)


def actor(ctx, who, *args, **kw):
    if who == 'dodo':
        return dodo(ctx, *args, **kw)
    kw.pop('tears', None) if who == 'dodo' else None
    return human(ctx, who, *args, **kw)


# ------------------------------------------------------------ backgrounds
def background(ctx, kind, t=0):
    if kind == 'kitchen':
        setc(ctx, '#fdf0d5'); ctx.paint()
        setc(ctx, '#f6dfb5')
        for y in range(0, 540, 70):
            for x in range(0 if (y // 70) % 2 else -35, W, 70):
                ctx.rectangle(x + 3, y + 3, 64, 64)
        ctx.fill()
        ctx.new_path(); rrect(ctx, 1250, 70, 420, 280, 16); blob(ctx, '#bfe8ff')
        ctx.set_line_width(LW); setc(ctx, OUT); ctx.move_to(1460, 70); ctx.line_to(1460, 350); ctx.move_to(1250, 210); ctx.line_to(1670, 210); ctx.stroke()
        for x in (120, 420, 720):
            ctx.new_path(); rrect(ctx, x, 40, 270, 210, 12); blob(ctx, '#7cc6a4')
            circle(ctx, x + 240, 145, 9, '#ffd23f')
        ctx.new_path(); ctx.rectangle(-10, 560, W + 20, 50); blob(ctx, '#f3f3f3')
        for x in range(30, W, 300):
            ctx.new_path(); rrect(ctx, x, 618, 270, 220, 10); blob(ctx, '#f2a65a')
            circle(ctx, x + 135, 650, 8, '#2b2b3a', False)
        setc(ctx, '#e3b07a'); ctx.rectangle(0, 850, W, H - 850); ctx.fill()
        ctx.set_line_width(LW); setc(ctx, OUT); ctx.move_to(0, 850); ctx.line_to(W, 850); ctx.stroke()
        setc(ctx, '#d39c66')
        for x in range(0, W, 160):
            ctx.rectangle(x, 850, 3, H)
        ctx.fill()
    elif kind == 'room':
        setc(ctx, '#e8f1ff'); ctx.paint()
        setc(ctx, '#c9a27a'); ctx.rectangle(0, 760, W, H); ctx.fill()
        ctx.new_path(); rrect(ctx, 1300, 120, 380, 300, 14); blob(ctx, '#bfe8ff')
        ctx.new_path(); rrect(ctx, 160, 140, 300, 200, 10); blob(ctx, '#ffd6a5')
    elif kind == 'city':
        setc(ctx, '#bfe8ff'); ctx.paint()
        r = random.Random(4)
        x = -20
        while x < W:
            w = 140 + r.random() * 160
            h = 250 + r.random() * 380
            ctx.new_path(); ctx.rectangle(x, 800 - h, w, h); blob(ctx, r.choice(['#a5b4fc', '#93c5fd', '#c4b5fd', '#fca5a5']))
            setc(ctx, '#ffffff', 0.7)
            for wy in range(int(800 - h + 30), 780, 60):
                for wx in range(int(x + 20), int(x + w - 30), 50):
                    ctx.rectangle(wx, wy, 24, 30)
            ctx.fill()
            x += w + 10
        setc(ctx, '#7c8a9a'); ctx.rectangle(0, 800, W, H); ctx.fill()
    elif kind == 'classroom':
        setc(ctx, '#fff6e0'); ctx.paint()
        setc(ctx, '#c9a27a'); ctx.rectangle(0, 800, W, H); ctx.fill()
    else:  # park
        g = cairo.LinearGradient(0, 0, 0, 760)
        g.add_color_stop_rgb(0, 0.62, 0.85, 1.0); g.add_color_stop_rgb(1, 0.86, 0.95, 1.0)
        ctx.set_source(g); ctx.paint()
        circle(ctx, 1650, 170, 80, '#ffd23f')
        for k, (cx, cy) in enumerate(((300, 180), (900, 120), (1300, 260))):
            cx = (cx + t * 12) % (W + 300) - 150
            setc(ctx, '#ffffff', 0.95)
            for dx, dy, rr in ((0, 0, 50), (55, -20, 62), (115, 0, 46)):
                ctx.new_path(); ctx.arc(cx + dx, cy + dy, rr, 0, 6.283); ctx.fill()
        setc(ctx, '#8fd16a'); ctx.rectangle(0, 760, W, H); ctx.fill()
        for x in (140, 520, 1500, 1820):
            capsule(ctx, x, 760, x, 640, 26, '#8a5a34')
            circle(ctx, x, 600, 80, '#4cb860')


def prop(ctx, kind, x, y, s, t=0, a=1.0):
    ctx.push_group()
    if kind in ('onion', 'onion_cut'):
        ctx.new_path(); ctx.move_to(x, y - s * 0.55)
        ctx.curve_to(x + s * 0.5, y - s * 0.3, x + s * 0.48, y + s * 0.4, x, y + s * 0.42)
        ctx.curve_to(x - s * 0.48, y + s * 0.4, x - s * 0.5, y - s * 0.3, x, y - s * 0.55)
        blob(ctx, '#b35aa6')
        ctx.set_line_width(3); setc(ctx, '#7d3a73')
        for k in (-0.2, 0, 0.2):
            ctx.new_path(); ctx.move_to(x, y - s * 0.5); ctx.curve_to(x + k * s * 1.6, y - s * 0.1, x + k * s * 1.4, y + s * 0.2, x, y + s * 0.4); ctx.stroke()
        if kind == 'onion_cut':
            setc(ctx, '#fff4fb'); ctx.new_path(); ctx.rectangle(x + s * 0.02, y - s * 0.6, s * 0.6, s * 1.1); ctx.fill()
            ctx.new_path(); ctx.move_to(x + s * 0.08, y - s * 0.5)
            ctx.curve_to(x + s * 0.55, y - s * 0.25, x + s * 0.5, y + s * 0.35, x + s * 0.08, y + s * 0.4); ctx.close_path()
            blob(ctx, '#f6e3f2')
            ctx.set_line_width(3); setc(ctx, '#c99ac2')
            for k in range(1, 4):
                ctx.new_path(); ctx.arc(x + s * 0.08, y - s * 0.05, s * 0.11 * k, -1.3, 1.3); ctx.stroke()
        capsule(ctx, x, y - s * 0.55, x + s * 0.05, y - s * 0.75, s * 0.06, '#7cc66a')
    elif kind == 'gas':
        r = random.Random(3)
        for k in range(14):
            ph = (t * 0.35 + k / 14) % 1
            cx = x + math.sin(k * 2.1 + t) * s * 0.35
            cy = y + s * 0.4 - ph * s
            setc(ctx, '#b9f27a', 0.8 * (1 - ph)); ctx.new_path(); ctx.arc(cx, cy, s * (0.05 + r.random() * 0.06), 0, 6.283); ctx.fill()
        text(ctx, 'gas', x, y + s * 0.62, s * 0.22, 'toon', '#4a8a2a', 'center', 1, keep_in_frame=False)
    elif kind in ('eye', 'tear'):
        ctx.new_path(); ctx.move_to(x - s * 0.5, y)
        ctx.curve_to(x - s * 0.2, y - s * 0.38, x + s * 0.2, y - s * 0.38, x + s * 0.5, y)
        ctx.curve_to(x + s * 0.2, y + s * 0.38, x - s * 0.2, y + s * 0.38, x - s * 0.5, y); blob(ctx, '#ffffff')
        circle(ctx, x, y, s * 0.2, '#4a90e2'); circle(ctx, x, y, s * 0.1, OUT, False)
        if kind == 'tear':
            ph = (t * 0.8) % 1
            ty = y + s * 0.3 + ph * s * 0.45
            setc(ctx, '#5ec8ff', 1 - ph * 0.6); ctx.new_path()
            ctx.move_to(x + s * 0.2, ty - s * 0.14); ctx.curve_to(x + s * 0.32, ty, x + s * 0.3, ty + s * 0.12, x + s * 0.2, ty + s * 0.12)
            ctx.curve_to(x + s * 0.1, ty + s * 0.12, x + s * 0.08, ty, x + s * 0.2, ty - s * 0.14); ctx.fill()
    elif kind == 'fridge':
        ctx.new_path(); rrect(ctx, x - s * 0.3, y - s * 0.55, s * 0.6, s * 1.1, s * 0.06); blob(ctx, '#e6f4ff')
        ctx.set_line_width(LW); setc(ctx, OUT); ctx.move_to(x - s * 0.3, y - s * 0.15); ctx.line_to(x + s * 0.3, y - s * 0.15); ctx.stroke()
        capsule(ctx, x + s * 0.2, y - s * 0.45, x + s * 0.2, y - s * 0.28, 8, '#9aa7b4')
        capsule(ctx, x + s * 0.2, y - s * 0.05, x + s * 0.2, y + s * 0.2, 8, '#9aa7b4')
        text(ctx, '❄', x - s * 0.05, y + s * 0.3, s * 0.3, 'body', '#4a90e2', 'center', 1, keep_in_frame=False)
    elif kind == 'knife':
        ctx.save(); ctx.translate(x, y); ctx.rotate(-0.6)
        ctx.new_path(); ctx.move_to(-s * 0.1, -s * 0.05); ctx.line_to(s * 0.5, -s * 0.05); ctx.line_to(s * 0.4, s * 0.09); ctx.line_to(-s * 0.1, s * 0.09)
        ctx.close_path(); blob(ctx, '#dfe6ee')
        ctx.new_path(); rrect(ctx, -s * 0.5, -s * 0.07, s * 0.42, s * 0.18, s * 0.06); blob(ctx, '#8a5a34')
        setc(ctx, '#ffffff', 0.8 * (0.5 + 0.5 * math.sin(t * 4))); ctx.new_path(); ctx.arc(s * 0.3, -s * 0.0, s * 0.03, 0, 6.283); ctx.fill()
        ctx.restore()
    elif kind == 'lightbulb':
        circle(ctx, x, y - s * 0.12, s * 0.33, '#ffe066')
        ctx.new_path(); rrect(ctx, x - s * 0.15, y + s * 0.18, s * 0.3, s * 0.22, 6); blob(ctx, '#b0b8c4')
    elif kind == 'clock':
        circle(ctx, x, y, s * 0.42, '#ffffff')
        ctx.set_line_width(LW); setc(ctx, OUT); ctx.new_path()
        ctx.move_to(x, y); ctx.line_to(x + math.sin(t) * s * 0.3, y - math.cos(t) * s * 0.3)
        ctx.move_to(x, y); ctx.line_to(x + s * 0.18, y); ctx.stroke()
    elif kind == 'coin':
        circle(ctx, x, y, s * 0.4, '#ffd23f'); text(ctx, '$', x, y + s * 0.16, s * 0.45, 'toon', '#b8860b', 'center', 1, keep_in_frame=False)
    elif kind == 'heart':
        ctx.new_path(); ctx.move_to(x, y + s * 0.35)
        ctx.curve_to(x - s * 0.6, y - s * 0.05, x - s * 0.3, y - s * 0.5, x, y - s * 0.18)
        ctx.curve_to(x + s * 0.3, y - s * 0.5, x + s * 0.6, y - s * 0.05, x, y + s * 0.35); blob(ctx, '#ff6b8a')
    elif kind == 'book':
        ctx.new_path(); rrect(ctx, x - s * 0.4, y - s * 0.3, s * 0.8, s * 0.6, 8); blob(ctx, '#5a84e0')
        ctx.set_line_width(LW); setc(ctx, OUT); ctx.move_to(x, y - s * 0.3); ctx.line_to(x, y + s * 0.3); ctx.stroke()
    elif kind == 'globe':
        circle(ctx, x, y, s * 0.4, '#5ab0f0')
        setc(ctx, '#7cc66a'); ctx.new_path(); ctx.arc(x - s * 0.1, y - s * 0.05, s * 0.18, 0, 6.283); ctx.fill()
    else:  # question
        circle(ctx, x, y, s * 0.42, '#ffffff')
        text(ctx, '?', x, y + s * 0.2, s * 0.6, 'toon', OUT, 'center', 1, keep_in_frame=False)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


def bubble(ctx, s, x, y, a=1.0, size=44):
    if a <= 0 or not s:
        return
    lines = wrap(ctx, s, 'toon', size, 560)
    w = max(text_w(ctx, ln, 'toon', size) for ln in lines) + 70
    h = len(lines) * size * 1.25 + 46
    bx = clamp(x - w / 2, 40, W - 40 - w)
    by = clamp(y - h - 50, 30, H - h - 30)
    ctx.save(); ctx.translate(bx + w / 2, by + h); ctx.scale(a, a); ctx.translate(-(bx + w / 2), -(by + h))
    ctx.new_path(); rrect(ctx, bx, by, w, h, 34)
    tx = clamp(x, bx + 40, bx + w - 40)
    ctx.move_to(tx - 22, by + h - 2); ctx.line_to(tx, by + h + 40); ctx.line_to(tx + 24, by + h - 2)
    blob(ctx, '#ffffff')
    setc(ctx, '#ffffff'); ctx.rectangle(tx - 18, by + h - 8, 40, 10); ctx.fill()
    for i, ln in enumerate(lines):
        text(ctx, ln, bx + w / 2, by + 30 + (i + 0.8) * size * 1.2, size, 'toon', OUT, 'center', 1, keep_in_frame=False)
    ctx.restore()


def banner(ctx, title, kicker, a, y=110):
    if a <= 0:
        return
    size = 84
    lines = wrap(ctx, title, 'toon', size, 1500)
    while len(lines) > 2:
        size *= 0.9
        lines = wrap(ctx, title, 'toon', size, 1500)
    w = max(text_w(ctx, ln, 'toon', size) for ln in lines) + 120
    h = len(lines) * size * 1.15 + 60
    ctx.save(); ctx.translate(W / 2, y + h / 2); ctx.scale(a, a); ctx.rotate(-0.015)
    setc(ctx, OUT); rrect(ctx, -w / 2 + 10, -h / 2 + 12, w, h, 30); ctx.fill()
    ctx.new_path(); rrect(ctx, -w / 2, -h / 2, w, h, 30); blob(ctx, '#ffd23f')
    for i, ln in enumerate(lines):
        text(ctx, ln, 0, -h / 2 + 30 + (i + 0.82) * size * 1.12, size, 'toon', OUT, 'center', 1, keep_in_frame=False)
    if kicker:
        kw = text_w(ctx, kicker.upper(), 'toon', 28, 3) + 50
        ctx.new_path(); rrect(ctx, -kw / 2, -h / 2 - 30, kw, 52, 26); blob(ctx, '#ff6b8a')
        text(ctx, kicker.upper(), 0, -h / 2 + 6, 28, 'toon', '#ffffff', 'center', 1, spacing=3, keep_in_frame=False)
    ctx.restore()


def speaking(S, t):
    return S.lead < t < S.lead + S.audio


def mouth_at(S, t, who_speaks):
    if not who_speaks or not speaking(S, t):
        return 0.0
    return abs(math.sin(t * 13)) * (0.6 + 0.4 * math.sin(t * 3.1))


def floor_y():
    return 960


# ------------------------------------------------------------ scenes
@scene('toon_title')
def toon_title(ctx, t, S):
    """params: title, kicker, cast [who...], bg"""
    background(ctx, S.get('bg', 'park'), t)
    cast = S.get('cast', ['ali', 'zoya', 'dodo'])
    n = len(cast)
    for i, who in enumerate(cast):
        st = 0.3 + i * 0.25
        g = ease_back(prog(t, st, 0.6))
        x = W * (0.5 + (i - (n - 1) / 2) * 0.22)
        foot = floor_y() + (1 - g) * 700
        actor(ctx, who, x, foot, 520, 'wave' if t > st + 0.6 and i % 2 == 0 else 'cheer' if who == 'dodo' else 'idle',
              t, 1 if x < W / 2 else -1, 'happy', 0, i * 1.3)
    banner(ctx, S.get('title', ''), S.get('kicker'), ease_back(prog(t, 0.9, 0.6)), 70)


@scene('toon_talk')
def toon_talk(ctx, t, S):
    """params: bg, cast [{who, x (0..1), pose, face, facing, bubble, bubble_at, speaks (bool), tears}],
    prop {kind, x, y, size}"""
    background(ctx, S.get('bg', 'park'), t)
    pr = S.get('prop')
    if pr:
        prop(ctx, pr.get('kind', 'question'), pr.get('x', 0.5) * W, pr.get('y', 0.6) * H, pr.get('size', 180), t,
             ease_back(prog(t, 0.2, 0.5)))
    heads = []
    for i, c in enumerate(S.get('cast', [])):
        x = c.get('x', 0.3 + i * 0.4) * W
        g = ease_out(prog(t, 0.0 + i * 0.12, 0.5))
        facing = c.get('facing', 1 if x < W / 2 else -1)
        head = actor(ctx, c['who'], x + (1 - g) * (-300 if facing > 0 else 300), floor_y(), c.get('size', 560),
                     c.get('pose', 'idle'), t, facing, c.get('face', 'happy'), mouth_at(S, t, c.get('speaks')), i * 1.7,
                     tears=c.get('tears', False), a=clamp(g * 2))
        heads.append((c, head))
    for c, head in heads:
        if c.get('bubble'):
            st = S.cue(c.get('bubble_at'), 0.6)
            bubble(ctx, c['bubble'], head[0], head[1] - 10, ease_back(prog(t, st, 0.4)))
    if S.get('caption'):
        text(ctx, S.get('caption'), W / 2, H - 50, 44, 'toon', '#ffffff', 'center', ease_out(prog(t, 0.4, 0.4)))


@scene('toon_steps')
def toon_steps(ctx, t, S):
    """params: title, items [{prop, label, at}], host (who points, default 'zoya'), bg"""
    background(ctx, S.get('bg', 'classroom'), t)
    items = S.get('items', [])
    n = len(items)
    host = S.get('host', 'zoya')
    L, R = 520, W - 120
    cy = 470
    actor(ctx, host, 230, floor_y(), 600, 'point', t, 1, 'happy', 0, 0.5)
    # panel
    ctx.new_path(); rrect(ctx, L - 50, 210, R - L + 100, 560, 30); blob(ctx, '#ffffff')
    if S.get('title'):
        text(ctx, S.get('title'), (L + R) / 2, 175, 56, 'toon', OUT, 'center', ease_out(prog(t, 0, 0.5)), max_w=R - L)
    times = S.stagger(n, 0.4)
    step = (R - L) / n
    for i, it in enumerate(items):
        st = S.cue(it.get('at'), times[i])
        g = ease_back(prog(t, st, 0.5))
        if g <= 0:
            continue
        x = L + step * (i + 0.5)
        ctx.save(); ctx.translate(x, cy); ctx.scale(g, g); ctx.translate(-x, -cy)
        prop(ctx, it.get('prop', 'question'), x, cy, min(220, step * 0.7), t)
        ctx.restore()
        text_block(ctx, it.get('label', ''), x, cy + 175, 38, 'toon', OUT, 'center', clamp(g), max_w=step - 30, max_lines=3)
        if i > 0:
            ag = ease_out(prog(t, st - 0.2, 0.4))
            ax0, ax1 = x - step + step * 0.36, x - step * 0.36
            capsule(ctx, ax0, cy, lerp(ax0, ax1, ag), cy, 10, '#ff8a3d')
            if ag > 0.9:
                ctx.new_path(); ctx.move_to(ax1 + 18, cy); ctx.line_to(ax1 - 8, cy - 20); ctx.line_to(ax1 - 8, cy + 20); ctx.close_path()
                blob(ctx, '#ff8a3d', lw=4)


@scene('toon_board')
def toon_board(ctx, t, S):
    """params: who, heading, big, lines [..], bg"""
    background(ctx, S.get('bg', 'classroom'), t)
    bx, by, bw, bh = 640, 120, 1160, 680
    setc(ctx, '#8a5a34'); ctx.new_path(); rrect(ctx, bx - 24, by - 24, bw + 48, bh + 48, 24); blob(ctx, '#c08850')
    ctx.new_path(); rrect(ctx, bx, by, bw, bh, 12); blob(ctx, '#2f5d50')
    a = ease_out(prog(t, 0.3, 0.5))
    if S.get('heading'):
        text(ctx, S.get('heading'), bx + bw / 2, by + 100, 56, 'toon', '#ffd23f', 'center', a, max_w=bw - 80)
    g = ease_back(prog(t, S.cue(S.get('big_at'), 0.8), 0.5)) if S.get('big') else 0
    if g > 0.001:
        ctx.save(); ctx.translate(bx + bw / 2, by + 300); ctx.scale(g, g)
        text(ctx, S.get('big'), 0, 0, 84, 'toon', '#ffffff', 'center', 1, max_w=bw - 100, keep_in_frame=False)
        ctx.restore()
    lines = S.get('lines', [])
    times = S.stagger(len(lines), 1.2) if lines else []
    for i, ln in enumerate(lines):
        la = ease_out(prog(t, times[i], 0.4))
        text(ctx, ln, bx + bw / 2, by + 440 + i * 70, 42, 'toon', '#e8f5e9', 'center', la, max_w=bw - 100)
    actor(ctx, S.get('who', 'ali'), 330, floor_y(), 600, S.get('pose', 'point'), t, 1, S.get('face', 'happy'), 0, 0.3)
    if S.get('sidekick'):
        actor(ctx, S.get('sidekick'), 520, floor_y() + 10, 520, 'idle', t, 1, 'happy', 0, 1.1)


@scene('toon_reveal')
def toon_reveal(ctx, t, S):
    """params: text, sub, cast, bg"""
    background(ctx, S.get('bg', 'park'), t)
    r = random.Random(7)
    for k in range(70):  # confetti
        x0 = r.random() * W
        sp = 120 + r.random() * 200
        y = (r.random() * H + t * sp) % (H + 100) - 50
        x = x0 + math.sin(t * 2 + k) * 30
        setc(ctx, r.choice(['#ff6b8a', '#ffd23f', '#5ab0f0', '#7cc66a', '#ff8a3d']), 0.9 * ease_out(prog(t, 0.6, 0.5)))
        ctx.save(); ctx.translate(x, y); ctx.rotate(t * 3 + k); ctx.rectangle(-8, -4, 16, 8); ctx.fill(); ctx.restore()
    cast = S.get('cast', ['ali', 'zoya', 'dodo'])
    n = len(cast)
    for i, who in enumerate(cast):
        x = W * (0.5 + (i - (n - 1) / 2) * 0.24)
        actor(ctx, who, x, floor_y(), 520, 'cheer', t, 1 if x < W / 2 else -1, 'happy', 0, i * 0.9)
    g = ease_back(prog(t, 0.2, 0.6))
    banner(ctx, S.get('text', ''), S.get('kicker'), g, 80)
    if S.get('sub'):
        text(ctx, S.get('sub'), W / 2, 330, 44, 'toon', OUT, 'center', ease_out(prog(t, 0.8, 0.5)), max_w=1500)

