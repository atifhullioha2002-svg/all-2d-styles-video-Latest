#!/usr/bin/env python3
"""The Studio - script.json in, finished YouTube documentary out.

  python studio.py voice    films/my-film     # narration (free Kokoro voice)
  python studio.py stills   films/my-film     # one frame per scene + contact sheet
  python studio.py render   films/my-film     # every scene as its own mp4 (parallel, resumable)
  python studio.py assemble films/my-film     # join, music, -14 LUFS, captions, chapters, thumbnail
  python studio.py all      films/my-film     # all of the above
  python studio.py scenes                     # list every scene type per style

Every step skips work that is already done, so after editing one scene
only that scene is voiced/rendered again.
"""
import argparse, hashlib, importlib, json, os, subprocess, sys, time, wave
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def _format_from_argv():
    """Vertical films (\"format\": \"vertical\") render at 1080x1920. Set before the engine loads."""
    for a in sys.argv[2:3]:
        p = os.path.join(a, 'script.json')
        if os.path.exists(p):
            try:
                fmt = json.load(open(p, encoding='utf-8')).get('format', 'landscape')
            except Exception:
                fmt = 'landscape'
            if fmt == 'vertical':
                os.environ['STUDIO_W'], os.environ['STUDIO_H'] = '1080', '1920'


_format_from_argv()
from engine import core  # noqa: E402

STYLES = ['isometric', 'atlas', 'empire', 'casefile', 'archive', 'cosmos', 'toon', 'warfront']
LEAD, TAIL = 0.35, 0.5
VOICE_SR = 24000


# ------------------------------------------------------------------ helpers
def load(film):
    with open(os.path.join(film, 'script.json'), encoding='utf-8') as f:
        s = json.load(f)
    s.setdefault('voice', 'am_michael')
    s.setdefault('speed', 1.0)
    s.setdefault('music', 'calm')
    s['_dir'] = film
    return s


def bdir(film, *parts):
    p = os.path.join(film, 'build', *parts)
    os.makedirs(p if not os.path.splitext(p)[1] else os.path.dirname(p), exist_ok=True)
    return p


def h(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:12]


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        sys.stderr.write(r.stderr.decode(errors='ignore')[-3000:])
        raise SystemExit('ffmpeg failed: ' + ' '.join(cmd[:6]))
    return r


def style_module(name):
    if name not in STYLES:
        raise SystemExit(f'Unknown style "{name}". Styles: {", ".join(STYLES)}')
    return importlib.import_module(f'engine.styles.{name}')


def read_wav(path):
    with wave.open(path) as w:
        n = w.getnframes()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(axis=1)
        return data, w.getframerate()


