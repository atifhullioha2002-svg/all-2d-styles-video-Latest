# usage: python3 tighten_vo.py vo.wav vo_tight.wav [cap_seconds=0.34]  -> caps every pause, removes only silence
import sys, re, subprocess, numpy as np, soundfile as sf
src, dst = sys.argv[1], sys.argv[2]; CAP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.34
x, sr = sf.read(src, dtype='float32')
out = subprocess.run(['ffmpeg', '-i', src, '-af', 'silencedetect=n=-40dB:d=0.25', '-f', 'null', '-'], capture_output=True, text=True).stderr
st = [float(v) for v in re.findall(r'silence_start: ([\d.]+)', out)]; en = [float(v) for v in re.findall(r'silence_end: ([\d.]+)', out)]
pieces, pos = [], 0
for a, b in zip(st, en):
    if b - a <= CAP: continue
    pieces.append(x[int(pos * sr):int((a + CAP / 2) * sr)]); pos = b - CAP / 2
pieces.append(x[int(pos * sr):]); y = np.concatenate(pieces)
sf.write(dst, y, sr); print(f'{len(x) / sr:.1f}s -> {len(y) / sr:.1f}s')
