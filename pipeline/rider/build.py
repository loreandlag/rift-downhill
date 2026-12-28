"""Bike, helmet, gloves and shoes, joined with the clothed body of human.py into one mesh on 40 bones in three grades -> public/assets/rider/rider.{json,bin}
    Blender -b --factory-startup --python pipeline/rider/build.py
A corner has 36 bytes: place (3 f32), normal (2 snorm16), 4 bones (u8), 4 weights (u8), stuff, light, mark, 0 (u8), place in the painted picture (2 f32; -1: none)."""
import bpy, bmesh, openvdb, json, os, sys, time, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import *
t0 = time.time(); H1, H2 = (dict(np.load(f'{HERE}/../../build/rider/human_{k}.npz')) for k in ('jersey', 'pants')); names = list(H1['names']); IX = {k: i for i, k in enumerate(names)}; rest = dict(zip(H1['rest_names'], H1['rest'])); BR, BT, AR_, AT_ = H1['B_R'], H1['B_t'], H1['A_R'], H1['A_t']
BONE = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', '', '', '', '', 'frame', 'swing', 'link', 'steer', 'lower', 'wheel_f', 'wheel_r', 'crank', 'pedal_l', 'pedal_r', 'shock', '', '', '', '', '']; BI = {k: i for i, k in enumerate(BONE) if k}
TYRE, METAL, BLACK, PAINT, TRIM, JERSEY, PANTS, GLOVE, SHOE, SOLE, HELMET, LINING, LENS, STRAP, SKIN, GOLD, DISC, CHAIN, SPOKE, GRIPM = range(20)
from shapes import *
# =========================================================== the parts
class Part:
    """soft: may be thinned out by Blender. P, N, F; stuff for each face; weights W (n, 40); uv(places at rest, face) -> picture."""
    def __init__(s, P, N, F, mat, W, uv=None, P0=None, soft=True, mark=0): s.P, s.N, s.F = np.asarray(P, float), np.asarray(N, float), np.asarray(F, int); s.M = np.broadcast_to(np.asarray(mat), (len(s.F),)).copy(); s.W = np.broadcast_to(W, (len(s.P), 40)) if np.ndim(W) == 1 else W; s.uv = uv; s.P0 = s.P if P0 is None else P0; s.soft = soft; s.mark = np.broadcast_to(np.asarray(mark), (len(s.P),)); s.ao = None
def on_(b): w = np.zeros(40); w[BI[b]] = 1; return w
SOFT, HARD = [], {0: [], 1: [], 2: []}
def blob(b, mat, lo, hi, h, f, uv=None, mark=None): P, N, F = field(lo, hi, h, f); m = mat(P[F].mean(1), N[F].mean(1)) if callable(mat) else mat; SOFT.append(Part(P, N, F, m, on_(b), uv, mark=0 if mark is None else mark(P, N))); return SOFT[-1]
X_ = np.array([1., 0, 0])
def tube(b, mat, pts, r, lods=(0, 1, 2), m=(12, 8, 5), uvl=None, caps=True):
    p = np.asarray(pts, float); n = len(p); r = np.broadcast_to(np.asarray(r, float), (n,)); d = norm(np.gradient(p, axis=0)); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for L in lods:
        k = m[L]; q = np.arange(k + 1) / k * 2 * np.pi; up = np.array([0, 0, 1.]) if abs(d[0][2]) < .9 else np.array([0, 1., 0]); V, NN, U = [], [], []
        for i in range(n): e = norm(np.cross(up, d[i])); up = np.cross(d[i], e); f = up; nn = np.cos(q)[:, None] * e + np.sin(q)[:, None] * f; V.append(p[i] + nn * r[i]); NN.append(nn); U.append(np.full(k + 1, l[i]))
        F = [[i*(k+1)+j, i*(k+1)+j+1, (i+1)*(k+1)+j+1] for i in range(n-1) for j in range(k)] + [[i*(k+1)+j, (i+1)*(k+1)+j+1, (i+1)*(k+1)+j] for i in range(n-1) for j in range(k)]; V, NN = list(np.concatenate(V)), list(np.concatenate(NN)); u = list(np.concatenate(U))
        if caps:
            for i, s in ((0, -1), (n - 1, 1)): c = len(V); V += [p[i]] + [V[i*(k+1)+j] for j in range(k)]; NN += [d[i] * s] * (k + 1); u += [l[i]] * (k + 1); F += [[c, c + 1 + j, c + 1 + (j + 1) % k][::s] for j in range(k)]
        HARD[L].append(Part(V, NN, F, mat, on_(b), (lambda U_: (lambda P, i, F: np.stack([U_[F[i]], 0 * U_[F[i]]], -1)))(np.array(u)) if uvl else None, soft=False))
def lathe(b, mat, c, prof, segs, lods=(0, 1, 2), ax=X_, uv=False):
    """Turned about the X axis through c: prof = [(x, radius)...] from the left to the right, seen from outside."""
    for L in lods:
        k = segs[L]; a = np.arange(k + 1) / k * 2 * np.pi; pr = np.asarray(prof, float); V, NN, F, U = [], [], [], []
        for (x0, r0), (x1, r1) in zip(pr[:-1], pr[1:]):
            nx, nr = -(r1 - r0), (x1 - x0); l = np.hypot(nx, nr)
            if l < 1e-9: continue
            o = len(V) * (k + 1) * 0 + sum(len(q) for q in V); ring = lambda x, r: np.stack([np.full(k + 1, x), np.cos(a) * r, np.sin(a) * r], 1) + c; V += [ring(x0, r0), ring(x1, r1)]; q = np.stack([np.full(k + 1, nx / l), np.cos(a) * nr / l, np.sin(a) * nr / l], 1); NN += [q, q]; U += [a / 6.2832, a / 6.2832]; F += [[o + j, o + k + 1 + j + 1, o + j + 1] for j in range(k)] + [[o + j, o + k + 1 + j, o + k + 1 + j + 1] for j in range(k)]
        V, NN, U = np.concatenate(V), np.concatenate(NN), np.concatenate(U); F = np.array(F); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = np.einsum('ij,ij->i', fn, NN[F[:, 0]]) < 0; F[bad] = F[bad][:, ::-1]; HARD[L].append(Part(V, NN, F, mat, on_(b), (lambda U_: (lambda P, i, F: np.stack([U_[F[i]], 0 * U_[F[i]]], -1)))(U) if uv else None, soft=False))
def cubes(b, mat, C, S, R, lods=(0,), five=False):
    """Many small blocks at once: middles C, halves S, axes R (n, 3, 3)."""
    C, S, R = np.asarray(C, float), np.asarray(S, float), np.asarray(R, float); V, NN, F = [], [], []; o = 0
    for ax in range(3):
        for s in (1, -1):
            if five and ax == 2 and s < 0: continue
            e, f = (ax + 1) % 3, (ax + 2) % 3; n = R[:, :, ax] * s
            for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append(C + n * S[:, ax:ax+1] + R[:, :, e] * S[:, e:e+1] * q + R[:, :, f] * S[:, f:f+1] * r); NN.append(n)
            i = np.arange(len(C)); a = [o + j * len(C) + i for j in range(4)]; t = [np.stack([a[0], a[1], a[2]], 1), np.stack([a[0], a[2], a[3]], 1)]; F += [q[:, ::s] for q in t]; o += 4 * len(C)
    for L in lods: HARD[L].append(Part(np.concatenate(V), np.concatenate(NN), np.concatenate(F), mat, on_(b), soft=False))
