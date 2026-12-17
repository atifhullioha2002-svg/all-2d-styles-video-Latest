"""Original music beds synthesised from scratch (no samples, no copyright claims)."""
import numpy as np

SR = 44100

MOODS = {
    # chord roots (MIDI) + chord quality, tempo of the pulse, brightness
    'calm':   dict(chords=[(48, 'maj7'), (45, 'm7'), (41, 'maj7'), (43, 'sus')], bar=4.0, pulse=0.0, bright=0.35),
    'tense':  dict(chords=[(45, 'm'), (45, 'm'), (41, 'maj'), (40, 'm')], bar=4.0, pulse=0.5, bright=0.25),
    'bright': dict(chords=[(48, 'maj'), (43, 'maj'), (45, 'm7'), (41, 'maj7')], bar=3.2, pulse=0.4, bright=0.6),
    'epic':   dict(chords=[(38, 'm'), (34, 'maj'), (41, 'maj'), (36, 'maj')], bar=4.0, pulse=0.75, bright=0.4),
}
QUAL = {'maj': [0, 4, 7, 12], 'm': [0, 3, 7, 12], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], 'sus': [0, 5, 7, 12]}


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def _pad(freq, n, bright, rnd):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, amp in ((1, 1.0), (2, 0.45 * bright), (3, 0.25 * bright), (4, 0.12 * bright)):
        for det in (-0.12, 0.0, 0.11):  # chorus detune (Hz)
            ph = rnd.random() * 6.28
            out += amp * np.sin(2 * np.pi * (freq * k + det) * t + ph)
    return out / 6


def _env(n, attack, release):
    e = np.ones(n)
    a, r = min(int(attack * SR), n // 2), min(int(release * SR), n // 2)
    e[:a] = np.linspace(0, 1, a) ** 2
    e[n - r:] *= np.linspace(1, 0, r) ** 2
    return e


def _reverb(x, seconds=2.4, mix=0.35, seed=1):
    rnd = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rnd.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir[0] = 0
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    y /= (np.abs(y).max() + 1e-9)
    return (1 - mix) * x / (np.abs(x).max() + 1e-9) + mix * y


def make_bed(seconds, mood='calm', seed=7):
    m = MOODS.get(mood, MOODS['calm'])
    rnd = np.random.default_rng(seed)
    total = int((seconds + 2) * SR)
    out = np.zeros(total)
    bar = m['bar']
    bn = int(bar * SR)
    i = 0
    pos = 0
    while pos < total:
        root, q = m['chords'][i % len(m['chords'])]
        n = min(bn + int(1.2 * SR), total - pos)
        seg = np.zeros(n)
        for iv in QUAL[q]:
            seg += _pad(midi(root + 12 + iv), n, m['bright'], rnd)
        seg += 0.6 * _pad(midi(root), n, 0.1, rnd)  # bass
        seg *= _env(n, 1.2, 1.4)
        if m['pulse']:
            # soft plucked arpeggio
            notes = [root + 24 + iv for iv in QUAL[q]]
            step = bar / 8
            for s in range(8):
                st = int(s * step * SR)
                ln = int(min(step * 2.5, 1.2) * SR)
                if st + ln > n:
                    break
                tt = np.arange(ln) / SR
                f = midi(notes[(s * 2) % len(notes)])
                pl = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5) * m['pulse'] * 0.5
                seg[st:st + ln] += pl
        out[pos:pos + n] += seg
        pos += bn
        i += 1
    # gentle low-pass (one-pole) for warmth
    cutoff = 1200 + 2500 * m['bright']
    spec = np.fft.rfft(out)
    f = np.fft.rfftfreq(len(out), 1 / SR)
    spec *= 1 / np.sqrt(1 + (f / cutoff) ** 4)
    y = np.fft.irfft(spec, len(out))
    y = _reverb(y, mix=0.4, seed=seed)
    y = y[:int(seconds * SR)]
    fade = int(3 * SR)
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    y = y / (np.abs(y).max() + 1e-9) * 0.7
    return np.stack([y, np.roll(y, 300)], axis=1).astype(np.float32)  # tiny stereo width

