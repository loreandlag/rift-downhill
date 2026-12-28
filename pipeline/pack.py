"""Makes the built game light enough for the web: only dist/ changes, the files of the project stay as they are.
The pictures of ground, things and riders become AVIF: relief with full colour in every point, colours with half. Data is zipped before by pack.mjs. What was packed once is kept in build/pack. Runs at the end of npm run build."""
import os, shutil, sys, re; from concurrent.futures import ThreadPoolExecutor; from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D, C = f'{R}/dist/assets', f'{R}/build/pack'; MAX = 25 * 1024 * 1024; Q, QC = 78, 72; os.makedirs(C, exist_ok=True)
FLAT, TINT = re.compile(r'(_n|/wear|/surface)\.webp$'), re.compile(r'(ground|object)/\d+_c\.webp$|/s/plants/atlas_c\.webp$')   # the same rule as in src/core/assets.ts
def one(p):
    n = os.path.relpath(p, D); s = os.stat(f'{R}/public/assets/{n}'); t = bool(TINT.search(p)); out = p[:-5] + '.avif'; q = QC if t else Q; keep = f'{C}/{n.replace("/", "_")}.{s.st_size}.{int(s.st_mtime)}.{q}'
    if not os.path.exists(keep):
        for f in os.listdir(C):
            if f.startswith(n.replace('/', '_') + '.'): os.remove(f'{C}/{f}')
        Image.open(p).save(keep + '~', format='AVIF', quality=q, subsampling='4:2:0' if t else '4:4:4', speed=6, max_threads=2)
        os.replace(keep + '~', keep)
    shutil.copyfile(keep, out); os.remove(p); return s.st_size, os.path.getsize(out)
L = [os.path.join(d, f) for d, _, F in os.walk(D) for f in F]; L = sorted((p for p in L if FLAT.search(p) or TINT.search(p)), key=lambda p: '/s/' not in p)
with ThreadPoolExecutor(3) as e: done = list(e.map(one, L))
A = [(os.path.getsize(os.path.join(d, f)), os.path.join(d, f)) for d, _, F in os.walk(f'{R}/dist') for f in F]; big = [p for s, p in A if s > MAX]
print(f'pictures: {len(L)} files, {sum(a for a, _ in done) / 1e6:.0f} -> {sum(b for _, b in done) / 1e6:.0f} MB; whole game {sum(s for s, _ in A) / 1e6:.0f} MB in {len(A)} files, the biggest {max(A)[0] / 1e6:.1f} MB')
if big: print('too big for Cloudflare (25 MiB):', big); sys.exit(1)