box = lambda b, mat, c, s, R=np.eye(3), lods=(0, 1): cubes(b, mat, [c], [s], [R], lods)
# ----------------------------------------------------------- frame
FA = np.stack([X_, np.cross(FORK, X_), FORK], 1)   # axes of the fork: x, forward, up
SEAT = np.array([0, -.318, .745]); LINK = np.array([0, -.262, .625]); SHK0, SHK1 = np.array([0, -.150, .652]), np.array([0, -.030, .452]); STAY = np.array([0, -.352, .640])
NK = lambda t: (HEAD0 + (HEAD1 - HEAD0) * t)[1:]; dn_ = pipe([NK(.12) + [-.004, 0], [.128, .668], [.02, .540], BB[1:] + [.018, .022]], [.0235, .0245, .0275, .0315], [.0265, .0295, .0325, .0300], [.014, .013, .014, .018]); top = pipe([NK(.80) + [-.004, 0], [.10, .842], [-.06, .770], [-.285, .700]], [.0205, .0195, .0175, .0150], [.0185, .0165, .0150, .0150], [.011, .009, .009, .012])
mast = pipe([BB[1:] + [-.004, .012], [-.212, .47], [-.262, .625], SEAT[1:]], [.0300, .0235, .0205, .0182], [.0270, .0215, .0190, .0182], [.016, .013, .013, .018]); frame = any_(.014, dn_, top, mast, rod(HEAD0 - FORK * .004, HEAD1 + FORK * .004, .0262), rod(HEAD0 - FORK * .004, HEAD0 + FORK * .010, .0292), rod(HEAD1 - FORK * .008, HEAD1 + FORK * .004, .0288), rod(BB - X_ * .034, BB + X_ * .034, .0265), rod(PIVOT - X_ * .034, PIVOT + X_ * .034, .0185), pipe([[-.262, .625], [-.215, .685], [-.175, .738]], [.011, .010, .010], [.010, .009, .010], [.006, .006, .006]))
def flat_ends(f, lim): return lambda X, Y, Z: np.maximum(f(X, Y, Z), np.abs(X) - lim)
cutH = lambda X, Y, Z: (lambda t: np.maximum(t - .695 - .006, .585 - .006 - t))((Y - STEER[1]) * FORK[1] + (Z - STEER[2]) * FORK[2])
DT = norm(HEAD0 - BB); 
def frame_uv(P, i, F):   # the name along both sides of the lower tube
    q = P[F[i]]; c = q.mean(1); n = norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])); t = (q - BB) @ DT / np.linalg.norm(HEAD0 - BB); w = (q - BB) @ np.array([0, -DT[2], DT[1]]); u = np.where(c[:, None, 0] > 0, .50 + .48 * (t - .10) / .80, .98 - .48 * (t - .10) / .80); v = np.where(c[:, None, 0] > 0, .91, .85) - w / .092 * .06; tt = (c - BB) @ DT / np.linalg.norm(HEAD0 - BB); ok = (np.abs(n[:, 0]) > .35) & (np.abs((c - BB) @ np.array([0, -DT[2], DT[1]])) < .046) & (tt > .12) & (tt < .88); return np.where(ok[:, None, None], np.stack([np.clip(u, .502, .978), np.clip(v, .822, .938)], -1), -1.)
blob('frame', PAINT, (-.06, -.36, .29), (.06, .40, 1.01), .0032, flat_ends(frame, .0365), frame_uv)
side = lambda f: (lambda X, Y, Z: f(np.abs(X), Y, Z))
cs = pipe([PIVOT[1:], [-.262, .418], [-.42, .388], REAR[1:] + [.012, 0]], [.0125, .0118, .0095, .0095], [.0215, .0185, .0155, .0215], [.007, .007, .006, .007], [.040, .0475, .0535, .0700]); ss = pipe([STAY[1:], [-.445, .560], REAR[1:] + [0, .014]], [.0092, .0088, .0095], [.0150, .0128, .0165], [.006, .006, .006], [.040, .0505, .0700])
blob('swing', PAINT, (-.10, -.67, .33), (.10, -.10, .68), .0030, any_(.010, side(cs), side(ss), rod([-.045, -.232, .425], [.045, -.232, .425], .0115), rod([-.042, -.372, .612], [.042, -.372, .612], .0085), side(rod(REAR + [.062, 0, 0], REAR + [.080, 0, 0], .0185))))
def cap(b, c, x, r=.0088):   # the head of a pivot bolt, on both sides
    for s in (-1, 1): p = [(x, 0), (x + .0042, 0), (x + .0042, r * .45), (x + .0022, r * .5), (x + .0036, r * .62), (x + .0036, r * .9), (x + .0022, r), (x - .003, r)]; lathe(b, METAL, c, [(s * a, q) for a, q in p][1:], (20, 10, 5), (0, 1))
cap('swing', PIVOT, .0530, .0125); cap('link', LINK, .0530, .0105); cap('link', STAY, .0590, .0085); cap('link', SHK0, .0375, .0075); cap('frame', SHK1, .0190, .0075)
dn2 = np.array([0, -DT[2], DT[1]]); 
for x, e_x in ((-.0095, -.030), (.0085, .030)):   # hoses along the lower tube, held by clips
    q = [HEAD0 + [x * 2.6, .036, .006], *[BB + (HEAD0 - BB) * t - dn2 * (.0375 if dn2[2] > 0 else -.0375) + [x, 0, 0] for t in (.86, .66, .46, .26)], BB + [x, .064, .006], BB + [x * 1.6, .040, -.034], BB + [e_x, -.035, -.022]]; tube('frame', BLACK, q, .0025, (0, 1), (7, 4, 4), caps=False)
