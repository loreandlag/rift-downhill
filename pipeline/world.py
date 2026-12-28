"""The mountains: trail, ground, materials, trees and loose things -> public/assets/<name>/.
World space: X east, Y north, Z up, metres; 1024 x 1024 m round 0,0 and the far land out to +-4096 m.
    /Applications/Blender.app/Contents/MacOS/Blender -b --python pipeline/world.py -- serra|canyon|crista
(any Python with numpy will do as well: python3 pipeline/world.py serra)"""
import numpy as np, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import courses
NAME = sys.argv[-1]; C = courses.COURSES[NAME]; OUT = f'{HERE}/../public/assets/{NAME}'; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(C['seed']); t0 = time.time()
N, SIZE = 2048, 1024.
_p = rng.permutation(512); _g = np.stack([np.cos(np.arange(512) * 2.399), np.sin(np.arange(512) * 2.399)], 1).astype('f4')
def noise(x, y, f, seed=0):
    x, y = x * f + seed * 17.3, y * f + seed * 9.1; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j
    def g(a, b): h = _g[_p[(_p[(i + a) & 511] + j + b) & 511]]; return h[..., 0] * (u - a) + h[..., 1] * (v - b)
    s, t = u*u*u*(u*(u*6-15)+10), v*v*v*(v*(v*6-15)+10); return ((g(0,0)*(1-s) + g(1,0)*s)*(1-t) + (g(0,1)*(1-s) + g(1,1)*s)*t) * 1.5
def fbm(x, y, f, o=4, seed=0): return sum(noise(x, y, f * 2.03**k, seed + k) * .5**k for k in range(o))
def ridge(x, y, f, o=5, seed=0):
    """Sharp crests with worn flanks: every finer octave is weaker in the hollows."""
    s = 0; w = 1.; a = 1.
    for k in range(o): n = (1 - np.abs(noise(x, y, f * 2.07**k, seed + k)) * 1.5); n = np.clip(n, 0, 1) ** 2; s = s + n * a * w; w = np.clip(n * 1.6, 0, 1); a *= .5
    return s / 1.6
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t*t*(3-2*t)
def blur(a, s):
    """Gaussian blur by the way of frequencies; the picture is mirrored at its edges."""
    p = int(s * 4) + 1; b = np.pad(a, p, mode='reflect'); h, w = b.shape; fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; return np.fft.irfft2(np.fft.rfft2(b) * np.exp(-2 * (np.pi * s) ** 2 * (fx**2 + fy**2)), s=(h, w))[p:-p, p:-p].astype('f4')
def blur1(a, s): k = np.arange(-int(s*4)-1, int(s*4)+2); g = np.exp(-k*k / (2*s*s)); g /= g.sum(); n = len(k) // 2; return np.convolve(np.pad(a, n, mode='edge'), g, 'valid')
def spline(p, step=1.):
    """Smooth curve through points (centripetal, natural ends), one point every metre."""
    p = np.asarray(p, float); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .5)]); h = np.diff(t); n = len(p); A = np.zeros((n, n)); B = np.zeros_like(p); A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1): A[i, i-1:i+2] = h[i-1], 2 * (h[i-1] + h[i]), h[i]; B[i] = 6 * ((p[i+1] - p[i]) / h[i] - (p[i] - p[i-1]) / h[i-1])
    m = np.linalg.solve(A, B); q = np.linspace(0, t[-1], 24000); i = np.clip(np.searchsorted(t, q, 'right') - 1, 0, n - 2); a, b, H = (t[i+1] - q)[:, None], (q - t[i])[:, None], h[i][:, None]
    f = (m[i] * a**3 + m[i+1] * b**3) / (6*H) + (p[i] / H - m[i] * H / 6) * a + (p[i+1] / H - m[i+1] * H / 6) * b; l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(f, axis=0), axis=1))]); k = int(round(l[-1] / step)); s = np.linspace(0, l[-1], k + 1); return np.stack([np.interp(s, l, f[:, c]) for c in range(p.shape[1])], 1)
def frame(P):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; h = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); return T, np.stack([T[:, 1], -T[:, 0]], 1), blur1(np.gradient(h), 3.)
# --- the trail ------------------------------------------------------------------------------------------------------
def hooked(P):
    """Sharp bends that ask for the brakes: the way swings out round a spur of rock and back (1), or out on one side and then on the other (2)."""
    tot = sum(q[1] for q in C['plan']); at_ = 0; want = []
    for q in C['plan']: want += [((at_ + f[1] * q[1]) / tot, f[2], f[3], f[4] if len(f) > 4 else 18.5) for f in q[2] if f[0] == 'hook']; at_ += q[1]
    marks = []
    for fr, A, form, Rc in sorted(want, reverse=True):   # from the end, so that what comes before keeps its place
        T, R, K = frame(P); M = len(P); a_ = abs(A); sg = np.sign(A); th = np.radians(64 if Rc < 16 else 57); run = a_ / np.tan(th); top = Rc * 1.18; off = [(0, 0), (run, a_), (run + top, a_)]
        if form == 2: b_ = a_ * .92; r2 = (a_ + b_) / np.tan(th); off += [(run + top + r2, -b_), (run + 2 * top + r2, -b_), (run + 2 * top + r2 + b_ / np.tan(th), 0)]
        else: off += [(2 * run + top, 0)]
        L = off[-1][0]; w = int(fr * (M - 1) - L / 2); i0 = min(range(max(50, w - 45), min(M - int(L) - 60, w + 46)), key=lambda i: np.abs(K[i - 22:i + int(L) + 22]).max() + .00012 * abs(i - w)); i1 = i0 + int(round(L)); a, b = P[i0], P[i1]; d = (b - a) / np.linalg.norm(b - a); n = np.array([d[1], -d[0]]) * sg; k = np.linalg.norm(b - a) / L; pts = [P[i0 - 34]] + [a + d * u * k + n * v for u, v in off] + [P[i1 + 34]]; way = [pts[0]]
        for q0, q1, q2 in zip(pts, pts[1:], pts[2:]):   # corners rounded with one radius
            u, v = q0 - q1, q2 - q1; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; tn = np.arccos(np.clip(-u @ v, -1, 1))
            if tn < .02: way.append(q1); continue
            r_ = min(Rc, .49 * min(lu, lv) / np.tan(tn / 2)); t_ = r_ * np.tan(tn / 2); c = q1 + (u + v) / np.linalg.norm(u + v) * r_ / np.cos(tn / 2); s0, s1 = q1 + u * t_ - c, q1 + v * t_ - c
            for e in np.linspace(0, 1, 12): g = (s0 * np.sin((1 - e) * tn) + s1 * np.sin(e * tn)) / np.sin(tn); way.append(c + g)
        way.append(pts[-1]); X_ = np.concatenate([P[:i0 - 34], np.array(way), P[i1 + 35:]]); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X_, axis=0), axis=1))]); keep = np.concatenate([[True], np.diff(l) > 1e-6]); X_, l = X_[keep], l[keep]; f = np.arange(0, l[-1], .25); f = np.stack([blur1(np.interp(f, l, X_[:, c]), 9.) for c in (0, 1)], 1); near_ = lambda p: int(np.argmin(((f - p) ** 2).sum(1)))
        ia, ib = near_(a), near_(b); l2 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(f, axis=0), axis=1))]); m = int(round(l2[-1])); s = np.linspace(0, l2[-1], m + 1); P2 = np.stack([np.interp(s, l2, f[:, c]) for c in (0, 1)], 1); g = len(P2) - M; marks = [(p + g, q + g, r, e) for p, q, r, e in marks] + [(int(l2[ia]), int(l2[ib]), int(sg) * form, Rc)]; P = P2
    return P, sorted(marks)
