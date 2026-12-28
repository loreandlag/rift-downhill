"""What the rider wears, as meshes with sewn panels (charts) in one picture, and the pictures of its surface: slope, hollows and gloss of every thread, seam and vent. Used by build.py.
One picture for all: 1 unit of it = 2.083 m of cloth, so that writing keeps its shape. The same places are used by src/game/kit.ts."""
from gear import *
K = .48
CH = dict(back=(0, 0, .24, .31), front=(.24, 0, .24, .31), sleeve_l=(.48, 0, .20, .31), sleeve_r=(.68, 0, .20, .31), leg_l=(0, .31, .32, .49), leg_r=(.32, .31, .32, .49), helm_l=(.64, .31, .18, .14), helm_r=(.82, .31, .18, .14), helm_c=(.64, .45, .36, .07), visor=(.64, .52, .12, .12), strap=(.76, .52, .24, .022), shoe_lo=(.64, .64, .15, .085), shoe_li=(.79, .64, .15, .085), shoe_ro=(.64, .725, .15, .085), shoe_ri=(.79, .725, .15, .085), glove_lb=(0, .81, .12, .115), glove_lp=(.12, .81, .12, .115), glove_rb=(.24, .81, .12, .115), glove_rp=(.36, .81, .12, .115))
CID = {k: i for i, k in enumerate(CH)}
class M:
    """Triangles with everything that hangs on their corners: P bind place, N, Q place at rest or in the axes of the part, W bones, S other numbers by name; per face: mat, ch (chart or -1), uv (n, 3, 2)."""
    def __init__(s, P, N, F, Q, W, mat, S=None): s.P, s.N, s.F, s.Q, s.W, s.S = np.asarray(P, float), np.asarray(N, float), np.asarray(F, int), np.asarray(Q, float), W, dict(S or {}); s.mat = np.broadcast_to(np.asarray(mat), (len(s.F),)).copy(); s.ch = np.full(len(s.F), -1); s.uv = np.full((len(s.F), 3, 2), -1.)
    def cut(s, f):
        """Cuts the faces along f = 0 (one number for each corner), so that a seam is a clean line."""
        f = np.asarray(f, float).copy(); f[np.abs(f) < 1e-7] = 1e-7; g = f[s.F]; pos = g > 0; n = pos.sum(1); keep = (n == 0) | (n == 3); X = np.nonzero(~keep)[0]
        if not len(X): return s
        F = s.F[X]; odd = np.where(n[X] == 1, pos[X].argmax(1), (~pos[X]).argmax(1)); r = np.arange(len(X)); a, b, c = F[r, odd], F[r, (odd + 1) % 3], F[r, (odd + 2) % 3]; E = np.sort(np.concatenate([np.stack([a, b], 1), np.stack([a, c], 1)]), 1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); t = (f[u[:, 0]] / (f[u[:, 0]] - f[u[:, 1]]))[:, None]; mix = lambda A: np.concatenate([A, A[u[:, 0]] * (1 - (t if A.ndim > 1 else t[:, 0])) + A[u[:, 1]] * (t if A.ndim > 1 else t[:, 0])]); o = len(s.P); ab, ac = o + inv[:len(X)], o + inv[len(X):]
        s.P, s.Q, s.W = mix(s.P), mix(s.Q), mix(s.W); s.N = norm(mix(s.N)); s.S = {k: mix(v) for k, v in s.S.items()}; s.F = np.concatenate([s.F[keep], np.stack([a, ab, ac], 1), np.stack([ab, b, c], 1), np.stack([ab, c, ac], 1)]); q = lambda A: np.concatenate([A[keep], A[X], A[X], A[X]]); s.mat, s.ch, s.uv = q(s.mat), q(s.ch), q(s.uv)
        ar = np.linalg.norm(np.cross(s.P[s.F[:, 1]] - s.P[s.F[:, 0]], s.P[s.F[:, 2]] - s.P[s.F[:, 0]]), axis=1); g = ar > 1e-12; s.F, s.mat, s.ch, s.uv = s.F[g], s.mat[g], s.ch[g], s.uv[g]; return s
    mid = lambda s, k=None: (s.Q if k is None else s.S[k] if isinstance(k, str) else k)[s.F].mean(1)
    def put(s, sel, chart, uv):   # uv: (faces, 3, 2) in 0..1 of the chart
        x, y, w, h = CH[chart]; e = .0012; s.ch[sel] = CID[chart]; s.uv[sel] = np.stack([x + e + np.clip(uv[..., 0], 0, 1) * (w - 2 * e), y + e + np.clip(uv[..., 1], 0, 1) * (h - 2 * e)], -1)