def write_wav(path, data, sr, ch=1):
    data = np.clip(data, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((data * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ voice
_KOKORO = None


def kokoro():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro
        _KOKORO = Kokoro(os.path.join(ROOT, 'models', 'kokoro-v1.0.onnx'),
                         os.path.join(ROOT, 'models', 'voices-v1.0.bin'))
    return _KOKORO


def spoken(text, fixes):
    for k, v in (fixes or {}).items():
        text = text.replace(k, v)
    return text


def cmd_voice(film):
    s = load(film)
    timing = []
    for i, sc in enumerate(s['scenes']):
        out = bdir(film, 'voice', f'{i:03d}.wav')
        say = sc.get('say', '').strip()
        key = h([say, sc.get('speak'), sc.get('audio'), sc.get('voice', s['voice']), sc.get('speed', s['speed']), s.get('fix'), s.get('lang')])
        meta = out + '.key'
        if os.path.exists(out) and os.path.exists(meta) and open(meta).read() == key:
            pass
        elif sc.get('audio'):  # your own recorded line (any format ffmpeg reads)
            run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(film, sc['audio']),
                 '-ac', '1', '-ar', str(VOICE_SR), out])
        elif say:
            print(f'  voice {i:03d}: {say[:60]}')
            audio, sr = kokoro().create(sc.get('speak') or spoken(say, s.get('fix')), voice=sc.get('voice', s['voice']),
                                        speed=sc.get('speed', s['speed']), lang=s.get('lang', 'en-us'))
            write_wav(out, np.asarray(audio, dtype=np.float32), sr)
        else:
            write_wav(out, np.zeros(int(VOICE_SR * 0.1), dtype=np.float32), VOICE_SR)
        open(meta, 'w').write(key)
        data, sr = read_wav(out)
        alen = len(data) / sr if say or sc.get('audio') else 0.0
        D = max(sc.get('min', 2.5 if not s.get('pad') else 1.5), LEAD + alen + sc.get('pad', s.get('pad', TAIL)))
        timing.append({'audio': round(alen, 3), 'duration': round(D, 3)})
    json.dump(timing, open(bdir(film, 'timing.json'), 'w'), indent=1)
    total = sum(t['duration'] for t in timing)
    print(f'voice done: {len(timing)} scenes, {total / 60:.1f} min')
    return timing


def get_timing(film):
    p = os.path.join(film, 'build', 'timing.json')
    s = load(film)
    if not os.path.exists(p) or len(json.load(open(p))) != len(s['scenes']):
        return cmd_voice(film)
    return json.load(open(p))


# ------------------------------------------------------------------ drawing
def scene_info(s, i, timing):
    sc = dict(s['scenes'][i])
    sc['_handle'] = s.get('handle')
    sc['_film'] = os.path.abspath(s.get('_dir', '.'))
    return core.SceneInfo(sc, timing[i]['duration'], sc.get('say', ''), LEAD, timing[i]['audio'], i)


def draw_frame(style, s, i, timing, t, ctx=None):
    import cairo
    mod = style_module(sc_style(s, i))
    sc = s['scenes'][i]
    if sc['type'] not in core.REGISTRY:
        raise SystemExit(f'Scene {i}: unknown type "{sc["type"]}". Run: python studio.py scenes')
    surf = None
    if ctx is None:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, core.W, core.H)
        ctx = cairo.Context(surf)
    S = scene_info(s, i, timing)
    ctx.save()
    core.REGISTRY[sc['type']](ctx, t, S)
    ctx.restore()
    # film-level fades
    n = len(s['scenes'])
    a = 0.0
    if i == 0:
        a = max(a, 1 - core.clamp(t / 0.6))
    if i == n - 1:
        a = max(a, core.clamp((t - (S.D - 0.9)) / 0.9))
    if a > 0:
        ctx.set_source_rgba(0, 0, 0, a)
        ctx.paint()
    return surf


def sc_style(s, i):
    return s['scenes'][i].get('style', s['style'])


