"""The trees of the three mountains, modelled again: spruces built bough by bough (a flat bough and the curtain of twigs that hangs from it), junipers, dead trunks, ferns.
They take the places of kinds that no mountain uses (0 juniper, 3 fern, 6 dead trunk) and of the old spruces (7 grown, 8 young) in public/assets/plants; the others stay as they are.
blender -b --factory-startup --python trees.py [-- mesh]   (mesh: leaves the picture of the twigs as it is)
Vertex: position f32x3, normal oct i16x2, (layer, light, sway, tint) u8x4, uv f32x2. Layer < 128 bark; 128 + cell leaves; 192 + cell needles."""
import bpy, numpy as np, json, os, sys, subprocess
H = os.path.dirname(os.path.abspath(__file__)); OUT = f'{H}/../public/assets/plants'; B = f'{H}/../build'; nm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
DT = np.dtype([('p', '<f4', 3), ('n', '<i2', 2), ('a', 'u1', 4), ('uv', '<f4', 2)]); Z = np.array([0, 0, 1.])
def oct16(n): q = n / np.abs(n).sum(1, keepdims=True); x, y = q[:, 0].copy(), q[:, 1].copy(); b = q[:, 2] < 0; sg = lambda v: np.where(v >= 0, 1., -1.); x[b], y[b] = (1 - np.abs(q[b, 1])) * sg(q[b, 0]), (1 - np.abs(q[b, 0])) * sg(q[b, 1]); return np.round(np.stack([x, y], 1) * 32767)
uv_ = lambda cell, x, y: ((cell % 5 + x) / 5, (cell // 5 + 1 - y) / 3)
class T:
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.v, s.n, s.t, s.a, s.uv, s.c = [], [], [], [], [], 0
    def add(s, v, n, t, a, uv): v = np.asarray(v, float); s.v.append(v); s.n.append(nm(np.asarray(n, float))); s.t.append(np.asarray(t) + s.c); s.a.append(np.broadcast_to(np.asarray(a, float), (len(v), 4)).copy()); s.uv.append(np.asarray(uv, float)); s.c += len(v)
    def limb(s, p, rr, k, sway=0., tint=.5, light=200, bump=0.):
        """A round limb along the points p with the radii rr."""
        p = np.asarray(p, float); m = len(p); rr = np.broadcast_to(np.asarray(rr, float), (m,)) if np.ndim(rr) == 0 else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(rr)), rr); d = nm(np.gradient(p, axis=0)); u = nm(np.cross(d, [.31, .17, .93] if abs(d[0][2]) < .8 else [.93, .17, .31])); w = np.cross(d, u); a = np.linspace(0, 2 * np.pi, k + 1); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); o = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]
        q = 1 + bump * (s.r.normal(0, 1, (m, k + 1))); q[:, -1] = q[:, 0]; v = p[:, None] + o * (rr[:, None] * q)[..., None]; i, j = np.meshgrid(np.arange(m - 1), np.arange(k), indexing='ij'); q = (i * (k + 1) + j).ravel(); per = max(1, round(2 * np.pi * rr[0] / .7)); uv = np.stack([np.broadcast_to(a / (2 * np.pi) * per, (m, k + 1)), np.broadcast_to(l[:, None] / 1.2, (m, k + 1))], 2)
        A = np.zeros((m, k + 1, 4)); A[..., 0] = 6; A[..., 1] = light; A[..., 2] = np.clip(sway * 255 * np.linspace(0, 1, m)[:, None] + p[:, 2:3] * 1.5, 0, 255); A[..., 3] = tint * 255; s.add(v.reshape(-1, 3), o.reshape(-1, 3), np.concatenate([np.stack([q, q + 1, q + k + 2], 1), np.stack([q, q + k + 2, q + k + 1], 1)]), A.reshape(-1, 4), uv.reshape(-1, 2))
    def strip(s, P, side, w, cell, base, light, nrm, tint, x0=0., x1=1., mid=None, sway=(.25, .8)):
        """A picture along the points P, `side` wide to both hands (or, with mid, folded along its middle: how far the edges hang)."""
        m = len(P); V, N, U, A, F = [], [], [], [], []; X = (x0, (x0 + x1) / 2, x1) if mid is not None else (x0, x1); k = len(X)
        for i in range(m):
            t = i / (m - 1)
            for x in X: e = (x - (x0 + x1) / 2) / (x1 - x0) * 2 if x0 == 0 and x1 == 1 else x; V.append(P[i] + side[i] * w[i] * e + (Z * -mid * w[i] * abs(e) if mid is not None else 0)); N.append(nrm[i] + side[i] * .30 * e); U.append(uv_(cell, .003 + x * .994, .003 + t * .994)); A.append((base + cell, 255 * np.clip(light(t, abs(e)), .03, 1), 255 * (sway[0] + (sway[1] - sway[0]) * t), tint * 255))
        for i in range(m - 1):
            for j in range(k - 1): a = i * k + j; F += [(a, a + 1, a + k + 1), (a, a + k + 1, a + k)]
        s.add(V, N, F, A, U)
    def out(s): return [np.concatenate(x) for x in (s.v, s.n, s.t, s.a, s.uv)]