P, HOOK = hooked(spline(C['cp'])); T, R, K = frame(P); M = len(P); print('hooks', HOOK); S = np.arange(M, dtype=float); print(NAME, 'length', M, 'tightest radius', round(1 / np.abs(K).max(), 1))
g0_ = np.linalg.lstsq(np.stack([P[:, 0], P[:, 1], np.ones(M)], 1), -S, rcond=None)[0]; low = np.sign(-(R @ g0_[:2])); low = np.sign(blur1(low, 25) + 1e-9)   # the side on which the mountain falls: +1 right
def bent(i, a=-10, b=34): return np.abs(K[max(0, i + a):max(1, i + b)]).max()
# stretches after each other; what is measured in metres in the plan is stretched so that the whole fits
KD = courses.KIND; PLAN = C['plan']; f_ = (M - 1) / sum(q[1] for q in PLAN); SEC = []; at_ = 0.
for q in PLAN: d = dict(KD[q[0]], **(q[3] if len(q) > 3 else {})); SEC.append(dict(k=q[0], a=at_, b=at_ + q[1] * f_, f=q[2], d=d)); at_ += q[1] * f_
def lay(get, s): a = np.zeros(M); [a.__setitem__(slice(int(round(q['a'])), int(round(q['b'])) + 1), get(q)) for q in SEC]; return blur1(a, s)
hw = lay(lambda q: q['d']['hw'], 7.); hw += .55 * noise(S, S * 0, 1/85, 5) * np.clip(hw - 4.5, 0, 2) / 2; WL, WR = np.zeros(M), np.zeros(M)
for q in SEC:   # the way draws in before a bridge or a tunnel, not at its mouth
    if 'deck' in q['d'] or 'roof' in q['d']: a_, b_ = int(q['a']), int(q['b']); hw = np.minimum(hw, q['d']['hw'] + .6 + .42 * np.maximum(0, np.maximum(a_ - 6 - S, S - b_ - 2)))
for q in SEC:
    i, j = int(round(q['a'])), int(round(q['b'])) + 1; w0, w1 = q['d']['w']; v = 1 + .35 * noise(S[i:j], S[i:j] * 0, 1/42, 21)
    if w1 < 0 < w0: r_ = low[i:j] > 0; WL[i:j], WR[i:j] = np.where(r_, w0, w1) * v, np.where(r_, w1, w0) * v
    else: WL[i:j], WR[i:j] = w0 * v, w1 * (1 + .35 * noise(S[i:j], S[i:j] * 0, 1/42, 22))
WL, WR = blur1(WL, 10.), blur1(WR, 10.); TIGHT = np.zeros(M)
for a_, b_, _, Rc in HOOK: hw = np.minimum(hw, (5.6 if Rc < 16 else 6.2) + .30 * np.maximum(0, np.maximum(a_ - 4 - S, S - b_ - 4))); TIGHT[a_ - 6:b_ + 7] = 1.
TIGHT = blur1(TIGHT, 4.); inner = sm(.022, .05, np.abs(blur1(K, 3.))) * TIGHT; turn = 6. * sm(.008, .026, np.abs(blur1(K, 6.))); WR += turn * (K > 0); WL += turn * (K < 0); IL, IR = blur1(inner * (K > 0), 5.), blur1(inner * (K < 0), 5.); sp_ = lambda a, k: a * (1 - np.clip(k * 1.6, 0, 1)) + np.maximum(a, 10.5) * np.clip(k * 1.6, 0, 1); WL, WR = blur1(sp_(WL, IL), 3.), blur1(sp_(WR, IR), 3.); RUN = lay(lambda q: q['d']['run'], 9.); RUN = RUN * (1 - TIGHT) + np.minimum(RUN, 6.5) * TIGHT; CUP = lay(lambda q: q['d']['cup'], 10.); ICE = lay(lambda q: q['d'].get('ice', 0), 8.); [CUP.__imul__(sm(4, 34, np.maximum(q['a'] - S, S - q['b']))) for q in SEC if q['d'].get('deck')];   # planks are flat, and so is the ground before them
FALL = lay(lambda q: q['d']['g'], 12.)   # outside of a bend the wall is higher
# spines: where the way parts, the ground rises in the middle
IW, IC, IH = np.zeros(M), np.zeros(M), np.zeros(M); SPL = []
for q in SEC:
    if 'isl' not in q['d']: continue
    w, h = q['d']['isl']; i, j = int(q['a'] + 26), int(q['b'] - 26); u = S[i:j]; e = np.minimum(sm(i, i + 34, u), sm(j, j - 30, u)); IW[i:j] = w * e * (1 + .22 * noise(u, u * 0, 1/28, 31)); IH[i:j] = h * e ** 1.5 * (1 + .4 * noise(u, u * 0, 1/24, 32)); IC[i:j] = 1.7 * noise(u, u * 0, 1/60, 33); SPL.append((i, j))
# how steep: slow in bends, fast between them
G = FALL * (1 + .42 * noise(S, S * 0 + 9, 1/140, 6) + .28 * noise(S, S * 0 + 4, 1/60, 8)) * (1 - .28 * sm(.012, .032, np.abs(blur1(K, 5)))); G *= .25 + .75 * sm(8, 45, S); G *= .10 + .90 * sm(M - 8, M - 75, S); G = blur1(np.clip(G, .14, 3), 8)
# what is built or broken: (kind, metre, size, middle, half width); a place near the wanted one where the way runs straight
feats, HOLE = [], []
for q in SEC:
    for ft in q['f']:
        if ft[0] == 'hook': continue
        L_ = q['b'] - q['a']; want = int(q['a'] + ft[1] * L_); c_ = [i for i in range(max(30, int(q['a'] + 12)), min(M - 80, int(q['b'] - 30)))]; i = min(c_, key=lambda i: abs(i - want) / 70 + 60 * max(0, bent(i, -8, 40 if ft[0] == 'step' else 26) - .009)); feats.append((ft[0], i, ft[2], ft[3] if len(ft) > 3 else None, ft[4] if len(ft) > 4 else None))