def cmd_stills(film, only=None):
    import cairo
    s = load(film)
    timing = get_timing(film)
    paths = []
    for i, sc in enumerate(s['scenes']):
        if only is not None and i not in only:
            continue
        D = timing[i]['duration']
        t = sc.get('still_at', D * 0.8)
        surf = draw_frame(None, s, i, timing, min(t, D - 0.95) if i == len(s['scenes']) - 1 else t)
        p = bdir(film, 'stills', f'{i:03d}.png')
        surf.write_to_png(p)
        paths.append((i, p))
    # contact sheet
    cols, tw, th = (6, 240, 427) if core.H > core.W else (4, 480, 270)
    rows = (len(paths) + cols - 1) // cols
    sheet = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols * tw, rows * (th + 30))
    c = cairo.Context(sheet)
    c.set_source_rgb(0.1, 0.1, 0.1)
    c.paint()
    for k, (i, p) in enumerate(paths):
        img = cairo.ImageSurface.create_from_png(p)
        x, y = (k % cols) * tw, (k // cols) * (th + 30)
        c.save()
        c.translate(x, y + 30)
        c.scale(tw / core.W, th / core.H)
        c.set_source_surface(img, 0, 0)
        c.paint()
        c.restore()
        c.set_source_rgb(1, 1, 1)
        c.select_font_face('Inter')
        c.set_font_size(16)
        c.move_to(x + 8, y + 21)
        c.show_text(f'{i:03d}  {s["scenes"][i]["type"]}')
    out = bdir(film, 'contact_sheet.png')
    sheet.write_to_png(out)
    print('contact sheet:', out)
    return out


def _render_one(args):
    import cairo
    film, i, force = args
    s = load(film)
    timing = get_timing(film)
    sc = s['scenes'][i]
    D = timing[i]['duration']
    style_file = os.path.join(ROOT, 'engine', 'styles', sc_style(s, i) + '.py')
    key = h([sc, D, i == 0, i == len(s['scenes']) - 1, os.path.getmtime(style_file),
             os.path.getmtime(os.path.join(ROOT, 'engine', 'core.py'))])
    out = bdir(film, 'scenes', f'{i:03d}.mp4')
    meta = out + '.key'
    if not force and os.path.exists(out) and os.path.exists(meta) and open(meta).read() == key:
        return i, 0.0, True
    t0 = time.time()
    tmp = out[:-4] + '.part.mp4'
    nframes = int(round(D * core.FPS))
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                          '-s', f'{core.W}x{core.H}', '-r', str(core.FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', '-r', str(core.FPS), tmp], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, core.W, core.H)
    ctx = cairo.Context(surf)
    for f in range(nframes):
        ctx.save()
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        draw_frame(None, s, i, timing, f / core.FPS, ctx)
        ctx.restore()
        surf.flush()
        p.stdin.write(surf.get_data())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit(f'render failed on scene {i}')
    os.replace(tmp, out)
    open(meta, 'w').write(key)
    return i, time.time() - t0, False


def cmd_render(film, workers=2, only=None, force=False):
    s = load(film)
    get_timing(film)
    todo = [(film, i, force) for i in range(len(s['scenes'])) if only is None or i in only]
    t0 = time.time()
    with Pool(workers) as pool:
        for i, sec, skipped in pool.imap_unordered(_render_one, todo):
            print(f'  scene {i:03d} ' + ('(unchanged, skipped)' if skipped else f'rendered in {sec:.0f}s'))
    print(f'render done in {time.time() - t0:.0f}s')


# ------------------------------------------------------------------ assemble
def srt_time(x):
    ms = int(round(x * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def chunks(text, max_chars=42):
    words, out, cur = text.split(), [], ''
    for w in words:
        if len(cur) + len(w) + 1 > max_chars and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
        if cur.endswith(('.', '?', '!')) and len(cur) > 8:
            out.append(cur)
            cur = ''
    if cur:
        out.append(cur)
    return out


def cmd_assemble(film):
    from engine.music import make_bed, SR as MSR
    s = load(film)
    timing = get_timing(film)
    n = len(s['scenes'])
    for i in range(n):
        if not os.path.exists(bdir(film, 'scenes', f'{i:03d}.mp4')):
            raise SystemExit(f'scene {i} not rendered yet - run: python studio.py render {film}')
    starts = np.cumsum([0] + [t['duration'] for t in timing])
    total = float(starts[-1])
    # narration track
    nar = np.zeros(int(total * VOICE_SR) + VOICE_SR)
    for i in range(n):
        d, sr = read_wav(bdir(film, 'voice', f'{i:03d}.wav'))
        a = int((starts[i] + LEAD) * VOICE_SR)
        nar[a:a + len(d)] += d[:len(nar) - a]
    write_wav(bdir(film, 'narration.wav'), nar, VOICE_SR)
    # music
    mpath = bdir(film, 'music.wav')
    if s.get('music') != 'none':
        bed = make_bed(total + 1, s.get('music', 'calm'), seed=s.get('music_seed', 7))
        write_wav(mpath, bed.reshape(-1), MSR, ch=2)
    # join video
    lst = bdir(film, 'concat.txt')
    with open(lst, 'w') as f:
        for i in range(n):
            f.write(f"file '{os.path.abspath(bdir(film, 'scenes', f'{i:03d}.mp4'))}'\n")
    vid = bdir(film, 'video_only.mp4')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid])
    name = s.get('slug', os.path.basename(os.path.normpath(film)))
    final = os.path.join(film, name + '.mp4')
    mv = s.get('music_volume', 0.32)
    if s.get('music') != 'none':
        fc = (f'[1:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v1][v2];'
              f'[2:a]aresample=48000,volume={mv}[m];'
              f'[m][v2]sidechaincompress=threshold=0.02:ratio=5:attack=30:release=500[md];'
              f'[v1][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]')
        inputs = ['-i', vid, '-i', bdir(film, 'narration.wav'), '-i', mpath]
    else:
        fc = '[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11[a]'
        inputs = ['-i', vid, '-i', bdir(film, 'narration.wav')]
    run(['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', fc, '-map', '0:v', '-map', '[a]',
         '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest',
         '-movflags', '+faststart', final])
    # captions
    with open(os.path.join(film, name + '.srt'), 'w', encoding='utf-8') as f:
        k = 1
        for i, sc in enumerate(s['scenes']):
            say = sc.get('say', '').strip()
            if not say:
                continue
            parts = chunks(say)
            tot = sum(len(p) for p in parts)
            t = starts[i] + LEAD
            for p in parts:
                d = timing[i]['audio'] * len(p) / tot
                f.write(f'{k}\n{srt_time(t)} --> {srt_time(t + d)}\n{p}\n\n')
                t += d
                k += 1
    # chapters
    chap = [(0.0, s.get('title', name))]
    for i, sc in enumerate(s['scenes']):
        if sc.get('chapter') and i > 0:
            chap.append((float(starts[i]), sc['chapter']))
    with open(os.path.join(film, name + '_chapters.txt'), 'w', encoding='utf-8') as f:
        for t, c in chap:
            f.write(f'{int(t // 60)}:{int(t % 60):02d} {c}\n')
    # thumbnail
    make_thumbnail(film, s, timing, name)
    print(f'DONE  {final}  ({total / 60:.1f} min)')
    return final


def make_thumbnail(film, s, timing, name):
    import cairo
    th = s.get('thumbnail', {})
    i = th.get('scene', 0)
    D = timing[i]['duration']
    surf = draw_frame(None, s, i, timing, th.get('at', min(D * 0.8, D - 1.0)) if i == len(s['scenes']) - 1
                      else th.get('at', D * 0.8))
    if th.get('text'):
        c = cairo.Context(surf)
        g = cairo.LinearGradient(0, core.H * 0.45, 0, core.H)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
        c.set_source(g)
        c.paint()
        lines = th['text'].split('\n')
        size = 150 if len(lines) == 1 else 120
        for k, ln in enumerate(lines):
            y = core.H - 110 - (len(lines) - 1 - k) * size * 1.02
            core.text(c, ln, 92, y + 6, size, 'display', '#000000', alpha=0.6)
            core.text(c, ln, 86, y, size, 'display', th.get('color', '#FFD23F'))
    tw, th = (720, 1280) if core.H > core.W else (1280, 720)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, tw, th)
    c = cairo.Context(out)
    c.scale(tw / core.W, th / core.H)
    c.set_source_surface(surf, 0, 0)
    c.paint()
    out.write_to_png(os.path.join(film, name + '_thumbnail.png'))


# ------------------------------------------------------------------ cli
def parse_only(v):
    if not v:
        return None
    out = set()
    for part in v.split(','):
        if '-' in part:
            a, b = part.split('-')
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['voice', 'stills', 'render', 'assemble', 'all', 'scenes'])
    ap.add_argument('film', nargs='?')
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--only', help='scene numbers, e.g. 3 or 2,5 or 4-7')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'scenes':
        for st in STYLES:
            before = set(core.REGISTRY)
            style_module(st)
            print(f'{st}: ' + ', '.join(sorted(set(core.REGISTRY) - before)))
        return
    if not a.film:
        raise SystemExit('give a film folder, e.g. films/dubai')
    s = load(a.film)
    for st in {s['style'], *[sc.get('style', s['style']) for sc in s['scenes']]}:
        style_module(st)
    only = parse_only(a.only)
    if a.cmd in ('voice', 'all'):
        cmd_voice(a.film)
    if a.cmd in ('stills', 'all'):
        cmd_stills(a.film, only)
    if a.cmd in ('render', 'all'):
        cmd_render(a.film, a.workers, only, a.force)
    if a.cmd in ('assemble', 'all'):
        cmd_assemble(a.film)


if __name__ == '__main__':
    main()

