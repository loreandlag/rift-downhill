"""What people have put up along the trails, and the boulders: tape on stakes, start and finish, signs, spectators, huts, a chair lift -> public/assets/<name>/props.{json,bin}.
    /Applications/Blender.app/Contents/MacOS/Blender -b --python pipeline/props.py -- serra|canyon|crista   (or any Python with numpy)
A corner is 28 bytes: place (3 f32), normal (octahedral, 2 snorm16), layer, light, colour, flags (4 u8), picture (2 f32)."""
import numpy as np, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); NAME = sys.argv[-1]; OUT = f'{HERE}/../public/assets/{NAME}/'; W = json.load(open(OUT + 'world.json')); LAND = W['land']; rng = np.random.default_rng(900 + LAND); U = lambda a=0., b=1.: float(rng.uniform(a, b))
N = W['n']; H = np.fromfile(OUT + 'height.bin', '<u2').reshape(N, N) * ((W['hi'] - W['lo']) / 65535) + W['lo']; T = W['track']; P = np.stack([T['x'], T['y']], 1); HW = np.array(T['hw']); K = np.array(T['k']); M = len(P); TG = np.gradient(P, axis=0); TG /= np.linalg.norm(TG, axis=1)[:, None]; RT = np.stack([TG[:, 1], -TG[:, 0]], 1)
CUTS = [np.stack([c['x'], c['y']], 1) for c in W['cuts']]; CHW = [np.array(c['hw']) for c in W['cuts']]; ALLC = np.concatenate(CUTS) if CUTS else np.zeros((0, 2)); ALLW = np.concatenate(CHW) if CUTS else np.zeros(0)
TREES = np.fromfile(OUT + 'trees.bin', '<f4').reshape(-1, 6)
def ground(x, y):
    u, v = np.clip((x / 1024 + .5) * N - .5, 0, N - 1.001), np.clip((y / 1024 + .5) * N - .5, 0, N - 1.001); i, j = int(u), int(v); f, g = u - i, v - j; return float((H[j, i] * (1-f) + H[j, i+1] * f) * (1-g) + (H[j+1, i] * (1-f) + H[j+1, i+1] * f) * g)
def off(x, y): return float((np.hypot(P[:, 0] - x, P[:, 1] - y) - HW).min())             # metres outside of the trail
def steep(x, y): return float(np.hypot(ground(x + 1, y) - ground(x - 1, y), ground(x, y + 1) - ground(x, y - 1))) / 2
def offc(x, y): return float((np.hypot(ALLC[:, 0] - x, ALLC[:, 1] - y) - ALLW).min()) if len(ALLC) else 99.
norm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
# layers of the pictures; colours
CONC, IRON, PLANK, RUST, BARK, ROCK, WALL, ROOF, STRAW, SIGN, PLAIN, CLOTH = 0, 1, 3, 4, 6, 14, 15, 16, 17, 64, 65, 66
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); GLOW = []
LINE = [np.array(q) for q in W['line']]; ISC, ISW = np.array(W['isl']['c']), np.array(W['isl']['w']); SECT = W['sec']; DECKS = W['decks']; ROOFS = W['roofs']; TZ = np.array(T['z']); inside = lambda i, l, m=0: any(q[0] - m < i < q[1] + m for q in l); DK = [(d['a'], d['b']) for d in DECKS]
clear_ = lambda i, o: min(abs(o - LINE[0][i]), abs(o - LINE[1][i]))   # metres to the nearer of the quick lines
COL = [[.8, .8, .78], [.80, .045, .03], [.95, .62, .04], [.03, .13, .42], [.03, .03, .035], [.35, .36, .38], [.05, .32, .16], [.92, .27, .02], [.55, .4, .22], [.18, .16, .14], [.05, .42, .62], [.74, .06, .28], [.40, .30, .19], [.62, .62, .60], [.86, .84, .78], [.25, .17, .10], [.12, .12, .13], [.02, .30, .34], [.42, .66, .80], [1., .74, .36], [.012, .008, .055], [.045, .72, .54], [.035, .075, .045], [.21, .030, .022], [.62, .05, .03], [.30, .165, .085], [.24, .22, .20]]
WHITE, RED, YEL, BLUE, BLACK, GREY, GREEN, ORANGE, WOOD, DARK, CYAN, PINK, TIMBER, ALU, CREAM, BROWN, COAL, TEAL, ICE, LAMP, LORE, LAG, FIR, OXIDE, BLOOM, LOGS, SLATE = range(27)
class Mesh:
    def __init__(s): s.v, s.n, s.t, s.a, s.uv, s.k = [], [], [], [], [], 0
    def add(s, v, n, t, a, uv): v = np.asarray(v, float); m = len(v); s.v.append(v); s.n.append(np.broadcast_to(np.asarray(n, float), (m, 3))); s.t.append(np.asarray(t, int) + s.k); a = np.asarray(a); s.a.append(np.broadcast_to(a, (m, 4))); s.uv.append(np.asarray(uv, float)); s.k += m
S = Mesh(); solid = []
def quad(p, a, n=None, uv=None, both=False):
    """Four corners round; uv in metres of the picture unless given."""
    p = np.asarray(p, float); m = norm(np.cross(p[1] - p[0], p[3] - p[0])) if n is None else np.asarray(n, float); uv = [[0, 1], [1, 1], [1, 0], [0, 0]] if uv is None else uv; S.add(p, m, [[0, 1, 2], [0, 2, 3]], a, uv)
    if both: S.add(p, -m, [[0, 2, 1], [0, 3, 2]], a, uv)
def box(c, size, a, R=None, scale=1.6, along=0, skip=()):
    """Box round c; R columns = its axes. The picture runs along axis `along`."""
    c = np.asarray(c, float); h = np.asarray(size, float) / 2; R = np.eye(3) if R is None else R
    for ax in range(3):
        for sg in (1, -1):
            if (ax, sg) in skip: continue
            b, d = (ax + 1) % 3, (ax + 2) % 3; e = lambda q, r: c + R[:, ax] * h[ax] * sg + R[:, b] * h[b] * q + R[:, d] * h[d] * r; q = [e(-1, -1), e(1, -1), e(1, 1), e(-1, 1)]; uv = np.array([[-h[b], -h[d]], [h[b], -h[d]], [h[b], h[d]], [-h[b], h[d]]]) / scale + rng.random(2)
            if d == along: uv = uv[:, ::-1]
            if sg < 0: q = q[::-1]; uv = uv[::-1]
            quad(q, a, R[:, ax] * sg, uv)
def yawm(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def axes(d, up=(0, 0, 1)): x = norm(np.asarray(d, float)); u = np.asarray(up, float); u = np.array([1., 0, 0]) if abs(x @ u) > .97 else u; y = norm(np.cross(u, x)); return np.stack([x, y, np.cross(x, y)], 1)
def tubes(pts, r, a, m=8, cap=True, scale=1.):
    """Round bar through points; r one radius or one for each."""
    p = np.asarray(pts, float); k = len(p); r = np.broadcast_to(np.asarray(r, float), (k,)); d = norm(np.gradient(p, axis=0)); up = np.array([0, 0, 1.]) if abs(d[0] @ [0, 0, 1]) < .95 else np.array([1., 0, 0]); q = np.arange(m + 1) / m * 2 * np.pi; V, NN, UV = [], [], []; l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i in range(k): up = up if abs(up @ d[i]) < .98 else np.array([.6, .8, 0.]) if abs(d[i][2]) > .7 else np.array([0, 0, 1.]); e = norm(np.cross(up, d[i])); f = np.cross(d[i], e); n = np.cos(q)[:, None] * e + np.sin(q)[:, None] * f; V.append(p[i] + n * r[i]); NN.append(n); UV.append(np.stack([q / 6.283 * max(1, round(r[i] * 6.28 / scale)), np.full(m + 1, l[i] / scale)], 1))
    t = [[i * (m+1) + j, i * (m+1) + j + 1, (i+1) * (m+1) + j + 1] for i in range(k-1) for j in range(m)] + [[i * (m+1) + j, (i+1) * (m+1) + j + 1, (i+1) * (m+1) + j] for i in range(k-1) for j in range(m)]; S.add(np.concatenate(V), np.concatenate(NN), t, a, np.concatenate(UV))
    if cap:
        for i, s in ((0, -1), (k - 1, 1)): S.add(np.concatenate([V[i][:-1], [p[i]]]), d[i] * s, [[m, j, (j+1) % m][::s] for j in range(m)], a, np.concatenate([np.stack([np.cos(q[:-1]), np.sin(q[:-1])], 1) * r[i] / scale + .5, [[.5, .5]]]))
def stand(x, y, w, d, h, yaw=0., z=None): solid.append([x, y, w / 2, d / 2, yaw, ground(x, y) - .3 if z is None else z, h])
# --- boulders: lumps cut by many planes, half sunk --------------------------------------------------------------------------------
def ico(k):
    f = (1 + 5 ** .5) / 2; v = norm(np.array([[-1, f, 0], [1, f, 0], [-1, -f, 0], [1, -f, 0], [0, -1, f], [0, 1, f], [0, -1, -f], [0, 1, -f], [f, 0, -1], [f, 0, 1], [-f, 0, -1], [-f, 0, 1]], float)); t = np.array([[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]])
    for _ in range(k):
        e = {}; w = list(v); nt = []
        def mid(a, b):
            q = (min(a, b), max(a, b))
            if q not in e: e[q] = len(w); w.append(norm(w[a] + w[b]))
            return e[q]
        for a, b, c in t: x, y, z = mid(a, b), mid(b, c), mid(c, a); nt += [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]
        v, t = np.array(w), np.array(nt)
    return v, t
def boulder(seed, k):
    r = np.random.default_rng(seed); v, t = ico(k); d = norm(r.normal(size=(15, 3))); q = r.uniform(.62, .95, 15); h = np.min(np.where(v @ d.T > .05, q / np.maximum(v @ d.T, .05), 9), 1); h = np.minimum(h, 1.06); f = [r.normal(size=(6, 3)) * s for s in (2.2, 5., 11.)]; ph = r.random(6) * 6.28
    for a, g in zip((.055, .026, .012), f): h = h + a * np.sin(v @ g.T + ph).mean(1) * 2.
    p = v * h[:, None] * [1.18, .92, .78]; n = np.zeros_like(p); c = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); [np.add.at(n, t[:, i], c) for i in range(3)]; return p, norm(n), t, norm(c)
ROCKS = [(boulder(20 + i, 3), boulder(20 + i, 2), boulder(20 + i, 1)) for i in range(7)]; nb = 0
def rock(x, y, s, sink=.28, hard=True):
    global nb
    p, n, t, fn = ROCKS[int(rng.integers(7))][0 if s > .95 else 1 if s > .42 else 2]; R = yawm(U(0, 6.28)) @ axes([1, U(-.25, .25), U(-.25, .25)]); e = 1e-1; gx, gy = (ground(x + .6, y) - ground(x - .6, y)) / 1.2, (ground(x, y + .6) - ground(x, y - .6)) / 1.2; q = p @ R.T * s; z = ground(x, y) - sink * s * .7; v = q + [x, y, z] + np.stack([0 * q[:, 0], 0 * q[:, 0], (q[:, 0] * gx + q[:, 1] * gy) * .5], 1); m = n @ R.T; f = fn @ R.T; ax = np.abs(f).argmax(1); w = v[t]; uv = np.where((ax == 2)[:, None, None], w[:, :, :2], np.where((ax == 0)[:, None, None], w[:, :, 1:], w[:, :, ::2])) / 2.6; l = np.clip(110 + 150 * (v[:, 2] - z) / s, 70, 255).astype(int)[t]   # a corner of its own for each of three sides: the picture is laid on from the side it looks to
    _, i1, i2 = np.unique(t.ravel() * 3 + np.repeat(ax, 3), return_index=True, return_inverse=True); a = np.zeros((len(i1), 4), int); a[:, 0] = ROCK; a[:, 1] = l.ravel()[i1]; S.add(w.reshape(-1, 3)[i1], m[t].reshape(-1, 3)[i1], i2.reshape(-1, 3), a, uv.reshape(-1, 2)[i1]); nb += 1
    if hard and s > .45: solid.append([x, y, s * .80, s * .66, float(np.arctan2(R[1, 0], R[0, 0])), z - .3, s * .62 + .5])