for t in (.76, .56, .36): box('frame', BLACK, BB + (HEAD0 - BB) * t - dn2 * (.0365 if dn2[2] > 0 else -.0365), (.0155, .0055, .0042), np.stack([X_, DT, np.cross(X_, DT)], 1), (0,))
tube('swing', BLACK, [PIVOT + [-.058, -.01, .010], [-.0625, -.262, .443], [-.066, -.42, .410], REAR + [-.060, .075, .055]], .0025, (0, 1), (7, 4, 4), caps=False)
blob('link', BLACK, (-.07, -.40, .57), (.07, -.10, .70), .0032, lambda X, Y, Z: np.maximum(any_(.012, side(rod(STAY + [.052, 0, 0], LINK + [.046, 0, 0], .012, .017, (.4, 1.))), side(rod(LINK + [.046, 0, 0], SHK0 + [.030, 0, 0], .017, .012, (.4, 1.))), rod(LINK - X_ * .044, LINK + X_ * .044, .013), rod(SHK0 - X_ * .030, SHK0 + X_ * .030, .010))(X, Y, Z), -9.))
# the spring: a real coil
d_ = norm(SHK1 - SHK0); L_ = np.linalg.norm(SHK1 - SHK0); e_ = norm(np.cross(d_, X_)); s_ = np.linspace(0, 1, 150); ang = s_ * 7.5 * 2 * np.pi; coil = SHK0 + d_ * (.052 + s_[:, None] * (L_ - .098)) + (np.cos(ang)[:, None] * X_ + np.sin(ang)[:, None] * e_) * .0265; tube('shock', TRIM, coil, .0052, (0,), (8, 6, 4)); tube('shock', TRIM, [SHK0 + d_ * .05, SHK1 - d_ * .045], .029, (1, 2), (8, 8, 5)); tube('shock', BLACK, [SHK0, SHK0 + d_ * .012, SHK0 + d_ * .013, SHK0 + d_ * .10], [.012, .012, .019, .019]); tube('shock', METAL, [SHK0 + d_ * .08, SHK1 - d_ * .02], .0075, (0, 1)); tube('shock', BLACK, [SHK1 - d_ * .046, SHK1 - d_ * .038, SHK1 - d_ * .037, SHK1], [.030, .030, .013, .013]); tube('shock', BLACK, [SHK0 + d_ * .018 + [.0, .036, .012], SHK0 + d_ * .125 + [.0, .036, .012]], .0155, (0, 1))
# ----------------------------------------------------------- fork, bars
legs = lambda f: [f(-1), f(1)]
for s in (-1, 1): q = FRONT + X_ * s * .069; tube('steer', GOLD, [q + FORK * .33, q + FORK * .762], .0198, (0, 1, 2), (22, 12, 6)); tube('steer', BLACK, [q + FORK * .762, q + FORK * .768, q + FORK * .776], [.0205, .0205, .015], (0, 1), (18, 10, 6))
low_ = any_(.018, side(rod(FRONT + X_ * .069 + FORK * -.012, FRONT + X_ * .069 + FORK * .455, .0262, .0245)), side(rod(FRONT + X_ * .069, FRONT + X_ * .058, .021)), bow([FRONT + X_ * .066 + FORK * .425, FRONT + X_ * .052 + FORK * .452 + FA[:, 1] * .034, FRONT + FORK * .462 + FA[:, 1] * .044, FRONT - X_ * .052 + FORK * .452 + FA[:, 1] * .034, FRONT - X_ * .066 + FORK * .425], [.012, .0105, .010, .0105, .012], (1, 1.), .015, (0, 1, 0)))
stan = side(rod(FRONT + X_ * .069 + FORK * .15, FRONT + X_ * .069 + FORK * .6, .0206)); 
def fork_uv(P, i, F): q = P[F[i]] - FRONT; c = q.mean(1); n = norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])); t, w = q @ FORK, q @ FA[:, 1]; r = c[:, None, 0] > 0; ok = (n[:, 0] * np.sign(c[:, 0]) > .25) & (np.abs(c[:, 0]) > .062) & (c @ FORK > .05) & (c @ FORK < .41); return np.where(ok[:, None, None], np.stack([.12 + (t - .23) / .34 * .216, .9625 + np.where(r, w, -w) / .09 * .065], -1), -1.)
blob('lower', BLACK, (-.105, .38, .33), (.105, .72, .82), .0032, lambda *p: smax(.004, low_(*p), -stan(*p)), fork_uv)
for d, th in ((.560, .017), (.722, .014)): c = STEER + FORK * d + FA[:, 1] * .030; blob('steer', BLACK, c - [.11, .08, .07], c + [.11, .08, .07], .0034, (lambda c, th, d: (lambda *p: np.maximum(any_(.02, side(rod(FRONT + X_ * .069 + FORK * (d - .03), FRONT + X_ * .069 + FORK * (d + .03), .0265)), rod(STEER + FORK * (d - .03), STEER + FORK * (d + .03), .027), brick(c, (.072, .020, th), .006, FA))(*p), np.abs((p[1] - c[1]) * FORK[1] + (p[2] - c[2]) * FORK[2]) - th)))(c, th, d))
tube('steer', BLACK, [HEAD0 - FORK * .012, HEAD0 + FORK * .002], .0305, (0, 1), (24, 12, 6)); tube('steer', METAL, [HEAD1 - FORK * .002, HEAD1 + FORK * .010], .0285, (0, 1), (24, 12, 6))
blob('steer', BLACK, BARC - [.05, .07, .07], BARC + [.05, .05, .04], .003, any_(.012, rod(BARC - X_ * .027, BARC + X_ * .027, .0225), side(rod(BARC + X_ * .02 - FORK * .002, FRONT + X_ * .02 + FORK * .735 - FA[:, 1] * .01, .011, .013))))
gx = GRIP['r']; bar = np.array([[-.405, gx[1] - .008, gx[2] + .002], gx * [-1, 1, 1], [-.20, BARC[1] - .020, BARC[2] + .027], [-.12, BARC[1] - .006, BARC[2] + .008], [-.055, BARC[1], BARC[2]], [.055, BARC[1], BARC[2]], [.12, BARC[1] - .006, BARC[2] + .008], [.20, BARC[1] - .020, BARC[2] + .027], gx, [.405, gx[1] - .008, gx[2] + .002]]); tube('steer', BLACK, bar, [.0111, .0111, .0118, .0145, .0158, .0158, .0145, .0118, .0111, .0111], m=(16, 8, 5))
for s in (-1, 1):
    a, b = np.array([s * .272, gx[1] + .0035, gx[2] - .0015]), np.array([s * .404, gx[1] - .008, gx[2] + .002]); u = np.linspace(0, 1, 7)[:, None]; tube('steer', GRIPM, a + (b - a) * u, .0168, m=(16, 8, 5)); [tube('steer', TRIM, [a + (b - a) * q, a + (b - a) * (q + .05)], .0182, (0, 1), (16, 8, 5)) for q in (0., .95)]
    c = np.array([s * .238, gx[1] + .012, gx[2] - .004]); tube('steer', BLACK, [c - X_ * .009, c + X_ * .009], .0165, (0, 1), (14, 8, 5)); tube('steer', BLACK, [c + [0, .022, -.004], c + [-s * .062, .030, -.010]], [.0095, .0085], (0, 1), (12, 7, 5)); tube('steer', METAL, [c + [0, .034, -.010], c + [s * .035, .056, -.022], c + [s * .080, .050, -.026]], [.0052, .0048, .0042], (0, 1), (10, 6, 4))   # brake lever
    h = c + [-s * .066, .030, -.010]; e = FRONT + FORK * .40 + X_ * -.080 + FA[:, 1] * .015 if s < 0 else HEAD0 + [.030, .0, -.02]; t = np.linspace(0, 1, 15)[:, None]; m1, m2 = h + [-s * .06, .075, -.03], e + ([-.004, .06, .14] if s < 0 else [.012, .085, .09]); tube('steer', BLACK, (1-t)**3 * h + 3*(1-t)**2*t * m1 + 3*(1-t)*t*t * m2 + t**3 * e, .0026, (0, 1), (7, 4, 4), caps=False)
# plate with the number
pc = BARC + [0, .062, -.028]; PR = np.stack([X_, norm(np.array([0, .30, 1.])), np.cross(X_, norm(np.array([0, .30, 1.])))], 1); PR[:, 2] *= 1; k = 12; g_ = np.array([[x, y] for y in np.linspace(-1, 1, 5) for x in np.linspace(-1, 1, k + 1)]); w_ = np.where(g_[:, 1] < 0, .098 + .022 * g_[:, 1], .098); pl = pc + PR[:, 0] * (g_[:, :1] * w_[:, None]) - PR[:, 1] * (-.082 * g_[:, 1:]) + np.array([0, -1., .3]) * (.030 * g_[:, :1] ** 2); nn = norm(np.stack([g_[:, 0] * .55, 0 * g_[:, 0] + 1, 0 * g_[:, 0] - .3], 1)); F = np.array([[y*(k+1)+x, y*(k+1)+x+1, (y+1)*(k+1)+x+1] for y in range(4) for x in range(k)] + [[y*(k+1)+x, (y+1)*(k+1)+x+1, (y+1)*(k+1)+x] for y in range(4) for x in range(k)]); fn = np.cross(pl[F[:, 1]] - pl[F[:, 0]], pl[F[:, 2]] - pl[F[:, 0]]); (fn[:, 1].sum() < 0) and (F := F[:, ::-1]); pu = np.stack([.94 - .058 * g_[:, 0], .060 - .058 * g_[:, 1]], 1)
for L in (0, 1, 2): HARD[L] += [Part(pl, nn, F, HELMET, on_('steer'), lambda P, i, F: pu[F[i]], soft=False), Part(pl - nn * .002, -nn, F[:, ::-1], BLACK, on_('steer'), soft=False)]
# ----------------------------------------------------------- wheels
def rimtape(b, c):   # the name on both sides of the rim, four times round
    for L, k in ((0, 24), (1, 9)):
        for sg in (-1, 1): a = np.arange(4 * k + 1) / (4 * k) * 2 * np.pi; V = np.concatenate([np.stack([0 * a + sg * x, np.cos(a) * r, np.sin(a) * r], 1) + c for x, r in ((.0153, .2895), (.0171, .3138))]); N = np.concatenate([norm(np.stack([0 * a + sg, -.07 * np.cos(a), -.07 * np.sin(a)], 1))] * 2); j = np.arange(4 * k); o = 4 * k + 1; F = np.concatenate([np.stack([j, j + 1, j + o + 1], 1), np.stack([j, j + o + 1, j + o], 1)]); u = np.concatenate([np.stack([j % k, j % k + 1, j % k + 1], 1), np.stack([j % k, j % k + 1, j % k], 1)]) / k; v = np.concatenate([np.tile([1, 1, 0], (4 * k, 1)), np.tile([1, 0, 0], (4 * k, 1))]); u = u if sg < 0 else 1 - u; U = np.stack([.501 + u * .478, .946 + v * .048], -1); F, U = (F, U) if sg > 0 else (F[:, ::-1], U[:, ::-1]); HARD[L].append(Part(V, N, F, BLACK, on_(b), (lambda U_: (lambda P, i, F: U_[i]))(U), soft=False))
