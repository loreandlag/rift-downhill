"""The spectators: eight people, each on 18 bones in four grades -> public/assets/crowd/crowd.{json,bin}
    Blender -b --factory-startup --python pipeline/people.py -- 0,1,2   (which of them; "join" puts the finished ones into one file)
The MakeHuman base mesh (CC0) gives body, face and hands. Shirts, jackets and trousers are sewn wider than the body and fall on it as cloth; hair, caps, shoes and what people hold are shapes of their own.
A corner has 36 bytes, as the rider's: place (3 f32), normal (2 snorm16), 4 bones (u8), 4 weights (u8), what it is, light, how loose, 0 (u8), place in the face (2 f32)."""
import json, os, sys, time, gzip, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/rider'); B = f'{HERE}/../build/people'; OUT = f'{HERE}/../public/assets/crowd/'; ARG = sys.argv[-1]
FIG = [   # sex, how old, muscle, weight (-1..1), where the face comes from, top, trousers, hair
    dict(sex='male', old=.10, mus=.2, wei=-.1, race=dict(caucasian=.6, african=.4), top='tee', low='jeans', hair='short'),
    dict(sex='male', old=.35, mus=0., wei=.75, race=dict(caucasian=1.), top='tee', low='shorts', hair='short'),
    dict(sex='female', old=.05, mus=.1, wei=-.2, race=dict(african=.45, caucasian=.55), top='tee', low='jeans', hair='long'),
    dict(sex='female', old=.15, mus=.3, wei=.05, race=dict(asian=.6, caucasian=.4), top='tee', low='shorts', hair='tail'),
    dict(sex='male', old=.85, mus=-.2, wei=.25, race=dict(caucasian=1.), top='shirt', low='jeans', hair='thin'),
    dict(sex='male', old=.10, mus=.4, wei=-.2, race=dict(asian=.4, caucasian=.6), top='jacket', low='jeans', hair='short'),
    dict(sex='female', old=.25, mus=0., wei=.15, race=dict(caucasian=1.), top='jacket', low='jeans', hair='long'),
    dict(sex='male', old=.30, mus=.1, wei=.5, race=dict(african=.8, caucasian=.2), top='jacket', low='jeans', hair='short')]
BONES = ['pelvis', 'belly', 'chest', 'head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r']; BI = {k: i for i, k in enumerate(BONES)}
SKIN, HAIR, TOP, LOW, SHOE, CAP, SLEEVE, EYE, SOLE, GLASS, BEANIE, PHONE, BELL, FLAG, POLE = range(15)
if ARG == 'join':
    blob = b''; figs = []
    for i in range(len(FIG)):
        j = json.load(open(f'{B}/{i}.json')); b = open(f'{B}/{i}.bin', 'rb').read()
        for l in j['lods']: l['v'] += len(blob); l['i'] += len(blob)
        blob += b; figs.append(j)
    json.dump(dict(bones=BONES, figs=figs), open(OUT + 'crowd.json', 'w')); open(OUT + 'crowd.bin', 'wb').write(blob); print('crowd', len(blob) // 1000, 'kB', [[l['ni'] // 3 for l in f['lods']] for f in figs]); sys.exit()
import bpy; from mathutils import Vector; from mathutils.bvhtree import BVHTree; from mathutils.kdtree import KDTree
from rig import *; from shapes import *
D = os.path.expanduser('~/Library/Application Support/Blender/5.2/extensions/user_default/mpfb/data'); v0, vt, g, G, GT = [], [], '', {}, {}
for l in open(D + '/3dobjs/base.obj'):
    s = l.split()
    if not s: continue
    if s[0] == 'v': v0.append([float(q) for q in s[1:4]])
    if s[0] == 'vt': vt.append([float(q) for q in s[1:3]])
    if s[0] == 'g': g = s[1]
    if s[0] == 'f': G.setdefault(g, []).append([int(t.split('/')[0]) - 1 for t in s[1:]]); GT.setdefault(g, []).append([int(t.split('/')[1]) - 1 for t in s[1:]])
v0 = np.array(v0); vt = np.array(vt); RIG = json.load(open(D + '/rigs/standard/rig.game_engine.json')); WJ = json.load(open(D + '/rigs/standard/weights.game_engine.json'))['weights']
def lips():   # which corners the picture of the lips marks
    im = bpy.data.images.load(D + '/textures/mpfb_lips.jpg'); w, h = im.size; a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., 0]; m = np.zeros(len(v0))
    for F, T in zip(G['body'], GT['body']):
        for i, t in zip(F, T): x, y = vt[t]; m[i] = max(m[i], a[min(h - 1, int(y * h)), min(w - 1, int(x * w))])
    return m
