import json, sys, os, subprocess, skia
from shots import *
PROJ = os.environ.get('VID_PROJECT', os.path.expanduser('~/vid/project'))

FPS = 30
L = [x for x in json.load(open(PROJ + '/lines.json')) if 't' in x]
_tm = json.load(open(PROJ + '/timing.json'))
TIGHT = _tm['TIGHT']
SPLIT = _tm['SPLIT']; CARD = 2.2
def tl(t): return t if t < SPLIT else t + CARD
TOTAL = TIGHT + CARD

import importlib.util
_sp = importlib.util.spec_from_file_location('spec', PROJ + '/spec.py'); _m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
SPEC, CARDS = _m.SPEC, _m.CARDS

def build():
    shots = []
    for i, ln in enumerate(L):
        segs = SPEC.get(i, [])
        if not segs: continue
        st = ln['t']
        for j, sg in enumerate(segs):
            fn, kw = sg[0], sg[1]
            s0 = st + (sg[2] if len(sg) > 2 else 0)
            shots.append(dict(line=i, fn=fn, kw=kw, start=tl(s0), card=i in CARDS))
    # chapter card
    shots.append(dict(line=-1, fn=s_card, kw=dict(s1='Chapter 2:', s2='Paisa Kahan Gaya?', accent='Paisa'), start=SPLIT, card=True))
    shots.sort(key=lambda s: s['start'])
    shots[0]['start'] = 0.0
    for k, s in enumerate(shots):
        s['end'] = shots[k + 1]['start'] if k + 1 < len(shots) else TOTAL + 1.5
    return shots

SHOTS = build()

def draw(sh, t, surf):
    cv = surf.getCanvas(); cv.clear(skia.Color(0, 0, 0))
    d = sh['end'] - sh['start']
    cv.save()
    if not sh['card']:
        z = 1 + 0.07 * (t / d)
        if d > 4.2 and t > d * 0.55: z += 0.10
        cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-W / 2, -H / 2)
    sh['fn'](cv, t, d, **sh['kw'])
    cv.restore()
    if not sh['card']: vignette(cv, 0.36)

def frame_img(sh, t):
    surf = skia.Surface(W, H); draw(sh, t, surf)
    return surf.makeImageSnapshot().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)

def render(idx):
    sh = SHOTS[idx]; out = PROJ + f'/shots/{idx:03d}.mp4'
    if os.path.exists(out): return
    f0, f1 = round(sh['start'] * FPS), round(sh['end'] * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out + '.tmp.mp4'], stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    for f in range(f0, f1):
        t = f / FPS - sh['start']
        draw(sh, t, surf)
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType).tobytes())
    p.stdin.close(); p.wait(); os.rename(out + '.tmp.mp4', out)

if __name__ == '__main__':
    os.makedirs(PROJ + '/shots', exist_ok=True)
    cmd = sys.argv[1]
    if cmd == 'list':
        for k, s in enumerate(SHOTS): print(k, s['line'], s['fn'].__name__, round(s['start'], 2), round(s['end'] - s['start'], 2))
    elif cmd == 'stills':
        import cv2, numpy as np
        pos = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
        ims = []
        for k, s in enumerate(SHOTS):
            a = frame_img(s, (s['end'] - s['start']) * pos)
            im = cv2.cvtColor(a, cv2.COLOR_RGBA2BGR); im = cv2.resize(im, (384, 216))
            cv2.putText(im, str(k), (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            ims.append(im)
        while len(ims) % 6: ims.append(np.zeros_like(ims[0]))
        rows = [np.hstack(ims[i:i + 6]) for i in range(0, len(ims), 6)]
        for j in range(0, len(rows), 4):
            cv2.imwrite(PROJ + f'/sheet_{j // 4}.jpg', np.vstack(rows[j:j + 4]))
    elif cmd == 'one':
        import cv2
        k = int(sys.argv[2]); pos = float(sys.argv[3])
        a = frame_img(SHOTS[k], (SHOTS[k]['end'] - SHOTS[k]['start']) * pos)
        cv2.imwrite(PROJ + '/one.jpg', cv2.cvtColor(a, cv2.COLOR_RGBA2BGR))
    elif cmd == 'render':
        part, n = int(sys.argv[2]), int(sys.argv[3])
        for k in range(part, len(SHOTS), n): render(k)