def wheel(b, c, dr):
    a = np.linspace(-2.15, 2.15, 17); rt = .0295; Rc = RW - rt - .0045; prof = [(np.sin(q) * rt * 1.05, Rc + np.cos(q) * rt) for q in a]; lathe(b, TYRE, c, prof, (112, 40, 18), uv=True); K = 72; kn, ks, kr = [], [], []
    for row, off, sx, st, q in ((0, 0, .0052, .0085, 0), (.0095, 0, .0048, .0078, .30), (-.0095, 0, .0048, .0078, .30), (.0205, .5, .0052, .0068, .78), (-.0205, .5, .0052, .0068, .78)):
        if row == 0: continue
        for i in range(K):
            t = (i + off + (.25 if row < 0 and off == 0 else 0)) / K * 2 * np.pi; tilt = np.sign(row) * q; n = np.array([np.sin(tilt), np.cos(tilt) * np.cos(t), np.cos(tilt) * np.sin(t)]); tg = np.array([0, -np.sin(t), np.cos(t)]); ang = np.arcsin(np.clip(row / (rt * 1.05), -1, 1)); p = c + np.array([row, (Rc + np.cos(ang) * rt) * np.cos(t), (Rc + np.cos(ang) * rt) * np.sin(t)]); kn.append(p + n * .0010); ks.append([sx, st * (.62 + .30 * ((i % 2) if off == 0 else 1)), .0030]); kr.append(np.stack([np.cross(tg, n), tg, n], 1))
    cubes(b, TYRE, kn, ks, kr, (0,), five=True)
    lathe(b, BLACK, c, [(-.0150, .2890), (-.0168, .3140), (-.0145, .3175), (.0145, .3175), (.0168, .3140), (.0150, .2890), (.0095, .2830), (-.0095, .2830), (-.0150, .2890)], (96, 36, 16)); rimtape(b, c); fl = .036 if dr else .031; lathe(b, BLACK, c, [(-.052, .0), (-.052, .012), (-fl - .004, .014), (-fl - .003, .030), (-fl + .003, .030), (-fl + .004, .017), (fl - .004, .017), (fl - .003, .030), (fl + .003, .030), (fl + .004, .014), (.052, .012), (.052, 0)], (28, 14, 8))
    for i in range(32):
        s = 1 if i % 2 else -1; t = i / 32 * 2 * np.pi; h = t + (1 if (i // 2) % 2 else -1) * .92; tube(b, SPOKE, [c + [s * fl, np.cos(h) * .0275, np.sin(h) * .0275], c + [s * .004, np.cos(t) * .290, np.sin(t) * .290]], .00125, (0, 1) if i % 2 else (0, 1), (4, 3, 3), caps=False)
    if True: S2 = [c + [0, np.cos(t) * .02, np.sin(t) * .02] for t in np.arange(10) / 10 * 6.283]; [tube(b, SPOKE, [p, c + (p - c) / .02 * .29], .0016, (2,), (3, 3, 3), caps=False) for p in S2]
    dx = -.0465; ro, ri = .102, .083; n = 96; a = np.arange(n) / n * 2 * np.pi; wo, wi = ro + .0022 * np.sin(a * 12), ri + .0022 * np.sin(a * 12 + .8); ring = lambda r, x: np.stack([np.full(n, x), np.cos(a) * r, np.sin(a) * r], 1) + c; V = np.concatenate([ring(wo, dx - .001), ring(wi, dx - .001), ring(wo, dx + .001), ring(wi, dx + .001)]); j = np.arange(n); q = (j + 1) % n; F = np.concatenate([np.stack([j, j + n, q + n], 1), np.stack([j, q + n, q], 1), np.stack([j + 2*n, q + 3*n, j + 3*n], 1), np.stack([j + 2*n, q + 2*n, q + 3*n], 1)]); N = np.concatenate([np.tile([-1., 0, 0], (2*n, 1)), np.tile([1., 0, 0], (2*n, 1))])
    [HARD[L].append(Part(V, N, F, DISC, on_(b), soft=False)) for L in (0, 1)]; [tube(b, BLACK, [c + [dx, np.cos(t) * .018, np.sin(t) * .018], c + [dx, np.cos(t + .35) * .085, np.sin(t + .35) * .085]], .0032, (0, 1), (6, 4, 4)) for t in np.arange(6) / 6 * 2 * np.pi]
    if dr:
        for i, r in enumerate((.050, .045, .040, .035, .030, .025, .021)): lathe(b, METAL, c, [(.040 + i * .0042 - .0009, r - .012), (.040 + i * .0042 - .0009, r), (.040 + i * .0042 + .0009, r), (.040 + i * .0042 + .0009, r - .012)], (36, 14, 8), (0, 1) if i % 2 else (0,))
wheel('wheel_f', FRONT, False); wheel('wheel_r', REAR, True)
for b, c, R in (('lower', FRONT + X_ * -.052 + FORK * .088 - FA[:, 1] * .052, FA), ('swing', REAR + [-.052, .052, .078], rx(-.6))): box(b, BLACK, c, (.0145, .017, .030), R); box(b, TRIM, c + X_ * -.0135, (.0025, .012, .022), R, (0,))
tube('lower', METAL, [FRONT - X_ * .096, FRONT + X_ * .096], .0085, (0, 1), (10, 6, 4)); tube('swing', METAL, [REAR - X_ * .086, REAR + X_ * .086], .0085, (0, 1), (10, 6, 4))
# ----------------------------------------------------------- cranks, chain, pedals, saddle
for s, k in ((-1, 'l'), (1, 'r')):
    p = PEDAL[k]; y = CRANK if s < 0 else -CRANK; blob('crank', BLACK, np.minimum(BB, BB + [s * .10, y, 0]) - .035, np.maximum(BB, BB + [s * .10, y, 0]) + .035, .003, any_(.01, rod(BB + [s * .056, 0, 0], BB + [s * .082, y, 0], .0165, .0135, (.62, 1.)), rod(BB + [s * .036, 0, 0], BB + [s * .060, 0, 0], .0175))); tube('crank', METAL, [BB + [s * .070, y, 0], BB + [s * .088, y, 0]], .0085, (0, 1), (10, 6, 4))
    blob('pedal_' + k, TRIM, p - [.066, .062, .018], p + [.066, .062, .018], .003, lambda X, Y, Z: np.maximum(brick(p, (.052, .054, .0085), .005)(X, Y, Z), -np.minimum(brick(p + [0, .028, 0], (.034, .014, .02), .004)(X, Y, Z), brick(p - [0, .028, 0], (.034, .014, .02), .004)(X, Y, Z)))); q = [p + [a * .044, b_ * .046, c_ * .0112] for a in (-1, 0, 1) for b_ in (-1, 1) for c_ in (-1, 1)]; cubes('pedal_' + k, METAL, q, [[.0016, .0016, .0036]] * len(q), [np.eye(3)] * len(q), (0,))
CRX = .0495; n = 40; lathe('crank', BLACK, BB, [(CRX - .0016, .052), (CRX - .0016, .0665), (CRX + .0016, .0665), (CRX + .0016, .052)], (68, 24, 12)); [tube('crank', BLACK, [BB + [CRX, np.cos(t) * .02, np.sin(t) * .02], BB + [CRX, np.cos(t) * .056, np.sin(t) * .056]], .0055, (0, 1), (6, 4, 4)) for t in np.arange(5) / 5 * 6.283]
r1, r2 = .0685, .034; D = REAR - BB; dl = np.hypot(D[1], D[2]); b0 = np.arctan2(D[2], D[1]); w = np.arcsin((r1 - r2) / dl); a1 = np.linspace(b0 + np.pi / 2 - w + .0, b0 - np.pi / 2 + w + 0, 18) if False else None
up1, dn1 = b0 - np.pi / 2 + (-w) * -1, b0 + np.pi / 2 - w; arc = lambda c, r, a0, a1_, m: np.stack([np.full(m, 0.), c[1] + np.cos(np.linspace(a0, a1_, m)) * r, c[2] + np.sin(np.linspace(a0, a1_, m)) * r], 1); C1 = arc(BB, r1, b0 + np.pi / 2 - w, b0 + np.pi / 2 - w + (np.pi + 2 * w), 22); C2 = arc(REAR, r2, b0 - np.pi / 2 + w, b0 + np.pi / 2 - w, 14); ch = np.concatenate([C1, C2, C1[:1]]); ch = np.concatenate([ch[i] + (ch[i+1] - ch[i]) * np.linspace(0, 1, max(1, int(np.linalg.norm(ch[i+1] - ch[i]) / .05)) + 1)[:-1, None] for i in range(len(ch) - 1)] + [ch[-1:]]); ch[:, 0] = CRX + (.004) * np.clip((BB[1] - ch[:, 1]) / dl, 0, 1); tube('frame', CHAIN, ch, .0042, (0, 1, 2), (6, 4, 3), uvl=True, caps=False)
dq = REAR + [.058, .018, -.062]; box('swing', BLACK, REAR + [.066, .012, -.028], (.010, .016, .028), rx(.3)); box('swing', BLACK, dq, (.007, .012, .036), rx(-.35)); [lathe('swing', BLACK, dq + [-.004, y, z], [(-.004, 0), (-.004, .021), (.004, .021), (.004, 0)], (20, 10, 6), (0, 1)) for y, z in ((.012, .030), (.026, -.034))]
tube('frame', BLACK, [SEAT + (SADDLE - SEAT) * -.6, SEAT + (SADDLE - SEAT) * .82], .0152, m=(16, 8, 5)); tube('frame', TRIM, [SEAT + (SADDLE - SEAT) * -.02, SEAT + (SADDLE - SEAT) * .13], .0205, (0, 1), (16, 8, 5)); sd = SADDLE; blob('frame', BLACK, sd + [-.09, -.15, -.05], sd + [.09, .17, .05], .0034, lambda X, Y, Z: smax(.012, smin(.03, egg(sd + [0, -.075, .0], (.068, .070, .026))(X, Y, Z), rod(sd + [0, -.06, .002], sd + [0, .125, -.004], .030, .017, (1.1, .75))(X, Y, Z)), -(Z - (sd[2] - .012)))); tube('frame', METAL, [sd + [.02, -.08, -.02], sd + [.02, -.03, -.034], sd + [.02, .04, -.034], sd + [.012, .09, -.014]], .0035, (0,), (6, 4, 4)); tube('frame', METAL, [sd + [-.02, -.08, -.02], sd + [-.02, -.03, -.034], sd + [-.02, .04, -.034], sd + [-.012, .09, -.014]], .0035, (0,), (6, 4, 4)); box('frame', BLACK, sd + [0, -.0, -.032], (.024, .02, .008))
fend = [REAR + [0, np.cos(t) * .392, np.sin(t) * .392] for t in np.linspace(.35, 1.15, 9)]; ff = [FRONT + [0, np.cos(t) * .388, np.sin(t) * .388] for t in np.linspace(.62, 2.35, 13)]
def guard(b, pts, c, w):   # a light mudguard
    P, N, F = [], [], []; m = 6
    for i, p in enumerate(pts): r = norm(p - c); f = 1 - .5 * abs(i / (len(pts) - 1) * 2 - 1) ** 3; [(P.append(p + X_ * w * f * q - r * .012 * q * q), N.append(norm(r + X_ * q * .4))) for q in np.linspace(-1, 1, m + 1)]
    F = [[i*(m+1)+j, i*(m+1)+j+1, (i+1)*(m+1)+j+1] for i in range(len(pts)-1) for j in range(m)] + [[i*(m+1)+j, (i+1)*(m+1)+j+1, (i+1)*(m+1)+j] for i in range(len(pts)-1) for j in range(m)]; P, N, F = np.array(P), np.array(N), np.array(F); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); (np.einsum('ij,ij->i', fn, N[F[:, 0]]).sum() < 0) and (F := F[:, ::-1]); [HARD[L].extend([Part(P, N, F, BLACK, on_(b), soft=False), Part(P - N * .002, -N, F[:, ::-1], BLACK, on_(b), soft=False)]) for L in (0, 1)]
guard('lower', ff, FRONT, .040)
print('bike', round(time.time() - t0, 1))
# =========================================================== the rider
from wear import *
bpy.ops.wm.read_factory_settings(use_empty=True); RES = int(os.environ.get('RES', 4096)); S0 = H1['skin0']; SK, SW = H1['skin'], H1['skinW']; SF = H1['faces']; waist, neck = rest['spine_01'][2], rest['neck_01'][2]
def remap(w):
    o = np.zeros((len(w), 40))
    for i, k in enumerate(names): s = k[-2:]; b = k if k in BI else 'foot' + s if k.startswith('ball') else 'hand' + s; o[:, BI[b]] += w[:, i]
    keep = np.sort(o, 1)[:, -4:-3]; o = np.where(o >= keep, o, 0); return o / o.sum(1, keepdims=True)
def tris(F): F = np.asarray(F); t = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
def vnorm(P, F): n = np.zeros_like(P); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(n, F[:, k], c) for k in range(3)]; return norm(n)
def rim_of(F): e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); u, ix, cn = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True); return e[ix[cn == 1]]
def way(P, ids):   # how far every corner is from the nearest of these
    kd = KDTree(len(ids)); [kd.insert(P[a], i) for i, a in enumerate(ids)]; kd.balance(); return np.array([kd.find(a)[2] for a in P])
