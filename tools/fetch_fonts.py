import os, subprocess, tarfile, glob, sys
from fontTools.ttLib import TTFont
want = {'bebas-neue': ['latin-400-normal'], 'caveat': ['latin-500-normal', 'latin-700-normal'],
        'fredoka': ['latin-500-normal', 'latin-700-normal'], 'jetbrains-mono': ['latin-500-normal', 'latin-700-normal'],
        'oswald': ['latin-500-normal', 'latin-700-normal'],
        'playfair-display': ['latin-400-italic', 'latin-700-normal', 'latin-900-normal'],
        'special-elite': ['latin-400-normal']}
out = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/.fonts'); os.makedirs(out, exist_ok=True)
tmp = '/tmp/fontsrc'; os.makedirs(tmp, exist_ok=True)
for pkg, files in want.items():
    tgz = subprocess.run(['npm', 'pack', f'@fontsource/{pkg}', '--silent'], cwd=tmp, capture_output=True, text=True).stdout.strip().splitlines()[-1]
    d = os.path.join(tmp, pkg); os.makedirs(d, exist_ok=True)
    tarfile.open(os.path.join(tmp, tgz)).extractall(d, filter="data")
    for f in files:
        src = os.path.join(d, 'package', 'files', f'{pkg}-{f}.woff')
        ft = TTFont(src); ft.flavor = None; ft.save(os.path.join(out, f'{pkg}-{f}.ttf'))
subprocess.run(['fc-cache', '-f', out])
print('fonts ready:', len(os.listdir(out)))