feats.sort(key=lambda q: q[1]); dz = np.zeros(M); stay = np.zeros(M); SIDE = []   # SIDE: profile along the way, middle (m), half width (m) or which side of the spine
def shape(k, a, u):
    """Height above the way, and what stays lower for good."""
    if k == 'kicker': return a * np.where(u <= 0, np.clip((u + 7.5) / 7.5, 0, 1) ** 1.8, np.clip(1 - u / 1.1, 0, 1)), -.55 * a * sm(1, 16, u)
    if k == 'table': return a * np.where(u <= 0, np.clip((u + 7) / 7, 0, 1) ** 1.6, np.where(u < 6, 1, 1 - sm(6, 14, u))), 0 * u
    if k == 'drop': return .22 * a * np.where(u <= 0, np.clip((u + 5) / 5, 0, 1) ** 2, np.clip(1 - u / .8, 0, 1)), -a * np.clip(u / .9, 0, 1)
    if k == 'step': L = 11 + 3.3 * a; return .30 * np.where(u <= 0, np.clip((u + 6) / 6, 0, 1) ** 2, np.clip(1 - u / .8, 0, 1)), -a * (.34 * np.clip(u / 1.3, 0, 1) + .66 * sm(.5, L, u))
    if k == 'rollers': return a * .5 * (1 - np.cos(np.clip(u, 0, 40) / 10 * 2 * np.pi)) * (u > 0) * (u < 40), 0 * u
    if k == 'whoops': return a * .5 * (1 - np.cos(np.clip(u, 0, 33) / 5.5 * 2 * np.pi)) * (u > 0) * (u < 33), 0 * u
    if k == 'gap': return 1.45 * np.where(u <= 0, np.clip((u + 8) / 8, 0, 1) ** 1.8, np.clip(1 - u / 1.1, 0, 1)), -1.7 * sm(0, a, u)
    if k == 'high': return a * sm(-64, -12, u) * np.where(u <= 0, 1, 1 - .36 * np.clip(u / 1.2, 0, 1) - .64 * sm(.5, 12 + 3.2 * a, u)), 0 * u   # one side climbs above the other and falls back to it
for k, s_, a, c, w in feats:
    d, st = shape(k, a, S - s_)
    if k == 'high': SIDE.append((d, c, None, s_)); continue
    if c is not None and k != 'gap': SIDE.append((d + st * sm(26, 16, S - s_), c * hw[s_], w, s_)); continue
    dz += d; stay += st
    if k == 'gap': HOLE.append(dict(a=s_, b=s_ + a, c=c * hw[s_], w=w))
drop = C['drop'] + stay[-1]; zb = -np.concatenate([[0], np.cumsum(G)[:-1]]); zb = zb / -zb[-1] * drop + C['drop'] / 2; z = zb + stay + dz; bank = np.clip(blur1(K, 5) * 13., -.36, .36) * sm(10, 40, S) * (1 - .62 * TIGHT)
grade = -np.gradient(blur1(zb, 5)); print('drop', C['drop'], 'grade mean', round(grade.mean(), 3), 'max', round(grade.max(), 3), 'built', [f"{f[0]}{f[1]}" for f in feats]); print('stretches', [f"{q['k']}{int(q['a'])}" for q in SEC])
DECK = [(int(q['a'] + 6), int(q['b'] - 6)) for q in SEC if q['d'].get('deck')]; ROOFS = [(int(q['a'] + 8), int(q['b'] - 8)) for q in SEC if q['d'].get('roof')]
# --- the quick lines: one past each side of the spines. Pulled straight like a string between the edges
def string(lo, hi):
    o = np.clip(np.zeros(M), lo, hi)
    for st, times in ((40, 260), (16, 420), (8, 420), (4, 300), (2, 120)):
        for _ in range(times): x, y = P[:, 0] + R[:, 0] * o, P[:, 1] + R[:, 1] * o; mx, my = (x[:-2*st] + x[2*st:]) / 2 - P[st:-st, 0], (y[:-2*st] + y[2*st:]) / 2 - P[st:-st, 1]; q = mx * R[st:-st, 0] + my * R[st:-st, 1]; o[st:-st] = np.clip(o[st:-st] + (q - o[st:-st]) * .5, lo[st:-st], hi[st:-st])
    return blur1(o, 3)
edge = np.minimum(hw - 1.3, 8.5 + 0 * hw); wide_ = blur1((IW > .3) * 1., 14) * 0 + np.where(IW > .02, hw - 1.8, edge); lo_, hi_ = -wide_, wide_.copy()
for d, c, w, s_ in SIDE:   # who jumps, jumps in the middle of the ramp: the string is led over some of them
    if w is not None and abs(c) < 4: j = slice(max(0, s_ - 26), s_ + 6); lo_[j], hi_[j] = np.maximum(lo_[j], c - w * .5), np.minimum(hi_[j], c + w * .5)
nl, nr = np.where(IW > .02, IC - IW - 1.5, hi_), np.where(IW > .02, IC + IW + 1.5, lo_); la, lb, ra, rb = lo_.copy(), np.minimum(hi_, nl), np.maximum(lo_, nr), hi_.copy()
for h in HOLE:   # one line takes the snow across the crevasse, the other the leap well beside it
    j = slice(int(h['a']) - 22, int(h['b']) + 7); one, two = ((la, lb), (ra, rb)) if h['c'] < 0 else ((ra, rb), (la, lb)); one[0][j], one[1][j] = h['c'] - h['w'] * .25, h['c'] + h['w'] * .25; e_ = -np.sign(h['c']); two[0][j], two[1][j] = sorted((h['c'] + e_ * (h['w'] + 4.5), h['c'] + e_ * (h['w'] + 13.)))
LL, LR = string(la, lb), string(ra, rb)
# --- what lies in the way. A trunk, fallen rock, blocks of ice or a low board over a part of the trail (0..2 nature, 3 board): there is always a gap, and whoever jumps gets over. And places where something comes rolling down from the wall
shut = (S < 170) | (S > M - 120) | (hw < 5.) | (np.abs(blur1(K, 6.)) > .0125)
for a_, b_ in [(max(0, int(i) - 34), int(i) + 24) for i in np.nonzero(IW > .01)[0]] + [(f[1] - 30, f[1] + 58) for f in feats] + [(h[0] - 32, h[1] + 48) for h in HOOK] + [(a - 26, b + 58) for a, b in DECK + ROOFS] + [(int(h['a']) - 40, int(h['b']) + 20) for h in HOLE]: shut[max(0, a_):b_] = True
for a_, b_ in C.get('keep', []): shut[a_:b_] = True   # where a short cut begins
rt = np.random.default_rng(C['seed'] + 5); ROLL, TRAP = [], []; far_ = lambda i, d: all(abs(i - q[0]) > d for q in ROLL + TRAP)
for i in sorted(range(M), key=lambda i: -max(WL[i], WR[i]) + 5. * rt.random()):   # from under the high walls
    if len(ROLL) < 4 and not shut[i] and not shut[max(0, i - 12):i + 16].all() and max(WL[i], WR[i]) > 5 and all(abs(i - q[0]) > 380 for q in ROLL): ROLL.append((i, 1 if WR[i] > WL[i] else -1))