def fewer(m, n):
    """About n faces by Blender's collapse; what hangs on a corner is taken from inside the nearest old face."""
    if len(m.F) <= n: return m
    q = bpy.data.meshes.new('t'); q.from_pydata(m.P.tolist(), [], m.F.tolist()); o = bpy.data.objects.new('t', q); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = n / len(m.F); d.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; P = np.empty(len(e.vertices) * 3, 'f4'); e.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); F = np.array([f.vertices[:] for f in e.polygons if len(f.vertices) == 3]); bpy.data.objects.remove(o); bt = BVHTree.FromPolygons([Vector(a) for a in m.P], m.F.tolist()); fi = np.empty(len(P), int); w = np.empty((len(P), 3))
    for i, a in enumerate(P):
        h, _, f, _ = bt.find_nearest(Vector(a)); A, B, C = m.P[m.F[f]]; u, v, x = B - A, C - A, np.array(h) - A; d0, d1, d2, d3, d4 = u @ u, u @ v, v @ v, x @ u, x @ v; k = d0 * d2 - d1 * d1; b, c = ((d2 * d3 - d1 * d4) / k, (d0 * d4 - d1 * d3) / k) if k > 1e-18 else (1/3, 1/3); fi[i] = f; w[i] = np.clip([1 - b - c, b, c], 0, 1)
    g = lambda A: np.einsum('ij,ij...->i...', w / w.sum(1, keepdims=True), A[m.F[fi]]); t = M(P, norm(g(m.N)), F, g(m.Q), g(m.W), m.mat[0], {k: g(v) for k, v in m.S.items()}); return t