FE = [(f['s'], f['k'], f['a']) for f in W['feats']]; FC = {(f['s'], f['k']): (f.get('c'), f.get('w')) for f in W['feats']}; busy = np.zeros(M, bool)
for s, k, a in FE: busy[max(0, s - 16):s + 46] = True
for q in W.get('traps', []) + W.get('rolls', []): busy[max(0, q[0] - 34):q[0] + 26] = True   # nothing else where one has to dodge
place = []
def free(x, y, r): return all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in place)
for q in range(2600):   # close to the trail, big ones further out
    i = int(rng.integers(40, M - 40)); s = .35 + 1.75 * rng.random() ** 2.6 * (1.25 if LAND == 6 else 1); o = .9 + s * 1.15 + 34 * rng.random() ** 1.7; sd = 1 if U() < .5 else -1; x, y = P[i] + RT[i] * sd * (HW[i] + o)
    if off(x, y) < .55 + s * 1.05 or offc(x, y) < .7 + s or max(abs(x), abs(y)) > 495 or steep(x, y) > .85 or not free(x, y, s * 1.3) or rng.random() > (.42 if LAND != 5 else .30): continue
    place.append((x, y, s)); rock(x, y, s)
for q in SECT:   # boulders in the wide ground itself, clear of the quick lines
    if q['k'] not in ('campo', 'mata', 'calha') or q['b'] > M - 60: continue
    for _ in range(int((q['b'] - q['a']) / (15 if LAND == 6 else 24))):
        i = int(U(q['a'] + 8, q['b'] - 8)); o = U(-.95, .95) * HW[i]; s = U(.6, 1.5); x, y = P[i] + RT[i] * o
        if clear_(i, o) < 3.8 + s or busy[i] or offc(x, y) < 3 or not free(x, y, s + 1.5) or np.hypot(TREES[:, 0] - x, TREES[:, 1] - y).min() < 2.5: continue
        place.append((x, y, s)); rock(x, y, s, .34)
lying = 0
for _ in range(5200):   # what fell from the walls lies at their feet, thickest below the steepest
    if lying >= (520 if LAND == 6 else 260): break
    i = int(rng.integers(40, M - 40)); sd = 1 if U() < .5 else -1; o = U(.8, 9.); x, y = P[i] + RT[i] * sd * (HW[i] + o); g_ = steep(x, y)
    if not .30 < g_ < 1.05 or steep(*(P[i] + RT[i] * sd * (HW[i] + o + 5))) < .9: continue
    s = .16 + .95 * U() ** 3.2
    if off(x, y) < .5 + s or offc(x, y) < .7 + s or not free(x, y, s * .9): continue
    rock(x, y, s, .34); lying += 1; s > .4 and place.append((x, y, s * .7))
print('boulders', nb, 'of the walls', lying, 'corners', S.k)
# --- rock in the large: a net of points roughened by noise, the picture laid on from three sides -----------------------------------
def rough(p, amp=1., seed=0): r = np.random.default_rng(seed); return sum(a * np.sin(p @ (norm(r.normal(size=(7, 3))) * 6.283 / l).T + r.random(7) * 6.28).sum(1) / 2.6 for a, l in ((.50, 9.), (.30, 4.2), (.16, 1.9), (.07, .9)))[:, None] * amp
def net(G_, loop=False, amp=1., seed=0, layer=ROCK, tint=0, light=(150, 105), out=None, pin=()):
    """G_: points [i, j, 3]; the outside is where i x j points."""
    G_ = np.asarray(G_, float); a, b = G_.shape[:2]; p = G_.reshape(-1, 3).copy(); j2 = b if loop else b - 1; q = np.arange(a * b).reshape(a, b); t = np.array([[q[i, j], q[i + 1, j], q[i + 1, (j + 1) % b]] for i in range(a - 1) for j in range(j2)] + [[q[i, j], q[i + 1, (j + 1) % b], q[i, (j + 1) % b]] for i in range(a - 1) for j in range(j2)])
    def nrm(v): c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v); [np.add.at(n, t[:, i], c) for i in range(3)]; return norm(n), norm(c)
    n, _ = nrm(p); d = rough(p, amp, seed); [d.__setitem__(q[k].ravel(), 0) for k in pin]; p = p + n * d; n, f = nrm(p); ax = np.abs(f).argmax(1); w = p[t]; uv = np.where((ax == 2)[:, None, None], w[:, :, :2], np.where((ax == 0)[:, None, None], w[:, :, 1:], w[:, :, ::2])) / 3.4; _, i1, i2 = np.unique(t.ravel() * 3 + np.repeat(ax, 3), return_index=True, return_inverse=True); A = np.zeros((len(i1), 4), int); A[:, 0] = layer; A[:, 1] = np.clip(light[0] + light[1] * n[t].reshape(-1, 3)[i1][:, 2], 30, 255); A[:, 2] = tint; S.add(w.reshape(-1, 3)[i1], n[t].reshape(-1, 3)[i1], i2.reshape(-1, 3), A, uv.reshape(-1, 2)[i1]); return p.reshape(a, b, 3)
STUFF = (PLAIN, ICE) if LAND == 5 else (ROCK, 0)
def stonearch(i, high=11., seed=1, stuff=(ROCK, 0)):   # a bridge of rock from wall to wall: thick shoulders, a thin worn crown, a ragged back
    q = P[i]; r = np.array([*RT[i], 0.]); f = np.array([*TG[i], 0.]); A_ = HW[i] + 6.5; z = TZ[i]; th = np.linspace(-.12, np.pi + .12, 45); m = 28; Gd = np.zeros((45, m, 3)); rr = np.random.default_rng(seed); wob = rr.random(4) * 6.28
    for k, a in enumerate(th):
        c = np.array([*q, z]) + r * np.cos(a) * A_ + np.array([0, 0, 1.]) * (high * np.clip(np.sin(a), -.2, 1) ** (.62 if np.sin(a) > 0 else 1) if np.sin(a) > 0 else high * np.sin(a) * 1.2); e = norm(r * np.cos(a) / A_ + np.array([0, 0, 1.]) * np.sin(a) / high); w = 2.0 + 2.9 * np.cos(a) ** 2 + .45 * np.sin(a * 5 + wob[0]); long = 2.9 + 2.9 * np.cos(a) ** 2 + 1.1 * np.sin(a * 3 + seed) + .4 * np.sin(a * 7 + wob[1])
        for j in range(m): b = j / m * 6.2832; o_ = abs(np.cos(b)) ** .72 * np.sign(np.cos(b)); Gd[k, j] = c + e * o_ * w * (1. if o_ < 0 else 1.18 + .22 * np.sin(a * 9 + wob[2])) + f * np.sin(b) * long
    net(Gd[:, ::-1], True, 1.05, seed, *stuff); [stand(*(q + RT[i] * s * A_), 4., 6., 12.) for s in (-1, 1)]; place.extend([(*(q + RT[i] * s * A_), 6.) for s in (-1, 1)])
def tower(x, y, R_, h, seed, stuff=(ROCK, 0)):
    """A pillar that the weather left: beds one upon the other, hard ones that jut out with a sharp lower edge, soft ones worn back, clefts from top to bottom. Three shapes: with a broad cap, a blunt one, a leaning blade."""
    r = np.random.default_rng(seed); kind = int(r.integers(3)); a, b = max(14, int(h / .36)), 24; u = np.linspace(0, 1, a); zz = u * h; bz = np.concatenate([[0], np.cumsum(r.uniform(.55, 2.1, 60))]); bw = r.uniform(.70, 1.10, 61); n_ = np.searchsorted(bz, zz, side='right') - 1; v = (zz - bz[n_]) / (bz[n_ + 1] - bz[n_]); bulge = bw[n_] * (.90 + .16 * np.sin(np.pi * np.clip(v, 0, 1)) ** .5) - .10 * (v < .12)
    waist = (1.30 - .74 * sm(0, .52, u) + .10 * np.sin(u * 7 + seed)) if kind == 0 else (1.25 - .55 * u) if kind == 1 else (1.35 - .72 * u ** .8)
    if kind == 0: cap = sm(.80, .815, u); waist = waist * (1 - cap) + cap * r.uniform(1.02, 1.30); bulge = bulge * (1 - cap) + cap * (.92 + .10 * np.sin(np.clip((u - .8) / .2, 0, 1) * np.pi))
    prof = R_ * waist * bulge * np.sqrt(np.clip((1.006 - u) * (26 if kind == 0 else 9), 0, 1)); lean = r.normal(0, .035 if kind < 2 else .09, 2) * h; th = np.arange(b) / b * 6.2832; el = 1 + (.12 if kind < 2 else .42) * np.cos(2 * (th - r.random() * 3)) + sum(.055 * np.cos(q * th + r.random() * 6.28) for q in (3, 5)); cleft = 1 - .24 * sum(np.exp(-((th - t + np.pi) % 6.2832 - np.pi) ** 2 * 26) for t in r.random(3) * 6.28); g = ground(x, y) - .8
    Gd = np.stack([np.stack([x + lean[0] * u[k] ** 2 + prof[k] * el * cleft ** (.4 + u[k]) * np.cos(th), y + lean[1] * u[k] ** 2 + prof[k] * el * cleft ** (.4 + u[k]) * np.sin(th), np.full(b, g + zz[k])], 1) for k in range(a)]); net(Gd, True, .30, seed, *stuff); solid.append([x, y, R_ * .92, R_ * .92, 0., g, h]); place.append((x, y, R_ * 1.4))
    for _ in range(4): t = r.random() * 6.28; d = R_ * r.uniform(1.5, 2.3); off(x + np.cos(t) * d, y + np.sin(t) * d) > .8 and rock(x + np.cos(t) * d, y + np.sin(t) * d, r.uniform(.25, .8), .3)
def serac(x, y, R_, h, seed):   # a block of the glacier that stands and leans
    r = np.random.default_rng(seed); a, b = max(6, int(h / .8)), 12; u = np.linspace(0, 1, a); th = np.arange(b) / b * 6.2832; sq = 1 / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th))) ** .8; lean = r.normal(0, .12, 2) * h; g = ground(x, y) - .8; tilt = r.normal(0, .35, 2); prof = R_ * (1.12 - .34 * u) * np.sqrt(np.clip((1.004 - u) * 40, 0, 1)); ya = r.random() * 3
    Gd = np.stack([np.stack([x + lean[0] * u[k] + prof[k] * sq * np.cos(th + ya), y + lean[1] * u[k] + prof[k] * sq * np.sin(th + ya), g + h * u[k] + u[k] ** 3 * R_ * (tilt[0] * np.cos(th) + tilt[1] * np.sin(th))], 1) for k in range(a)]); net(Gd, True, .34, seed, PLAIN, ICE); solid.append([x, y, R_ * .9, R_ * .9, 0., g, h]); place.append((x, y, R_ * 1.4))
towers = arches_ = 0
for q in SECT:
    L_ = q['b'] - q['a']; hot = lambda i, a=-26, b=62: any(s + a < i < s + b for s, k, _ in FE if k in ('step', 'kicker', 'drop', 'table', 'high'))
    if q['name'] == 'arch' or (LAND == 5 and q['k'] == 'gelo') or (LAND == 7 and q['k'] == 'garganta' and q['a'] > 2000):
        for u in (.12, .90) if L_ > 180 else (.88,):
            i = min(range(q['a'] + 8, q['b'] - 6), key=lambda i: abs(i - q['a'] - u * L_) + 900 * hot(i) + 400 * abs(K[i])); (not hot(i)) and off(*P[i]) < 0 and (stonearch(i, 12.5 if LAND == 6 else 11., i, STUFF), globals().__setitem__('arches_', arches_ + 1))
    if q['name'] == 'pillars' or (LAND == 6 and q['k'] in ('beira', 'calha', 'cume')):
        n = 0; want = 13 if q['name'] == 'pillars' else 5; near_ = lambda i: min(abs(i - g) for g in [*W['gates'], W['start'] + 9, M - 40]) < 20
        for _ in range(900):
            i = int(U(q['a'] + 6, q['b'] - 6)); o = U(-1.7, 1.7) * HW[i] if q['name'] == 'pillars' else (1 if U() < .5 else -1) * (HW[i] + U(4, 26)); R_ = U(1.3, 2.5); x, y = P[i] + RT[i] * o
            if n >= want or near_(i) or (abs(o) < HW[i] + R_ + 1 and (clear_(i, o) < 5. + R_ or busy[i])) or offc(x, y) < 4 + R_ or not free(x, y, R_ + 4.5) or np.abs(np.arange(M)[np.hypot(P[:, 0] - x, P[:, 1] - y) < HW + R_ + .5] - i).max(initial=0) > 40: continue
            tower(x, y, R_, U(7, 17), 300 + i); n += 1; towers += 1