flip = lambda q: q * np.array([-1., 1, 1])
def line(q, ks):
    """Along joints: metres from the first, way round the limb (0 = outside, + = to the front), how far off the axis."""
    q = np.asarray(q, float); best = np.full(len(q), 9.); at = np.zeros(len(q)); D = np.zeros_like(q); run = 0; U = np.zeros_like(q)
    for i, (a, b) in enumerate(zip(ks[:-1], ks[1:])): l = np.linalg.norm(b - a); u = (b - a) / l; t = (q - a) @ u; t = np.clip(t, 0 if i else -.2, l + (.2 if i == len(ks) - 2 else 0)); d = q - a - t[:, None] * u; e = np.linalg.norm(d, axis=1); m = e < best; best[m] = e[m]; at[m] = run + t[m]; D[m] = d[m]; U[m] = u; run += l
    out = np.array([1., 0, 0]) - U * U[:, :1]; out = norm(out); fr = np.cross(U, out); fr *= np.where(fr[:, 1:2] < 0, -1, 1); return at, np.einsum('ij,ij->i', D, out), np.einsum('ij,ij->i', D, fr), run
# ---------------------------------------------------------------- jersey and trousers
def jersey(m, rest):
    neck = rest['neck_01'][2]; Q = m.Q; s = np.where(Q[:, 0] < 0, -1., 1.); A = Q * np.stack([s, 0 * s + 1, 0 * s + 1], 1); sh, el, wr = (flip(rest[k + '_l']) for k in ('upperarm', 'lowerarm', 'hand')); ad = norm(el - sh); p0 = sh - np.array([.012, 0, 0]); n = norm(np.array([.86, 0, -.10]) + ad * .42); arm = (A - p0) @ n; arm = np.minimum(arm, (m.S['arm'] - .10) * .25); m.S['arm_d'] = arm; m.S['side_d'] = Q[:, 1] - np.interp(Q[:, 2], [rest['pelvis'][2], sh[2]], [rest['pelvis'][1] + .005, sh[1] - .004]); ks = [sh - ad * .10, sh, el, wr]; at, co, si, run = line(A, ks); m.S.update(at=at, co=co, si=si)
    m.cut(m.S['arm_d']); m.S['under'] = np.where(m.S['arm_d'] > -1e-6, m.S['si'], 1.); under = np.where(m.S['co'] < .01, m.S['si'], 1.); m.cut(np.where(m.S['arm_d'] > -1e-6, under, 1.)); m.cut(np.where(m.S['arm_d'] < 1e-6, m.S['side_d'], 1.)); a = m.mid('arm_d') > 0; fr = m.mid('side_d') > 0; x = m.Q[:, 0]; z = m.Q[:, 2]; y = m.Q[:, 1]; yc = y - m.S['side_d']
    th = np.arctan2(x / .165, np.abs(y - yc) / .115 + 1e-9); low = step(sh[2] - .03, sh[2] - .17, z); sx = x * (1 - low) + th / (np.pi / 2) * .232 * low; m.S['sx'] = sx; v = (neck + .035 - z) * K / .31; m.S['down'] = neck + .035 - z
    for sel, k, sg in ((~a & ~fr, 'back', 1), (~a & fr, 'front', -1)): f = m.F[sel]; m.put(sel, k, np.stack([.5 + sg * sx[f] / .5, v[f]], -1))
    ph = np.arctan2(m.S['si'], m.S['co']) / (2 * np.pi); right = m.mid()[:, 0] > 0
    for sel, k, sg in ((a & ~right, 'sleeve_l', -1), (a & right, 'sleeve_r', 1)): f = m.F[sel]; p = ph[f]; c = m.S['si'][f].mean(1)[:, None]; p = np.where((np.abs(p) > .25) & (np.sign(p) != np.sign(c)), p + np.sign(c), p); m.put(sel, k, np.stack([.5 + sg * p, m.S['at'][f] * K / .31], -1))
    m.S['cuff'] = run + 0 * m.S['at'] - m.S['at']; return m