def mellow(F, A, it, keep=0.):
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); i, j = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); n = len(A); d = np.maximum(np.bincount(i, minlength=n), 1); B = A.reshape(n, -1).astype(float).copy(); use = np.nonzero(B.any(0))[0]
    for _ in range(it):
        for k in use: B[:, k] = .4 * B[:, k] + .6 * np.bincount(i, B[j, k], minlength=n) / d
    return B.reshape(A.shape)
def iron(m, it):
    """Prints run evenly over folds: inside every chart each corner takes the place in the picture that lies between those of its neighbours (by the shape of the cloth); seams stay."""
    ok = np.nonzero(m.ch >= 0)[0]; F = m.F[ok]; key = np.column_stack([np.repeat(m.ch[ok], 3), F.ravel(), np.round(m.uv[ok].reshape(-1, 2) * 1024)]); _, i1, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); T = inv.reshape(-1, 3); uv = m.uv[ok].reshape(-1, 2)[i1].copy(); n = len(uv); P = m.P[F.ravel()[i1]]
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, cn = np.unique(e, axis=0, return_counts=True); fix = np.zeros(n, bool); fix[u[cn == 1].ravel()] = True; I, J, C = [], [], []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)): x, y = P[T[:, a]] - P[T[:, c]], P[T[:, b]] - P[T[:, c]]; w = np.clip(np.einsum('ij,ij->i', x, y) / np.maximum(np.linalg.norm(np.cross(x, y), axis=1), 1e-12), .02, 6.); I += [T[:, a], T[:, b]]; J += [T[:, b], T[:, a]]; C += [w, w]
    I, J, C = np.concatenate(I), np.concatenate(J), np.concatenate(C); d = np.maximum(np.bincount(I, C, n), 1e-9)
    for _ in range(it):
        for k in (0, 1): uv[:, k] = np.where(fix, uv[:, k], .35 * uv[:, k] + .65 * np.bincount(I, C * uv[J, k], n) / d)
    was = m.uv[ok]; m.uv[ok] = uv[T]; print('ironed', len(ok), 'moved', np.round(np.percentile(np.abs(m.uv[ok] - was), (50, 99, 100)) * 2048, 1), 'texels'); return m
WORN = [[], [], []]; EXACT = {}   # meshes of the three grades; exact shapes for the pictures
def wear(ms, sdf=None):
    if sdf: EXACT[len(WORN[0])] = sdf
    for L in range(3): WORN[L].append(ms[min(L, len(ms) - 1)])
body_ = BVHTree.FromPolygons([Vector(a) for a in SK], [tuple(int(x) for x in dict.fromkeys(f)) for f in SF.tolist()])
arms = np.array([k.startswith(('upperarm', 'lowerarm', 'hand')) for k in names])
for d, k, mt, fn in ((H1, 'jersey', JERSEY, jersey), (H2, 'pants', PANTS, pants)):
    out = []; NL = d[k + 'N']; top_ = len(NL) - 1; WS = mellow(tris(d[f'{k}F{top_}']), d[k + 'W'], 70)
    for L, lv in enumerate((top_, top_ - 1, max(top_ - 2, 0))):
        n = int(NL[lv]); F = tris(d[f'{k}F{lv}']); P, Q = d[k][:n].astype(float), d[k + '0'][:n].astype(float); hi = vnorm(d[k].astype(float), tris(d[f'{k}F{top_}']))[:n]; fn_ = vnorm(P, F); w = WS[:n]; r = np.unique(rim_of(F)); S = dict(arm=(w[:, arms].sum(1) / np.maximum(w.sum(1), 1e-6)))
        if k == 'jersey': S['hem'] = way(Q, r[Q[r, 2] < waist + .02]) if (Q[r, 2] < waist + .02).any() else 0 * Q[:, 0] + 1; c = r[(Q[r, 2] > neck - .06) & (np.abs(Q[r, 0]) < .12)]; S['col'] = way(Q, c)
        else: S['wb'] = way(Q, r[Q[r, 2] > waist - .02]); S['knee'] = 0 * Q[:, 0] + (np.linalg.norm(np.array([.085, rest['pelvis'][1], rest['spine_01'][2] + .06]) - np.array([.092, rest['thigh_l'][1], rest['thigh_l'][2] - .06])) + np.linalg.norm(np.array([.092, rest['thigh_l'][1], rest['thigh_l'][2] - .06]) - rest['calf_l'] * [-1, 1, 1]))
        m = M(P, hi, F, Q, remap(w), mt, S); m.S['loose'] = np.clip((np.array([body_.find_nearest(Vector(a))[3] or 0 for a in P]) - .006) / .028, 0, 1); m = iron(fn(m, rest), (90, 40, 16)[L]); out.append(m)
    wear(out); print(k, [len(m.F) for m in out], round(time.time() - t0, 1)); p = out[0]
    for L in (0, 1): q = out[L]; b = np.einsum('ij,ij->i', q.N[q.F[:, 0]], q.P[q.F[:, 0]] * 0 + 1) * 0; g = M(q.P - q.N * .0022, -q.N, q.F[:, ::-1], q.Q, q.W, LINING); near = np.minimum(*( (q.S['cuff'], q.S.get('hem', q.S.get('wb'))) )) if True else 0; g.F = g.F[near[g.F].min(1) < .05]; g.mat = np.full(len(g.F), LINING); g.ch = np.full(len(g.F), -1); g.uv = np.full((len(g.F), 3, 2), -1.); INNER = globals().setdefault('INNER', [[], [], []]); INNER[L].append(g)