if LAND == 5:   # the broken edge of the glacier: blocks of ice beside the ice stretches and the crevasses
    ns = 0
    for q in SECT:
        if q['k'] not in ('gelo', 'fenda', 'calha'): continue
        n = 0
        for _ in range(500):
            i = int(U(q['a'] + 4, q['b'] - 4)); R_ = U(.9, 2.3); x, y = P[i] + RT[i] * (1 if U() < .5 else -1) * (HW[i] + R_ + U(1.6, 17))
            if n >= 9 or off(x, y) < R_ + 1.2 or offc(x, y) < 3 + R_ or steep(x, y) > .8 or not free(x, y, R_ + 1.) or np.hypot(TREES[:, 0] - x, TREES[:, 1] - y).min() < R_ + 1.5: continue
            serac(x, y, R_, R_ * U(1.6, 3.4), 700 + i); n += 1; ns += 1
    print('seracs', ns)
# tunnels: a vault of rock or ice over the slot, sets of timber, lanterns
MOUTH = []
def tunnel(a, b, ice):
    I = np.arange(a, b + 1, 2 if b - a < 160 else 3); m = 15; In, Out = [], []
    for i in I:
        r = np.array([*RT[i], 0.]); c = np.array([*P[i], TZ[i]]); w = HW[i] + 2.7; th = np.linspace(-.05, np.pi + .05, m); hi = 7.0 + .7 * np.sin(i * .21) + (1.6 if ice else 0); In.append([c - r * np.cos(t) * w + [0, 0, 1.8 + (hi - 1.8) * max(0, np.sin(t)) ** .72] for t in th]); wo = HW[i] + 9.; zl, zr = [ground(*(P[i] + RT[i] * s * (HW[i] + 10.5))) for s in (-1, 1)]; u = np.linspace(-1, 1, m); Out.append([np.array([*(P[i] + RT[i] * wo * k), max(c[2] + hi + 1.6, zl + (zr - zl) * (k + 1) / 2 + 1.0 + 2.2 * (1 - k * k))]) for k in u])
    In, Out = np.array(In), np.array(Out); st = STUFF; q = net(In, False, .62, a, *st, light=(118, 70)); o = net(Out[:, ::-1], False, 1.1, a + 1, *st)[:, ::-1]
    for k, sg in ((0, 1), (-1, -1)):   # the brow over each mouth
        G2 = np.stack([q[k] + (o[k] - q[k]) * u for u in np.linspace(0, 1, 15)]); G2 = G2 + np.array([*TG[I[k]], 0.]) * -sg * (2.6 * np.sin(np.pi * np.linspace(0, 1, 15)) ** .8 * (1 + .35 * np.sin(np.linspace(0, 1, 15) * 19)))[:, None, None]; G2 = G2 if sg < 0 else G2[::-1]; net(G2, False, 1.5, a + 7, *st, pin=(0, -1)); c_ = np.array([*P[I[k]], TZ[I[k]] + 9.3]) - np.array([*TG[I[k]], 0.]) * sg * 4.6; sg > 0 and MOUTH.append((I[k], c_))
    step = 7; n = 0
    for i in range(a + 1, b, step):
        n += 1; r = np.array([*RT[i], 0.]); g = TZ[i]; w = HW[i] + .55; X = yawm(np.arctan2(TG[i][1], TG[i][0])); top = 5.0
        if not ice or i < a + 3 or i > b - 7:
            for s in (-1, 1): p = P[i] + RT[i] * s * w; zg = ground(*p); box([*p, (zg + g + top) / 2 - .2], (.34, .34, g + top - zg + .5), [PLANK, 190, 0, 0], X, 1.4, 2); tubes([[*(p - RT[i] * s * .1), g + top - 1.3], [*(p - RT[i] * s * 1.5), g + top - .05]], .10, [PLANK, 180, 0, 0], 4); stand(*p, .4, .4, 5.)
            box([*P[i], g + top + .1], (.36, 2 * w + .9, .36), [PLANK, 190, 0, 0], X, 1.4, 1)
        if n % 2 == 1:
            s = 1 if n % 4 == 1 else -1; p = P[i] + RT[i] * s * (w - 1.3); z = g + top - .85; tubes([[*p, z + .9], [*p, z + .2]], .012, [PLAIN, 200, COAL, 0], 4); tubes([[*p, z - .16], [*p, z + .16]], .10, [PLAIN, 255, LAMP, 3], 8); tubes([[*p, z + .16], [*p, z + .24]], [.15, .05], [PLAIN, 220, COAL, 0], 8); GLOW.append([p[0], p[1], z, 17. if not ice else 20., *((900, 520, 190) if not ice else (240, 520, 900))])
    for s in (-1, 1):   # boards along the foot of the walls: one scrapes along them and does not run into a post
        V_ = [np.array([*(P[i] + RT[i] * s * (HW[i] + .16)), ground(*(P[i] + RT[i] * s * (HW[i] + .1)))]) for i in range(a - 3, b + 4, 3)]
        for p, q_ in zip(V_[:-1], V_[1:]): d = q_ - p; L_ = np.linalg.norm(d); m_ = (p + q_) / 2; [box(m_ + [0, 0, h_], (L_ + .1, .06, .2), [PLANK, 215, 0, 0], axes(d), 1.4, 0) for h_ in (.38, .86)]; box(p + [0, 0, .35], (.12, .12, 1.3), [PLANK, 205, 0, 0], axes(d), 1.2, 2); solid.append([m_[0], m_[1], L_ / 2, .12, float(np.arctan2(d[1], d[0])), min(p[2], q_[2]) - .4, 1.6])
    if ice:   # icicles at the mouths and along the vault
        for _ in range(120): i = int(rng.choice([U(a, b), a + U(0, 5), b - U(0, 5)])); o_ = U(-.9, .9) * HW[i]; z = TZ[i] + 1.8 + (8.0 - 1.8) * np.sqrt(max(0, 1 - (o_ / (HW[i] + 2.7)) ** 2)) ** 1.1 + .5; L_ = U(.5, 2.1); p = P[i] + RT[i] * o_; tubes([[*p, z], [*p, z - L_ * .5], [*p, z - L_]], [U(.07, .16), .06, .008], [PLAIN, 235, ICE, 0], 6, False)
for a, b in ROOFS: tunnel(a, b, LAND == 5)
print('arches', arches_, 'towers', towers, 'tunnels', len(ROOFS), 'corners', S.k)
# flags like feathers
def feather(x, y, n, look, h=3.6):
    z = ground(x, y); d = norm(np.array([look[1], -look[0], 0.])); k = 9; u = np.arange(k + 1) / k; pole = np.stack([x + d[0] * .55 * np.maximum(0, u - .62) ** 2 * 6, y + d[1] * .55 * np.maximum(0, u - .62) ** 2 * 6, z + u * h], 1); tubes(pole, .018, [PLAIN, 255, COAL, 0], 6); r, c = 6, n % 8; nn = np.array([look[0], look[1], 0.])
    for j in range(2, k): w = lambda q: .78 * np.sqrt(np.clip((q - .16) * 5, 0, 1)) * (1 - .35 * max(0, q - .7) / .3); p, q = pole[j], pole[j + 1]; a, b = w(u[j]), w(u[j + 1]); t0, t1 = 1 - (u[j] - 2 / k) / (1 - 2 / k), 1 - (u[j + 1] - 2 / k) / (1 - 2 / k); V = lambda t: (6 + 2 * t) / 8; quad([p, p + d * a, q + d * b, q], [SIGN, 255, 0, 4], nn, [[(c + .93) / 8, V(t0)], [(c + max(.01, .93 - a / .8)) / 8, V(t0)], [(c + max(.01, .93 - b / .8)) / 8, V(t1)], [(c + .93) / 8, V(t1)]]); quad([v - nn / np.linalg.norm(nn) * .02 for v in (q, q + d * b, p + d * a, p)], [SIGN, 255, 0, 4], -nn, [[c / 8, V(t1)], [(c + b / .8) / 8, V(t1)], [(c + a / .8) / 8, V(t0)], [c / 8, V(t0)]])   # sewn from two cloths: it reads right from both sides
# --- bridges: planks on beams, trestles down into the ravine, rails that hold a bike ----------------------------------------------------
for a, b in DK:
    hwd = lambda s: 3.6 + 2.4 * (float(sm(a + 10, a, s)) + float(sm(b - 10, b, s))); BK = np.array(T['bank']); zat = lambda s, o=0.: float(np.interp(s, np.arange(M), TZ) + o * np.interp(s, np.arange(M), BK)); pos = lambda s, o: np.array([np.interp(s, np.arange(M), P[:, 0] + RT[:, 0] * o), np.interp(s, np.arange(M), P[:, 1] + RT[:, 1] * o)])
    s = a - .2
    while s < b + .2:
        i = int(np.clip(round(s), 0, M - 1)); w = hwd(s); dz_ = zat(s + .5) - zat(s - .5); X = axes([*TG[i], dz_], [*(-RT[i] * BK[i]), 1.]); e1, e2 = U(-.12, .12), U(-.12, .12); c = pos(s, (e1 + e2) / 2); box([*c, zat(s) - .045 + U(-.008, .012)], (.262, 2 * w + 1.1 + e2 - e1, .07), [PLANK, int(U(190, 250)), 0, 0], X, 1.5, 1, skip=((2, -1),)); s += .285
    for o in (-2.9, 0, 2.9): tubes([[*pos(s, o), zat(s, o) - .30] for s in np.arange(a + 1, b, 3.)], .17, [BARK, 200, 0, 0], 7, True, .6)
    for sd in (-1, 1):
        S_ = np.arange(a - 1., b + 1.5, 2.6); V_ = [np.array([*pos(s, sd * (hwd(s) + .02)), zat(s, sd * hwd(s))]) for s in S_]
        for k, p in enumerate(V_):
            box(p + [0, 0, .42], (.11, .11, 1.35), [PLANK, 225, 0, 0], X, 1.2, 2)
            if k: d = p - V_[k - 1]; L_ = np.linalg.norm(d); m_ = (p + V_[k - 1]) / 2; [box(m_ + [0, 0, h_], (L_ + .1, .045, .15), [PLANK, 235, 0, 0], axes(d), 1.4, 0) for h_ in (.52, 1.0)]; solid.append([m_[0], m_[1], L_ / 2, .12, float(np.arctan2(d[1], d[0])), min(p[2], V_[k - 1][2]) - .4, 1.55])
        [feather(*pos(s_, sd * (hwd(s_) + .7)), 2, -TG[a], 3.2) for s_ in (a - 1,)]
    for s in np.arange(a + 7, b - 5, 6.5):   # trestles
        i = int(s); zt = zat(s) - .42; low = [ground(*pos(s, o * 1.)) for o in (-5.2, 5.2)]; ends = [np.array([*pos(s, o), zat(s, o) - .44]) for o in (-3.5, 3.5)]; box((ends[0] + ends[1]) / 2, (7.0, .30, .30), [BARK, 210, 0, 0], axes(ends[1] - ends[0]), .8, 0)
        for o0, o1, lz in ((-2.7, -5.2, low[0]), (2.7, 5.2, low[1]), (-.9, -1.5, ground(*pos(s, -1.5))), (.9, 1.5, ground(*pos(s, 1.5)))):
            if zt - lz > .8: tubes([[*pos(s, o0), zat(s, o0) - .5], [*pos(s, o1), lz - .5]], .16, [BARK, 215, 0, 0], 7, False, .6)
        zt -= 1.; d_ = zt - max(low); n = int(max(0, d_) // 3.4)
        for k in range(n):
            f0, f1 = (k + .1) / (n + .2), (k + 1.) / (n + .2); w0, w1 = 2.7 + 2.5 * f0, 2.7 + 2.5 * f1; z0, z1 = zt - d_ * f0, zt - d_ * f1; [tubes([[*pos(s, sg * w0), z0], [*pos(s, -sg * w1), z1]], .075, [PLANK, 215, 0, 0], 5, False) for sg in (-1, 1)]; box([*pos(s, 0), z1], (.13, 2 * w1 + .5, .20), [PLANK, 215, 0, 0], yawm(np.arctan2(TG[i][1], TG[i][0])), 1.2, 1)
        for sg in (-1, 1): stand(*pos(s, sg * 3.6), .7, 3.2, 12., float(np.arctan2(TG[i][1], TG[i][0])), zt - 13.)
print('bridges', len(DK), 'corners', S.k)
# --- tape on stakes ----------------------------------------------------------------------------------------------------------------
def gap(i, s):   # where another way leaves or comes in
    for c, q in zip(W['cuts'], CUTS):
        m = len(q)
        for e, w in ((c['a'], q[9]), (c['b'], q[m - 10])):
            if abs(i - e) < 17 and np.sign((w - P[e]) @ RT[e]) == s: return True
    return False
TAPE = {7: (RED, WHITE), 6: (BLUE, WHITE), 5: (ORANGE, YEL)}[LAND]; stakes = 0
for sd in (-1, 1):
    last = None; i = 30
    while i < M - 28:
        q = P[i] + RT[i] * sd * (HW[i] + .75 + (.5 if K[i] * sd < -.02 else 0)); far = np.abs(np.arange(M) - i) > 40; bad = gap(i, sd) or offc(*q) < .5 or (np.hypot(P[far, 0] - q[0], P[far, 1] - q[1]) - HW[far]).min() < .5
        ledge = any(e['k'] == 'beira' and e['a'] - 4 < i < e['b'] + 4 for e in SECT) and W['wall'][0 if sd < 0 else 1][i] < 0; bend = abs(K[i]) > .017 and K[i] * sd > 0 and HW[i] < 12.5 and W['wall'][0 if sd < 0 else 1][i] < 13; bad = bad or inside(i, DK, 5) or inside(i, ROOFS, 6) or not (ledge or bend or i < 70 or i > M - 130)
        if bad: last = None; i += 2; continue
        z = ground(*q); h = 1.08 + U(-.04, .05); lean = np.array([U(-.05, .05), U(-.05, .05), 1]); box([q[0] + lean[0] * .4, q[1] + lean[1] * .4, z + h / 2 - .1], (.045, .045, h + .25), [PLAIN, 255, CREAM if stakes % 3 else TAPE[0], 0], axes(lean) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]]), skip=((2, -1),)); top = np.array([q[0] + lean[0] * .85, q[1] + lean[1] * .85, z + h - .12]); stakes += 1
        if last is not None:
            d = top - last; L = np.linalg.norm(d); m = 6; sag = U(.03, .13); side = norm(np.array([d[1], -d[0], 0.])); u = np.arange(m + 1) / m; c = last + d * u[:, None]; c[:, 2] -= sag * 4 * u * (1 - u); tw = np.sin(u * np.pi) * U(-.5, .5)
            for j in range(m):   # red and white by turns; `fract(uv.y * 3.3)` says how far it flutters
                f = lambda k, s: c[k] + (np.array([0, 0, np.cos(tw[k])]) + side * np.sin(tw[k])) * .036 * s; w0, w1 = (np.sin(u[k] * np.pi) * .28 for k in (j, j + 1)); quad([f(j, -1), f(j + 1, -1), f(j + 1, 1), f(j, 1)], [CLOTH, 255, TAPE[j % 2], 1], side, [[0, w0], [1, w1], [1, w1], [0, w0]], both=True)
        last = top; i += 5 + int(U(0, 2.4)) if abs(K[i]) < .03 else 3
