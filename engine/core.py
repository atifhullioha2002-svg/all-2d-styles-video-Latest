"""Core drawing helpers shared by every style engine.

Every scene is a function  draw(ctx, t, S)  where
  ctx = cairo context (1920x1080), t = seconds into the scene,
  S   = SceneInfo (params, duration, cue times, helpers).
"""
import math, random, re
import cairo

import os as _os
W, H = int(_os.environ.get('STUDIO_W', 1920)), int(_os.environ.get('STUDIO_H', 1080))
FPS = 30
SAFE = 90  # px margin that text never crosses

REGISTRY = {}


def scene(name):
    def deco(fn):
        REGISTRY[name] = fn
        return fn
    return deco


# ---------------------------------------------------------------- easing
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def prog(t, start, dur):
    return clamp((t - start) / dur) if dur > 0 else (1.0 if t >= start else 0.0)


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_in_out(p):
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def ease_back(p, s=1.6):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


def lerp(a, b, p):
    return a + (b - a) * p


# ---------------------------------------------------------------- colour
def hexrgb(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (r, g, b, a)


def shade(h, f):
    """f>0 lighten, f<0 darken."""
    r, g, b, _ = hexrgb(h)
    if f >= 0:
        r, g, b = r + (1 - r) * f, g + (1 - g) * f, b + (1 - b) * f
    else:
        r, g, b = r * (1 + f), g * (1 + f), b * (1 + f)
    return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(b * 255))


def setc(ctx, c, a=1.0):
    if isinstance(c, str):
        r, g, b, _ = hexrgb(c)
        ctx.set_source_rgba(r, g, b, a)
    else:
        ctx.set_source_rgba(c[0], c[1], c[2], (c[3] if len(c) > 3 else 1) * a)


# ---------------------------------------------------------------- text
FONTS = {
    # name: (family, slant, weight)
    'display': ('Archivo Black', 0, 0),
    'heavy': ('Inter Display Black', 0, 0),
    'bold': ('Inter', 0, 1),
    'body': ('Inter', 0, 0),
    'serif': ('Lora', 0, 0),
    'serif_b': ('Lora', 0, 1),
    'serif_i': ('Lora', 1, 0),
    'round': ('Poppins', 0, 1),
    'type': ('Special Elite', 0, 0),       # typewriter
    'hand': ('Caveat', 0, 1),              # handwriting
    'cond': ('Oswald', 0, 1),              # condensed headline
    'news': ('Playfair Display Black', 0, 0),
    'news_b': ('Playfair Display', 0, 1),
    'news_i': ('Playfair Display', 1, 0),
    'toon': ('Fredoka Light', 0, 1),       # rounded cartoon
    'poster': ('Bebas Neue', 0, 0),
    'mono': ('JetBrains Mono', 0, 1),
    'didone': ('Playfair Display', 0, 0),
    'didone_i': ('Playfair Display', 1, 0),
}