def pants(m, rest):
    Q = m.Q; m.cut(np.where(np.abs(Q[:, 0]) < .2, Q[:, 0], 1.)); Q = m.Q; s = np.where(Q[:, 0] < 0, -1., 1.); A = Q * np.stack([s, 0 * s + 1, 0 * s + 1], 1); th, kn, an = (flip(rest[k + '_l']) for k in ('thigh', 'calf', 'foot')); top = np.array([.085, rest['pelvis'][1], rest['spine_01'][2] + .06]); at, co, si, run = line(A, [top, np.array([.092, th[1], th[2] - .06]), kn, an]); m.S.update(at=at, co=co, si=si); m.cut(np.where(co < 0, si, 1.)); ph = np.arctan2(m.S['si'], m.S['co']) / (2 * np.pi); right = m.mid()[:, 0] > 0
    for sel, k, sg in ((~right, 'leg_l', -1), (right, 'leg_r', 1)): f = m.F[sel]; p = ph[f]; c = m.S['si'][f].mean(1)[:, None]; p = np.where((np.abs(p) > .25) & (np.sign(p) != np.sign(c)), p + np.sign(c), p); m.put(sel, k, np.stack([.5 + sg * p, (m.S['at'][f] + .01) * K / .49], -1))
    m.S['cuff'] = run - m.S['at']; return m
# ---------------------------------------------------------------- helmet, shoes, gloves
def helmet(m, lining, helmet_):
    ins = lambda q: np.minimum(hollow(q[:, 0], q[:, 1], q[:, 2]) - .0025, np.where(np.minimum(cranium(q[:, 0], q[:, 1], q[:, 2]), chinbar(q[:, 0], q[:, 1], q[:, 2])) < -.0035, slots(q[:, 0], q[:, 1], q[:, 2]) - .0012, 1.)); m.cut(ins(m.Q)); inn = ins(m.mid()) < 0; m.mat[:] = np.where(inn, lining, helmet_); w = .058; m.cut(m.Q[:, 0] - w); m.cut(m.Q[:, 0] + w); c = m.mid(); inn = m.mat == lining; f = m.F; q = m.Q
    an = np.arctan2(q[:, 2] + .012, q[:, 1]) ; an = np.where(an < -np.pi * .72, an + 2 * np.pi, an); mid = np.abs(c[:, 0]) < w; e = an[f]; e = np.where(e - e.max(1, keepdims=True) < -np.pi, e + 2 * np.pi, e); sel = ~inn & mid; m.put(sel, 'helm_c', np.stack([(e[sel] + .75 * np.pi) / (2.0 * np.pi), .5 - q[:, 0][f[sel]] / (2 * w + .004)], -1))
    for sg, k in ((-1, 'helm_l'), (1, 'helm_r')): sel = ~inn & ~mid & (np.sign(c[:, 0]) == sg); y, z = q[:, 1][f[sel]], q[:, 2][f[sel]]; u = (y + .165) / .385; m.put(sel, k, np.stack([u if sg > 0 else 1 - u, (.140 - z) / .285], -1))
    return m