def spruce(seed, K, old):
    """Whorls of boughs, each its own length and fall: long ones low down that droop and lift their ends, short ones on top that point up; gaps where one broke off."""
    s = T(seed); r = s.r; h = r.uniform(18, 23) if old else r.uniform(4.4, 6.6); odd = seed % 2; R = h * ((.150, .185)[odd] if old else .24); z0 = h * ((.09, .20)[odd] if old else .03); lean = r.normal(0, .012, 2); tr = np.array([[lean[0] * z + .05 * np.sin(z * .4 + seed), lean[1] * z, z] for z in np.linspace(-.3, h, 14 if K else 6)]); at = lambda z: np.array([np.interp(z, tr[:, 2], tr[:, 0]), np.interp(z, tr[:, 2], tr[:, 1]), z])
    s.limb(tr, [h * .0175, h * .013, h * .010, h * .006, .012], (9 if K else 5) if old else 4, 0, .32, 150, .05 if K else 0)
    if old:   # dead stubs and thin dry branches where no light comes
        for _ in range(16 if K else 5): a = r.uniform(0, 6.283); z = r.uniform(h * .05, z0 + h * .10); o = np.array([np.cos(a), np.sin(a), -.18]); s.limb([at(z), at(z) + o * .5, at(z) + o * r.uniform(.8, 1.9) - Z * .12], [.030, .016, .006], 3, .1, .55, 120)
    z, w, lop = z0, 0, r.uniform(0, 6.283)
    while z < h * .972:
        t = (z - z0) / (h - z0); L0 = R * ((1 - t) ** .88 * (.80 + .20 * min(1., t * 7)) + .035); n = max(4, int(round((6.6 if old else 5.6) * (.70 + .30 * (1 - t))))); n = n if K else max(4, n - 1)
        for k in range(n):
            a = k / n * 6.283 + w * 2.39996 + r.normal(0, .20); l = L0 * r.choice([.62, .85, 1., 1.12], p=[.16, .30, .38, .16]) * r.uniform(.92, 1.08) * (1 + .13 * np.cos(a - lop)); zz = z + r.normal(0, .14) * (1 if old else .4)
            if old and r.random() < .06 and t < .8: continue
            up = .72 * t ** 2.2 - .34 * (1 - t) + r.normal(0, .07) + (.45 if t > .93 else 0); o = np.array([np.cos(a), np.sin(a), 0]); side = np.array([-np.sin(a), np.cos(a), 0]); m = 5 if K else 3; q = np.linspace(0, 1, m); sag = (.30 * (1 - t) + .06) * l; b0 = at(min(zz, h * .985)); P = np.array([b0 + o * l * x + Z * (up * l * x - sag * (x * x * 1.5 - x ** 3 * 1.25)) + side * l * .06 * np.sin(x * 3 + k) for x in q]); G = nm(np.gradient(P, axis=0)); sd = nm(np.cross(G, Z)); upn = np.cross(sd, G); tint = np.clip(r.normal(.45, .24), 0, 1); deep = .50 + .50 * t   # the lower a bough, the less sky it sees
            wd = np.full(m, l * r.uniform(.29, .35) * (1. if K else 1.18)); lit = lambda u, e, q=deep: (.16 + .84 * u ** 1.15) * (.62 + .38 * q) * (.82 + .18 * e)
            s.strip(P, sd, wd, 1, 192, lit, upn * .70 + o * .45 + Z * .10, tint, mid=.34 if K else None)
            hang = l * (.40 if old else .34) * (1.15 - .75 * t) * r.uniform(.75, 1.2)
            if t < .90:
                dn = nm(-Z + o * .10 + sd * r.normal(0, .16)); D = dn * 1.; s.strip(P[1:] if K and l > 1 else P, D, np.full(m, hang), 3, 192, lambda u, e, q=deep: (.12 + .66 * u) * (.60 + .40 * q) * (1.05 - .45 * e), o * .55 + sd * .35 * (1 if k % 2 else -1) + Z * .12, tint, 0., .999)
            if K and old and t < .9: s.limb(P[:4], [.040 * (1.15 - t), .022 * (1.1 - t), .008], 3, .15, .34, 110)
            if K and l > 1.5:   # two side boughs that fill the hand
                for e in (-1, 1): j = 1 + (k + (e > 0)) % 2; d2 = nm(G[j] * .72 + sd[j] * e * .75 - Z * .10); l2 = l * r.uniform(.34, .48); P2 = np.array([P[j] + d2 * l2 * x - Z * .16 * l2 * x * x for x in (0, .5, 1)]); G2 = nm(np.gradient(P2, axis=0)); s2 = nm(np.cross(G2, Z)); s.strip(P2, s2, np.full(3, l2 * .32), 1, 192, lambda u, e_, q=deep, b=q[j]: (.16 + .84 * min(1., b + .5 * u)) * (.62 + .38 * q), np.cross(s2, G2) * .7 + o * .4 + Z * .1, tint)
        z += ((.50 if old else .30) * (.60 + .55 * (1 - t))) * (1 if K else 1.42) * r.uniform(.80, 1.22); w += 1
    top = at(h * .955); g = h * (.075 if old else .13)
    for a in ((0, 1.05, 2.09) if K else (0, 1.57)): sd = np.array([np.cos(a), np.sin(a), 0]); s.strip(np.array([top, top + Z * g * .5, top + Z * g]), np.tile(sd, (3, 1)), np.array([g * .15, g * .12, g * .07]), 1, 192, lambda u, e: .9, np.tile(np.array([-sd[1], sd[0], .6]), (3, 1)), .6)
    return s.out()