# gloves out of the hands of the body, rounder and thicker
dom = np.array(names)[SW[SF].mean(1).argmax(1)]; cz = S0[SF].mean(1); isk = lambda *k: np.array([q.startswith(k) for q in dom])
def rounder(F, P, Q, w, n):
    ids, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 4); P, Q, w = P[ids], Q[ids], w[ids]
    for _ in range(n):
        e = np.sort(np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2), 1); u, i = np.unique(e, axis=0, return_inverse=True); nf = len(F); c = len(P) + len(u) + np.arange(nf); i = i.reshape(-1, 4) + len(P); cnt = np.bincount(np.unique(e, axis=0, return_inverse=True)[1].ravel(), minlength=len(u)); rm = np.zeros(len(P), bool); rm[u[cnt == 1].ravel()] = True; out = []
        for A, sm in ((P, 1), (Q, 1), (w, 0)):
            C = A[F].mean(1); E = A[u].mean(1); fs = np.zeros_like(E); np.add.at(fs, (i - len(P)).ravel(), np.repeat(C, 4, 0)); inn = cnt == 2; E2 = E.copy(); E2[inn] = (E[inn] + fs[inn] / 2) / 2; V = A.copy()
            if sm: val = np.bincount(e.ravel(), minlength=len(A)) / 2; r = np.zeros_like(A); np.add.at(r, u[:, 0], E); np.add.at(r, u[:, 1], E); k = np.maximum(np.bincount(u.ravel(), minlength=len(A)), 1)[:, None]; q = np.zeros_like(A); np.add.at(q, F.ravel(), np.repeat(C, 4, 0)); kf = np.maximum(np.bincount(F.ravel(), minlength=len(A)), 1)[:, None]; V = np.where(rm[:, None], A, (q / kf + 2 * r / k + (k - 3) * A) / k)
            out.append(np.concatenate([V, E2, C]))
        P, Q, w = out; F = np.concatenate([np.stack([F[:, k], i[:, k], c, i[:, (k + 3) % 4]], 1) for k in range(4)])
    return P, Q, w, F
for s in 'lr':
    wd = np.linalg.norm(cz - rest[f'hand_{s}'], axis=1); sel = (isk('hand', 'index', 'middle', 'ring', 'pinky', 'thumb') | isk('lowerarm') & (wd < .062)) & ((cz[:, 0] < 0) == (s == 'l')); y = norm(rest[f'middle_01_{s}'] - rest[f'hand_{s}']); x = norm(rest[f'index_01_{s}'] - rest[f'pinky_01_{s}']); x = norm(x - y * (x @ y)); z = np.cross(x, y) * (1 if s == 'l' else -1); z = z if z[2] > 0 else -z; Hx = np.stack([x, y, z], 1); out = []
    for n in (1, 0, 0): P, Q, w, F = rounder(SF[sel], SK, S0, SW, n); F = tris(F); nq, np_ = vnorm(Q, F), vnorm(P, F); cu = np.clip(1 - np.abs((Q - rest[f'hand_{s}']) @ y + .012) / .03, 0, 1); P = P + np_ * (.0026 + .0030 * cu[:, None]); m = M(P, vnorm(P, F), F, Q, remap(w), GLOVE, dict(up=nq @ z)); out.append(glove(m, s, Hx, rest[f'hand_{s}']))
    wear(out)
print('gloves', [len(m.F) for m in out], round(time.time() - t0, 1))
P, Q, w, F = rounder(SF[(cz[:, 2] > neck - .06) & (cz[:, 2] < rest['head'][2] + .03) & (np.abs(cz[:, 0]) < .10)], SK, S0, SW, 1); F = tris(F); nk = M(P, vnorm(P, F), F, Q, remap(w), SKIN); [INNER[L].append(nk) for L in (0, 1)]
# --- head: everything in the axes of the head
hR, hT = BR[IX['head']], BT[IX['head']]; hv = S0[(S0[:, 2] > rest['head'][2] - .02) & (np.arange(len(S0)) < 13380)] - rest['head']; Cx = np.array([0, (hv[:, 1].min() + hv[:, 1].max() - .02) / 2, hv[:, 2].max() - .112]); print('head', hv.min(0).round(3), hv.max(0).round(3), Cx.round(3))
def piece(key, mat, h, ns, R, T, bone, fn, sdf=True, mirror=False):
    big = .94 if bone == 'head' else 1.
    f, lo, hi = PARTS[key]; P, N, F = field(lo, hi, h, f); RT = R @ np.diag([-1., 1, 1]) if mirror else R; F = F[:, ::-1] if mirror else F; base = M(P * big @ RT.T + T, N @ RT.T, F, P, np.broadcast_to(on_(bone), (len(P), 40)), mat); out = []
    for n in ns: m = fewer(base, n); m = M(m.P, m.N, m.F, m.Q, m.W, mat, m.S); out.append(fn(m) if fn else m)
    return out, (f, RT)
hC = hT + hR @ Cx; HC = [hR, hC, 'head']
q, x = piece('shell', HELMET, .0024, (13000, 3600, 900), *HC, lambda m: helmet(m, LINING, HELMET)); wear(q, x); q, x = piece('visor', HELMET, .0020, (2600, 700, 200), *HC, lambda m: visor_(m, BLACK)); wear(q, x); q, x = piece('strap', STRAP, .0020, (1500, 420, 120), *HC, strap_); wear(q, x)
for k, mt, h, ns in (('screws', BLACK, .0020, (500, 120, 40)), ('rim', SOLE, .0020, (3600, 800, 160)), ('lens', LENS, .0018, (1400, 400, 100)), ('frame', TRIM, .0018, (3600, 900, 160)), ('foam', LINING, .0024, (900, 300, 60)), ('clips', BLACK, .0020, (900, 300, 60)), ('face', LINING, .005, (900, 400, 90))):
    q, x = piece(k, mt, h, ns, *HC, None); [INNER[L].append(q[L]) for L in range(3)]
for s in 'lr':
    B_ = 'foot_' + s; fR, fT = BR[IX[B_]], BT[IX[B_]]; q0 = S0[(SW.argmax(1) == IX[f'foot_{s}']) | (SW.argmax(1) == IX[f'ball_{s}'])] - rest[f'foot_{s}']; off_ = np.array([q0[:, 0].mean() * .25, q0[:, 1].min() + .062 - .008, q0[:, 2].min() - SOLEZ - .010]); print('foot', s, q0.min(0).round(3), q0.max(0).round(3)) if s == 'l' else 0; T = fT + fR @ off_; mr = s == 'l'
    def up_(m): m, inn = shoe(m, s); m.mat[inn] = LINING; return m
    q, x = piece('upper', SHOE, .0024, (5000, 1400, 320), fR, T, B_, up_, mirror=mr); wear(q, x); q, x = piece('sole', SOLE, .0022, (4000, 900, 220), fR, T, B_, None, mirror=mr); [INNER[L].append(q[L]) for L in range(3)]