for i in rt.permutation(M):
    if len(TRAP) >= 13 or shut[i] or not far_(i, 88): continue
    m_ = (LL[i] + LR[i]) / 2; sd = int(np.sign(m_)) if abs(m_) > .5 else (1 if rt.random() < .5 else -1); w = float(hw[i]); inner = w - min(9.6, 2 * w - max(3.6, .74 * w)); TRAP.append((int(i), sd, round(inner, 2), 0))
    if w > 8.4 and not shut[min(M - 1, i + 30)] and hw[i + 30] > 8.: TRAP[-1] = (int(i), sd, round(inner + 1., 2), 0); TRAP.append((int(i) + 30, -sd, round(float(hw[i + 30]) - w + inner + 1.3, 2), 0))
TRAP.sort(); ROLL.sort(); TRAP = [(s_, sd, n_, 3 if k % 4 == 2 else {7: 0, 6: 1, 5: 2}[C['land_id']]) for k, (s_, sd, n_, _) in enumerate(TRAP)]; print('traps', TRAP, 'rolls', ROLL)
for s_, sd, n_, _ in TRAP:   # the quick lines go through the gap
    for lo__, hi__ in ((la, lb), (ra, rb)):
        j = slice(s_ - 6, s_ + 5)
        if sd > 0: hi__[j] = np.minimum(hi__[j], n_ - 1.9); lo__[j] = np.minimum(lo__[j], hi__[j] - .2)
        else: lo__[j] = np.maximum(lo__[j], 1.9 - n_); hi__[j] = np.maximum(hi__[j], lo__[j] + .2)
LL, LR = string(la, lb), string(ra, rb)
# --- the other ways: steep chutes that cut a bend
def near(x, y): return int(np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2))
taken = np.zeros(M, bool); [taken.__setitem__(slice(max(0, int(q['a']) - (6 if q['k'] == 'racha' else 75)), int(q['b']) + 6), True) for q in SEC if q['k'] in ('racha', 'ponte', 'tunel')]; [taken.__setitem__(slice(f[1] - 14, f[1] + 40), True) for f in feats]; [taken.__setitem__(slice(a_ - 30, b_ + 30), True) for a_, b_, _, _ in HOOK]; [taken.__setitem__(slice(q[0] - 16, q[0] + 14), True) for q in TRAP + ROLL]
CUT = []; best = []
for a in range(110, M - 200, 5):
    if taken[a:a + 12].any(): continue
    for b in range(a + 130, min(a + 460, M - 90), 5):
        if taken[b - 12:b + 4].any() or sum(abs(h[2]) + 9 * (h[3] < 16) for h in HOOK if a < h[1] and b > h[0]) > C.get('skip', 0): continue
        d = np.hypot(*(P[b] - P[a])); u = (P[b] - P[a]) / d
        if (IW[a:b] > 0).any() or d < 60 or d / (b - a) > C.get('bow', .80) or u @ T[a] < .22 or u @ T[b] < .22: continue   # one can turn into it and out of it at speed
        best.append((min(b - a - d, 120) - .25 * d, a, b))
for _, a, b in sorted(best, reverse=True):
    if len(CUT) >= C.get('cuts', 4) or any(a < q['b'] + 160 and b > q['a'] - 160 for q in CUT): continue
    d = np.hypot(*(P[b] - P[a])); sa, sb = (np.sign((P[b] - P[a]) @ R[a]), np.sign((P[a] - P[b]) @ R[b])); A_, B_ = P[a] + R[a] * sa * hw[a] * .55, P[b] + R[b] * sb * hw[b] * .5; q = np.array([A_, A_ + T[a] * d * .22 + (B_ - A_) * .06, B_ - T[b] * d * .22 - (B_ - A_) * .06, B_]); Q = spline(q); T2, R2, K2 = frame(Q); m = len(Q); u = np.arange(m) / (m - 1); za, zb2 = zb[a] + stay[a], zb[b] + stay[b]; ga, gb_ = -grade[a] * m * .5, -grade[b] * m * .5
    w = 3*u*u - 2*u**3; zq = za * (1 - w) + zb2 * w + ga * (u**3 - 2*u*u + u) + gb_ * (u**3 - u*u); mid = min(range(int(m * .22), int(m * .68)), key=lambda i: np.abs(K2[max(0, i - 6):i + 30]).max() + .00004 * abs(i - m * .45)); v = np.arange(m) - mid;   # the leap where the chute runs straight
    big = min(3.2, .09 * (za - zb2)); zq = zq + big * np.where(v <= 0, sm(-22, -3, v) + .12 * np.clip((v + 5) / 5, 0, 1) ** 2, (1 - .4 * np.clip(v / 1.2, 0, 1) - .6 * sm(.5, 10 + 3 * big, v)))
    if min(np.hypot(P[:, 0] - x, P[:, 1] - y)[np.r_[0:max(0, a - 70), min(M, b + 70):M]].min() for x, y in Q[12:-12:5]) < 34: continue
    dm = np.array([(np.hypot(P[:, 0] - x, P[:, 1] - y) - hw).min() for x, y in Q]); far_ = np.nonzero(dm > 3.5)[0]
    if len(far_) < 40 or (dm[far_[0]:far_[-1]] < 3.4).any() or far_[0] > m * .30 or far_[-1] < m * .70 or dm.max() < 12: continue   # it leaves the way once and comes back once, and never hangs above it
    CUT.append(dict(P=Q, R=R2, K=K2, z=zq, hw=np.full(m, 2.6) + 1.1 * sm(12, 0, np.minimum(np.arange(m), m - 1 - np.arange(m))), a=a, b=b, jump=mid)); print('  cut', a, '->', b, 'saves', b - a - m, 'm, drop', round(za - zb2, 1), 'grade', round((za - zb2) / m, 2))
if 'LAYOUT' in os.environ: sys.exit()   # only the numbers of the trail
# --- distance to the trail for every half metre near it, every 4 m beyond
g1 = (np.arange(N) + .5) / N * SIZE - SIZE / 2; X, Y = np.meshgrid(g1.astype('f4'), g1.astype('f4'))
def tube(Q, R_, reach):
    """Nearest point of a line: distance, metres right of it, number; only within `reach` metres."""
    d2 = np.full((N, N), 1e9, 'f4'); idx = np.zeros((N, N), 'i4'); c = lambda v: np.clip(int((v + SIZE / 2) / SIZE * N), 0, N)
    for i in range(0, len(Q)):
        x, y = Q[i]; a, b, e, f = c(x - reach), c(x + reach), c(y - reach), c(y + reach)
        if i % 3: a, b, e, f = c(x - 14), c(x + 14), c(y - 14), c(y + 14)
        d = (X[e:f, a:b] - x) ** 2 + (Y[e:f, a:b] - y) ** 2; D = d2[e:f, a:b]; k = d < D; D[k] = d[k]; idx[e:f, a:b][k] = i
    n = R_[idx]; q = Q[idx]; return np.sqrt(d2), ((X - q[..., 0]) * n[..., 0] + (Y - q[..., 1]) * n[..., 1]).astype('f4'), idx