LIPS = lips()
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def person(n):
    f = FIG[n]; t0 = time.time(); v = v0.copy()
    def target(p, w):
        if abs(w) < 1e-3: return
        for l in gzip.open(f'{D}/targets/{p}.target.gz', 'rt'):
            s = l.split()
            if len(s) == 4 and s[0][0] != '#': v[int(s[0])] += np.array([float(q) for q in s[1:]]) * w
    three = lambda x, lo, hi: [(lo, max(-x, 0)), ('average' + lo[3:], 1 - abs(x)), (hi, max(x, 0))]
    for age, wa in (('young', 1 - f['old']), ('old', f['old'])):
        for mu, wm in three(f['mus'], 'minmuscle', 'maxmuscle'):
            for we, ww in three(f['wei'], 'minweight', 'maxweight'): target(f"macrodetails/universal-{f['sex']}-{age}-{mu}-{we}", wa * wm * ww)
        for r, wr in f['race'].items(): target(f"macrodetails/{r}-{f['sex']}-{age}", wa * wr)
    r0 = max(f['race'], key=f['race'].get); target(f'expression/units/{r0}/mouth-corner-puller', .45)
    V = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1) * .1; J = lambda k, e='head': V[np.unique(np.concatenate(G[RIG[k][e]['cube_name']]))].mean(0); bodyV = np.unique(np.concatenate(G['body'])); V[:, 2] += .020 - V[bodyV, 2].min()
    rest = {k: J(k) for k in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head')}
    for s in 'lr':
        for k in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball'): rest[f'{k}_{s}'] = J(f'{k}_{s}')
        for k in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for i in (1, 2, 3): rest[f'{k}_0{i}_{s}'] = J(f'{k}_0{i}_{s}')
    names = [k for k in WJ if WJ[k] and k in rest]; WT = np.zeros((len(V), len(names)))
    for i, k in enumerate(names): q = np.array(WJ[k]); WT[q[:, 0].astype(int), i] = q[:, 1]
    WT /= np.maximum(WT.sum(1, keepdims=True), 1e-9); NI = {k: i for i, k in enumerate(names)}
    # --- relaxed hands, their ways
    hands = {}
    for s in 'lr':
        sx = -1 if s == 'l' else 1; hd = norm(rest[f'middle_01_{s}'] - rest[f'hand_{s}']); lat = norm(rest[f'index_01_{s}'] - rest[f'pinky_01_{s}']); ax = norm(lat - hd * (lat @ hd)) * -sx; hands[s] = (hd, norm(-np.cross(ax, hd))); O = V.copy(); W2 = np.zeros((len(V), 1)); out = np.zeros_like(V)
        for k, c in (('index', (10, 22, 14)), ('middle', (15, 26, 16)), ('ring', (20, 28, 18)), ('pinky', (24, 28, 18)), ('thumb', (4, 8, 8))):
            p = rest[f'{k}_01_{s}'].copy(); t = 0
            d0 = norm(rest[f'{k}_02_{s}'] - rest[f'{k}_01_{s}']); la_ = norm(np.cross(hd, np.cross(ax, hd))); d1 = norm(d0 - la_ * (d0 @ la_) * (.62 if k != 'thumb' else .35)); Q_ = align(d0, d1)
            for i in (1, 2, 3):
                m = f'{k}_0{i}_{s}'; t += np.radians(c[i - 1]); Rf = about(ax, -t) @ Q_; w = WT[:, NI[m]:NI[m] + 1]; out += w * ((O - rest[m]) @ Rf.T + p); W2 += w
                if i < 3: p = p + Rf @ (rest[f'{k}_0{i+1}_{s}'] - rest[m])
        V = O * (1 - W2) + out
    # --- weights on our own bones
    M = np.zeros((len(names), 18))
    for i, k in enumerate(names):
        if k[-2:] in ('_l', '_r') and k.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb'): M[i, BI['hand_' + k[-1]]] = 1
        elif k.startswith('ball'): M[i, BI['foot_' + k[-1]]] = 1
        elif k == 'neck_01': M[i, [BI['chest'], BI['head']]] = .45, .55
        elif k in ('spine_01', 'spine_02'): M[i, BI['belly']] = 1
        elif k == 'spine_03': M[i, BI['chest']] = 1
        else: M[i, BI[k]] = 1
    W = WT @ M; lab = np.array(names)[WT.argmax(1)]; jt = dict(pelvis=rest['pelvis'], belly=rest['spine_01'], chest=rest['spine_03'], head=rest['head'] * .6 + rest['neck_01'] * .4, **{k: rest[k] for k in BONES[4:]})
    def on(b, n_): w = np.zeros((n_, 18)); w[:, BI[b]] = 1; return w
    # --- cloth out of the "tights" of the base mesh
    T = np.array(G['helper-tights']); cen = V[T].mean(1); la = np.array(names)[WT[T].mean(1).argmax(1)]; st = lambda *k: np.array([q.startswith(k) for q in la]); arm = st('upperarm', 'lowerarm', 'clavicle'); hand = st('hand', 'index', 'middle', 'ring', 'pinky', 'thumb'); foot = st('foot', 'ball'); waist = rest['spine_01'][2]
    def along(P, a, b): q = rest[b] - rest[a]; return (P - rest[a]) @ q / (q @ q)
    ta = np.where(cen[:, 0] < 0, along(cen, 'upperarm_l', 'lowerarm_l'), along(cen, 'upperarm_r', 'lowerarm_r')); tl = np.where(cen[:, 0] < 0, along(cen, 'thigh_l', 'calf_l'), along(cen, 'thigh_r', 'calf_r')); long_ = f['top'] != 'tee'; hem = {'tee': .115, 'shirt': .125, 'jacket': .10}[f['top']]
    top = ((cen[:, 2] > waist + .015) & ~hand & (cen[:, 2] < rest['neck_01'][2] + (.02 if long_ else .0)) & ~arm) | (arm & ~hand & (long_ | st('clavicle') | (st('upperarm') & (ta < .60)))); low = (cen[:, 2] < waist + .03) & ~arm & ~foot & ~hand & ((f['low'] == 'jeans') | (tl < .86) & ~st('calf'))
    bpy.ops.wm.read_factory_settings(use_empty=True); link = bpy.context.scene.collection.objects.link
    def obj(name, P, F): m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(P).tolist(), [], F if isinstance(F, list) else F.tolist()); m.update(); o = bpy.data.objects.new(name, m); link(o); return o
    ids, inv = np.unique(np.concatenate(G['body']), return_inverse=True); at = np.cumsum([0] + [len(q) for q in G['body']]); skin = obj('skin', V[ids], [inv[a:b].tolist() for a, b in zip(at[:-1], at[1:])]); skin.modifiers.new('c', 'COLLISION'); skin.collision.thickness_outer = .004; skin.collision.cloth_friction = 10
    def sub(F, P, w):
        i0, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 4); P = P[i0]; w = w[i0]; e = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2); e.sort(1); u, i = np.unique(e, axis=0, return_inverse=True); i = i.reshape(-1, 4) + len(P); c = np.arange(len(F)) + len(P) + len(u); F2 = np.concatenate([np.stack([F[:, k], i[:, k], c, i[:, (k + 3) % 4]], 1) for k in range(4)]); m = [(q[u[:, 0]] + q[u[:, 1]]) / 2 for q in (P, w)]; cc = [q[F].mean(1) for q in (P, w)]; return np.concatenate([P, m[0], cc[0]]), np.concatenate([w, m[1], cc[1]]), F2
    def vn(P, F): nn = np.zeros_like(P); F = np.asarray(F); c = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, -1]] - P[F[:, 1]]) if F.shape[1] == 4 else np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(nn, F[:, k], c) for k in range(F.shape[1])]; return norm(nn)
    def rim_(F, P): e = np.concatenate([np.stack([F[:, k], F[:, (k+1) % 4]], 1) for k in range(4)]); e.sort(1); ue, cn = np.unique(e, axis=0, return_counts=True); return ue, np.unique(ue[cn == 1])
    def skirt(P, w, F, z0, z1, off, k=6):
        """Continues the cloth from its lower edge down over hips and trousers to the height z1."""
        ue, rim = rim_(F, P); e = np.concatenate([np.stack([F[:, i], F[:, (i+1) % 4]], 1) for i in range(4)]); es = np.sort(e, 1); _, i1, cn = np.unique(es, axis=0, return_index=True, return_counts=True); nx = {int(a): int(b) for a, b in e[i1[cn == 1]] if P[a, 2] < z0 + .07 and P[b, 2] < z0 + .07 and abs(P[a, 0]) < .3}; a = next(iter(nx)); ring = [a]
        while nx[ring[-1]] != a: ring.append(nx[ring[-1]])
        ring = np.array(ring); m = len(ring); P = P.copy(); P[ring, 2] = z0; hb = V[bodyV]; hips = hb[(hb[:, 2] < z0 + .02) & (hb[:, 2] > z1 - .03) & (np.abs(hb[:, 0]) < .30) & ~np.isin(W[bodyV].argmax(1), [BI[b] for b in BONES[6:12]])]; c = P[ring].mean(0); th = np.arctan2(P[ring, 0] - c[0], P[ring, 1] - c[1]); u = np.stack([np.sin(th), np.cos(th)], 1); rows, ws, Fs = [], [], []; last = ring; base = len(P); r_ = np.linalg.norm(P[ring, :2] - c[:2], axis=1)
        for j in range(1, k + 1):
            z = z0 + (z1 - z0) * j / k; h_ = hips[np.abs(hips[:, 2] - z) < .022][:, :2] - c[:2]; r_ = np.maximum(r_, np.array([(h_ @ q_).max() if len(h_) else 0 for q_ in u]) * .985 + off * j / k * .5); row = np.stack([c[0] + u[:, 0] * r_, c[1] + u[:, 1] * r_, np.full(m, z)], 1); w_ = np.zeros((m, 18)); t_ = j / k; w_[:, BI['belly']] = .5 * (1 - t_); w_[:, BI['pelvis']] = 1 - .5 * (1 - t_) - .3 * t_; sd_ = smooth(-.09, .09, row[:, 0]); w_[:, BI['thigh_l']] = .3 * t_ * (1 - sd_); w_[:, BI['thigh_r']] = .3 * t_ * sd_; ix = base + (j - 1) * m + np.arange(m); rows.append(row); ws.append(w_); Fs.append(np.stack([np.roll(last, -1), last, ix, np.roll(ix, -1)], 1)); last = ix
        return np.concatenate([P] + rows), np.concatenate([w] + ws), np.concatenate([F] + Fs)
    def garment(sel, wide, ease, pins, bend, level, frames=32, down=None):
        P, w, F = sub(T[sel], V, W)
        if down: P, w, F = skirt(P, w, F, *down)
        ue, rim = rim_(F, P); q = P.copy(); ct = np.maximum(np.bincount(ue.ravel(), minlength=len(P)), 1)[:, None]
        for _ in range(6): nb = np.zeros_like(P); np.add.at(nb, ue[:, 0], q[ue[:, 1]]); np.add.at(nb, ue[:, 1], q[ue[:, 0]]); nb /= ct; nb[rim] = q[rim]; q = q * .5 + nb * .5   # no print of the body's own creases
        for z, reach in level: i = rim[(np.abs(P[rim, 0]) < .3) & (np.abs(q[rim, 2] - z) < reach) & (np.abs(P[rim, 2] - z) < .09)]; q[i, 2] = z
        re_ = np.concatenate([np.stack([F[:, k], F[:, (k+1) % 4]], 1) for k in range(4)]); re_.sort(1); u_, c_ = np.unique(re_, axis=0, return_counts=True); u_ = u_[c_ == 1]; rc = np.maximum(np.bincount(u_.ravel(), minlength=len(P)), 1)[:, None]
        for _ in range(14): nb = np.zeros_like(P); np.add.at(nb, u_[:, 0], q[u_[:, 1]]); np.add.at(nb, u_[:, 1], q[u_[:, 0]]); q[rim] = q[rim] * .4 + (nb / rc)[rim] * .6   # edges run smoothly
        for _ in range(3): nb = np.zeros_like(P); np.add.at(nb, ue[:, 0], q[ue[:, 1]]); np.add.at(nb, ue[:, 1], q[ue[:, 0]]); nb /= ct; nb[rim] = q[rim]; q = q * .5 + nb * .5
        n = vn(P, F); lb = w.argmax(1); off = wide(q, lb)[:, None]; R0 = q + n * off; S0 = q + n * np.minimum(off, .010); o = obj('g', S0, F); o.shape_key_add(name='now'); k = o.shape_key_add(name='cut'); k.data.foreach_set('co', R0.astype('f4').ravel()); k.value = 0.
        pg = o.vertex_groups.new(name='pin'); pin = pins(P, lb); [pg.add([int(i)], float(pin[i]), 'REPLACE') for i in np.nonzero(pin > .01)[0]]; c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 7; s.mass = .25; s.tension_stiffness = 16; s.compression_stiffness = 8; s.shear_stiffness = 4; s.bending_stiffness = bend; s.tension_damping = 8; s.compression_damping = 8; s.shear_damping = 5; s.air_damping = 1.5; s.shrink_min = s.shrink_max = -ease; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.; s.rest_shape_key = k; c.collision_settings.distance_min = .003; c.collision_settings.collision_quality = 3; c.collision_settings.use_self_collision = False; c.point_cache.frame_end = frames
        for fr in range(1, frames + 1): bpy.context.scene.frame_set(fr)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); d = np.empty(len(P) * 3, 'f4'); e.data.vertices.foreach_get('co', d); d = d.reshape(-1, 3).astype(float); bad = np.linalg.norm(d - S0, axis=1) > .2; d[bad] = S0[bad]; o.modifiers.remove(c); bpy.data.objects.remove(o); return d, w, F, rim
    near = lambda P, k: np.minimum(np.linalg.norm(P - rest[k + '_l'], axis=1), np.linalg.norm(P - rest[k + '_r'], axis=1)); limb_ = [BI[k] for k in BONES[6:10]]; jk = f['top'] == 'jacket'
    wt = lambda P, lb: np.where(np.isin(lb, limb_), (.030 if jk else .020) + (.004 if long_ else .014), (.044 if jk else .032) + .016 * np.clip((waist + .05 - P[:, 2]) / .2, 0, 1) - (.034 if jk else .024) * np.clip((P[:, 2] - rest['neck_01'][2] + .07) / .06, 0, 1))
    pt = lambda P, lb: np.maximum((near(P, 'hand') < .04) * 1. * long_, np.clip((P[:, 2] - rest['neck_01'][2] + .035) / .02, 0, 1) * (np.abs(P[:, 0]) < .1)); wl = lambda P, lb: .012 + .010 * smooth(rest['thigh_l'][2] - .05, rest['calf_l'][2] + .1, P[:, 2]) + .012 * smooth(rest['calf_l'][2], rest['calf_l'][2] - .16, P[:, 2]); pl = lambda P, lb: np.clip((P[:, 2] - waist + .03) / .02, 0, 1)
    ank = rest['foot_l'][2] - .050; Tg = garment(top, wt, .045 if jk else .03, pt, .9 if jk else .12, [], down=(waist + .005, waist - hem, .02 if jk else .012)); Lg = garment(low, wl, .035, pl, .45, [(ank, .05)] if f['low'] == 'jeans' else []); print(n, 'cloth', len(Tg[0]), len(Lg[0]), round(time.time() - t0, 1))
    # under the shirt the trousers keep inside it
    P_, w_, F_, r_ = Lg; zc = P_[F_].mean(1)[:, 2]; F_ = F_[zc < waist - hem + .035]; P_ = P_ - vn(P_, Lg[2]) * (.014 * smooth(waist - hem - .025, waist - hem + .015, P_[:, 2]))[:, None]; Lg = (P_, w_, F_, r_)
    PARTS = []   # what, places, normals, faces, weights, loose, faces wanted in each grade
    def add(what, P, N, F, w, want, loose=0., uv=None): PARTS.append([what, np.asarray(P, float), N, np.asarray(F, int), w, np.broadcast_to(np.asarray(loose, float), (len(P),)), want, uv])
    tri = lambda F: np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    def cloth(what, C, want, thick, loose):
        P, w, F, rim = C; N = vn(P, F); k = len(P); F3 = tri(F); e = np.concatenate([np.stack([F[:, i], F[:, (i+1) % 4]], 1) for i in range(4)]); es = np.sort(e, 1); _, i1, cn = np.unique(es, axis=0, return_index=True, return_counts=True); b = e[i1[cn == 1]]; r = np.unique(b); mp = {int(a): k + i for i, a in enumerate(r)}; inn = P[r] - N[r] * thick; ins = P[r] - N[r] * thick; up = np.zeros_like(ins); PP = np.concatenate([P, inn]); FF = np.array([[a, mp[int(a)], mp[int(c)]] for a, c in b] + [[a, mp[int(c)], c] for a, c in b]); add(what, P, N, F3, w, want, loose(P, w)); i, q = np.unique(FF, return_inverse=True); add(what, PP[i], np.concatenate([N, N[r]])[i], q.reshape(-1, 3), np.concatenate([w, w[r]])[i], (9999, 0, 0, 0), np.concatenate([loose(P, w), loose(P, w)[r]])[i])
    lt = lambda P, w: smooth(waist + .25, waist - .1, P[:, 2]) * (1 - .4 * (np.isin(w.argmax(1), limb_)))
    cloth(TOP, Tg, (2100, 700, 190, 44), .012, lt); cloth(LOW, Lg, (1500, 460, 150, 40), .010, lambda P, w: .35 * smooth(rest['calf_l'][2] + .15, rest['foot_l'][2], P[:, 2]))
    # --- skin that shows: head and neck, arms from the sleeves on, hands, legs below short trousers
    Fb = np.array([q if len(q) == 4 else q + q[-1:] for q in G['body']]); cb = V[Fb].mean(1); lb = np.array(names)[WT[Fb].mean(1).argmax(1)]; sb = lambda *k: np.array([q.startswith(k) for q in lb]); ub = np.where(cb[:, 0] < 0, along(cb, 'upperarm_l', 'lowerarm_l'), along(cb, 'upperarm_r', 'lowerarm_r')); ul = np.where(cb[:, 0] < 0, along(cb, 'thigh_l', 'calf_l'), along(cb, 'thigh_r', 'calf_r')); Nb = vn(V, Fb)
    head = sb('head', 'neck'); hnd = sb('hand', 'index', 'middle', 'ring', 'pinky', 'thumb'); arms = (not long_) & ((sb('upperarm') & (ub > .48)) | sb('lowerarm')) | sb('lowerarm') & (near(cb, 'hand') < .035); legs = (f['low'] == 'shorts') & (sb('thigh') & (ul > .72) | sb('calf')) | sb('calf') & (cb[:, 2] < ank + .02); chest = ~head & (cb[:, 2] > rest['neck_01'][2] - .045) & (np.abs(cb[:, 0]) < .10) & sb('spine', 'clavicle')
    eL, eR = (V[np.unique(np.concatenate(G[f'helper-{s}-eye']))].mean(0) for s in 'lr'); E = (eL + eR) / 2; lipv = np.nonzero(LIPS > .5)[0]; lipv = lipv[V[lipv, 1] > np.percentile(V[lipv, 1], 35)]; mo = V[lipv]; mouth = [float((mo[:, 2].max() + mo[:, 2].min()) / 2), float(np.abs(mo[:, 0]).max()), float((mo[:, 2].max() - mo[:, 2].min()) / 2), float(mo[:, 1].max())]; eye = [float(abs(eR[0])), float(E[2]), float(E[1])]
    inside = (cb[:, 2] < E[2] - .03) & (cb[:, 2] > mouth[0] - .04) & (cb[:, 1] < mouth[3] - .034) & (np.abs(cb[:, 0]) < .03) & head & (cb[:, 1] > rest['head'][1] + .02)   # throat and gums
    for sel, want in ((head & ~inside | chest, (2400, 620, 150, 40)), (hnd | arms & (near(cb, 'hand') < .04), (1100, 260, 60, 16)), (arms & (near(cb, 'hand') >= .04), (420, 150, 44, 14)), (legs, (420, 130, 40, 14))):
        if sel.any(): i, q = np.unique(Fb[sel], return_inverse=True); add(SKIN, V[i], Nb[i], (lambda F: F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])])(tri(q.reshape(-1, 4))), W[i], want)
    for s, e in (('l', eL), ('r', eR)): Fe = np.array(G[f'helper-{s}-eye']); Fe = Fe[V[Fe].mean(1)[:, 1] > e[1] - .001]; i, q = np.unique(Fe, return_inverse=True); add(EYE, V[i], norm(V[i] - e), tri(q.reshape(-1, 4)), on('head', len(i)), (90, 24, 0, 0), uv=(V[i][:, [0, 2]] - e[[0, 2]]) / max(1e-6, np.linalg.norm(V[i] - e, axis=1).max()))
    # --- shapes round the head
    hs = head & (cb[:, 2] > rest['neck_01'][2]) & ~inside; i, q = np.unique(Fb[hs], return_inverse=True); ear = np.abs(V[i][:, 0]); bv = BVHTree.FromPolygons([Vector(a) for a in V[i]], q.reshape(-1, 4).tolist()); wide_ = np.percentile(np.abs(V[i][V[i][:, 2] > E[2] + .03][:, 0]), 99.5); crown = V[i][:, 2].max(); back = V[i][V[i][:, 2] > E[2]][:, 1].min()
    lo, hi = np.array([-.13, back - .06, rest['neck_01'][2] - .16]), np.array([.13, E[1] + .14, crown + .06]); h = .0055; nn_ = np.ceil((hi - lo) / h).astype(int) + 1; gx = [lo[k] + h * np.arange(nn_[k]) for k in range(3)]; DS = np.full(nn_, .09)
    for a in range(nn_[0] // 2 + 1):
        for b_ in range(nn_[1]):
            for c in range(nn_[2]):
                p = Vector((gx[0][a], gx[1][b_], gx[2][c]))
                if p.z < rest['neck_01'][2] - .03: continue
                r = bv.find_nearest(p, .085)
                if r[0] is not None: DS[a, b_, c] = r[3] if (p - r[0]).dot(r[1]) > 0 or abs(p.x) > wide_ + .003 and r[3] > .004 else -r[3]
    mid = nn_[0] // 2 + 1; DS[mid:] = DS[:nn_[0] - mid][::-1]
    def ds(X, Y, Z):   # the distance from the skin of the head, looked up
        o = 0; q = [np.clip((np.broadcast_to(c, np.broadcast(X, Y, Z).shape) - lo[k]) / h, 0, nn_[k] - 1.001) for k, c in enumerate((X, Y, Z))]; i = [a.astype(int) for a in q]; u = [a - b for a, b in zip(q, i)]
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): o = o + DS[i[0] + a, i[1] + b, i[2] + c] * (u[0] if a else 1 - u[0]) * (u[1] if b else 1 - u[1]) * (u[2] if c else 1 - u[2])
        return o
    def prof(pts):   # inside of an outline seen from the side: y before and z above the eyes
        q = np.array(pts) + [E[1], E[2]]
        def go(X, Y, Z):
            Y, Z = (np.broadcast_to(c, np.broadcast(Y, Z).shape) for c in (Y, Z)); d = np.full(Y.shape, 9.); ins = np.zeros(Y.shape, bool)
            for a, b in zip(q, np.roll(q, -1, 0)): e = b - a; t = np.clip(((Y - a[0]) * e[0] + (Z - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(Y - a[0] - e[0] * t, Z - a[1] - e[1] * t)); cr = (a[1] > Z) != (b[1] > Z); ins ^= cr & (Y < (b[0] - a[0]) * (Z - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
            return np.where(ins, -d, d)
        return go
    earY = V[i][np.argsort(-ear)[:40]][:, 1].mean() - E[1]; earZ = V[i][np.argsort(-ear)[:40]][:, 2].mean() - E[2]; kind = f['hair']; hl = {'short': .069, 'thin': .086, 'long': .070, 'tail': .072}[kind]
    line = prof([(.08, hl + .004), (-.012, hl), (-.040, hl * .62), (earY + .030, .004), (earY + .024, earZ - .012), (earY + .008, earZ - .010), (earY + .004, earZ + .034), (earY - .026, earZ + .024), (earY - .034, earZ - .030), (earY - .05, earZ - .078), (-.40, earZ - .085), (-.40, .40), (.08, .40)])
    def hair(X, Y, Z):
        d = ds(X, Y, Z); z = Z - E[2]; an = np.arctan2(X, -(Y - E[1] + .09)); lock = .0022 * np.sin(an * 17 + z * 60) + .0016 * np.sin(an * 31 - z * 43 + 1.3); up_ = np.clip((z - .02) / .08, 0, 1); t = {'short': .007 + .016 * up_, 'thin': .004 + .004 * up_, 'long': .013 + .010 * up_, 'tail': .008 + .006 * up_}[kind]; m_ = line(X, Y, Z + 4. * X * X + .0025 * np.sin(X * 210) + .0015 * np.sin(X * 470 + 1)); o = np.maximum(d - (t + lock * (.4 if kind == 'thin' else 1.)) * (.12 + .88 * smooth(.002, -.030, m_)), np.maximum(m_, np.abs(X) - wide_ - .010))
        if kind == 'long':   # falls round the neck on the shoulders
            zz = np.clip((E[2] + .01 - Z) / .24, 0, 1); cy = E[1] - .098 - .018 * zz; rx_ = .080 + .012 * zz; ry_ = .082 + .008 * zz; q = np.hypot(X / rx_, (Y - cy) / ry_); shell = np.abs(q - 1) * .083 - .013 * (1 - .45 * zz) - lock * 1.4; front = (Y - cy) - .034 + .02 * zz; o = smin(.03, o, smax(.012, smax(.012, shell, front), np.maximum(Z - E[2] - .03, E[2] - .235 - .012 * np.sin(an * 9) - Z)))
        if kind == 'tail': a = np.array([0, back - .006, E[2] + .035]); o = smin(.014, o, bow([a, a + [0, -.030, -.012], a + [0, -.040, -.07], a + [0, -.030, -.15], a + [0, -.026, -.19]], [.016, .024, .026, .020, .006], (1.15, .8))(X, Y, Z) - lock)
        return o
    def shape(what, w, want, f_, lo_, hi_, h_=.0055, keep=None, loose=0.):
        P, N, F = field(lo_, hi_, h_, f_)
        if keep is not None: F = F[keep(P[F].mean(1))]
        if not len(F): print('nothing of', what); return
        i, q = np.unique(F, return_inverse=True); add(what, P[i], N[i], q.reshape(-1, 3), w(P[i]) if callable(w) else on(w, len(i)), want, loose(P[i]) if callable(loose) else loose)
    out_ = lambda d0: (lambda C: ds(C[:, 0], C[:, 1], C[:, 2]) > d0)
    def hw(P): w = on('head', len(P)); k = smooth(rest['neck_01'][2] + .03, rest['neck_01'][2] - .06, P[:, 2]) * .85; w[:, BI['head']] = 1 - k; w[:, BI['chest']] = k; return w
    shape(HAIR, hw, (1500, 420, 120, 32) if kind in ('long', 'tail') else (900, 260, 80, 24), hair, lo, hi, keep=out_(-.008), loose=(lambda P: smooth(E[2] - .02, E[2] - .2, P[:, 2]) * .6))
    base = .013; cl = prof([(.10, .046), (-.02, .046), (-.075, .034), (-.40, .012), (-.40, .4), (.10, .4)]); 
    def cap(X, Y, Z): d = ds(X, Y, Z); fr_ = np.clip((Y - E[1] + .10) / .10, 0, 1) * np.clip((Z - E[2] - .05) / .05, 0, 1); return smax(.003, d - base - .009 * fr_, cl(X, Y, Z))
    def plate(what, G1, G2, want, uv=None):   # two sheets with a rim between them
        a, b = G1.shape[:2]; q = np.arange(a * b).reshape(a, b); Fq = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); A, B_ = G1.reshape(-1, 3), G2.reshape(-1, 3); N1 = vn(A, Fq); m = a * b; sg = 1 if np.einsum('ij,ij->i', N1, A - B_).mean() > 0 else -1; edge = np.concatenate([q[0, :], q[1:, -1], q[-1, -2::-1], q[-2:0:-1, 0]]); e2 = np.roll(edge, -1); R1 = np.concatenate([np.stack([edge, e2, e2 + m], 1), np.stack([edge, e2 + m, edge + m], 1)]); F3 = tri(Fq); mid_ = (A + B_).mean(0) / 2; cr = np.cross(np.concatenate([A, B_])[R1[:, 1]] - np.concatenate([A, B_])[R1[:, 0]], np.concatenate([A, B_])[R1[:, 2]] - np.concatenate([A, B_])[R1[:, 0]]); R1 = R1[:, ::-1] if np.einsum('ij,ij->i', cr, np.concatenate([A, B_])[R1].mean(1) - mid_).mean() < 0 else R1; add(what, np.concatenate([A, B_]), np.concatenate([N1 * sg, -N1 * sg]), np.concatenate([F3[:, ::sg], (F3 + m)[:, ::-sg], R1]), on('head', 2 * m), want)
    ph = np.linspace(-1.12, 1.12, 13); pc = np.array([0, E[1] - .080]); zc_ = E[2] + .047; rr = []
    for a in ph:
        q = np.linspace(.03, .16, 120); d = ds(pc[0] + np.sin(a) * q, pc[1] + np.cos(a) * q, np.full(120, zc_)); rr.append(q[np.argmin(np.abs(d - base + .003))])
    rr = np.array(rr); k_ = np.linspace(0, 1, 5); rad = rr[:, None] + (.070 * np.cos(ph * 1.28).clip(0) ** .55)[:, None] * k_ + .001 * k_; PX = np.sin(ph)[:, None] * rad; PY = pc[1] + np.cos(ph)[:, None] * rad; PZ = zc_ - .20 * (rad - rr[:, None]) - 2.4 * PX ** 2 * (.35 + .65 * k_) + .006; G1 = np.stack([PX, PY, PZ + .002], -1); plate(CAP, G1, G1 - [0, 0, .004], (160, 90, 36, 12))
    shape(CAP, 'head', (460, 150, 50, 16), cap, lo, hi + [0, .02, 0], .0050, keep=out_(-.002)); bl = prof([(.10, .030), (-.03, .028), (-.40, -.022), (-.40, .4), (.10, .4)])
    def beanie(X, Y, Z): d = ds(X, Y, Z); z = Z - E[2] - .030 - .055 * np.clip((Y - E[1]) / .15, -1, 0) * .9; top_ = np.clip((Z - crown + .05) / .05, 0, 1); rib = .0009 * np.sin(np.arctan2(X, Y - E[1] + .09) * 60); return smax(.006, d - base - .002 - .006 * smooth(.050, .044, z) - .016 * top_ ** 2 - rib, bl(X, Y, Z))
    shape(BEANIE, 'head', (700, 200, 70, 20), beanie, lo, hi, .005, keep=out_(-.002)); shape(BEANIE, 'head', (90, 40, 16, 0), egg((0, back + .085, crown + base + .034), (.022, .022, .021)), (-.03, back + .05, crown + base), (.03, back + .12, crown + base + .07), .006)
    bend_ = lambda x: E[1] + .024 - 3.4 * x * x
    for sx in (-1, 1):   # sunglasses: two lenses, a bridge, the arms to the ears
        a_ = np.linspace(0, 2 * np.pi, 17); rg = np.linspace(.001, 1, 4); sg = lambda q, e: np.sign(q) * np.abs(q) ** e; x = sx * eye[0] * 1.03 + (.0265 * sg(np.cos(a_), .72))[:, None] * rg; z = E[2] - .002 + (.0195 * sg(np.sin(a_), .80))[:, None] * rg + .05 * (np.abs(x) - eye[0]); G1 = np.stack([x, bend_(x), z], -1); plate(GLASS, G1, G1 - [0, .0028, 0], (150, 60, 20, 0)); xo = sx * (eye[0] * 1.03 + .026); hx_ = sx * (wide_ + .004); q = np.array([[xo, bend_(xo) - .001, E[2] + .010], [hx_, E[1] - .035, E[2] + .010], [hx_, E[1] + earY + .012, E[2] + .006]]); G1 = np.stack([q + [0, 0, .003], q - [0, 0, .003]], 1); plate(GLASS, G1 + [sx * .0012, 0, 0], G1 - [sx * .0012, 0, 0], (16, 12, 0, 0))
    x = np.linspace(-.008, .008, 5); G1 = np.stack([np.stack([x, bend_(x) + .001, np.full(5, E[2] + .006 + q)], 1) for q in (.0028, -.0018)], 1); plate(GLASS, G1, G1 - [0, .003, 0], (24, 12, 0, 0))
    # --- collar and hood
    nk = rest['neck_01']; cy = V[i][np.abs(V[i][:, 2] - nk[2] - .02) < .012]; ny, nr, nq = (cy[:, 1].max() + cy[:, 1].min()) / 2, np.ptp(cy[:, 0]) / 2, np.ptp(cy[:, 1]) / 2
    if long_:
        hgt = .040 if jk else .026
        def collar(X, Y, Z): z = Z - nk[2] - .004 - .32 * (ny - Y); q = np.hypot(X / (nr + .014 + .10 * np.maximum(-z, 0)), (Y - ny) / (nq + .014 - .25 * np.maximum(-z - .01, 0))); d = np.abs(q - 1) * (nr + .012) - .0045; o = smax(.004, d, np.abs(z) - hgt); return smax(.004, o, .010 - np.hypot(X * 1.6, np.maximum(0, .04 - z) * .35) * 1. - 9. * (Y < ny))
        shape(TOP, lambda P: (lambda w: w)(np.eye(18)[BI['chest']] * .75 + np.eye(18)[BI['head']] * .25 + np.zeros((len(P), 18))), (420, 120, 40, 0), collar, (-.13, ny - .13, nk[2] - .09), (.13, ny + .14, nk[2] + .10), .0050)
    if jk and kind != 'long':
        yb = Tg[0][(np.abs(Tg[0][:, 0]) < .04) & (np.abs(Tg[0][:, 2] - nk[2] + .07) < .03)][:, 1].min(); hood = lambda X, Y, Z: smin(.03, egg((0, yb + .006, nk[2] - .055), (.105, .034, .075))(X, Y, Z), bow([(-.10, yb + .055, nk[2] - .012), (-.06, yb + .012, nk[2] + .012), (0, yb - .002, nk[2] + .016), (.06, yb + .012, nk[2] + .012), (.10, yb + .055, nk[2] - .012)], [.012, .021, .024, .021, .012], (1., 1.), .02)(X, Y, Z)) + .002 * np.sin(X * 70) * np.sin(Z * 55); shape(TOP, 'chest', (420, 130, 40, 0), hood, (-.15, yb - .07, nk[2] - .15), (.15, yb + .11, nk[2] + .06), .007)
    # --- shoes
    for s in 'lr':
        a, b = rest[f'foot_{s}'], rest[f'ball_{s}']; d = norm((b - a) * [1, 1, 0]); r_ = np.array([d[1], -d[0], 0]); fv = V[ids][np.isin(lab[ids], [f'foot_{s}', f'ball_{s}'])]; l = (fv - a) @ d; back_, toe = l.min(), l.max(); c0 = a * [1, 1, 0]; w0 = np.ptp((fv - a) @ r_) / 2 / .048; at_ = lambda t, z, x=0.: c0 + d * t + r_ * x + [0, 0, z]
        up_ = bow([at_(back_ + .030, .050), at_(back_ + .075, .066), at_(toe * .45, .056), at_(toe * .72, .042), at_(toe - .032, .036)], [.033 * w0, .037 * w0, .041 * w0, .041 * w0, .030 * w0], (1.06, .86), .02, r_); an_ = rod(at_(.004, .06), at_(.0, a[2] + .018), .043 * w0, .041 * w0)
        def shoe(X, Y, Z): o = smin(.030, up_(X, Y, Z), an_(X, Y, Z)); return smax(.004, o, .016 - Z)
        def sole(X, Y, Z): t = (X - c0[0]) * d[0] + (Y - c0[1]) * d[1]; x = (X - c0[0]) * r_[0] + (Y - c0[1]) * r_[1]; m_ = (back_ + toe) / 2; hw_ = (.041 + .007 * np.sin(np.clip((t - back_) / (toe - back_), 0, 1) * 3.1 - .55)) * w0; q = np.hypot(np.maximum(np.abs(t - m_) - (toe - back_) / 2 + hw_ - .006, 0), x) - hw_ - .004; return smax(.004, q, np.abs(Z - .012 - .06 * np.maximum(t - toe * .7, 0)) - .0125)
        lo_, hi_ = np.minimum(at_(back_ - .02, -.01), at_(toe + .03, -.01)) - [.07, .02, 0], np.maximum(at_(back_ - .02, 0), at_(toe + .03, 0)) + [.07, .02, a[2] + .035]; shape(SHOE, f'foot_{s}', (300, 100, 36, 12), shoe, lo_, hi_, .0065, keep=lambda C: C[:, 2] < a[2] + .014); shape(SOLE, f'foot_{s}', (150, 60, 0, 0), sole, lo_, hi_, .0065)
    # --- what some hold in their right hand
    hd, pn = hands['r']; sd = np.cross(hd, pn); gp = rest['hand_r'] + hd * .085 + pn * .030; R_ = np.stack([sd, hd, pn], 1); shape(PHONE, 'hand_r', (60, 24, 12, 0), brick(gp + hd * .045 + pn * .008, (.037, .076, .0045), .003, R_), gp - .14, gp + .14, .0042)
    bell = gp + sd * 0 + hd * .0; dn = -sd; bc = bell + dn * .055; shape(BELL, 'hand_r', (200, 70, 24, 0), lambda X, Y, Z: (lambda t, r: np.maximum(np.abs(r - .018 - .28 * np.clip(t, 0, .09)) - .0025, np.maximum(-t, t - .085)))((X - bc[0]) * dn[0] + (Y - bc[1]) * dn[1] + (Z - bc[2]) * dn[2], np.sqrt(np.maximum((X - bc[0]) ** 2 + (Y - bc[1]) ** 2 + (Z - bc[2]) ** 2 - ((X - bc[0]) * dn[0] + (Y - bc[1]) * dn[1] + (Z - bc[2]) * dn[2]) ** 2, 0))), bc - .13, bc + .13, .005)
    pole0, pole1 = gp + sd * -.14, gp + sd * .86; shape(POLE, 'hand_r', (40, 24, 12, 0), rod(pole0, pole1, .0075), np.minimum(pole0, pole1) - .02, np.maximum(pole0, pole1) + .02, .0075); nu, nv = 12, 8; gu, gv = np.meshgrid(np.arange(nu + 1) / nu, np.arange(nv + 1) / nv, indexing='ij'); Pf = pole1 - sd * (.02 + .46 * gv.ravel()[:, None]) + hd * (.70 * gu.ravel()[:, None]); q = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1); Fq = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); Ff = tri(Fq); m_ = len(Pf); add(FLAG, np.concatenate([Pf, Pf]), np.concatenate([np.tile(pn, (m_, 1)), np.tile(-pn, (m_, 1))]), np.concatenate([Ff, Ff[:, ::-1] + m_]), on('hand_r', 2 * m_), (400, 400, 100, 0), 0., np.tile(np.stack([gu.ravel(), gv.ravel()], 1), (2, 1))); print(n, 'shapes', round(time.time() - t0, 1))
    if np.einsum('ij,ij->i', np.cross(Pf[Ff[:, 1]] - Pf[Ff[:, 0]], Pf[Ff[:, 2]] - Pf[Ff[:, 0]]), np.tile(pn, (len(Ff), 1))).mean() < 0: PARTS[-1][3] = PARTS[-1][3][:, ::-1]
    # --- light that reaches each corner
    solid = [p for p in PARTS if p[0] in (SKIN, TOP, LOW, SHOE, HAIR)]; o = np.cumsum([0] + [len(p[1]) for p in solid]); tree = BVHTree.FromPolygons([Vector(a) for p in solid for a in p[1]], [tuple(int(x) + int(a) for x in t) for p, a in zip(solid, o) for t in p[3]]); dirs = norm(np.random.default_rng(3).normal(size=(14, 3)))
    def light(P, N):
        r = np.empty(len(P))
        for i, (a, m) in enumerate(zip(P + N * .005, N)):
            A = Vector(a); hit = 0.
            for q in dirs + m * 1.02:
                t = tree.ray_cast(A, Vector(q), .30)
                if t[3] is not None: hit += 1 - .8 * t[3] / .30
            r[i] = 1 - hit / 14
        return np.clip(r * 1.12, .08, 1)
    # --- grades
    def thin(P, F, want, keep_rim=False):
        if want >= len(F): return P, F, np.arange(len(P))
        m = bpy.data.meshes.new('t'); m.from_pydata(P.tolist(), [], F.tolist()); o = bpy.data.objects.new('t', m); link(o); q = o.modifiers.new('d', 'DECIMATE'); q.ratio = want / len(F); q.use_collapse_triangulate = True
        if keep_rim: e_ = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); ue, cn = np.unique(e_, axis=0, return_counts=True); rm = np.zeros(len(P), bool); rm[ue[cn == 1].ravel()] = True; vg = o.vertex_groups.new(name='in'); vg.add(np.nonzero(~rm)[0].tolist(), 1., 'REPLACE'); q.vertex_group = 'in'; q.vertex_group_factor = 1.
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; A = np.empty(len(e.vertices) * 3, 'f4'); e.vertices.foreach_get('co', A); A = A.reshape(-1, 3).astype(float); T_ = np.array([t.vertices[:] for t in e.polygons if len(t.vertices) == 3]).reshape(-1, 3); bpy.data.objects.remove(o); kd = KDTree(len(P)); [kd.insert(a, i) for i, a in enumerate(P)]; kd.balance(); return A, T_, np.array([kd.find(a)[1] for a in A])
    lods, blob = [], b''; prev = [None] * len(PARTS); show = None
    for L in range(4):
        CP, CN, CW, CA, CU, CI = [], [], [], [], [], []; at = 0
        for k, (what, P, N, F, w, loose, want, uv) in enumerate(PARTS):
            if want[L] < 4: continue
            A, T_, j = thin(P, F, want[L], L < 2 and what in (TOP, LOW) and want[0] > 1000 and want[0] < 9000); ao = light(A, N[j]) if L < 2 else prev[k][1][prev[k][2](A)]
            if L < 2: kd = KDTree(len(A)); [kd.insert(a, i) for i, a in enumerate(A)]; kd.balance(); prev[k] = (A, ao, (lambda kd: lambda Q: np.array([kd.find(a)[1] for a in Q]))(kd))
            w_ = w[j].copy(); w_[w_ < .04] = 0; w_ /= w_.sum(1, keepdims=True); wh = np.full(len(A), what)
            if what == TOP: wh = np.where(np.isin(w_.argmax(1), limb_), SLEEVE, TOP)
            U = uv[j] if uv is not None else np.stack([A[:, 0], A[:, 2] - E[2]], 1); CP.append(A); CN.append(N[j]); CW.append(w_); eg = np.round(np.clip(-line(A[:, 0], A[:, 1], A[:, 2] + 4. * A[:, 0] ** 2) / .022, 0, 1) * 255).astype(int) if what == HAIR else 0 * wh; CA.append(np.stack([wh, np.round(ao * 255), np.round(loose[j] * 255), eg], 1)); CU.append(U); CI.append(T_ + at); at += len(A)
        P, N, w, A, U, I = (np.concatenate(q) for q in (CP, CN, CW, CA, CU, CI)); bn = np.argsort(-w, 1)[:, :4]; wt_ = np.take_along_axis(w, bn, 1); wt_ = np.round(wt_ / wt_.sum(1, keepdims=True) * 255); wt_[:, 0] += 255 - wt_.sum(1); bn = np.where(wt_ > 0, bn, 0); N = norm(np.nan_to_num(N)); N[np.linalg.norm(N, axis=1) < .5] = [0, 0, 1]; g_ = N / np.abs(N).sum(1, keepdims=True); oc = np.where(N[:, 2:] < 0, (1 - np.abs(g_[:, 1::-1])) * np.where(g_[:, :2] >= 0, 1, -1), g_[:, :2]); d = np.zeros(len(P), [('p', '<f4', 3), ('n', '<i2', 2), ('b', 'u1', 4), ('w', 'u1', 4), ('a', 'u1', 4), ('uv', '<f4', 2)]); d['p'] = P; d['n'] = np.round(oc * 32767); d['b'] = bn; d['w'] = wt_; d['a'] = A; d['uv'] = U; vv = len(blob); blob += d.tobytes(); lods.append(dict(v=vv, nv=len(P), i=len(blob), ni=int(I.size))); blob += I.astype('<u4').tobytes()
        if L == 0: show = (P, I, A[:, 0])
        if L == 1: show1 = (P, I, A[:, 0])
    r5 = lambda a: np.round(np.asarray(a, float), 5).tolist(); hinge = lambda a, b, c, d_: r5(norm(np.cross(b - a, c - a)) if np.linalg.norm(np.cross(b - a, c - a)) > .004 else d_); q = {k: rest[k] for k in rest}
    json.dump(dict(lods=lods, joints=[r5(jt[k]) for k in BONES], hinge=[hinge(q[f'upperarm_{s}'], q[f'lowerarm_{s}'], q[f'hand_{s}'], np.array([0, 0, 1.])) for s in 'lr'] + [hinge(q[f'thigh_{s}'], q[f'calf_{s}'], q[f'foot_{s}'], np.array([-1., 0, 0])) for s in 'lr'], hand=[r5(x) for s in 'lr' for x in hands[s]], eye=r5(eye), mouth=r5(mouth), crown=float(crown), waist=float(waist), hem=float(waist - hem), sex=f['sex'], top=f['top'], low=f['low'], hair=kind), open(f'{B}/{n}.json', 'w')); open(f'{B}/{n}.bin', 'wb').write(blob); print(n, 'grades', [(l['nv'], l['ni'] // 3) for l in lods], 'height', round(crown, 3), 'eye', r5(eye), 'mouth', r5(mouth), 'hinge', json.load(open(f'{B}/{n}.json'))['hinge'], round(time.time() - t0, 1), 's')
    # --- a look at it
    sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True; sc.display.shading.color_type = 'MATERIAL'; sc.render.resolution_x = 560; sc.render.resolution_y = 900; COL = {SKIN: (.72, .47, .35), HAIR: (.12, .07, .04), TOP: (.65, .15, .1), SLEEVE: (.65, .15, .1), LOW: (.12, .18, .32), SHOE: (.3, .3, .3), SOLE: (.8, .8, .8), CAP: (.1, .4, .2), EYE: (.9, .9, .9), GLASS: (.02, .02, .02), BEANIE: (.6, .5, .1), PHONE: (.05, .05, .05), BELL: (.7, .6, .2), FLAG: (.8, .7, .1), POLE: (.5, .4, .3)}; hide = {CAP, BEANIE, PHONE, BELL, FLAG, POLE, GLASS} if n % 2 == 0 else {BEANIE, PHONE, FLAG, POLE}
    ms = {}
    for k, c in COL.items(): ms[k] = bpy.data.materials.new(str(k)); ms[k].diffuse_color = (*c, 1)
    for x, (P, I, A) in ((0, show), (1.1, show1)):
        o = obj('all', P + [x * 0, 0, 0], I[~np.isin(A[I[:, 0]], list(hide))]); [o.data.materials.append(ms[k]) for k in COL]; ks = list(COL); [setattr(p, 'material_index', ks.index(int(A[p.vertices[0]]))) for p in o.data.polygons]; [setattr(p, 'use_smooth', True) for p in o.data.polygons]; o.name = f'g{x}'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); sc.camera = cam
    for i, (g0, e, t, ln_) in enumerate(((0, (1.2, 3.4, 1.35), (0, 0, .88), 60), (0, (-2.6, -2.4, 1.5), (0, 0, .88), 60), (0, (.33, .95, E[2] + .05), (0, .03, E[2] - .02), 75), (1.1, (1.2, 3.4, 1.35), (0, 0, .88), 60))):
        for o in bpy.data.objects:
            if o.type == 'MESH': o.hide_render = o.name != f'g{g0}'
        cam.location = e; cam.data.lens = ln_; cam.rotation_euler = (Vector(t) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{B}/p{n}_{i}.png'; bpy.ops.render.render(write_still=True)
for n in map(int, ARG.split(',')): person(n)