print('stakes', stakes, S.k)
# --- signs: parts of one picture, painted by src/game/signs.ts: rows of 1/8. 0 start, 1 finish, 2-4 two boards each, 5 eight square signs, 6-7 eight upright flags
ROW = lambda r, c, n, h=1: [[c / n, (r + h) / 8], [(c + 1) / n, (r + h) / 8], [(c + 1) / n, r / 8], [c / n, r / 8]]
def board(c, d, w, h, uv, back=BLACK, legs=0., frame=.05):
    """Board with its middle at c that looks towards d."""
    d = norm(np.array([d[0], d[1], 0.])); r = np.array([-d[1], d[0], 0.]); z = np.array([0, 0, 1.]); c = np.asarray(c, float); f = lambda a, b, o=0.: c + r * a * w / 2 + z * b * h / 2 + d * o; quad([f(-1, -1, .02), f(1, -1, .02), f(1, 1, .02), f(-1, 1, .02)], [SIGN, 255, 0, 4], d, uv); quad([f(1, -1, -.02), f(-1, -1, -.02), f(-1, 1, -.02), f(1, 1, -.02)], [PLAIN, 255, back, 0], -d)
    if legs: [box(c + r * a * w * .42 - z * (h / 2 + legs / 2) - d * .04, (.07, .07, legs + h * .9), [PLANK, 230, 0, 0], yawm(np.arctan2(d[1], d[0]))) for a in (-1, 1)]
def small(i, sd, n, w=.62, o=1.5, h=1.5):   # a square sign beside the trail that looks up the hill
    q = P[i] + RT[i] * sd * (HW[i] + o); board([*q, ground(*q) + h], -TG[i], w, w, ROW(5, n, 8), WHITE, h - w / 2 + .25); stand(*q, .3, .3, 1.8)
for s, k, a in FE:
    if k in ('kicker', 'drop', 'table', 'step', 'gap', 'high'): j_ = max(20, s - 26); [small(j_, sd, 3 if k in ('drop', 'step', 'gap') else 2, .8) for sd in ((-1, 1) if k in ('step', 'gap') else (-1 if s % 2 else 1,)) if not inside(j_, DK + ROOFS, 3)]
turns = [i for i in range(50, M - 40) if abs(K[i]) > .015 and abs(K[i]) == np.abs(K[max(0, i-34):i+35]).max() and not inside(i, DK + ROOFS, 8)]
for i in turns:   # rows of arrows and boards on the outside of the bend, where one would fly off
    sd = -int(np.sign(K[i])); sd = int(np.sign(K[i])) if False else sd; outer = 1 if K[i] > 0 else -1; hard = abs(K[i]) > .019
    for d in range(-24, 30, 6) if hard else (-7, 0, 7):
        j = min(M - 3, max(3, i + d)); q = P[j] + RT[j] * outer * (HW[j] + 2.3)
        if offc(*q) < 1.6 or off(*q) < 1.6: continue
        n = 0 if K[i] > 0 else 1; look = -(RT[j] * outer) * .75 - TG[j] * .65
        if not 0 < j < M - 3: continue
        board([*q, ground(*q) + 1.05], look, .85, .85, ROW(5, n, 8), BLACK, .75); place.append((*q, .8))
for c in W['cuts']:
    q = np.stack([c['x'], c['y']], 1); a = c['a']; sd = int(np.sign((q[9] - P[a]) @ RT[a])); j = max(5, a - 9); p = P[j] + RT[j] * sd * (HW[j] + 1.); board([*p, ground(*p) + 1.35], -TG[j], .8, .8, ROW(5, 4, 8), YEL, 1.05)
# --- the lips of kickers and drops: logs laid across that hold the earth
def log(a, b, r, tint=0): p = np.linspace(a, b, 5); p[1:-1] += rng.normal(0, r * .06, (3, 3)); tubes(p, np.linspace(r * 1.06, r * .94, 5), [BARK, 235, 0, 0], 10, False, .55); d = norm(np.asarray(b, float) - a); [S.add(np.concatenate([[e], e + (np.cos(q := np.arange(10) / 10 * 6.2832)[:, None] * axes(d)[:, 1] + np.sin(q)[:, None] * axes(d)[:, 2]) * r * w]), d * s, [[0, 1 + k, 1 + (k + 1) % 10][::s] for k in range(10)], [PLAIN, 240, WOOD, 0], np.zeros((11, 2))) for e, s, w in ((p[0], -1, 1.06), (p[-1], 1, .94))]
def face(q, r, t, hw, top, low):
    n = int(np.ceil(max(.2, top - low) / .21)); [log(np.array([*(q + t * .10 - r * (hw + U(.1, .5))), top - .10 - .2 * k]), np.array([*(q + t * .10 + r * (hw + U(.1, .5))), top - .10 - .2 * k]), .105 + U(0, .015)) for k in range(n)]; [box([*(q + t * .28 + r * s * hw * .8), top - .5], (.09, .09, 1.5), [PLANK, 220, 0, 0]) for s in (-1, -.3, .4, 1)]
for s, k, a in FE:
    if k in ('kicker', 'drop'):
        c, w = FC[(s, k)]; o = c or 0.; w = w or HW[s] - .2; q = P[s] + RT[s] * o; top = ground(*q); low = ground(*(q + TG[s] * 1.3)); parts = max(1, int(np.ceil(w / 4.5))); [(top - low > .25) and face(q + RT[s] * (-w + (2 * e + 1) * w / parts), RT[s], TG[s], w / parts - .1, top, low) for e in range(parts)]
        if c is not None:   # a ramp of planks on the earth
            for u in np.arange(-6.6, .1, .29): p = q + TG[s] * u; z = ground(*p); sl = (ground(*(p + TG[s] * .3)) - ground(*(p - TG[s] * .3))) / .6; box([*p, z + .035], (.268, 2 * w - .3 + U(-.1, .1), .06), [PLANK, int(U(195, 250)), 0, 0], axes([*TG[s], sl if u < -.4 else (z - ground(*(p - TG[s] * .3))) / .3]), 1.5, 1, skip=((2, -1),))
            [feather(*(q + RT[s] * e * (w + .5)), 4 + (e > 0), -TG[s], 3.) for e in (-1, 1)]
for c, q in zip(W['cuts'], CUTS): j = c['jump']; t = norm(q[j + 1] - q[j - 1]); r = np.array([t[1], -t[0]]); top, low = ground(*q[j]), ground(*(q[j] + t * 1.3)); (top - low > .25) and face(q[j], r, t, 1.7, top, low)
if LAND != 6:   # fallen trees in the wood, stumps
    n = 0
    while n < 70:
        i = int(rng.integers(60, M - 60)); o = U(4, 26); sd = 1 if U() < .5 else -1; x, y = P[i] + RT[i] * sd * (HW[i] + o); a = U(0, 3.14); L = U(3, 9); d = np.array([np.cos(a), np.sin(a)]) * L / 2; r = U(.12, .27)
        if min(off(x + d[0] * k, y + d[1] * k) for k in (-1.1, 0, 1.1)) < 1.2 or min(offc(x + d[0] * k, y + d[1] * k) for k in (-1.1, 0, 1.1)) < 1.2 or max(steep(x + d[0] * k, y + d[1] * k) for k in (-1, 0, 1)) > .75: n += .1; continue
        pa, pb = [np.array([x + d[0] * k, y + d[1] * k, ground(x + d[0] * k, y + d[1] * k) + r * .6]) for k in (-1, 1)]; mid = ground(x, y) + r * .4
        if (pa[2] + pb[2]) / 2 < mid: up_ = mid - (pa[2] + pb[2]) / 2; pa[2] += up_; pb[2] += up_
        log(pa, pb, r); solid.append([x, y, L / 2, r, a, min(pa[2], pb[2]) - .4, abs(pa[2] - pb[2]) + .4 + r]); n += 1
# --- people ----------------------------------------------------------------------------------------------------------------------------
FANS = []; lively = lambda: float(np.clip(rng.beta(1.2, 4) * 1.4 + .15, 0, 1))
STREET = [(q['a'] - 4, q['b'] + 4) for q in SECT if q['k'] == 'vila']; built = False
def person(x, y, look, pose=1, z=None):
    if not built and inside(int(np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2)), STREET): return   # first the houses, then the people between them
    if np.hypot(ground(x + .7, y) - ground(x - .7, y), ground(x, y + .7) - ground(x, y - .7)) > .95: return
    if off(x, y) < 1. or offc(x, y) < 2.2 or not free(x, y, .35) or np.hypot(TREES[:, 0] - x, TREES[:, 1] - y).min() < .7: return
    d = np.asarray(look) - (x, y); FANS.append([x, y, ground(x, y) + .02 if z is None else z, np.arctan2(-d[0], d[1]) + rng.normal(0, .2), 0, rng.normal(1., .055), lively(), pose]); place.append((x, y, .22))
def crowd(i, sd, long, n, deep=2.6):
    for _ in range(n): j = int(np.clip(i + rng.normal(0, long / 2.2), 4, M - 5)); q = P[j] + RT[j] * sd * (HW[j] + 1.35 + deep * rng.random() ** 1.4); person(*q, P[max(0, j - 7)], 2 if U() < .10 else 1)
for s, k, a in FE:
    if k in ('kicker', 'drop', 'table', 'step', 'gap', 'high'): [crowd(s + 8, sd, 20, int(U(9, 20)), 7.) for sd in (-1, 1)]