def aspen(seed, K):
    """A mountain aspen: a slim pale trunk that goes on into the crown, thin limbs that rise, loose clouds of small leaves with sky between them."""
    s = T(seed); r = s.r; h = r.uniform(9.5, 12.5); tr = np.array([[.22 * np.sin(q * 2.4 + seed), .18 * np.sin(q * 3.1 + 1 + seed), -.3 + h * q] for q in np.linspace(0, .94, 10 if K else 5)]); s.limb(tr, [.17, .135, .105, .07, .025], 9 if K else 5, 0, .94, 215, .03 if K else 0); at = lambda z: np.array([np.interp(z, tr[:, 2], tr[:, 0]), np.interp(z, tr[:, 2], tr[:, 1]), z]); c0 = np.array([0, 0, h * .62]); cr = np.array([h * .235, h * .235, h * .40]); C_ = []
    for k in range(26 if K else 20):
        u = .30 + .66 * (k + .5) / (26 if K else 20); a = k * 2.39996 + r.normal(0, .25); w = np.sin(np.pi * min(1., (u - .22) / .80)) ** .7; l = h * .235 * w * r.uniform(.45, 1.); o = np.array([np.cos(a), np.sin(a), 0]); e = at(h * u) + o * l + Z * l * .35; b = at(max(h * .2, h * u - l * .55)); s.limb([b, (b + e) / 2 - Z * l * .06, e], [.045 * (1.15 - u) + .008, .022, .006], 4 if K else 3, .2, .9, 190); C_.append((e, h * r.uniform(.065, .095)))
        if K: C_.append(((b * .42 + e * .58) + r.normal(0, .12, 3), h * r.uniform(.05, .075)))
    C_.append((tr[-1], h * .07))
    for p, rc in C_:
        hue = r.random(); n = 9 if K else 5
        for k in range(n):
            z = 1 - 2 * (k + .5) / n; b = k * 2.39996 + r.uniform(-.5, .5); q = np.sqrt(max(0, 1 - z * z)); u = np.array([q * np.cos(b), q * np.sin(b), z]); d = nm(u * .5 + r.normal(0, .55, 3) + Z * .12); g = rc * r.uniform(1.05, 1.5) * (1 if K else 1.55); o_ = p + u * rc * .45 - d * g * .4; sd = nm(np.cross(d, u + r.normal(0, .35, 3))); P = np.array([o_, o_ + d * g * .5 + u * g * .06, o_ + d * g]); Q = np.linalg.norm((P[1] - c0) / cr); s.strip(P if K else P[::2], np.tile(sd, (3 if K else 2, 1)), np.full(3, g * .52), (2, 11, 2)[k % 3], 128, lambda t, e, Q=Q, z=z: (.40 + .60 * min(1., Q) ** 1.4) * (.68 + .32 * t) * (.84 + .16 * z), nm(u * .6 + (P[1] - c0) / cr * .6)[None].repeat(3, 0), np.clip(hue * .7 + r.random() * .3, 0, 1), sway=(.35, .9))
    return s.out()