D0, LAT, IX = tube(P, R, 92.); print('tube', round(time.time() - t0, 1))
# finer place along the line than whole metres, or every metre would be a step
fr = (X - P[IX, 0]) * T[IX, 0] + (Y - P[IX, 1]) * T[IX, 1]; ks_ = blur1(K, 4)[IX]; SS = np.clip(IX + np.clip(fr / np.clip(1 + LAT * ks_, .22, 6), -2.5, 2.5), 0, M - 1).astype('f4'); fold_ = np.where(LAT * ks_ < 0, sm(.96, .62, np.abs(LAT * ks_)), 1.).astype('f4')   # inside of a bend the ways to it cross: there the land takes over
along = lambda a: np.interp(SS.ravel(), S, a).reshape(N, N).astype('f4')
# --- the land: a slope through the trail, bulges and hollows where the trail is not
c_ = np.stack([P[:, 0], P[:, 1], np.ones(M)], 1); pl = np.linalg.lstsq(c_, zb, rcond=None)[0]; gl = np.hypot(pl[0], pl[1]); ex, ey = pl[0] / gl, pl[1] / gl; Lc = C.get('Lc', 950.); base = lambda x, y: gl * Lc * np.tanh(((x * ex + y * ey)) / Lc) + pl[2]; print('slope of the land', round(gl, 3), 'uphill to', round(np.degrees(np.arctan2(ey, ex))))
W4 = 256; g4 = (np.arange(W4) + .5) / W4 * SIZE - SIZE / 2; X4, Y4 = np.meshgrid(g4, g4); num = np.zeros_like(X4); den = np.zeros_like(X4) + (1 / 260.) ** 3.2; res = zb + stay - base(P[:, 0], P[:, 1])
for i in range(0, M, 5): w = 1 / ((X4 - P[i, 0]) ** 2 + (Y4 - P[i, 1]) ** 2 + 60.) ** 1.6; num += w * res[i] ; den += w
def up(a):   # 256 -> 2048, smooth
    u = np.clip((g1 + SIZE / 2) / SIZE * W4 - .5, 0, W4 - 1.001); i = u.astype(int); f = (u - i); b = a[:, i] * (1 - f) + a[:, i + 1] * f; return (b[i] * (1 - f)[:, None] + b[i + 1] * f[:, None])
H = base(X, Y) + blur(up(num / den), 9.); far_d = up(np.sqrt(np.min([(X4 - P[i, 0]) ** 2 + (Y4 - P[i, 1]) ** 2 for i in range(0, M, 4)], 0))); D = np.where(D0 < 60, D0, np.maximum(far_d, 60)).astype('f4'); HW = along(hw); E = D - HW
cr = up(C['crest'][0] + (C['crest'][1] - C['crest'][0]) * np.clip(.5 + .9 * fbm(X4, Y4, 1/210, 2, 90), 0, 1)); rim = np.maximum(np.abs(X), np.abs(Y)); H = H + (cr * sm(24, 118, far_d) * (1 - .55 * sm(400, 500, rim))).astype('f4')   # between two legs stands a ridge: one rides in valleys
h2 = lambda a: a[::2, ::2]
def up2(a): b = np.empty((N, N), 'f4'); q = np.pad(a, 1, mode='edge'); r = q[1:-1] * .75; lo_, hi_ = r + q[:-2] * .25, r + q[2:] * .25; b[::2, ::2] = lo_[:, 1:-1] * .75 + lo_[:, :-2] * .25; b[::2, 1::2] = lo_[:, 1:-1] * .75 + lo_[:, 2:] * .25; b[1::2, ::2] = hi_[:, 1:-1] * .75 + hi_[:, :-2] * .25; b[1::2, 1::2] = hi_[:, 1:-1] * .75 + hi_[:, 2:] * .25; return b
H = H + up2(C['land'](h2(X) + .25, h2(Y) + .25, h2(E), dict(fbm=fbm, noise=noise, ridge=ridge, sm=sm, H=h2(H), s=h2(SS), blur=blur))); print('land', round(time.time() - t0, 1))
# --- cut the trail into it: floor, walls, spines, what is built on one side only
side = np.sign(LAT); al = np.abs(LAT); hollow = along(CUP); runs = along(RUN); e_ = np.maximum(al - HW, 0); t_ = e_ / runs; wall = np.where(LAT > 0, along(WR), along(WL)); rug = np.clip(.5 + .8 * fbm(X, Y, 1/17., 3, 92), 0, 1.3)
rock_ = 1 + .55 * (rug - .5) * sm(1., 7., e_); prof = wall * (1 - np.exp(-1.2 * t_ * t_)) * rock_ + hollow * np.where(al < HW, (LAT / HW) ** 2, 1 + 2 * (e_ / HW) / (1 + e_ / runs))
crown = along(z) + along(bank) * np.clip(LAT, -HW * .9, HW * .9) + prof; bz = along(zb + stay) - along(z); crown += bz * sm(HW - .1, HW + 2.2, al)   # ramps end at the edge
iw, ic, ih = along(IW), along(IC), along(IH); sp = iw > .05; u_ = np.where(sp, np.abs(LAT - ic) / np.maximum(iw, .05), 9); crown += np.where(sp, ih * (1 - sm(.30, 1.12, u_)) * (.78 + .5 * rug), 0)
for d_, c, w, s_ in SIDE:   # ramps on one side, the high side of a spine
    m_ = (SS > s_ - 72) & (SS < s_ + 46) & (D0 < 40); k_ = sm(w + .35, w - .55, np.abs(LAT[m_] - c)) if w is not None else sm(-.4, 1.2, (LAT[m_] - ic[m_]) * c) * sm(HW[m_] + 9, HW[m_] + 1, al[m_]); crown[m_] += (np.interp(SS[m_], S, d_) * k_).astype('f4')
