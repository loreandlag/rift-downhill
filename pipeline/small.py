"""The light edition of the pictures and data (public/assets/s): all a phone ever gets, and what a computer starts with until the full ones have arrived; and the ground at twice that (public/assets/m) for phones set to High or Ultra. python3 pipeline/small.py after anything in public/assets has changed."""
import array, json, math, os, sys; from concurrent.futures import ThreadPoolExecutor; from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/public/assets'; O = R + '/s'
def fresh(a, b): return os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(a)
def pic(n, w, to='s'):
    a, b = f'{R}/{n}', f'{R}/{to}/{n}'; os.makedirs(os.path.dirname(b), exist_ok=True)
    if fresh(a, b): return
    im = Image.open(a); im = Image.merge(im.mode, [c.resize((w, im.height * w // im.width), Image.BOX) for c in im.split()])   # one by one: the fourth is data, not a veil
    im.save(b, 'WEBP', lossless=True, exact=True, method=2)
def sky(n):   # half as wide and high; 9 bits a colour and 5 of a common exponent
    a, b = f'{R}/{n}', f'{O}/{n}'; os.makedirs(os.path.dirname(b), exist_ok=True)
    if fresh(a, b): return
    p = array.array('I', open(a, 'rb').read()); w = 4096; h = len(p) // w; o = array.array('I', bytes(len(p))); E = [2.0 ** (e - 24) for e in range(32)]; k = 0
    for y in range(0, h, 2):
        r0, r1 = p[y * w:(y + 1) * w], p[(y + 1) * w:(y + 2) * w]
        for x in range(0, w, 2):
            r = g = c = 0.0
            for v in (r0[x], r0[x + 1], r1[x], r1[x + 1]): e = E[v >> 27]; r += (v & 511) * e; g += (v >> 9 & 511) * e; c += (v >> 18 & 511) * e
            r *= .25; g *= .25; c *= .25; m = max(r, g, c, 1e-9); e = max(-16, math.floor(math.log2(m))) + 16; s = 2.0 ** (24 - e)
            if int(m * s + .5) == 512: e += 1; s *= .5
            o[k] = int(r * s + .5) | int(g * s + .5) << 9 | int(c * s + .5) << 18 | e << 27; k += 1
    open(b, 'wb').write(o.tobytes())
def lods(n, take, st):   # only the lighter shapes; `take`: which of the old ones stand in for each place
    a, b = f'{R}/{n}', f'{O}/{n}'; os.makedirs(os.path.dirname(b), exist_ok=True)
    if fresh(a + '.bin', b + '.bin'): return
    J, B = json.load(open(a + '.json')), open(a + '.bin', 'rb').read(); out = bytearray()
    for box in J.get('figs', [J]):
        L, new = box['lods'], {}
        for k in sorted(set(take)): m = dict(L[k]); q = len(out); out += B[m['v']:m['v'] + m['nv'] * st]; m['v'], i = q, len(out); out += B[m['i']:m['i'] + m['ni'] * 4]; m['i'] = i; new[k] = m
        box['lods'] = [new[k] for k in take]
    json.dump(J, open(b + '.json', 'w'), separators=(',', ':')); open(b + '.bin', 'wb').write(out)
jobs = [(pic, (f'{d}/{f}', w)) for d, w in (('ground', 512), ('object', 512)) for f in sorted(os.listdir(f'{R}/{d}')) if f.endswith('.webp')] + [(pic, (f'ground/{f}', 1024, 'm')) for f in sorted(os.listdir(f'{R}/ground')) if f.endswith('.webp')] + [(pic, ('plants/atlas_c.webp', 1280)), (pic, ('plants/atlas_n.webp', 1280)), (pic, ('rider/surface.webp', 1024)), (lods, ('rider/rider', [1, 1, 2], 36)), (lods, ('crowd/crowd', [1, 1, 2, 3], 36))] + [(sky, (f'sky/{f}',)) for f in os.listdir(f'{R}/sky') if f.endswith('.bin')]
with ThreadPoolExecutor(4) as e: list(e.map(lambda j: j[0](*j[1]), jobs))
print(f'{len(jobs)} files, {sum(os.path.getsize(os.path.join(d, f)) for d, _, F in os.walk(O) for f in F) / 1e6:.0f} MB')
