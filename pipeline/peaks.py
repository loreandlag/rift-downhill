"""Real relief round the Jungfrau (swisstopo, level 11 of the 3D terrain service) -> pipeline/source/peaks.npy: 1024 x 1024 heights, 28 km wide, north up.
Only needed once; the tiles came from https://3d.geo.admin.ch (see CREDITS.md).   python3 pipeline/peaks.py <folder of tiles>   (needs numpy)"""
import sys, math, struct, gzip, numpy as np, os
root = sys.argv[-1]; N = 1024; R = 14000.; lat, lon = 46.608, 7.938; step = 180 / 2**11; cl = math.cos(math.radians(lat)); Z = np.full((N, N), np.nan, 'f4')
for f in os.listdir(root):
    if not f.startswith('tile-'): continue
    x, y = map(int, f[5:].split('-')); b = open(f'{root}/{f}', 'rb').read(); b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
    lo, hi = struct.unpack_from('<ff', b, 24); nv = struct.unpack_from('<I', b, 88)[0]; q = np.frombuffer(b, '<u2', nv * 3, 92).reshape(3, nv).astype('i4'); q = np.cumsum((q >> 1) ^ (-(q & 1)), 1) / 32767
    X = ((-180 + (x + q[0]) * step - lon) * 111320 * cl / R * .5 + .5) * N - .5; Y = ((-90 + (y + q[1]) * step - lat) * 111320 / R * .5 + .5) * N - .5; H = lo + (hi - lo) * q[2]
    off = 92 + nv * 6; size = 2 if nv <= 65536 else 4; off = (off + size - 1) // size * size; nt = struct.unpack_from('<I', b, off)[0]; c = np.frombuffer(b, '<u2' if size == 2 else '<u4', nt * 3, off + 4).astype('i8'); ix = (np.cumsum(c == 0) - (c == 0) - c).reshape(-1, 3)
    for t in ix:
        a, d = X[t], Y[t]; x0, x1, y0, y1 = max(0, math.ceil(a.min())), min(N - 1, math.floor(a.max())), max(0, math.ceil(d.min())), min(N - 1, math.floor(d.max()))
        if x1 < x0 or y1 < y0: continue
        D = (d[1] - d[2]) * (a[0] - a[2]) + (a[2] - a[1]) * (d[0] - d[2])
        if abs(D) < 1e-9: continue
        u, v = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); w0 = ((d[1] - d[2]) * (u - a[2]) + (a[2] - a[1]) * (v - d[2])) / D; w1 = ((d[2] - d[0]) * (u - a[2]) + (a[0] - a[2]) * (v - d[2])) / D; w2 = 1 - w0 - w1; k = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4); Z[v[k], u[k]] = (w0 * H[t[0]] + w1 * H[t[1]] + w2 * H[t[2]])[k]
print('holes', np.isnan(Z).sum(), np.nanmin(Z), np.nanmax(Z)); Z = np.where(np.isnan(Z), np.nanmin(Z), Z); np.save('pipeline/source/peaks.npy', Z.astype('<i2'))