def juniper(seed, K):
    """Utah juniper: a short twisted trunk that divides near the ground, half of it grey and dead, thick clumps of scales at its ends."""
    s = T(seed); r = s.r; h = r.uniform(4.2, 5.4); tips = []; m = 4 if seed % 2 else 5
    for k in range(m):
        a = k / m * 6.283 + r.normal(0, .3); o = np.array([np.cos(a), np.sin(a), 0]); l = h * r.uniform(.62, .86); q = np.linspace(0, 1, 7 if K else 4); P = np.array([o * (.10 + l * .50 * x ** 1.15) + Z * (-.2 + l * x * (.92 - .10 * x)) + np.array([np.sin(x * 5 + k), np.cos(x * 4.4 + k * 2), 0]) * .13 * l * x for x in q]); s.limb(P, [.21, .15, .10, .045], 8 if K else 4, .1, .97 if k == 1 else .72, 190, .09 if K else 0); tips.append((P[-1], k == 1)); tips.append((P[int(len(P) * .62)], False))
        for _ in range(3): j = r.integers(len(P) // 2, len(P)); d = nm(o * r.uniform(.2, 1) + np.array([*r.normal(0, .7, 2), r.uniform(.1, .7)])); e = P[j] + d * h * r.uniform(.16, .27); s.limb([P[j], (P[j] + e) / 2 + Z * .06, e], [.055, .035, .014], 4 if K else 3, .2, .8, 170); tips.append((e, k == 1 and r.random() < .6))
    c0 = np.array([0, 0, h * .60]); cr = np.array([h * .52, h * .52, h * .46])
    for p, dead in tips:
        if dead: [s.limb([p, p + nm(r.normal(size=3) + Z * .6) * r.uniform(.4, .9)], [.018, .004], 3, .3, .97, 210) for _ in range(5 if K else 2)]; continue
        rc = h * r.uniform(.15, .205); tint = r.random(); n = 13 if K else 6
        for k in range(n):
            z = 1 - 1.7 * (k + .5) / n; b = k * 2.39996 + r.uniform(-.4, .4); q = np.sqrt(max(0, 1 - z * z)); u = np.array([q * np.cos(b), q * np.sin(b), z]); d = nm(u * .8 + Z * .45 + r.normal(0, .3, 3)); g = rc * r.uniform(1.25, 1.7) * (1 if K else 1.45); o_ = p + u * rc * .30 - d * g * .25; sd = nm(np.cross(d, u + r.normal(0, .3, 3))); P = np.array([o_, o_ + d * g * .5 + u * g * .05, o_ + d * g]); Q = np.linalg.norm((P[1] - c0) / cr); s.strip(P if K else P[::2], np.tile(sd, (3 if K else 2, 1)), np.full(3, g * .55), 0, 128, lambda t, e, Q=Q, z=z: (.30 + .70 * min(1., Q) ** 1.5) * (.52 + .48 * t) * (.80 + .20 * z), nm(u * .7 + (P[1] - c0) / cr * .5)[None].repeat(3, 0), np.clip(tint * .7 + r.random() * .3, 0, 1))
    return s.out()
def snag(seed, K):
    """A dead spruce, bleached by the weather: broken top, branches of all lengths, split wood."""
    s = T(seed); r = s.r; h = (13.5, 8.)[seed % 2] * r.uniform(.9, 1.1); m = 12 if K else 5; q = np.linspace(0, 1, m); P = np.array([[.25 * np.sin(x * 2.2 + seed), .16 * np.sin(x * 3 + 1), -.3 + h * x] for x in q]); s.limb(P, [.34, .22, .19, .15, .10, .055], 10 if K else 5, 0, .96, 210, .07 if K else 0)
    for a in (.3, 2.2, 4.4) if K else (): s.limb([P[-2] + [np.cos(a) * .05, np.sin(a) * .05, 0], P[-1] + [np.cos(a) * .07, np.sin(a) * .07, r.uniform(.25, .9)]], [.045, .004], 3, 0, .99, 230)
    for k in range(34 if K else 13):
        x = .16 + .80 * r.random(); b = np.array([np.interp(x, q, P[:, 0]), np.interp(x, q, P[:, 1]), np.interp(x, q, P[:, 2])]); a = k * 2.39996 + r.normal(0, .3); o = np.array([np.cos(a), np.sin(a), r.uniform(-.35, .10)]); l = (1.05 - x) * h * .20 * r.uniform(.25, 1.25); e = b + o * l + Z * .14 * l; s.limb([b, b + o * l * .5 - Z * .06 * l, e], [.050 * (1.1 - x) + .012, .024, .007], 4 if K else 3, .12, .97, 200)
        if K and l > .7: [s.limb([b + (e - b) * f, b + (e - b) * f + nm(o + np.array([*r.normal(0, .8, 2), r.normal(0, .4)])) * l * .32], [.014, .003], 3, .2, .97, 200) for f in (.5, .75)]
    return s.out()
def fern(seed, K):
    s = T(seed); r = s.r; n = (15, 11)[seed % 2] if K else 7
    for k in range(n):
        a = k * 2.39996 + r.normal(0, .2); el = (.45 + .75 * (k / n)) if n > 7 else r.uniform(.5, 1.1); o = np.array([np.cos(a), np.sin(a), 0]); l = r.uniform(.70, 1.10) * (1 if K else 1.15); m = 5 if K else 3; q = np.linspace(0, 1, m); P = np.array([o * (.04 + l * np.cos(el * .8) * x) + Z * (-.04 + l * (np.sin(el) * x * 1.45 - .55 * x * x)) for x in q]); G = nm(np.gradient(P, axis=0)); sd = nm(np.cross(G, Z)); s.strip(P, sd, np.full(m, l * .23), 13, 128, lambda t, e: .28 + .72 * t ** .7, np.cross(sd, G) * .8 + Z * .4, r.random(), mid=.16 if K else None, sway=(.05, .8))
    return s.out()
MAKE = {0: juniper, 2: aspen, 3: fern, 6: snag, 7: lambda q, K: spruce(q, K, True), 8: lambda q, K: spruce(q, K, False)}
src = f'{B}/plants_first'; os.makedirs(src, exist_ok=True)
for f in ('plants.bin', 'plants.json', 'atlas_c.webp', 'atlas_n.webp'): os.path.exists(f'{src}/{f}') or subprocess.run(['cp', f'{OUT}/{f}', f'{src}/{f}'], check=True)   # what came before is kept: the other kinds are taken from there
data, meta = open(f'{src}/plants.bin', 'rb').read(), json.load(open(f'{src}/plants.json')); blob = b''
for m in meta:
    if m['kind'] in MAKE:
        v, n, t, a, uv = MAKE[m['kind']](10 * m['kind'] + m['var'], m['lod'] == 0); d = np.zeros(len(v), DT); d['p'] = v; d['n'] = oct16(n); d['a'] = np.clip(a, 0, 255).round(); d['uv'] = uv; leaf = d['a'][t[:, 0], 0] >= 128; t = t[np.argsort(leaf, kind='stable')]; vb, ib = d.tobytes(), t.astype('<u4').tobytes(); m.update(nv=len(v), ni=len(t) * 3, wood=int((~leaf).sum()) * 3, h=float(v[:, 2].max()), r=float(np.hypot(v[:, 0], v[:, 1]).max())); print('kind', m['kind'], 'var', m['var'], 'lod', m['lod'], 'faces', len(t), 'h', round(m['h'], 1), 'r', round(m['r'], 1))
    else: vb, ib = data[m['v']:m['v'] + m['nv'] * 28], data[m['i']:m['i'] + m['ni'] * 4]
    m['v'] = len(blob); m['i'] = len(blob) + len(vb); blob += vb + ib
open(f'{OUT}/plants.bin', 'wb').write(blob); json.dump(meta, open(f'{OUT}/plants.json', 'w'))
def pic(f):
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; w, h = im.size; o = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(o); return o.reshape(h, w, 4)[::-1].copy()
def spread(rgb, al):
    """Colour runs on beyond the needles, so that no dark seam appears: means of ever wider squares fill what is empty."""
    lv = [(rgb * al[..., None], al)]
    while lv[-1][1].shape[0] > 1: c, a = lv[-1]; f = lambda q: (q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4; lv.append((f(c), f(a)))
    o = lv[-1][0] / max(float(lv[-1][1].max()), 1e-6)
    for c, a in lv[-2::-1]: o = o.repeat(2, 0).repeat(2, 1); k = np.clip(a * 1.0, 0, 1)[..., None]; o = np.where(k > 0, c / np.maximum(a, 1e-6)[..., None] * k + o * (1 - k), o)
    return o
if 'mesh' not in sys.argv:
    C, N = pic(f'{src}/atlas_c.webp'), pic(f'{src}/atlas_n.webp')
    for cell in (0, 1, 3, 13):
        c, n = pic(f'{B}/twig_{cell}_c.png'), pic(f'{B}/twig_{cell}_n.png'); al = c[..., 3]; y, x = cell // 5 * 1024, cell % 5 * 1024; hard = np.clip((al - .5) * 4, 0, 1); C[y:y+1024, x:x+1024, :3] = np.clip(spread(c[..., :3], hard), 0, 1) ** (1 / 2.2); C[y:y+1024, x:x+1024, 3] = al; N[y:y+1024, x:x+1024, :3] = spread(n[..., :3], hard); print('cell', cell, 'cover', round(float((al > .5).mean()), 2))
    jobs = []
    for k, im in (('c', C), ('n', N)):
        o = bpy.data.images.new(k, im.shape[1], im.shape[0], alpha=True); o.colorspace_settings.name = 'Non-Color'; o.alpha_mode = 'CHANNEL_PACKED'; o.pixels.foreach_set(im[::-1].ravel()); o.filepath_raw = f'{B}/atlas_{k}.png'; o.file_format = 'PNG'; o.save(); jobs.append(subprocess.Popen(['cwebp', '-quiet', '-exact', '-m', '3', '-q', '92', '-alpha_q', '95', f'{B}/atlas_{k}.png', '-o', f'{OUT}/atlas_{k}.webp']))
    [j.wait() for j in jobs]
