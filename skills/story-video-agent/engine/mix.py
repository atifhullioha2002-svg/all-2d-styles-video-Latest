import numpy as np, soundfile as sf, scipy.signal as ss, os
PROJ = os.environ.get('VID_PROJECT', os.path.expanduser('~/vid/project'))
from render import SHOTS, SPLIT, CARD, TOTAL
SR = 48000
vo, sr = sf.read(PROJ + '/vo_tight.wav', dtype='float32')
if vo.ndim > 1: vo = vo.mean(1)
vo = ss.resample_poly(vo, SR, sr).astype('float32')
i = int(SPLIT * SR)
vo = np.concatenate([vo[:i], np.zeros(int(CARD * SR), 'float32'), vo[i:]])
N = int((TOTAL + 1.5) * SR)
vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
t = np.arange(N) / SR
rng = np.random.default_rng(1)

# ---- music bed: soft pad + pluck arpeggio, A minor, 84 bpm ----
def note_hz(m): return 440 * 2 ** ((m - 69) / 12)
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
beat = 60 / 84; bar = beat * 4
mus = np.zeros(N, 'float32')
for k in range(int(TOTAL / bar) + 2):
    ch = chords[k % 4]; s0 = int(k * bar * SR); L = int(bar * SR)
    if s0 >= N: break
    tt = np.arange(min(L, N - s0)) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, (bar - tt) / 0.6)
    pad = sum(np.sin(2 * np.pi * note_hz(m) * tt) + 0.3 * np.sin(2 * np.pi * note_hz(m) * 2.003 * tt) for m in ch)
    mus[s0:s0 + len(tt)] += (0.05 * env * pad).astype('float32')
    bass = np.sin(2 * np.pi * note_hz(ch[0] - 12) * tt) * np.exp(-tt * 1.2)
    mus[s0:s0 + len(tt)] += (0.09 * bass).astype('float32')
    for j in range(8):
        p0 = s0 + int(j * beat / 2 * SR); pl = int(0.5 * SR)
        if p0 + pl >= N: break
        pt = np.arange(pl) / SR; m = ch[[0, 1, 2, 1][j % 4]] + 12
        mus[p0:p0 + pl] += (0.045 * np.sin(2 * np.pi * note_hz(m) * pt) * np.exp(-pt * 7)).astype('float32')
# duck under speech
env = np.abs(vo); win = int(0.25 * SR)
env = np.convolve(env, np.ones(win) / win, 'same'); env = env / (env.max() + 1e-9)
duck = 1 - 0.55 * np.clip(env * 6, 0, 1)
duck = np.convolve(duck, np.ones(win) / win, 'same')
mus *= duck.astype('float32')

# ---- sfx ----
sfx = np.zeros(N, 'float32')
def add(x, at, g):
    s = int(at * SR)
    if s < 0 or s >= N: return
    e = min(N, s + len(x)); sfx[s:e] += g * x[:e - s]
def whoosh():
    L = int(0.4 * SR); n = rng.standard_normal(L).astype('float32')
    b, a = ss.butter(2, [600 / (SR / 2), 4000 / (SR / 2)], 'band'); n = ss.lfilter(b, a, n)
    e = np.sin(np.linspace(0, np.pi, L)) ** 2; return (n * e / np.abs(n).max()).astype('float32')
def popsnd():
    L = int(0.12 * SR); tt = np.arange(L) / SR
    return (np.sin(2 * np.pi * (900 - 4000 * tt) * tt) * np.exp(-tt * 40)).astype('float32')
def thud():
    L = int(0.5 * SR); tt = np.arange(L) / SR
    return (np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 9) + 0.3 * rng.standard_normal(L) * np.exp(-tt * 40)).astype('float32')
def boom():
    L = int(1.6 * SR); tt = np.arange(L) / SR
    return (np.sin(2 * np.pi * 45 * tt) * np.exp(-tt * 2.5)).astype('float32')
W_, P_, T_, B_ = whoosh(), popsnd(), thud(), boom()
STAMP = {'s_meterfull', 's_letter', 's_bigcheck', 's_seal', 's_sealisb'}
for sh in SHOTS:
    d = sh['end'] - sh['start']; nm = sh['fn'].__name__
    if sh['card']:
        add(B_, sh['start'], 0.35)
        a, b = int(sh['start'] * SR), int(sh['end'] * SR)
        fade = np.ones(b - a, 'float32'); mus[a:b] *= 0.0
    else:
        add(W_, sh['start'] - 0.12, 0.16)
        add(P_, sh['start'] + 0.3, 0.12)
        if nm in STAMP: add(T_, sh['start'] + (0.2 if nm in ('s_seal', 's_sealisb') else d * 0.55), 0.35)
# music fade in/out
mus[:SR] *= np.linspace(0, 1, SR); fo = int(2.5 * SR); mus[-fo:] *= np.linspace(1, 0, fo)

mix = vo * 1.0 + mus * 0.55 + sfx
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
sf.write(PROJ + '/mix_raw.wav', mix, SR)
print('ok', N / SR)