def visor_(m, black): up = m.mid(m.N[:, 2]) > .12; m.mat[~up] = black; q = m.Q[m.F[up]]; m.put(up, 'visor', np.stack([.5 + q[..., 0] / .23, (.262 - q[..., 1]) / .235], -1)); return m
def strap_(m): out = np.einsum('ij,ij->i', m.mid(m.N), m.mid() * [1, 1, 0]) > 0; q = m.Q[m.F[out]]; a = np.arctan2(q[..., 0], -q[..., 1]); m.put(out, 'strap', np.stack([.5 + a / (1.35 * np.pi), .5 - (q[..., 2] + .004 + .06 * (q[..., 1] - .05)) / .044], -1)); return m
def shoe(m, side):   # Q in the axes of the right foot
    ins = rod((0, -.012, .02), (0, -.018, .09), .0375, .0400, (.92, 1.12)); I = lambda q: ins(q[:, 0], q[:, 1], q[:, 2]) - .0010; m.S['ins'] = I(m.Q); m.cut(np.where(m.Q[:, 2] > -.02, m.S['ins'], 1.)); m.cut(m.Q[:, 0] - .002 + 1e-6); c = m.mid(); inn = (I(c) < 0) & (c[:, 2] > -.02); q = m.Q
    for out in (True, False): sel = ~inn & ((c[:, 0] > .002) == out); p = q[m.F[sel]]; u = (p[..., 1] + .078) / .305; v = 1 - (p[..., 2] - SOLEZ + .004 + .80 * (.052 - np.abs(p[..., 0] - .002))) / .180; m.put(sel, f"shoe_{side}{'o' if out else 'i'}", np.stack([u if out == (side == 'r') else 1 - u, v], -1))
    return m, inn
def glove(m, side, H, wrist):   # H: axes of the hand at rest (to the thumb side, along the fingers, back of the hand)
    m.S['up'] = m.N0 @ H[:, 2] if hasattr(m, 'N0') else m.S['up']; m.cut(m.S['up'] + .12); q = (m.Q - wrist) @ H; m.S['hx'], m.S['hy'] = q[:, 0], q[:, 1]; up = m.mid('up') > -.12
    for sel, k in ((up, 'b'), (~up, 'p')): f = m.F[sel]; m.put(sel, f'glove_{side}{k}', np.stack([.5 + q[:, 0][f] / .25 * (1 if k == 'b' else -1), 1 - (q[:, 1][f] + .045) / .24], -1))
    return m
# ---------------------------------------------------------------- the pictures
def raster(ms, R):
    """Which face, and where in it, lies under every point of the picture."""
    fid = np.full((R, R), -1, 'i4'); ba = np.zeros((R, R, 2), 'f4'); o = 0; at = []
    for m in ms:
        at.append(o); T = m.uv * R - .5; ok = np.nonzero(m.ch >= 0)[0]
        for i in ok:
            (x0, y0), (x1, y1), (x2, y2) = T[i]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(D) < 1e-9: continue
            a, b, c, d = int(max(0, np.ceil(min(x0, x1, x2) - .75))), int(min(R - 1, np.floor(max(x0, x1, x2) + .75))), int(max(0, np.ceil(min(y0, y1, y2) - .75))), int(min(R - 1, np.floor(max(y0, y1, y2) + .75)))
            if b < a or d < c: continue
            X, Y = np.arange(a, b + 1)[None], np.arange(c, d + 1)[:, None]; u = ((X - x0) * (y2 - y0) - (x2 - x0) * (Y - y0)) / D; v = ((x1 - x0) * (Y - y0) - (X - x0) * (y1 - y0)) / D; e = .55 / max(abs(D) ** .5, 1.); k = (u >= -e) & (v >= -e) & (u + v <= 1 + e); z = fid[c:d+1, a:b+1]; z[k] = o + i; ba[c:d+1, a:b+1, 0][k] = u[k]; ba[c:d+1, a:b+1, 1][k] = v[k]
        o += len(m.F)
    return fid, ba, at
def noise2(x, y, seed=0):
    r = np.random.default_rng(seed).random((256, 256)).astype('f4'); i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: r[(j + b) & 255, (i + a) & 255]; return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