for h in HOLE: u_ = SS - h['a']; crown -= 9.5 * sm(-.1, .9, u_) * sm(h['b'] - h['a'] + .1, h['b'] - h['a'] - .9, u_) * sm(HW + 7, HW + 1.5, al) * (1 - sm(h['w'] + .5, h['w'] - .5, np.abs(LAT - h['c']))) * (D0 < 60)
jump_ = np.maximum(np.abs(np.diff(SS, axis=0, prepend=SS[:1])), np.abs(np.diff(SS, axis=1, prepend=SS[:, :1]))); seam = np.clip(blur((jump_ > 5).astype('f4'), 9.) * 16, 0, 1) * sm(5, 14, E); del jump_
e0 = runs * 1.25 + 1.5; wide = np.clip(7. + .95 * np.abs(H - crown), 8., 62.); k = 1 - sm(0, 1, np.clip((E - e0) / wide, 0, 1)); k = k * sm(90, 74, D0) * np.where(E > 3, fold_, 1); H = np.where(D0 < 90, H * (1 - k) + crown * k, H); H = H + (blur(H, 8.) - H) * seam   # and what is left of a crease is worn round
for a, b in DECK: H -= (13.5 * sm(a + 3., a + 15, SS) * sm(b - 3., b - 15, SS) * sm(64, 22, D0) * (.85 + .3 * rug)).astype('f4')   # the ravine below a bridge
# what of it is worn: a line of dirt on each of the ways, all of it where it is narrow
l0, l1 = along(LL), along(LR); near0 = np.abs(LAT - l0) < np.abs(LAT - l1); off_ = np.where(near0, LAT - l0, LAT - l1); wear_ = 2.9 + 1.5 * noise(X, Y, 1/19., 93) + 5.5 * sm(6.2, 4.8, HW) + 3. * sm(60, 20, SS) + 3. * sm(M - 70, M - 40, SS); ERB = np.maximum(np.abs(off_) - wear_, E)
road = sm(.8, -1.2, ERB) * (D0 < 88); lat_all = np.where(D0 < 88, off_, np.sign(LAT) * np.maximum(D, 80)); ways = road * 0; cutE = np.full((N, N), 99., 'f4'); ride = sm(.6, -.8, E) * (D0 < 88); bald = sm(.02, .34, fbm(X, Y, 1/23., 3, 95) + .10) * sm(3., -1.5, E)
print('valleys', round(time.time() - t0, 1))
def at(a, x, y): i = np.clip(((np.asarray(x) + 512) * 2).astype(int), 0, N - 1); j = np.clip(((np.asarray(y) + 512) * 2).astype(int), 0, N - 1); return a[j, i]
for q in CUT:   # it leaves and meets the trail at the trail's own height: no step on the way out, no wall on the way in
    m = len(q['P']); on = np.array([at(E, *p) for p in q['P']]) < .3; zh = np.array([at(H, *p) for p in q['P']]); k = np.arange(m); i0 = int(np.argmin(on)); i1 = m - 1 - int(np.argmin(on[::-1])); d0, d1 = zh[i0] - q['z'][i0], zh[i1] - q['z'][i1]; r0, r1 = min(q['jump'] - 26, i0 + 80), max(q['jump'] + 34, i1 - 85)
    q['z'] = q['z'] + d0 * sm(r0, i0, k) + d1 * sm(r1, i1, k); q['z'] = np.where((k < i0) | (k > i1), zh, q['z']); q['z'] = np.where((np.abs(k - i0) < 9) | (np.abs(k - i1) < 9), blur1(q['z'], 3.), q['z']); print('  cut', q['a'], 'meets the trail', round(float(d0), 1), round(float(d1), 1), 'm off before')
for q in CUT:
    d, l, ix = tube(q['P'], q['R'], 24.); m = len(q['P']); tt = np.gradient(q['P'], axis=0); fr = (X - q['P'][ix, 0]) * tt[ix, 0] + (Y - q['P'][ix, 1]) * tt[ix, 1]; sq = np.clip(ix + np.clip(fr, -1, 1), 0, m - 1); f = lambda a: np.interp(sq.ravel(), np.arange(m), a).reshape(N, N); h_, e = f(q['z']) + np.clip(f(q['K']) * 6, -.3, .3) * np.clip(l, -4, 4), d - f(q['hw']); wd = np.clip(2.5 + .9 * np.abs(H - h_), 3, 16); kk = (1 - sm(0, 1, np.clip((e - .4) / wd, 0, 1))) * (d < 23) * sm(-2.6, -.2, E); H = H * (1 - kk) + h_ * kk; r2 = sm(.4, -.7, e) * (d < 23); u = (r2 > .02) & (road < .5); lat_all = np.where(u, l, lat_all); ways = np.maximum(ways, r2); cutE = np.minimum(cutE, np.where(d < 23, e, 99)); q['z'] = None
print('cuts', round(time.time() - t0, 1)); EE = np.minimum(E, cutE)
# rough ground: rocks and roots under the wheels in parts of the trail
RG = np.zeros(M); s_ = 130
while s_ < M - 90: n_ = int(rng.integers(18, 40)); RG += np.minimum(sm(s_, s_ + 5, S), sm(s_ + n_, s_ + n_ - 5, S)); s_ += int(rng.integers(*C['rocks']))
rg = along(np.clip(RG, 0, 1)) * road + .8 * ways * (1 - road); H += rg * (.16 * np.clip(ridge(X, Y, 1/2.6, 2, 41) - .30, 0, 1) + .07 * noise(X, Y, 1/1.1, 43)); H += sm(-.5, 3, EE) * (.20 * noise(X, Y, 1/6., 44) + .10 * noise(X, Y, 1/2.2, 45)) * C.get('lumps', 1.)
# --- what the weather made of the walls. Nothing of it reaches the trail
gy, gx = np.gradient(blur(H, 3.), SIZE / N); steep = np.hypot(gx, gy); k_ = sm(1.6, 7.5, EE)
if NAME == 'canyon':   # beds of hard and soft stone: a small cliff, a ledge with rubble, the next cliff; gullies where rain comes down
    k_ = k_ * sm(.50, .95, steep); th = np.random.default_rng(5).uniform(1.9, 6.4, 400); zb_ = np.cumsum(th) - th.sum() / 2; q_ = H + .024 * X + .008 * Y + 1.3 * noise(X, Y, 1/46., 71) + .35 * noise(X, Y, 1/9., 72); n_ = np.clip(np.searchsorted(zb_, q_.ravel()).reshape(N, N) - 1, 0, 398); u_ = ((q_ - zb_[n_]) / (zb_[n_ + 1] - zb_[n_])).astype('f4'); f_ = .30 * sm(0, .50, u_) + .70 * sm(.50, .80, u_)
    H = H + (k_ * ((f_ - u_) * (zb_[n_ + 1] - zb_[n_]) * .84 - 1.7 * np.clip(ridge(X, Y, 1/15., 2, 73) - .45, 0, 1) - .55 * np.clip(ridge(X, Y, 1/4.6, 2, 74) - .4, 0, 1))).astype('f4')
else:   # hard rock breaks along its joints: ribs, clefts, blocks
    k_ = k_ * sm(.75, 1.25, steep); r1, r2 = ridge(X + .35 * H, Y - .2 * H, 1/17., 3, 71), ridge(X - .3 * H, Y + .4 * H, 1/6.2, 2, 72); H = H + (k_ * (3.1 * (r1 - .42) + 1.05 * (r2 - .42) + .8 * (np.floor(2.2 * (noise(X, Y, 1/7., 73) + .25 * H / 3)) / 2.2 - noise(X, Y, 1/7., 73) - .25 * H / 3))).astype('f4')