for g in W['gates']: [crowd(g, sd, 14, 16, 6.) for sd in (-1, 1)]
for i in turns: crowd(i, -1 if K[i] > 0 else 1, 12, int(U(4, 12))); crowd(i, 1 if K[i] > 0 else -1, 16, int(U(3, 10)), 4.)
for c in W['cuts']: q = np.stack([c['x'], c['y']], 1); [person(*(q[min(len(q) - 1, c['jump'] + int(U(0, 14)))] + np.array([U(-1, 1), U(-1, 1)]) * 5), q[c['jump']]) for _ in range(9)]
for _ in range(26): i = int(rng.integers(60, M - 60)); crowd(i, 1 if U() < .5 else -1, 8, int(U(2, 6)))
F0 = W['finish']; [crowd(F0 - 18, sd, 46, 95, 4.2) for sd in (-1, 1)]; [crowd(22, sd, 26, 34, 3.4) for sd in (-1, 1)]
# --- arches ------------------------------------------------------------------------------------------------------------------------------
def truss(a, b, w=.34, r=.024, step=.55):
    a, b = np.asarray(a, float), np.asarray(b, float); X = axes(b - a); L = np.linalg.norm(b - a); c = [X[:, 1] * p * w / 2 + X[:, 2] * q * w / 2 for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; [tubes([a + e, b + e], r, [PLAIN, 255, ALU, 0], 6, False) for e in c]; n = max(1, round(L / step))
    for k in range(n):
        for s in range(4): p, q = a + (b - a) * k / n + c[s], a + (b - a) * (k + 1) / n + c[(s + 1) % 4]; tubes([p, q], r * .55, [PLAIN, 240, ALU, 0], 5, False)
def arch(i, row, high=4.6, back=2):
    q = P[i]; r = np.array([*RT[i], 0.]); w = HW[i] + 1.5; z = max(ground(*(q + RT[i] * k * w)) for k in (-1, 0, 1)); L, Rr = [np.array([*(q + RT[i] * k * w), 0.]) for k in (-1, 1)]
    for e in (L, Rr): g = ground(*e[:2]); truss([*e[:2], g - .1], [*e[:2], z + high]); box([*e[:2], g + .10], (1.1, 1.1, .3), [CONC, 220, 0, 0], yawm(np.arctan2(TG[i][1], TG[i][0]))); stand(*e[:2], .6, .6, 5)
    truss([*L[:2], z + high], [*Rr[:2], z + high]); bw = min(2 * w - .5, 12.); m = np.array([*q, z + high - .24 - bw / 16 * 1.12]); board(m, -TG[i], bw, bw / 8 * 1.12, ROW(row, 0, 1), BLACK); board(m, TG[i], bw, bw / 8 * 1.12, ROW(back, 0, 1), BLACK)
arch(W['start'] + 9, 0); arch(F0, 1)
def blown(i, n):
    q = P[i]; r = np.array([*RT[i], 0.]); w = HW[i] + 1.3; L, Rr = ground(*(q - RT[i] * w)), ground(*(q + RT[i] * w)); z = max(L, Rr, TZ[i]); high = 6.2 + .16 * max(0, w - 9); th = np.linspace(0, np.pi, 25); pts = []
    for t in th: s_ = -np.cos(t); up_ = np.sin(t) ** .42; pts.append([*(q + RT[i] * w * np.sign(s_) * abs(s_) ** .55), (L if s_ < 0 else Rr) * (1 - up_) + (z + high) * up_ - .1 * (up_ < .02)])
    pts = np.array(pts)
    for k in range(0, 24, 2): tubes(pts[k:k + 3], .60, [CLOTH, 255, LORE if (k // 2) % 2 == 0 else (LAG if k in (2, 6, 10, 14, 18, 22) and n % 2 else WHITE), 0], 14, k in (0, 22), 1.)
    c = np.array([*q, z + high - .15]); [board(c + np.array([*d, 0.]) * .66, d, min(8.5, w * 1.1), 1.06, ROW(2, (n + (k_ > 0)) % 2, 2), LORE) for k_, d in enumerate((-TG[i], TG[i]))]
    for s_ in (-1, 1): p = q + RT[i] * s_ * w; stand(*p, 1.2, 1.2, 5.); place.append((*p, 1.2)); [feather(*(q + RT[i] * s_ * (w + 1.6 + k * 1.3) + TG[i] * k), n + k, -TG[i]) for k in range(2)]
for n, g in enumerate(W['gates']): blown(g, n)
# the edge of a crevasse, the snow that spans it
for h in W['holes']:
    for u, e in ((h['a'] - .8, -1), (h['a'] - .8, 1), (h['b'] + 1., -1), (h['b'] + 1., 1)): i = int(round(u)); o = h['c'] + e * (h['w'] + .5); abs(o) < HW[i] + 2 and feather(*(P[i] + RT[i] * o), 2 + (e > 0), -TG[i], 2.8)
for k in range(9):
    for sd in (-1, 1):
        for i, o in ((F0 - 46 + k * 6, 1.1), (4 + k * 6, 1.4)):
            if i < M - 3 and (k % 2 or i < 60): q = P[i] + RT[i] * sd * (HW[i] + o); feather(*q, k * 2 + (sd > 0), -TG[i])
# barriers with boards before the crowd at the finish, and boards along open stretches
def ads(i0, i1, sd, o=.95, h=.85, each=3.4):
    n = int((i1 - i0) / each)
    for k in range(n): i = i0 + int((k + .5) * each); q = P[i] + RT[i] * sd * (HW[i] + o); board([*q, ground(*q) + h / 2 + .12], -RT[i] * sd, each - .1, h, ROW(2, (k // 2) % 2, 2) if k % 2 == 0 else ROW(3 + (k // 2) % 2, (k // 4) % 2, 2), GREY, .1); stand(*q, each - .1, .12, 1., float(np.arctan2(TG[i][1], TG[i][0])))
[ads(F0 - 52, F0 + 14, sd) for sd in (-1, 1)]; [ads(2, 34, sd, 1.1) for sd in (-1, 1)]; k = 0
for i in range(90, M - 90, 11):
    if k < 34 and np.abs(K[i-8:i+9]).max() < .02 and not busy[i-6:i+7].any() and U() < .55:
        sd = 1 if U() < .5 else -1; q = P[i] + RT[i] * sd * (HW[i] + 1.9)
        if off(*q) > 1.4 and offc(*q) > 2.5: board([*q, ground(*q) + 1.], -RT[i] * sd * .8 - TG[i] * .6, 3., .75, ROW(2, (k // 2) % 2, 2) if k % 2 == 0 else ROW(3 + (k // 2) % 2, (k // 4) % 2, 2), GREY, .75); k += 1
# start: a floor of planks with a ramp and rails, tents behind
i = 6; g = ground(*P[i]); X = yawm(np.arctan2(TG[i][1], TG[i][0]))
def tent(x, y, yaw, tint, w=3.):
    R = yawm(yaw); z = ground(x, y); e = lambda a, b, c: np.array([x, y, z]) + R @ [a * w / 2, b * w / 2, c]; [tubes([e(a, b, -.3), e(a, b, 2.25)], .024, [PLAIN, 255, ALU, 0], 6) for a in (-1, 1) for b in (-1, 1)]; top = e(0, 0, 3.15); c = [e(-1.04, -1.04, 2.25), e(1.04, -1.04, 2.25), e(1.04, 1.04, 2.25), e(-1.04, 1.04, 2.25)]
    for k in range(4): a, b = c[k], c[(k + 1) % 4]; n = norm(np.cross(b - a, top - a)); S.add([a, b, top], n, [[0, 1, 2]], [CLOTH, 255, tint, 0], np.zeros((3, 2))); S.add([a, b, top], -n, [[0, 2, 1]], [CLOTH, 170, tint, 0], np.zeros((3, 2))); d = [0, 0, -.32]; quad([a + d, b + d, b, a], [CLOTH, 255, WHITE if k % 2 else tint, 0], None, np.zeros((4, 2)), both=True)
    box(e(0, .2, .74), (1.9, .7, .05), [PLAIN, 230, WHITE, 0], R); [box(e(a, .2, .36), (.05, .6, .72), [PLAIN, 220, ALU, 0], R) for a in (-.5, .5)]; stand(x, y, w, w, 2.4, yaw); place.append((x, y, w * .8))
def booth(x, y, yaw):
    """The tent of LoreAndLag.com: dark roof, its name on every side, a counter with books and pads, a wall behind."""
    R = yawm(yaw); w = 4.6; z = ground(x, y); e = lambda a, b, c: np.array([x, y, z]) + R @ [a * w / 2, b * w / 2, c]; [tubes([e(a, b, -.4), e(a, b, 2.5)], .035, [PLAIN, 255, ALU, 0], 6) for a in (-1, 1) for b in (-1, 1)]; top = e(0, 0, 3.7); c = [e(-1.04, -1.04, 2.55), e(1.04, -1.04, 2.55), e(1.04, 1.04, 2.55), e(-1.04, 1.04, 2.55)]
    for k in range(4): a, b = c[k], c[(k + 1) % 4]; n = norm(np.cross(b - a, top - a)); S.add([a, b, top], n, [[0, 1, 2]], [CLOTH, 255, LORE if k % 2 else LAG, 0], np.zeros((3, 2))); S.add([a, b, top], -n, [[0, 2, 1]], [CLOTH, 170, LORE, 0], np.zeros((3, 2))); m = (a + b) / 2 - [0, 0, .42]; d = norm(np.cross(b - a, [0, 0, 1.])); board(m + d * .03, d[:2], w * 1.04, w * 1.04 / 4 * .74, ROW(2, k % 2, 2), LORE)
    m = e(0, .92, 1.35); board(m, (R @ [0, -1., 0])[:2], w * .92, w * .92 / 4 * 1.6, ROW(2, 1, 2), LORE); box(e(0, -.45, .50), (w * .72, .62, 1.0), [PLAIN, 235, LORE, 0], R); box(e(0, -.45, 1.03), (w * .76, .74, .06), [PLAIN, 250, CREAM, 0], R)
    for k in range(7): box(e(-.62 + k * .2, -.45 + U(-.08, .08), 1.10 + .03 * (k % 3)), (.24, .30, .08 + .06 * (k % 3)), [PLAIN, 250, [LAG, CREAM, OXIDE, BLUE][k % 4], 0], R @ yawm(U(-.4, .4)))
    stand(x, y, w, w, 2.6, yaw); place.append((x, y, w * .8))
def airship(c, d, L_=19.):
    """A balloon of LoreAndLag.com above the crowd; d: from where one looks at its side."""
    d = norm(np.array([d[0], d[1], 0.])); ax = np.array([d[1], -d[0], 0.]); up = np.array([0, 0, 1.]); u = np.linspace(-1, 1, 25); rad = L_ * .165 * np.sqrt(np.clip(1 - np.abs(u) ** 2.3, 0, 1)) * (1 - .10 * u) + .02; c = np.asarray(c, float); pts = c + ax * u[:, None] * L_ / 2
    for k in range(0, 24, 1): tubes(pts[k:k + 2], rad[k:k + 2], [CLOTH, 255, LORE if k < 4 or k > 19 else CREAM, 0], 22, False, 3.)
    for sd in (1, -1):
        uv = np.array(ROW(2, 0 if sd > 0 else 1, 2), float); x0, x1, y0, y1 = uv[:, 0].min(), uv[:, 0].max(), uv[:, 1].min(), uv[:, 1].max(); G = np.linspace(-.60, .60, 17); B_ = np.linspace(-.44, .44, 7); V, NN, UV = [], [], []
        for g in G:
            rr = np.interp(-g * sd, u, rad) + .06
            for b in B_: n_ = d * sd * np.cos(b * 1.25) + up * np.sin(b * 1.25); V.append(c + ax * g * L_ / 2 * sd * -1 + n_ * rr); NN.append(n_); UV.append([x0 + (x1 - x0) * (g + .6) / 1.2, y1 + (y0 - y1) * (b + .44) / .88])
        q = lambda i, j: i * 7 + j; t = [f for i in range(16) for j in range(6) for f in ((q(i, j), q(i + 1, j), q(i + 1, j + 1)), (q(i, j), q(i + 1, j + 1), q(i, j + 1)))]; w_ = np.array(V); n0 = np.cross(w_[t[0][1]] - w_[t[0][0]], w_[t[0][2]] - w_[t[0][0]]); t = t if n0 @ NN[0] > 0 else [f[::-1] for f in t]; S.add(V, np.array(NN), t, [SIGN, 255, 0, 0], np.array(UV))
    for a in (0, 1.571, 3.1416, 4.712): n_ = d * np.cos(a) + up * np.sin(a); p = c + ax * L_ * .36; quad([p + n_ * 1.6, p + ax * L_ * .15 + n_ * 1.2, p + ax * L_ * .17 + n_ * 3.9, p + ax * L_ * .07 + n_ * 3.9], [CLOTH, 255, LAG, 0], None, np.zeros((4, 2)), both=True)
    box(c - up * (L_ * .165 + .55), (3.4, 1.3, 1.3), [PLAIN, 235, LORE, 0], np.stack([ax, d, up], 1)); [box(c - up * (L_ * .165 + .45) + d * s_ * .66, (2.8, .04, .55), [PLAIN, 255, BLACK, 3], np.stack([ax, d, up], 1)) for s_ in (-1, 1)]
def hoarding(i, sd, n):
    """A big board on a frame of tubes, outside of a bend, where all who come down look."""
    for t in range(26):
        j = int(np.clip(i + U(-14, 14), 20, M - 20)); q = P[j] + RT[j] * sd * (HW[j] + 4.5 + t * .3)
        if off(*q) < 3.6 or offc(*q) < 5 or steep(*q) > .75 or not free(*q, 2.6) or np.hypot(TREES[:, 0] - q[0], TREES[:, 1] - q[1]).min() < 3.2: continue
        d = norm(np.array([*(P[max(0, j - 34)] - q)])); r_ = np.array([-d[1], d[0]]); g = max(ground(*(q + r_ * a)) for a in (-3.6, 0, 3.6)); c = np.array([*q, g + 2.75]); board(c, d, 8., 2., ROW(2, n % 2, 2), LORE)
        for a in (-3.4, 0, 3.4): p = q + r_ * a - d * .16; tubes([[*p, ground(*p) - .5], [*p, g + 3.7]], .075, [PLAIN, 235, GREY, 0], 7); b = p - d * 1.7; tubes([[*b, ground(*b) - .4], [*p, g + 2.7]], .045, [PLAIN, 235, GREY, 0], 6)
        stand(*q, 7.4, .4, 4., float(np.arctan2(r_[1], r_[0]))); place.append((*q, 4.2)); return True
    return False
def fits(x, y, r, e=2.): return off(x, y) - r > e and offc(x, y) - r > 1 and max(abs(x), abs(y)) < 490 and np.hypot(TREES[:, 0] - x, TREES[:, 1] - y).min() > r and free(x, y, r) and max(ground(x + a, y + b) for a in (-r, r) for b in (-r, r)) - min(ground(x + a, y + b) for a in (-r, r) for b in (-r, r)) < r * 1.3
def seek(i, sd, r, tries=40, spread=14, near=3.):
    for t in range(tries):
        j = int(np.clip(i + U(-spread, spread), 2, M - 3)); q = P[j] + RT[j] * sd * (HW[j] + r + near + t * .35)
        if fits(*q, r): return q, j
    return None, 0
for i, c_ in MOUTH:   # the sponsor above the mouth of the mine
    board(c_, -TG[i], 7.2, 1.8, ROW(2, 0, 2), LORE); [tubes([c_ + np.array([*(RT[i] * e_), .7]), c_ + np.array([*(RT[i] * e_ * .8 + TG[i] * 4.5), 2.4])], .05, [PLAIN, 220, GREY, 0], 6) for e_ in (-3.2, 3.2)]
nb_ = 0
for i in (18, F0 - 26, F0 - 8):
    q, j = next(((q, j) for sd in (1, -1) for q, j in [seek(i, sd, 2.9, 60, 26, 3.2)] if q is not None), (None, 0))
    if q is not None: s_ = np.sign((q - P[j]) @ RT[j]); booth(*q, float(np.arctan2(-RT[j][0] * -s_, RT[j][1] * -s_))); nb_ += 1; [person(*(q - RT[j] * s_ * 3.1 + TG[j] * U(-2.4, 2.4)), q) for _ in range(4)]
for i, ah, u_ in ((40, 150., 34.), (M - 6, 46., 23.)): q = np.clip(P[i] + TG[i] * ah, -500, 500); airship([*q, max(TZ[i] + u_ - 8, max(ground(*(q + RT[i] * k * 5)) for k in range(-3, 4)) + 14)], -TG[i])
nh_ = 0; HOARD = []
for i in sorted(range(120, M - 140), key=lambda i: -abs(K[i])):
    if nh_ >= 6: break
    if all(abs(i - o) > 330 for o in HOARD) and not busy[i - 8:i + 9].any() and not inside(i, ROOFS, 40) and not inside(i, DK, 30) and hoarding(i, float(np.sign(K[i])), nh_): HOARD.append(i); nh_ += 1
print('booths', nb_, 'big boards', nh_, HOARD)
nt = 0
for i, n in ((14, 7), (F0 - 6, 12)):
    for k in range(n):
        q, j = seek(i, 1 if k % 2 else -1, 2.1, spread=34, near=4.)
        if q is not None: tent(*q, float(np.arctan2(TG[j][1], TG[j][0])), [RED, BLUE, YEL, TEAL, ORANGE, WHITE, PINK, BLACK][nt % 8]); nt += 1; [person(q[0] + U(-3, 3), q[1] + U(-3, 3), P[j]) for _ in range(3)]
# --- huts of stone and timber --------------------------------------------------------------------------------------------------------------
def hut(x, y, yaw, w=8., d=6., tall=1.):
    """A chalet: cellar of stone, walls of squared logs that cross at the corners, windows with bars, shutters and flowers, a balcony under the gable, firewood below the eaves. In the canyon the cabin of a miner: boards, a roof of rusty tin."""
    r = np.random.default_rng(int(abs(x * 13 + y * 7)) + 5); mine = LAND == 6; R = yawm(yaw); lo = min(ground(x + (R @ [a * w / 2, b * d / 2, 0])[0], y + (R @ [a * w / 2, b * d / 2, 0])[1]) for a in (-1, 1) for b in (-1, 1)); z = ground(x, y) + .1; e = lambda a, b, c: np.array([x, y, z]) + R @ [a, b, c]; h0, h1, rise = (.35 if mine else 1.0), (2.5 if mine else 2.75) * tall, d * (.34 if mine else .44); shut = [[FIR, OXIDE, SLATE][int(r.integers(3))], GREY, [OXIDE, FIR, BLUE][int(r.integers(3))]][LAND - 5]
    if LAND == 7: shut = [FIR, OXIDE, LOGS][int(r.integers(3))]
    box(e(0, 0, (h0 + lo - z - .5) / 2), (w + .12, d + .12, h0 - (lo - z) + .5), [WALL, 235, 0, 0], R, 2.4); box(e(0, 0, (h0 + h1) / 2), (w - .22, d - .22, h1 - h0), [PLANK, 190, 0, 0], R, 1.7); o = .95 if not mine else .5; sl = rise / (d / 2)
    if not mine:   # logs, their ends crossing at the corners
        n = int((h1 - h0) / .27); hh = (h1 - h0) / n
        for k in range(n):
            c_ = h0 + (k + .5) * hh
            for s in (-1, 1): box(e(0, s * (d / 2 - .09), c_ + hh * .25 * (s > 0) * 0), (w + .34, .17, hh * .90), [PLANK, 225 - 12 * (k % 2), 0, 0], R, 1.5); box(e(s * (w / 2 - .09), 0, c_), (.17, d + .34, hh * .90), [PLANK, 225 - 12 * (k % 2), 0, 0], R, 1.5, 1)
    else:
        for k in range(int(w / .3) + 1): [box(e(-w / 2 + k * .3, s * (d / 2 - .08), (h0 + h1) / 2), (.05, .07, h1 - h0), [PLANK, 200, 0, 0], R, 1.7, 2) for s in (-1, 1)]
        for k in range(int(d / .3) + 1): [box(e(s * (w / 2 - .08), -d / 2 + k * .3, (h0 + h1) / 2), (.07, .05, h1 - h0), [PLANK, 200, 0, 0], R, 1.7, 2) for s in (-1, 1)]
    def window(c, out, a, ww=.78, hh=.98, box_=True):   # c: middle; out: outwards; a: along the wall
        Q = np.stack([a, out, [0, 0, 1.]], 1); quad([c - a * ww / 2 + [0, 0, -hh / 2], c + a * ww / 2 + [0, 0, -hh / 2], c + a * ww / 2 + [0, 0, hh / 2], c - a * ww / 2 + [0, 0, hh / 2]][::1 if np.cross(a, [0, 0, 1.]) @ out > 0 else -1], [PLAIN, 255, BLACK, 3], out)
        for u_, v_, p_, q_ in ((0, hh / 2, ww + .22, .11), (0, -hh / 2, ww + .30, .13), (-ww / 2, 0, .11, hh), (ww / 2, 0, .11, hh), (0, 0, .045, hh), (0, hh * .12, ww, .045)): box(c + a * u_ + np.array([0, 0, v_]) + out * .035, (p_, .09, q_), [PLANK if mine else PLAIN, 250, 0 if mine else CREAM, 0], Q)
        if mine: r.random() < .5 and [box(c + np.array([0, 0, v_]) + out * .09, (ww + .3, .03, .17), [PLANK, 225, 0, 0], Q @ axes([1, 0, r.normal(0, .12)]), 1.2) for v_ in (-.25, .1)]; return
        for s in (-1, 1):
            m = c + a * s * (ww * .5 + .30); box(m + out * .03, (.42, .05, hh + .06), [PLAIN, 245, shut, 0], Q); [box(m + out * .065 + np.array([0, 0, v_]), (.42, .03, .07), [PLAIN, 215, shut, 0], Q) for v_ in (-hh * .36, hh * .36)]
        if box_:
            box(c + out * .20 - np.array([0, 0, hh / 2 + .16]), (ww + .34, .24, .20), [PLANK, 220, 0, 0], Q, 1.2)
            for k in range(15): p = c + out * (.20 + r.uniform(-.08, .1)) + a * (k / 14 - .5) * (ww + .2) - np.array([0, 0, hh / 2 - .01 - r.uniform(0, .07)]); box(p, (.085, .085, .085), [PLAIN, 250, [BLOOM, BLOOM, PINK, CREAM][int(r.integers(4))] if k % 3 else GREEN, 0], yawm(r.uniform(0, 3)))
    for s in (-1, 1):   # gable, roof
        g_ = [e(s * (w / 2 - .08), -d / 2 + .08, h1), e(s * (w / 2 - .08), d / 2 - .08, h1), e(s * (w / 2 - .08), 0, h1 + rise)]; S.add(g_, R @ [s, 0, 0], [[0, 1, 2][::s]], [PLANK, 235, 0, 0], np.array([[0, 0], [d, 0], [d / 2, rise]]) / 1.7); [box(e(s * (w / 2 - .05), b_, h1 + rise * (1 - abs(b_) / (d / 2)) / 2), (.05, .05, rise * (1 - abs(b_) / (d / 2))), [PLANK, 190, 0, 0], R, 1.5, 2) for b_ in np.arange(-d / 2 + .5, d / 2 - .3, .42)]
        ey = d / 2 + o; a, b, c_, f = e(-w / 2 - o, s * ey, h1 - sl * o), e(w / 2 + o, s * ey, h1 - sl * o), e(w / 2 + o, 0, h1 + rise), e(-w / 2 - o, 0, h1 + rise); L = np.hypot(ey, rise + sl * o); q = [a, b, c_, f][::s * -1] if s > 0 else [a, b, c_, f]; uv = np.array([[0, L], [w + 2 * o, L], [w + 2 * o, 0], [0, 0]]) / (2.4 if not mine else 1.9); uv = uv[::-1] if s > 0 else uv; quad([p + [0, 0, .10] for p in q], [RUST if mine else ROOF, 255, 0, 0], None, uv); quad([p + [0, 0, -.08] for p in q[::-1]], [PLANK, 110, 0, 0], None, uv[::-1])
        for a_, b_ in ((a, b), (b, c_), (f, a)): t_ = b_ - a_; box((a_ + b_) / 2 + [0, 0, .01], (np.linalg.norm(t_) + .06, .07, .24), [PLANK, 215, 0, 0], axes(t_), 1.5)   # boards along the edge of the roof
        for k in np.arange(-w / 2 - o + .3, w / 2 + o - .1, .85): p0, p1 = e(k, s * (d / 2 - .15), h1 + sl * .15 - .10), e(k, s * (ey - .06), h1 - sl * (o - .06) - .10); box((p0 + p1) / 2, (np.linalg.norm(p1 - p0), .10, .14), [PLANK, 175, 0, 0], axes(p1 - p0), 1.4)   # rafters
        if not mine: [tubes([e(-w / 2 - o + .1, s * ey * t, h1 + rise - (rise + sl * o) * t + .17), e(w / 2 + o - .1, s * ey * t, h1 + rise - (rise + sl * o) * t + .17)], .055, [PLANK, 215, 0, 0], 5) for t in (.33, .72)]; [box(e(k + r.uniform(-.3, .3), s * ey * .70, h1 + rise - (rise + sl * o) * .70 + .24), (.34, .30, .16), [WALL, 240, 0, 0], R @ yawm(r.uniform(0, 3)), 2.) for k in np.arange(-w / 2, w / 2 + .1, 1.6)]   # poles and stones that hold the shingles down
    tubes([e(-w / 2 - o, 0, h1 + rise + .13), e(w / 2 + o, 0, h1 + rise + .13)], .10, [RUST if mine else PLANK, 225, 0, 0], 6); X_, Y_ = R @ [1., 0, 0], R @ [0, 1., 0]; mid = h0 + (h1 - h0) * .50
    for s in (-1, 1):
        A_ = list(np.arange(-w / 2 + 1.35, w / 2 - 1., 2.05)); door = int(r.integers(len(A_))) if s < 0 or mine else -1
        for k, a in enumerate(A_):
            if k == door: box(e(a, s * (d / 2 + .01), h0 + .98), (.98, .10, 1.96), [PLANK, 200, 0, 0], R, 1.1, 2); [box(e(a + q * .55, s * (d / 2 + .03), h0 + 1.0), (.12, .14, 2.1), [PLANK, 240, 0, 0], R, 1.4, 2) for q in (-1, 1)]; box(e(a, s * (d / 2 + .03), h0 + 2.06), (1.24, .14, .13), [PLANK, 240, 0, 0], R, 1.4); [box(e(a, s * (d / 2 + .30 + .3 * q), h0 - .12 - .22 * q), (1.5, .36, .24), [WALL, 240, 0, 0], R, 2.) for q in range(max(1, int(h0 / .22)))]
            else: window(e(a, s * (d / 2 + .012), mid), Y_ * s, X_)
        window(e(s * (w / 2 + .012), -d * .24, mid), X_ * s, Y_); window(e(s * (w / 2 + .012), d * .24, mid), X_ * s, Y_)
        if not mine:   # balcony below the gable, with a window behind it
            window(e(s * (w / 2 + .012), 0, h1 + rise * .36), X_ * s, Y_, .66, .80, False); zb_ = h1 - .16; box(e(s * (w / 2 + .42), 0, zb_), (.86, d * .74, .10), [PLANK, 220, 0, 0], R, 1.4, 1); [box(e(s * (w / 2 + .40), q * d * .34, zb_ - .22), (.8, .13, .16), [PLANK, 200, 0, 0], axes(R @ [s, 0, .45]), 1.4) for q in (-1, 0, 1)]; box(e(s * (w / 2 + .82), 0, zb_ + .92), (.10, d * .74, .09), [PLANK, 235, 0, 0], R, 1.4, 1)
            for q in np.arange(-d * .36, d * .361, .16): box(e(s * (w / 2 + .82), q, zb_ + .47), (.035, .10, .84), [PLANK, 225, 0, 0], R, 1.2, 2)
    q = int(r.integers(2)) * 2 - 1   # firewood below the eaves
    if not mine:
        for k in range(15):
            for j in range(4 - (k > 11)): p = e(-w / 2 + 1.0 + k * .19 + .09 * (j % 2), -q * 0 + (d / 2 + .30), (lo - z) * .2 + .10 + j * .165); tubes([p - Y_ * .17, p + Y_ * .17], .088, [BARK if (k + j) % 3 else PLANK, 200 + int(r.integers(40)), 0, 0], 6)
    c = e(w * .27, d * .17, 0); box(c + [0, 0, h1 + rise * .72 + .35], (.72, .72, rise * .6 + 1.4), [WALL, 235, 0, 0], R, 2.); box(c + [0, 0, h1 + rise * 1.02 + 1.05], (.90, .90, .12), [CONC, 235, 0, 0], R); [box(c + R @ [a_ * .30, b_ * .30, 0] + [0, 0, h1 + rise * 1.02 + 1.22], (.12, .12, .24), [WALL, 235, 0, 0], R) for a_ in (-1, 1) for b_ in (-1, 1)]; box(c + [0, 0, h1 + rise * 1.02 + 1.38], (.92, .92, .07), [CONC, 235, 0, 0], R)
    stand(x, y, w, d, 5, yaw, lo - .5); place.append((x, y, w * .75))
nh = 0
for q0 in SECT:
    if q0['k'] != 'vila': continue
    for sd in (-1, 1):
        i = q0['a'] + 14 + (6 if sd > 0 else 0)
        while i < q0['b'] - 8:
            w_, d_ = U(7.5, 10.5), U(6., 7.4); o = HW[i] + d_ / 2 + U(2.2, 4.); p = P[i] + RT[i] * sd * o; yaw = float(np.arctan2(TG[i][1], TG[i][0])) + U(-.12, .12)
            if off(*p) > d_ / 2 + .8 and offc(*p) > d_ / 2 + 2 and free(*p, 4.5): hut(*p, yaw, w_, d_, U(1., 1.45)); nh += 1
            i += int(w_ + U(3.5, 8))
        last = None   # a fence of rails along the street
        for i in range(q0['a'] + 6, q0['b'] - 4, 3):
            p = P[i] + RT[i] * sd * (HW[i] + .7); e = np.array([*p, ground(*p)])
            if offc(*p) < 2.: last = None; continue
            box(e + [0, 0, .5], (.12, .12, 1.3), [PLANK, 225, 0, 0], yawm(0), 1.2, 2)
            if last is not None and (i // 3) % 7: d = e - last; L_ = np.linalg.norm(d); [box((e + last) / 2 + [0, 0, h_], (L_, .05, .13), [PLANK, 235, 0, 0], axes(d), 1.4, 0) for h_ in (.45, .92)]; solid.append([*((e + last) / 2)[:2], L_ / 2, .12, float(np.arctan2(d[1], d[0])), min(e[2], last[2]) - .3, 1.35])
            last = e
built = True
for q in SECT: q['k'] == 'vila' and [crowd((q['a'] + q['b']) // 2, sd, 150, 60, 4.) for sd in (-1, 1)]
for q0 in SECT:   # bales of straw in the meadows
    if q0['k'] != 'campo' or LAND != 7: continue
    for _ in range(16):
        i = int(U(q0['a'] + 10, q0['b'] - 20)); o = U(-1.25, 1.25) * HW[i]; x, y = P[i] + RT[i] * o
        if clear_(i, o) < 4.6 or busy[i] or offc(x, y) < 3 or not free(x, y, 3.) or np.hypot(TREES[:, 0] - x, TREES[:, 1] - y).min() < 2.4: continue
        a_ = U(0, 3.14); d = np.array([np.cos(a_), np.sin(a_), 0]) * .62; c = np.array([x, y, ground(x, y) + .68]); tubes([c - d, c + d], .74, [STRAW, 245, 0, 0], 16, True, 1.1); stand(x, y, 1.24, 1.4, 1.75, a_); place.append((x, y, 1.))
for i, n in ((20, 1), (F0 - 10, 3)):
    for k in range(n):
        for sd in ((1, -1) if (nh % 2) else (-1, 1)):
            q, j = seek(i, sd, 5.2, 70, 60, 6.)
            if q is not None: hut(*q, float(np.arctan2(TG[j][1], TG[j][0])) + U(-.3, .3), U(7, 10), U(5.5, 6.8)); nh += 1; break
# --- a chair lift straight up the hill -------------------------------------------------------------------------------------------------------
best = None
for x in np.arange(-300, 301, 20):   # over ridges and valleys: the fewer and lower pylons the better
    a, b = np.array([x, 470.]), np.array([x + 40., -455.]); L_ = np.linalg.norm(b - a); q = a + (b - a) * np.linspace(0, 1, 232)[:, None]; zg = np.array([ground(*p) for p in q]); of = np.array([off(*p) for p in q]); ok = (of > 7) & (np.array([offc(*p) for p in q]) > 5); need = zg + np.where(of < 3, 8.5, 5.); e = lambda z_, u: z_; at_ = [int(np.nonzero(ok)[0][0]), int(np.nonzero(ok)[0][-1])]
    for _ in range(60):
        worst = None
        for u, v in zip(at_[:-1], at_[1:]):
            if v - u < 8: continue
            w = np.arange(u, v + 1); t = (w - u) / (v - u); c = (zg[u] + 11.3) * (1 - t) + (zg[v] + 11.3) * t - 2.6 * 4 * t * (1 - t) * min(1, (v - u) / 18) - need[u:v + 1]; m = [k for k in range(3, v - u - 2) if ok[u + k]]
            if m and (c.min() < 0 or v - u > 45): k = min(m, key=lambda k: c[k] + .02 * abs(k - (v - u) / 2)); worst = (c.min(), u + k) if worst is None or c.min() < worst[0] else worst
        if worst is None or len(at_) > 26: break
        at_ = sorted(at_ + [worst[1]])
    bad = 0
    for u, v in zip(at_[:-1], at_[1:]): w = np.arange(u, v + 1); t = (w - u) / (v - u); c = (zg[u] + 11.3) * (1 - t) + (zg[v] + 11.3) * t - 2.6 * 4 * t * (1 - t) * min(1, (v - u) / 18) - need[u:v + 1]; bad += np.maximum(0, -c).sum()
    if best is None or bad + len(at_) < best[0]: best = (bad + len(at_), a, b, [q[k] for k in at_])
_, a, b, PY = best; ZT = []; n = len(PY) - 1; d2 = norm(b - a); r2 = np.array([d2[1], -d2[0]]); print('lift: pylons', n + 1, 'score', round(best[0], 1))
for k in range(n + 1):
    q = PY[k]; z = ground(*q); h = 11.5; tubes([[*q, z - 1], [*q, z + h]], [.42, .26], [PLAIN, 235, GREY, 0], 12); box([*q, z + h], (.35, 5.2, .35), [PLAIN, 240, GREY, 0], yawm(np.arctan2(d2[1], d2[0]))); ZT.append(np.array([*q, z + h - .15])); stand(*q, .8, .8, 9); [[tubes([[*(q + r2 * s * 2.35 + d2 * t), z + h - .32], [*(q + r2 * s * 2.42 + d2 * t), z + h - .32]], .17, [PLAIN, 230, BLACK, 0], 8) for t in (-.8, -.27, .27, .8)] for s in (-1, 1)]; box([*q, z + .1], (1.6, 1.6, .5), [CONC, 220, 0, 0])
for s in (-1, 1):
    for k in range(n):
        p, q = ZT[k] + [*(r2 * s * 2.38), 0], ZT[k + 1] + [*(r2 * s * 2.38), 0]; u = np.linspace(0, 1, 13); c = p + (q - p) * u[:, None]; c[:, 2] -= 2.6 * 4 * u * (1 - u) * min(1, np.linalg.norm(q - p) / 72); tubes(c, .026, [PLAIN, 255, BLACK, 0], 5, False)
        nc = max(1, round(np.linalg.norm(q - p) / 17))
        for m in range(nc):   # chairs
            t = (m + .5 + .25 * (s > 0)) / nc; i = t * 12; j = int(i); g = c[j] + (c[min(12, j + 1)] - c[j]) * (i - j); R = yawm(np.arctan2(d2[1], d2[0])); w = lambda x, y, z: g + R @ [x, y, z]; tubes([w(0, 0, 0), w(0, .35 * s, -.5), w(0, .35 * s, -1.9), w(0, 0, -2.0)], .035, [PLAIN, 240, GREY, 0], 6); box(w(0, 0, -2.75), (.45, 1.9, .06), [PLAIN, 235, TEAL, 0], R); box(w(-.24 * s, 0, -2.4), (.05, 1.9, .6), [PLAIN, 235, TEAL, 0], R); [tubes([w(0, 0, -2.0), w(0, e * .95, -2.0), w(0, e * .95, -2.75)], .025, [PLAIN, 240, GREY, 0], 5) for e in (-1, 1)]
# --- what lies in the way (world.py says where): solids that throw whoever runs into them; signs before them
TR = W.get('traps', []); way = lambda i, o: P[i] + RT[i] * o
def trunk(i, sd, n):
    a0, a1 = sd * (HW[i] + .5), sd * n; L = abs(a0 - a1); k = max(4, int(L / .8)); u = np.linspace(0, 1, k + 1); sk = U(-.16, .16) * L; r = .30 - .10 * u + .035 * np.exp(-u * L / .5) + .010 * np.sin(u * L * 2.3 + i); xy = P[i] + RT[i] * (a0 + (a1 - a0) * u)[:, None] + TG[i] * (sk * (u - .5) + .05 * np.sin(u * 5 + i))[:, None]; g_ = np.array([ground(*q) for q in xy]); f = np.polyfit(u, g_, 1); z = np.polyval(f, u) + r * .9; z += np.clip((g_ + r * .62 - z).max(), -.1, .16) + .02 * np.sin(u * 7 + i); p = np.column_stack([xy, z]); tubes(p, r, [BARK, 245, 0, 0], 14, False, .7); d = norm(p[-1] - p[-2]); A = axes(d)
    q = np.arange(12) / 12 * 6.2832; e = p[-1]; rag = np.array([U(.0, .22) for _ in q]); rim = e + (np.cos(q)[:, None] * A[:, 1] + np.sin(q)[:, None] * A[:, 2]) * r[-1] * .97 + d * rag[:, None]; S.add(np.concatenate([[e + d * .02], rim]), d, [[0, 1 + j, 1 + (j + 1) % 12] for j in range(12)], [PLAIN, 235, WOOD, 0], np.zeros((13, 2)))   # where it broke
    for m in range(int(L * 2.2)):   # stubs of branches
        j = int(rng.integers(1, k)); t = U(-.4, 3.5); g = norm(np.cos(t) * A[:, 1] * np.sign(A[2, 2] or 1) + np.sin(t) * np.array([0, 0, 1.]) + d * U(.2, .7)); l = U(.10, .75) * (.5 + .8 * j / k); tubes([p[j] + g * r[j] * .6, p[j] + g * (r[j] + l * .6), p[j] + g * (r[j] + l) + [0, 0, .06 * l]], np.array([.05, .034, .012]) * U(.7, 1.2), [BARK, 225, 0, 0], 6, True, .5)
    c = p[0] - d * .1; A0 = axes(-d); m = 9   # the plate of roots at the foot
    for j in range(15): t = j / 15 * 6.2832 + U(-.15, .15); g = np.cos(t) * A0[:, 1] + np.sin(t) * A0[:, 2]; l = U(.55, 1.0); c2 = c + g * l * .6 - d * U(-.05, .25); tubes([c + g * .10, c + g * l * .35 - d * .1, c2, c2 + g * l * .4 - d * U(-.2, .35) + [0, 0, U(-.2, .1)]], np.array([.12, .08, .05, .012]) * U(.8, 1.2), [BARK, 200, 0, 0], 6, False, .5)
    y = float(np.arctan2(*(xy[-1] - xy[0])[::-1])); e_ = int(np.ceil(L / 1.8)); [solid.append([*(xy[0] + (xy[-1] - xy[0]) * (b + .5) / e_), L / e_ / 2 + .14, .27, y, float(np.interp((b + .5) / e_, u, z)) - .5, .5 + float(np.interp((b + .5) / e_, u, r)) - .02, 1]) for b in range(e_)]
def rubble(i, sd, n, ice=False):
    a0, a1 = sd * (HW[i] + .8), sd * (n + .45); L = abs(a0 - a1); o = 0.; put = lambda q, s: chunk(*q, s, int(U(0, 1e6))) if ice else rock(*q, s, U(.12, .34), False)
    while o < L:   # the ones that throw a rider, large and small as they fell
        u = o / L; s = (U(.27, .50) if ice else U(.42, .74)) + (.12 if ice else .30) * (1 - u) ** 2; q = way(i, a0 + (a1 - a0) * min(1, u)) + TG[i] * U(-.75, .75) * (.4 + .6 * (u < .9)); put(q, s); z = ground(*q); solid.append([*q, s * .84, s * .80, 0., z - .4, .4 + s * (1.12 if ice else .60), 1]); o += s * U(1.0, 1.75)
    for _ in range(int(L * 1.6)): put(way(i, a0 + (a1 - a0) * U(0, 1.04)) + TG[i] * U(-1.7, 1.7), U(.14, .27))
    for _ in range(int(L * 5)): put(way(i, a0 + (a1 - a0) * U(0, 1.15)) + TG[i] * rng.normal(0, 1.5), U(.04, .12))
def chunk(x, y, s, seed):   # a block broken off the glacier: flat faces, sharp edges
    r = np.random.default_rng(seed); v = np.array([[a, b, c] for c in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float) * [r.uniform(.8, 1.35), r.uniform(.7, 1.05), r.uniform(.55, .95)] * s * r.uniform(.62, 1.10, (8, 3)); R = yawm(r.random() * 6.28) @ axes([1, r.normal(0, .3), r.normal(0, .3)]); v = v @ R.T + [x, y, ground(x, y) + s * U(.25, .5)]
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): q = v[list(f)]; [S.add(q[list(t)], norm(np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]])), [[0, 1, 2]], [PLAIN, int(r.integers(205, 255)), ICE, 4 if f != (4, 5, 6, 7) else 0], np.zeros((3, 2))) for t in ((0, 1, 2), (0, 2, 3))]
def hurdle(i, sd, n):   # a low board of the sponsor on feet, padded on top
    a0, a1 = sd * (HW[i] + .4), sd * n; L = abs(a0 - a1); k = max(1, round(L / 2.4)); w = L / k; Y = yawm(np.arctan2(RT[i][1], RT[i][0]))
    for j in range(k):
        q = way(i, a0 + (a1 - a0) * (j + .5) / k); z = ground(*q); [board([*(q + TG[i] * e * .055), z + .27], TG[i] * e, w - .06, .40, ROW(2, (j + (e > 0)) % 2, 2), LORE) for e in (-1, 1)]; box([*q, z + .27], (w - .04, .10, .44), [PLAIN, 235, LORE, 0], Y); tubes([[*(q - RT[i] * (w / 2 - .02)), z + .50], [*(q + RT[i] * (w / 2 - .02)), z + .50]], .062, [CLOTH, 250, LAG if j % 2 else CREAM, 0], 10); [box([*(q + RT[i] * e * (w / 2 - .25)), z + .03], (.10, .62, .07), [PLAIN, 230, GREY, 0], Y) for e in (-1, 1)]
        solid.append([*q, w / 2 + .1, .10, float(np.arctan2(RT[i][1], RT[i][0])), z - .3, .84, 1])
for i, sd, n, k in TR:
    (hurdle if k == 3 else trunk if k == 0 else rubble)(i, sd, n, *([True] if k == 2 else [])); j = max(20, i - 30)
    if not inside(j, DK + ROOFS, 3): small(j, sd, 7, .9)
for i, sd in W.get('rolls', []):
    j = max(20, i - 34); [small(j, e, 7, .9) for e in (-1, 1) if not inside(j, DK + ROOFS, 3)]
print('traps', len(TR), 'huts', nh, 'tents', nt, 'people', len(FANS), 'corners', S.k, 'faces', sum(map(len, S.t)), 'solids', len(solid))
# --- write -----------------------------------------------------------------------------------------------------------------------------------
v, n, t, a, uv = (np.concatenate(q) for q in (S.v, S.n, S.t, S.a, S.uv)); g = n / np.abs(n).sum(1, keepdims=True); o = np.where(n[:, 2:] < 0, (1 - np.abs(g[:, 1::-1])) * np.where(g[:, :2] >= 0, 1, -1), g[:, :2]); d = np.zeros(len(v), [('p', '<f4', 3), ('n', '<i2', 2), ('a', 'u1', 4), ('uv', '<f4', 2)]); d['p'] = v; d['n'] = np.round(o * 32767); d['a'] = a; d['uv'] = uv; blob = d.tobytes(); more = {}; at = len(blob); blob += t.astype('<u4').tobytes()
if FANS:
    f = np.array(FANS, float); key = np.floor(f[:, 0] / 24) * 1e6 + np.floor(f[:, 1] / 24) * 1e2 + f[:, 7]; f = f[np.argsort(key, kind='stable')]; sq = np.floor(f[:, :2] / 24).astype(int); sid = sq[:, 0] * 10000 + sq[:, 1]; parts = []
    for k in np.unique(sid): w = np.nonzero(sid == k)[0]; e = f[w]; c = (e[:, :2].min(0) + e[:, :2].max(0)) / 2; parts.append(dict(x=float(c[0]), y=float(c[1]), z0=float(e[:, 2].min() - .3), z1=float(e[:, 2].max() + 2.4), r=float(np.hypot(*np.ptp(e[:, :2], axis=0)) / 2 + .8), n=[[int(w[0] + np.nonzero(e[:, 7] == j)[0][0]), int((e[:, 7] == j).sum())] if (e[:, 7] == j).any() else [0, 0] for j in range(3)]))
    d = f.astype('<f4'); d[:, 4] = rng.permutation(len(d)); d[:, 7] = 0; more['crowd'] = dict(at=len(blob), n=len(d), parts=parts); blob += d.tobytes()
# what rolls: a boulder, a ball of snow, a trunk cut to length; round the origin, 1 = its radius (a trunk: metres)
balls = {}; still = dict(v=0, i=at, nv=len(v), ni=int(t.size))
for lod in (0, 1):
    S = Mesh(); Zr = np.zeros(3)
    if LAND == 7:
        u = np.linspace(-1.35, 1.35, 7); tubes(np.column_stack([u, .012 * np.sin(u * 3), .012 * np.cos(u * 2)]), .27 + .012 * np.sin(u * 7), [BARK, 250, 0, 0], 18 if not lod else 9, False, .7); q = np.arange(18) / 18 * 6.2832
        for e in (-1, 1): [S.add(np.concatenate([[[e * (1.35 + h), 0, 0]], np.column_stack([np.full(18, e * (1.35 + h)), np.cos(q) * w, np.sin(q) * w])]), [e, 0, 0], [[0, 1 + j, 1 + (j + 1) % 18][::e] for j in range(18)], [PLAIN, l_, c_, 0], np.zeros((19, 2))) for w, h, l_, c_ in ((.272, 0., 200, BROWN), (.245, .003, 250, WOOD), (.12, .005, 215, WOOD))]
        for e, t in ((-.8, .4), (-.1, 2.6), (.6, 4.4), (.95, 1.2)): g = np.array([.25, np.cos(t), np.sin(t)]); tubes([[e, 0, 0] + g * .2, [e, 0, 0] + g * .33], [.045, .035], [BARK, 235, 0, 0], 7, True, .5)
    else:
        p, nn, tt, fn = boulder(26, 3 if not lod else 2) if LAND == 6 else (lambda q: (q[0] * (1 + .045 * np.sin(q[0] @ np.array([5., 3., 1.])) + .035 * np.sin(q[0] @ np.array([-2., 6., 7.])) + .02 * np.sin(q[0] @ np.array([13., -9., 11.])))[:, None], q[0], q[1], None))(ico(3 if not lod else 2))
        if LAND == 6:
            p = p / np.linalg.norm(p, axis=1).max() * 1.06; ax = np.abs(fn).argmax(1); w = p[tt]; uv = np.where((ax == 2)[:, None, None], w[:, :, :2], np.where((ax == 0)[:, None, None], w[:, :, 1:], w[:, :, ::2])) / 2.; S.add(w.reshape(-1, 3), nn[tt].reshape(-1, 3), np.arange(tt.size).reshape(-1, 3), [ROCK, 235, 0, 7], uv.reshape(-1, 2))
        else: S.add(p, nn, tt, [PLAIN, 245, WHITE, 5], p[:, :2])
    v_, n_, t_, a_, uv_ = (np.concatenate(q) for q in (S.v, S.n, S.t, S.a, S.uv)); g = n_ / np.abs(n_).sum(1, keepdims=True); o = np.where(n_[:, 2:] < 0, (1 - np.abs(g[:, 1::-1])) * np.where(g[:, :2] >= 0, 1, -1), g[:, :2]); d = np.zeros(len(v_), [('p', '<f4', 3), ('n', '<i2', 2), ('a', 'u1', 4), ('uv', '<f4', 2)]); d['p'] = v_; d['n'] = np.round(o * 32767); d['a'] = a_; d['uv'] = uv_; balls[f'ball{lod}'] = dict(v=len(blob), i=len(blob) + d.nbytes, nv=len(v_), ni=int(t_.size)); blob += d.tobytes() + t_.astype('<u4').tobytes()
json.dump(dict(meshes=dict(static=still, **balls), solids=[[round(float(q), 3) for q in s] for s in solid], colors=[c + [1] for c in COL], lamps=[], glow=[[round(float(q), 2) for q in g] for g in GLOW], light=None, **more), open(OUT + 'props.json', 'w')); open(OUT + 'props.bin', 'wb').write(blob); print('written', len(blob) // 1000, 'kB')