def stitch(d, along_, at=.0032, w=.0005, L=.0032): return step(w, w * .3, np.abs(d - at)) * step(.40, .30, np.abs((along_ / L) % 1 - .5))
def seam(d, along_): d = np.abs(d); return -.0011 * np.exp(-(d / .0011) ** 2) + .0005 * step(.009, .006, d) + .00045 * stitch(d, along_, .0030) + .00045 * stitch(d, along_ + .0013, .0062)
def surface(ms, R, sdf):
    """Slope (x, y), hollows and gloss as one picture of R points; sdf: number of the mesh -> exact shape in the places Q."""
    fid, ba, at = raster(ms, R); H = np.zeros((R, R), 'f4'); G = np.full((R, R), .5, 'f4'); NT = np.zeros((R, R, 3), 'f4'); NT[..., 2] = 1; SC = np.full((R, R, 2), K, 'f4')
    for n, m in enumerate(ms):
        yy, xx = np.nonzero((fid >= at[n]) & (fid < at[n] + len(m.F)))
        if not len(yy): continue
        i = fid[yy, xx] - at[n]; b1, b2 = ba[yy, xx].T; w = np.stack([1 - b1 - b2, b1, b2], 1); g = lambda A: np.einsum('ij,ij...->i...', w, A[m.F[i]]); q = g(m.Q); S = {k: g(v) for k, v in m.S.items()}; ch = m.ch[i]; cell = {k: ch == v for k, v in CID.items()}; h = np.zeros(len(yy)); r = np.full(len(yy), .5)
        d1, d2 = m.uv[:, 1] - m.uv[:, 0], m.uv[:, 2] - m.uv[:, 0]; e1, e2 = m.P[m.F[:, 1]] - m.P[m.F[:, 0]], m.P[m.F[:, 2]] - m.P[m.F[:, 0]]; D = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; D = np.where(np.abs(D) < 1e-12, 1e-12, D)[:, None]; T, B = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / D, (e2 * d1[:, :1] - e1 * d2[:, :1]) / D; SC[yy, xx] = 1 / np.maximum(np.stack([np.linalg.norm(T, axis=1), np.linalg.norm(B, axis=1)], 1), .05)[i]
        if n in sdf:   # the true slope of the shape right under this point
            f, RT = sdf[n]; p = [q[:, k].astype('f4') for k in range(3)]; e = np.float32(.00035); grad = lambda p: np.stack([f(*[p[j] + (e if j == k else 0) for j in range(3)]) - f(*[p[j] - (e if j == k else 0) for j in range(3)]) for k in range(3)], 1) / (2 * e)
            for _ in range(2): v = f(*p); gr = grad(p); l = np.maximum((gr ** 2).sum(1), .2); p = [p[k] - np.clip(v / l * gr[:, k], -.004, .004) for k in range(3)]
            nh = norm(grad(p)) @ RT.T; nl = norm(g(m.N)); t = norm(T[i] - nl * np.einsum('ij,ij->i', T[i], nl)[:, None]); bb = np.cross(nl, t); bb *= np.where(np.einsum('ij,ij->i', bb, B[i]) < 0, -1, 1)[:, None]; z = np.einsum('ij,ij->i', nh, nl); good = z > .15; NT[yy, xx] = np.where(good[:, None], np.stack([np.einsum('ij,ij->i', nh, t), np.einsum('ij,ij->i', nh, bb), z], 1), [0, 0, 1])
        c = cell['back'] | cell['front']
        if c.any():
            u, d = S['sx'], S['down']; h += c * (seam(S['side_d'], d) * (d > .20) + seam(np.minimum(np.abs(S['arm_d']), .05), d)); hem = S['hem']; h += c * (.0006 * step(.026, .024, hem) - .0009 * np.exp(-((hem - .025) / .0009) ** 2) + .0004 * stitch(hem, u, .0225) + .0004 * stitch(hem, u, .0190)); col = S['col']; h += c * (.0012 * step(.022, .019, col) - .0008 * np.exp(-((col - .0215) / .001) ** 2) + .0003 * step(.02, .018, col) * np.sin(u * 5200)); mesh_ = c * step(.135, .150, np.abs(u)) * step(.16, .20, d); hol = (np.cos(u * 2 * np.pi / .0042) * np.cos(d * 2 * np.pi / .0042)); h -= mesh_ * .0004 * step(.2, .7, hol); r += c * (.12 * mesh_); wr = noise2(u * 26 + 2 * noise2(u * 9, d * 9, 4), d * 70, 1) - .5; h += c * .0016 * wr * (.35 + .65 * step(.32, .50, d))
        c = cell['sleeve_l'] | cell['sleeve_r']
        if c.any(): a = S['at']; rad = np.arctan2(S['si'], S['co']); h += c * (seam(np.minimum(np.abs(S['arm_d']), .05), rad * .06) + (S['co'] < 0) * seam(S['si'], a)); cu = S['cuff']; h += c * (.0007 * step(.034, .032, cu) + .0004 * step(.032, .030, cu) * np.sin(rad * 190) - .0008 * np.exp(-((cu - .033) / .001) ** 2) + .0004 * stitch(cu, rad * .035, .036)); el = np.exp(-((a - (a.max() * .52)) / .10) ** 2); h += c * .0022 * (noise2(rad * 3 + 3 * noise2(rad * 2, a * 14, 7), a * 62, 3) - .5) * (.4 + .8 * el)
        c = cell['leg_l'] | cell['leg_r']
        if c.any():
            a = S['at']; co, si = S['co'], S['si']; rad = np.arctan2(si, co); arc_ = rad * .085; h += c * ((co < 0) * seam(si, a) + seam((arc_ - .020 - .02 * np.sin(a * 6)), a) * (a > .06) + seam((arc_ + .055), a) * (a > .10)); kz = a - S['knee']; fr = step(.35, .75, np.sin(rad)); bk = step(.30, .7, -np.sin(rad)); rib = lambda k: .5 + .5 * np.cos(k * 2 * np.pi); above = fr * step(.135, .125, np.abs(kz + .115) * 2.6 + .0) * 1.; h += c * above * .0013 * rib(kz / .0085) ** .7; h += c * bk * step(.075, .065, np.abs(kz)) * .0012 * rib(kz / .0085) ** .7; edge = np.abs(np.abs(kz + .115) * 2.6 - .130) / 2.6; h += c * fr * (-.0008 * np.exp(-(edge / .001) ** 2))
            pad = fr * step(.085, .070, np.abs(kz - .01)); h += c * pad * (.0010 * step(.5, .3, np.abs(((rad * .085 + np.round(kz / .016) * .009) / .018) % 1 - .5) * 2 * .9 + 0 * kz) * step(.42, .34, np.abs((kz / .016) % 1 - .5))); r += c * (-.10 * pad + .10 * above); wb = S['wb']; h += c * (.0016 * step(.034, .032, wb) - .0010 * np.exp(-((wb - .033) / .001) ** 2) + .0004 * stitch(wb, arc_, .029)); cu = S['cuff']; h += c * (.0006 * step(.075, .073, cu) - .0008 * np.exp(-((cu - .074) / .001) ** 2)); zp = np.abs(arc_ - .055); zin = step(.075, .070, np.abs(a - .24)); h += c * zin * (-.0014 * step(.0032, .0022, zp) + .0012 * step(.0016, .0010, zp) * rib(a / .0026) + .0006 * step(.0085, .0075, zp)); h += c * .0018 * (noise2(rad * 3.2 + 3 * noise2(rad * 2, a * 9, 5), a * 48, 6) - .5) * (.45 + .8 * np.exp(-(kz / .12) ** 2))
        for s in 'lr':
            c = cell[f'glove_{s}b'] | cell[f'glove_{s}p']
            if c.any():
                x, y = S['hx'], S['hy']; b = cell[f'glove_{s}b']; p = ~b; h += c * (seam(S['up'] * .02 + .0024, y)); kn = y - .098 + 1.2 * x * x; h += b * (.0024 * step(.013, .008, np.abs(kn)) * step(.0100, .0075, np.abs(((x + .044) % .022) - .011)) * step(.047, .043, np.abs(x)) + .0012 * step(.0048, .0036, np.abs(((kn - .032) / .011 % 1 - .5) * .011)) * step(.02, .024, kn) * step(.07, .06, kn)); h += b * (-.0008 * step(.0010, .0004, np.abs(np.abs(x) - .030 - .1 * (y - .05))) * step(.09, .08, y)); cf = np.abs(y - .006); h += c * (.0016 * step(.017, .0155, cf) - .0007 * np.exp(-((cf - .0175) / .0009) ** 2) + .0004 * stitch(cf, x, .0135)); h += p * (-.0006 * step(.0011, .0005, np.abs((x * .7 + y * .7) / .011 % 1 - .5) * .011) + .0004 * noise2(x * 900, y * 900, 9)); r += b * -.05 + p * .1
        c = np.isin(ch, [CID[k] for k in CID if k.startswith('shoe')])
        if c.any(): x, y, z = q.T; zz = z - SOLEZ; h += c * (seam(zz - .028 - .55 * np.maximum(.178 - y, 0) * 2, y) * (y > .11) + seam(zz - .055 - .4 * (y + .06), y) * (y < -.0)); per = step(.0016, .0009, ln((x % .008) - .004, ((y % .008) - .004))); h -= c * per * .0008 * step(.06, .08, y) * step(.165, .155, y) * step(.045, .055, zz); r += c * (step(.0, .012, .022 - zz) * .15)
        c = cell['strap']
        if c.any(): h += c * (.0005 * np.sin(q[:, 2] * 2200) + .0004 * np.sin((q[:, 0] + q[:, 1]) * 2600))
        H[yy, xx] = h; G[yy, xx] = r
    cov = fid >= 0
    # spread past the edges of the panels, so that nothing bleeds in when the picture is made smaller
    fill = lambda A, c: None; c = cov.copy(); idx = [np.arange(R)[:, None] + np.zeros((1, R), int), np.arange(R)[None] + np.zeros((R, 1), int)]
    for _ in range(max(4, R // 400)):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): cn = np.roll(c, (dy, dx), (0, 1)); t = cn & ~c; idx = [np.where(t, np.roll(a, (dy, dx), (0, 1)), a) for a in idx]; c = c | t
    H, G, NT, SC = H[idx[0], idx[1]], G[idx[0], idx[1]], NT[idx[0], idx[1]], SC[idx[0], idx[1]]; dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5 * R * SC[..., 0]; dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5 * R * SC[..., 1]; lim = 1.6; dx, dy = np.clip(dx, -lim, lim), np.clip(dy, -lim, lim); N = np.stack([NT[..., 0] - dx * NT[..., 2], NT[..., 1] - dy * NT[..., 2], NT[..., 2]], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    def soft(A, k):
        for ax in (0, 1): c = np.cumsum(np.concatenate([np.take(A, np.arange(-k - 1, 0), ax), A, np.take(A, np.arange(0, k), ax)], ax), ax, dtype='f8'); n = A.shape[ax]; A = (np.take(c, np.arange(2*k+1, 2*k+1+n), ax) - np.take(c, np.arange(0, n), ax)) / (2*k+1)
        return A.astype('f4')
    e = max(2, R // 700); cav = np.clip(1 + (H - soft(soft(H, e), e)) * 620, .35, 1.0); curv = NT[..., 2]; out = np.stack([N[..., 0] * .5 + .5, N[..., 1] * .5 + .5, cav, np.clip(G, 0, 1)], -1); return np.round(np.clip(out, 0, 1) * 255).astype('u1'), cov