print('gear', [sum(len(m.F) for m in WORN[L] + INNER[L]) for L in range(3)], round(time.time() - t0, 1))
if 'NOBAKE' not in os.environ:
    pic, cov = surface(WORN[0], RES, EXACT); print('pictures', round(float(cov.mean()), 2), round(time.time() - t0, 1)); im = bpy.data.images.new('s', RES, RES, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set((pic[::-1].astype('f4') / 255).ravel()); im.file_format = 'PNG'; im.filepath_raw = f'{HERE}/../../build/rider/surface.png'; im.save(); os.system(f"cwebp -quiet -lossless -exact -z 6 '{HERE}/../../build/rider/surface.png' -o '{HERE}/../../public/assets/rider/surface.webp'"); print('stored', round(time.time() - t0, 1))
def as_part(m): p = Part(m.P, m.N, m.F, m.mat, m.W, (lambda U: (lambda P, i, F: U))(m.uv), m.Q, soft=False, mark=np.round(m.S['loose'] * 255).astype(int) if 'loose' in m.S else 0); return p
WP = [[as_part(m) for m in WORN[L] + INNER[L] if len(m.F)] for L in range(3)]
# =========================================================== light that reaches each corner
def shade(parts, tree, k, reach=.42):
    r = np.random.default_rng(3); d = norm(r.normal(size=(k, 3)))
    for p in parts:
        o = np.empty(len(p.P)); PN = p.P + p.N * .0035
        for i, (a, n) in enumerate(zip(PN, p.N)):
            w = d + n * 1.02; h = 0.; A = Vector(a)
            for q in w:
                t = tree.ray_cast(A, Vector(q), reach)
                if t[3] is not None: h += 1 - .75 * t[3] / reach
            o[i] = 1 - h / k
        p.ao = np.clip(o * 1.15, .06, 1)
def thin(p, ratio):
    """Fewer faces by Blender's collapse; what a corner is made of comes from the nearest one of the fine mesh."""
    m = bpy.data.meshes.new('t'); m.from_pydata(p.P.tolist(), [], p.F.tolist()); m.polygons.foreach_set('material_index', p.M.astype('i4')); o = bpy.data.objects.new('t', m); [m.materials.append(None) for _ in range(20)]; bpy.context.scene.collection.objects.link(o); q = o.modifiers.new('d', 'DECIMATE'); q.ratio = ratio; q.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; n = len(e.vertices); P = np.empty(n * 3, 'f4'); e.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); F = np.array([f.vertices[:] for f in e.polygons if len(f.vertices) == 3]); M = np.array([f.material_index for f in e.polygons if len(f.vertices) == 3]); bpy.data.objects.remove(o); kd = KDTree(len(p.P)); [kd.insert(a, i) for i, a in enumerate(p.P)]; kd.balance(); j = np.array([kd.find(a)[1] for a in P]); P0 = p.P0[j] + (P - p.P[j] if p.P0 is p.P else 0)
    if p.P0 is not p.P:   # where the corner lies on the uncut cloth: inside the nearest face, not at its corner
        bt = BVHTree.FromPolygons([Vector(a) for a in p.P], p.F.tolist())
        for i, a in enumerate(P):
            h, _, f, _ = bt.find_nearest(Vector(a)); A, B, C = p.P[p.F[f]]; u, v, w = B - A, C - A, np.array(h) - A; d0, d1, d2, d3, d4 = u @ u, u @ v, v @ v, w @ u, w @ v; q = d0 * d2 - d1 * d1
            if q > 1e-16: b = (d2 * d3 - d1 * d4) / q; c = (d0 * d4 - d1 * d3) / q; P0[i] = np.array([1 - b - c, b, c]) @ p.P0[p.F[f]]
    t = Part(P, p.N[j], F, M, p.W[j], p.uv, P0, mark=p.mark[j]); t.ao = p.ao[j] if p.ao is not None else None; return t
BL = [thin(p, .13 if len(p.F) > 9000 else .28) for p in SOFT]; print('bike thinned', sum(len(p.F) for p in BL), 'hard', sum(len(p.F) for p in HARD[0]), round(time.time() - t0, 1)); L0 = WP[0] + BL
occ = WP[1] + BL + HARD[1]; o = np.cumsum([0] + [len(p.P) for p in occ]); tree = BVHTree.FromPolygons([Vector(a) for p in occ for a in p.P], [tuple(int(x) + int(a) for x in f) for p, a in zip(occ, o) for f in p.F]); shade(L0 + HARD[0], tree, 20); print('light', round(time.time() - t0, 1))
for p in WP[0][:2]: p.ao = mellow(p.F, p.ao, 5)
wa = np.concatenate([p.P for p in WP[0]]); wo = np.concatenate([p.ao for p in WP[0]]); kd = KDTree(len(wa)); [kd.insert(a, i) for i, a in enumerate(wa)]; kd.balance()
for L in (1, 2):
    for p in WP[L]: p.ao = np.array([wo[kd.find(a)[1]] for a in p.P])
cl = np.concatenate([p.P for p in HARD[0]]); ca = np.concatenate([p.ao for p in HARD[0]]); kd = KDTree(len(cl)); [kd.insert(a, i) for i, a in enumerate(cl)]; kd.balance()
for L in (1, 2):
    for p in HARD[L]:
        if p.ao is None: p.ao = np.array([ca[kd.find(a)[1]] for a in p.P])
LODS = [L0 + HARD[0], WP[1] + [thin(p, .30 if len(p.F) > 1500 else .5) for p in BL] + HARD[1], WP[2] + [thin(p, .06 if len(p.F) > 1500 else .2) for p in BL] + HARD[2]]; blob_ = b''; lods = []
for parts in LODS:
    P, N, W, A, U, I = [], [], [], [], [], []; at = 0
    for p in parts:
        i = np.arange(len(p.F)); uv = p.uv(p.P0, i, p.F) if p.uv is not None else np.full((len(p.F), 3, 2), -1.); key = np.concatenate([p.F.reshape(-1, 1), np.repeat(p.M, 3)[:, None], np.round(uv.reshape(-1, 2) * 4096)], 1); _, i1, i2 = np.unique(key, axis=0, return_index=True, return_inverse=True); c = p.F.ravel()[i1]; P.append(p.P[c]); N.append(p.N[c]); W.append(p.W[c]); U.append(uv.reshape(-1, 2)[i1]); A.append(np.stack([np.repeat(p.M, 3)[i1], np.round(p.ao[c] * 255), p.mark[c], 0 * c], 1)); I.append(i2.reshape(-1, 3) + at); at += len(c)
    P, N, W, A, U, I = (np.concatenate(q) for q in (P, N, W, A, U, I)); bn = np.argsort(-W, 1)[:, :4]; wt = np.take_along_axis(W, bn, 1); wt = np.round(wt / wt.sum(1, keepdims=True) * 255); wt[:, 0] += 255 - wt.sum(1); bn = np.where(wt > 0, bn, 0); g = N / np.abs(N).sum(1, keepdims=True); oc = np.where(N[:, 2:] < 0, (1 - np.abs(g[:, 1::-1])) * np.where(g[:, :2] >= 0, 1, -1), g[:, :2]); d = np.zeros(len(P), [('p', '<f4', 3), ('n', '<i2', 2), ('b', 'u1', 4), ('w', 'u1', 4), ('a', 'u1', 4), ('uv', '<f4', 2)]); d['p'] = P; d['n'] = np.round(np.nan_to_num(oc) * 32767); d['b'] = bn; d['w'] = wt; d['a'] = A; d['uv'] = U; v = len(blob_); blob_ += d.tobytes(); lods.append(dict(v=v, nv=len(P), i=len(blob_), ni=int(I.size))); blob_ += I.astype('<u4').tobytes(); print('grade', len(P), 'corners', len(I), 'faces', 'nan', int(np.isnan(N).sum()))
out = f'{HERE}/../../public/assets/rider/'; r4 = lambda a: np.round(np.asarray(a, float), 5).tolist(); bind = {k: dict(R=r4(BR[IX[k]]), t=r4(BT[IX[k]])) for k in BONE[:20]}
json.dump(dict(lods=lods, bones=BONE, bind=bind, rest={k: r4(rest[k]) for k in rest if not k[:5] in ('index', 'middl', 'ring_', 'pinky', 'thumb')}, bike=dict(RW=RW, REAR=r4(REAR), FRONT=r4(FRONT), BB=r4(BB), FORK=r4(FORK), STEER=r4(STEER), PIVOT=r4(PIVOT), LINK=r4(LINK), STAY=r4(STAY), SHK0=r4(SHK0), SHK1=r4(SHK1), CRANK=CRANK, SADDLE=r4(SADDLE), GRIP={k: r4(q) for k, q in GRIP.items()}, PEDAL={k: r4(q) for k, q in PEDAL.items()}, HEAD=r4(hC)), pose={k: r4(q) for k, q in POSE.items()}), open(out + 'rider.json', 'w')); open(out + 'rider.bin', 'wb').write(blob_); print('written', len(blob_) // 1000, 'kB', round(time.time() - t0, 1), 's')