def font(ctx, name, size):
    fam, sl, wt = FONTS.get(name, FONTS['body'])
    ctx.select_font_face(fam, cairo.FONT_SLANT_ITALIC if sl else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if wt else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_w(ctx, s, name, size, spacing=0):
    font(ctx, name, size)
    return ctx.text_extents(s).x_advance + spacing * max(0, len(s) - 1)


def text(ctx, s, x, y, size, name='body', color='#000000', align='left', alpha=1.0,
         max_w=None, spacing=0, keep_in_frame=True):
    """Draw one line. y = baseline. Shrinks the font so the line fits max_w
    and never leaves the safe area. Returns the width drawn."""
    if alpha <= 0 or not s:
        return 0
    if max_w is None:
        max_w = W - 2 * SAFE
    w = text_w(ctx, s, name, size, spacing)
    if w > max_w:
        size *= max_w / w
        w = text_w(ctx, s, name, size, spacing)
    if align == 'center':
        x0 = x - w / 2
    elif align == 'right':
        x0 = x - w
    else:
        x0 = x
    if keep_in_frame:
        x0 = clamp(x0, SAFE * 0.5, W - SAFE * 0.5 - w)
        y = clamp(y, size + SAFE * 0.3, H - SAFE * 0.3)
    font(ctx, name, size)
    setc(ctx, color, alpha)
    if spacing:
        cx = x0
        for ch in s:
            ctx.move_to(cx, y)
            ctx.show_text(ch)
            cx += ctx.text_extents(ch).x_advance + spacing
    else:
        ctx.move_to(x0, y)
        ctx.show_text(s)
    ctx.new_path()  # show_text leaves a current point; clear it so the next arc doesn't draw a line
    return w


def wrap(ctx, s, name, size, max_w):
    words, lines, cur = s.split(), [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if text_w(ctx, trial, name, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def text_block(ctx, s, x, y, size, name='body', color='#000', align='left', alpha=1.0,
               max_w=900, line_h=1.25, max_lines=4):
    """Wrapped paragraph; shrinks until it fits in max_lines. Returns height."""
    lines = wrap(ctx, s, name, size, max_w)
    while len(lines) > max_lines and size > 14:
        size *= 0.92
        lines = wrap(ctx, s, name, size, max_w)
    for i, ln in enumerate(lines):
        text(ctx, ln, x, y + i * size * line_h, size, name, color, align, alpha, max_w=max_w)
    return len(lines) * size * line_h


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def fmt_num(v, decimals=0, prefix='', suffix=''):
    if decimals:
        s = f'{v:,.{decimals}f}'
    else:
        s = f'{int(round(v)):,}'
    return f'{prefix}{s}{suffix}'


def grain(ctx, seed=0, amount=0.035, t=0.0):
    """Cheap film grain: a cached noise tile, shifted every frame."""
    key = (seed, amount)
    if key not in _GRAIN:
        rnd = random.Random(seed)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 256, 256)
        c = cairo.Context(surf)
        for _ in range(2600):
            v = rnd.random()
            c.set_source_rgba(v, v, v, amount * rnd.random() * 2)
            c.rectangle(rnd.random() * 256, rnd.random() * 256, 1.5, 1.5)
            c.fill()
        _GRAIN[key] = surf
    pat = cairo.SurfacePattern(_GRAIN[key])
    pat.set_extend(cairo.EXTEND_REPEAT)
    m = cairo.Matrix()
    f = int(t * 6)
    m.translate((f * 73) % 256, (f * 151) % 256)
    pat.set_matrix(m)
    ctx.set_source(pat)
    ctx.paint()


_GRAIN = {}


def vignette(ctx, strength=0.45, color=(0, 0, 0)):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 1.05)
    g.add_color_stop_rgba(0, *color, 0)
    g.add_color_stop_rgba(1, *color, strength)
    ctx.set_source(g)
    ctx.paint()


# ---------------------------------------------------------------- scene info
class SceneInfo:
    def __init__(self, params, duration, say='', lead=0.35, audio_len=None, index=0):
        self.p = params
        self.D = duration
        self.say = say or ''
        self.lead = lead
        self.audio = audio_len if audio_len is not None else max(0.1, duration - lead - 0.4)
        self.index = index
        self.rnd = random.Random(1000 + index)

    def get(self, k, default=None):
        return self.p.get(k, default)

    def cue(self, word, default=None):
        """Time (s) when `word` is spoken, estimated from its position in the line."""
        if word is None:
            return default if default is not None else 0.0
        if isinstance(word, (int, float)):
            return float(word)
        m = re.search(re.escape(str(word)), self.say, re.I)
        if not m or not self.say:
            return default if default is not None else 0.0
        return self.lead + self.audio * (m.start() / max(1, len(self.say)))

    def stagger(self, n, start=0.3, end=None):
        """n evenly spread start times across the narration."""
        end = end if end is not None else self.lead + self.audio * 0.85
        if n <= 1:
            return [start]
        return [start + (end - start) * i / (n - 1) for i in range(n)]


def interp(a, b, p, curve='linear'):
    """Counter value between a and b. curve='exp' grows like real compounding."""
    if curve == 'exp' and a > 0 and b > 0:
        return a * (b / a) ** p
    return a + (b - a) * p