H = H + (blur(H, .7) - H) * np.clip(k_ * 1.3, 0, 1); gy, gx = np.gradient(H, SIZE / N); slope = np.hypot(gx, gy); print('steepest', round(float(np.percentile(slope, 99.8)), 2))
# --- the far land, every 8 m
F = 1025; gf = np.linspace(-4096, 4096, F); XF, YF = np.meshgrid(gf, gf); FAR = C['far'](XF, YF, dict(fbm=fbm, ridge=ridge, sm=sm, base=base, blur=blur, here=HERE, ex=ex, ey=ey)).astype('f4'); u = np.clip((XF + 512) / 1024 * N - .5, 0, N - 1.001), np.clip((YF + 512) / 1024 * N - .5, 0, N - 1.001); i, j = u[0].astype(int), u[1].astype(int); inner = blur(H, 6.)[j, i]; mx = np.maximum(np.abs(XF), np.abs(YF)); kf = sm(500, 760, mx); FAR = FAR + (inner - FAR) * (1 - kf); print('far', FAR.min(), FAR.max(), round(time.time() - t0, 1))
# --- what the ground is made of
g0 = noise(X, Y, 1/9., 50) * .6 + noise(X, Y, 1/3.1, 51) * .4; rockm = sm(*C['cliff'], slope + .10 * g0) * sm(.5, 3, EE); mats = C['cover'](X, Y, dict(E=EE, noise=noise, fbm=fbm, sm=sm, slope=slope, rock=rockm, ride=ride, s=SS, grain=g0, road=road, ways=ways, H=H))
allroad = np.maximum(road, .85 * ways); loose = np.clip(np.maximum.reduce([.75 * sm(-1.3, .4, ERB + .5 * g0) * sm(3.2, .8, ERB), .30 * ride * (.6 + .8 * g0), .55 * bald, .9 * ways * (1 - road), .9 * rg, .25 + .5 * noise(X, Y, 1/24., 52) * road, mats.get('loose', 0 * road)]), 0, 1) ; grass = mats['grass'] * (1 - .42 * ride) * (1 - .92 * bald) * sm(-.1, 1.5, np.minimum(ERB, cutE) + .9 * g0) * (1 - rockm); wood = mats['wood'] * (1 - rockm); wetS = np.clip(noise(S, S * 0 + 2, 1/70, 60) * 2.2 - .55, 0, 1) * C['mud']; ice = along(ICE) * sm(HW + runs * 1.6, HW + runs * .6, al) * (D0 < 60); wet = np.clip(np.maximum(along(wetS) * allroad * (1 + .5 * g0), ice * np.clip(.62 + .8 * g0, 0, 1)) + mats.get('wet', 0), 0, 1); patch = np.clip(mats.get('patch', .5 + .5 * fbm(X, Y, 1/60, 3, 61)), 0, 1)
# --- trees
tr = []; grid = {}
def clear(x, y, r):
    a, b = int(x // 6), int(y // 6)
    for u in (-1, 0, 1):
        for v in (-1, 0, 1):
            for q in grid.get((a + u, b + v), ()):
                if (q[0] - x) ** 2 + (q[1] - y) ** 2 < (r + q[2]) ** 2: return False
    return True
BARE = np.zeros(M); [BARE.__setitem__(slice(max(0, int(q['a']) - 6), int(q['b']) + 6), {'vila': 17., 'ponte': 11., 'tunel': 10.}[q['k']]) for q in SEC if q['k'] in ('vila', 'ponte', 'tunel')]
def plant(x, y, k, s, r):
    if float(at(E, x, y)) < BARE[int(np.clip(round(float(at(SS, x, y))), 0, M - 1))]: return   # room for houses, planks, the mouth of a tunnel
    tr.append((x, y, float(at(H, x, y)) - .12 - .25 * min(1., float(at(slope, x, y))), rng.random() * 6.283, s, k)); grid.setdefault((int(x // 6), int(y // 6)), []).append((x, y, r))
SOLO = 0
for q in SEC:
    if q['k'] not in ('mata', 'campo') or NAME == 'canyon' or q['b'] > M - 40: continue
    for _ in range(int((q['b'] - q['a']) / (3.2 if q['k'] == 'mata' else 9.))):
        i = int(rng.uniform(q['a'] + 18, q['b'] - 12)); o = rng.uniform(-1, 1) * (hw[i] + 1.); kind, size, rr = C['tree'](rng, 9., 1., float(P[i, 1])); kind = 7
        if min(abs(o - LL[i]), abs(o - LR[i])) < 4.6 or any(f[1] - 22 < i < f[1] + 46 and f[0] != 'rollers' for f in feats): continue
        x, y = P[i] + R[i] * o
        if at(cutE, x, y) > 3 and clear(x, y, 4.2): plant(x, y, kind, .8 + .5 * rng.random(), 1.6); SOLO += 1
print('trees in the way', SOLO)
for n, dens in ((C['trees'][0], 'near'), (C['trees'][1], 'all')):
    if dens == 'near': i = rng.integers(0, M, n); o = (hw[i] + 2.2 + 58 * rng.random(n) ** 1.6) * rng.choice([-1, 1], n); x, y = (P[i] + R[i] * o[:, None]).T
    else: x, y = rng.uniform(-508, 508, (2, n))
    ok = (np.abs(x) < 508) & (np.abs(y) < 508); x, y = x[ok], y[ok]; w, e, sl = at(wood, x, y), at(EE, x, y), at(slope, x, y); r_ = rng.random(len(x))
    for a, b, wd, ee, s1, q in zip(x, y, w, e, sl, r_):
        if ee < 1.7 or s1 > 1.3 or q > wd: continue
        kind, size, r = C['tree'](rng, ee, wd, float(at(H, a, b)))
        if ee < 1.1 + .85 * size * {7: 4., 8: 2.5, 4: 1., 5: .8, 3: .5, 6: 2.2, 0: 4.6}.get(int(kind), 6.): continue   # no bough hangs over the trail
        if clear(a, b, r): plant(a, b, kind, size, r)
trees = np.array(tr, 'f4').reshape(-1, 6); shade = np.zeros((N, N), 'f4'); big = trees[(trees[:, 5] != 4) & (trees[:, 5] != 3)]; np.add.at(shade, (np.clip(((big[:, 1] + 512) * 2).astype(int), 0, N-1), np.clip(((big[:, 0] + 512) * 2).astype(int), 0, N-1)), big[:, 4]); shade = np.clip(blur(shade, 6.) * 55, 0, 1); print('trees', len(trees), round(time.time() - t0, 1))
# --- loose things: bales outside of the bends, rocks, cones at the start   (0 tyre, 2 post, 5 cone, 6 hay, 7 rock)
things = []; put = lambda k, x, y, yaw, s=1., dz=0.: things.append((k, x, y, float(at(H, x, y)) + dz, yaw, s)); last = -99
for i in range(40, M - 30):
    if abs(K[i]) > .019 and hw[i] < 12 and i - last >= 2.3 and rng.random() < C.get('hay', .8) and np.abs(K[i]) >= np.abs(K[max(0, i-14):i+15]).max() * .62:
        o = -np.sign(K[i]) * -1; q = P[i] + R[i] * np.sign(K[i]) * (hw[i] + 1.75)
        if at(cutE, *q) > 1.5: put(6, *q, np.arctan2(T[i, 1], T[i, 0]) + rng.normal(0, .07)); last = i
for i in range(60, M - 20, 5):
    for sd in (-1, 1):
        if rng.random() < C.get('stones', .35): q = P[i] + R[i] * sd * (hw[i] + .5 + 6 * rng.random() ** 2); s = .22 + .75 * rng.random() ** 2; (at(cutE, *q) > .6) and put(7, *q, rng.random() * 6.28, s, -.10 * s)
# --- write
A8 = lambda *m: (np.clip(np.stack([blur(np.asarray(q, 'f4'), .7)[::2, ::2] * .25 + blur(np.asarray(q, 'f4'), .7)[1::2, ::2] * .25 + blur(np.asarray(q, 'f4'), .7)[::2, 1::2] * .25 + blur(np.asarray(q, 'f4'), .7)[1::2, 1::2] * .25 for q in m], -1), 0, 1) * 255 + .5).astype('u1')
lo, hi = float(H.min()) - .5, float(H.max()) + .5; ((H - lo) / (hi - lo) * 65535 + .5).astype('<u2').tofile(f'{OUT}/height.bin'); FAR.astype('<f4').tofile(f'{OUT}/far.bin'); A8(road * 0, loose * sm(9, 4, EE) + mats.get('scree', 0 * road), grass, wood).tofile(f'{OUT}/mask_a.bin'); A8(wet, shade, allroad, patch).tofile(f'{OUT}/mask_b.bin'); (np.clip(lat_all[::2, ::2] * .5 + lat_all[1::2, 1::2] * .5, -80, 80) * 400).astype('<i2').tofile(f'{OUT}/lateral.bin'); trees.tofile(f'{OUT}/trees.bin'); np.array(things, '<f4').tofile(f'{OUT}/things.bin')
zt = at(H, P[:, 0], P[:, 1]); r3 = lambda a: np.round(np.asarray(a, float), 3).tolist()
dk = []
for a, b in DECK:   # the planks as heights of their own, half a metre apart
    m_ = (SS > a - .6) & (SS < b + .6) & (al < 4.5 + 2.4 * (sm(a + 10, a, SS) + sm(b - 10, b, SS))) & (D0 < 12); j, i = np.nonzero(m_); i0, i1, j0, j1 = i.min(), i.max() + 1, j.min(), j.max() + 1; g_ = np.where(m_, np.interp(SS.ravel(), S, zb + stay).reshape(N, N) + along(bank) * LAT + .06, np.nan)[j0:j1, i0:i1]; dk.append(dict(i=int(i0), j=int(j0), w=int(i1 - i0), h=int(j1 - j0), a=int(a), b=int(b), z=[None if np.isnan(v) else round(float(v), 2) for v in g_.ravel()]))
way_z = np.where(IW > .05, zb + stay, zt)   # height of the way itself, not of the spine or of the bottom of a crevasse
for h in HOLE: way_z[int(h['a']) - 1:int(h['b']) + 2] = (zb + stay)[int(h['a']) - 1:int(h['b']) + 2]
for a, b in DECK: way_z[a:b + 1] = (zb + stay)[a:b + 1] + .1
gates = [int(M * k) for k in (.17, .34, .50, .66, .82)]; gates = [min((i for i in range(g - 110, g + 110) if not (IW[i] > .01 or any(a - 34 < i < b + 14 for a, b in DECK + ROOFS) or any(f[1] - 16 < i < f[1] + 44 for f in feats) or not all(abs(i - q[0]) > 24 for q in TRAP + ROLL))), key=lambda i: abs(i - g) + 500 * abs(K[i]) + 4 * abs(hw[i] - 8)) for g in gates]; print('gates', gates)
json.dump(dict(gates=gates, traps=[list(q) for q in TRAP], rolls=[list(q) for q in ROLL], hooks=[[int(h[0]), int(h[1]), int(h[2])] for h in HOOK], decks=dk, holes=[dict(a=int(h['a']), b=round(h['b'], 1), c=round(h['c'], 2), w=h['w']) for h in HOLE], isl=dict(c=np.round(IC, 2).tolist(), w=np.round(IW, 2).tolist()), line=[np.round(LL, 2).tolist(), np.round(LR, 2).tolist()], wall=[np.round(WL, 1).tolist(), np.round(WR, 1).tolist()], sec=[dict(k=q['k'], a=int(q['a']), b=int(q['b']), name=q['d'].get('name', '')) for q in SEC], roofs=ROOFS, size=1024, n=N, lo=lo, hi=hi, length=M - 1, start=16, finish=M - 26, land=C['land_id'], cuts=[dict(a=q['a'], b=q['b'], jump=q['jump'], x=r3(q['P'][:, 0]), y=r3(q['P'][:, 1]), hw=r3(q['hw'])) for q in CUT], feats=[dict(k=k, s=s, a=round(a, 2), **({} if c is None else dict(c=round(float(c * (1 if k == 'high' else hw[s])), 2), w=w or 0))) for k, s, a, c, w in feats], track=dict(x=r3(P[:, 0]), y=r3(P[:, 1]), z=r3(way_z), hw=r3(hw), k=np.round(K, 5).tolist(), bank=r3(bank), a=[0] * M)), open(f'{OUT}/world.json', 'w')); print('things', len(things), 'written', round(time.time() - t0, 1), 's; heights', round(lo), round(hi))
# --- a map to look at (plain PPM -> png by ffmpeg)
L = np.clip(.55 + .6 * (gx * .6 - gy * .5) / np.sqrt(1 + slope ** 2), .1, 1.2); im = np.stack([.45 + 0 * L, .42 + 0 * L, .36 + 0 * L], -1); mix = lambda a, c, k: a * (1 - k[..., None]) + np.array(c) * k[..., None]; im = mix(im, (.38, .50, .22), grass); im = mix(im, (.16, .28, .14), wood * .8); im = mix(im, (.62, .60, .58), rockm); im = mix(im, (.80, .55, .32), allroad); im = im * L[..., None]; im = (np.clip(im[::-2, ::2], 0, 1) * 255).astype('u1'); open(f'{OUT}/map.ppm', 'wb').write(b'P6 1024 1024 255\n' + im.tobytes())
