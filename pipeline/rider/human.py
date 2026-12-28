"""The rider's body and clothes. The MakeHuman base mesh (CC0, from the MPFB extension) gets the build of a trained man, sits down on the bike in the attack position, and Blender lets the
clothes fall on it: they are sewn wider than the body in its resting pose, so arms, hips and knees that bend make real folds. -> build/rider/human.npz
    Blender -b --factory-startup --python pipeline/rider/human.py"""
import bpy, json, os, gzip, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import *
D = os.path.expanduser('~/Library/Application Support/Blender/5.2/extensions/user_default/mpfb/data'); OUT = f'{HERE}/../../build/rider'; os.makedirs(OUT, exist_ok=True)
v, g, G = [], '', {}
for l in open(D + '/3dobjs/base.obj'):
    s = l.split()
    if not s: continue
    if s[0] == 'v': v.append([float(q) for q in s[1:4]])
    if s[0] == 'g': g = s[1]
    if s[0] == 'f': G.setdefault(g, []).append([int(t.split('/')[0]) - 1 for t in s[1:]])
v = np.array(v)
def target(p, w):
    for l in gzip.open(f'{D}/targets/macrodetails/{p}.target.gz', 'rt'):
        s = l.split()
        if len(s) == 4 and s[0][0] != '#': v[int(s[0])] += np.array([float(q) for q in s[1:]]) * w
target('universal-male-young-averagemuscle-averageweight', .55); target('universal-male-young-maxmuscle-averageweight', .45); target('caucasian-male-young', 1.)
V = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1) * .1; r = json.load(open(D + '/rigs/standard/rig.game_engine.json')); wj = json.load(open(D + '/rigs/standard/weights.game_engine.json'))['weights']
J = lambda k, e='head': V[np.unique(np.concatenate(G[r[k][e]['cube_name']]))].mean(0)
# --- frames of the bones at rest and on the bike --------------------------------------------------------------------------------------
rest = {'pelvis': J('pelvis'), 'spine_01': J('spine_01'), 'spine_02': J('spine_02'), 'spine_03': J('spine_03'), 'neck_01': J('neck_01'), 'head': J('head')}
for s in 'lr':
    for k in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball'): rest[f'{k}_{s}'] = J(f'{k}_{s}')
    for k in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        for i in (1, 2, 3): rest[f'{k}_0{i}_{s}'] = J(f'{k}_0{i}_{s}')
        rest[f'{k}_tip_{s}'] = J(f'{k}_03_{s}', 'tail')
A, B = {}, {}   # name -> (axes, place): at rest, on the bike
def body(P, o, pose):   # the trunk: turns about X, one after the other
    p = P['pelvis'] if pose is None else pose['hip']; last = None
    for k in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'):
        if last: p = o[last][1] + o[last][0] @ (P[k] - P[last])
        o[k] = (rx(-(0 if pose is None else pose[k])), p); last = k
body(rest, A, None); body(rest, B, POSE); print('head', np.round(B['head'][1], 3), 'shoulders', np.round(B['spine_03'][1] + B['spine_03'][0] @ (rest['upperarm_l'] - rest['spine_03']), 3))
for s in 'lr':
    sx = -1 if s == 'l' else 1; k = lambda n: f'{n}_{s}'; R3, p3 = B['spine_03']; cl = p3 + R3 @ (rest[k('clavicle')] - rest['spine_03']); d = rest[k('upperarm')] - rest[k('clavicle')]; Rc = R3 @ rz(-sx * POSE['shrug'] * -1) @ ry(-sx * POSE['lift']); sh = cl + Rc @ d
    A[k('clavicle')] = (np.eye(3), rest[k('clavicle')]); B[k('clavicle')] = (Rc, cl)
    # the hand lies on the grip
    hd = norm(rest[k('middle_01')] - rest[k('hand')]); lat = norm(rest[k('index_01')] - rest[k('pinky_01')]); up = norm(np.cross(hd, lat) * sx); lat = np.cross(up, hd) * sx; A[k('hand')] = (np.stack([lat * -sx, hd, np.cross(lat * -sx, hd)], 1), rest[k('hand')]); Hh = hand_axes(s); wr = GRIP[s] - Hh[:, 1] * .072 + Hh[:, 2] * .031; B[k('hand')] = (Hh, wr)
    a, b = np.linalg.norm(rest[k('lowerarm')] - rest[k('upperarm')]), np.linalg.norm(rest[k('hand')] - rest[k('lowerarm')]); el = two(sh, wr, a, b, np.array([sx * 1., -.18, .10])); print(s, 'arm', round(a, 3), round(b, 3), 'reach', round(np.linalg.norm(wr - sh), 3), 'elbow', np.round(el, 3))
    A[k('upperarm')] = limb(rest[k('upperarm')], rest[k('lowerarm')], rest[k('hand')]); A[k('lowerarm')] = limb2(rest[k('upperarm')], rest[k('lowerarm')], rest[k('hand')]); B[k('upperarm')] = limb(sh, el, wr); B[k('lowerarm')] = limb2(sh, el, wr)
    # the fingers close round it
    Q = B[k('hand')][0] @ A[k('hand')][0].T
    for f, c in (('index', (58, 62, 40)), ('middle', (62, 66, 45)), ('ring', (64, 66, 45)), ('pinky', (62, 66, 45)), ('thumb', (0, 0, 0))):
        p = wr + Q @ (rest[f'{f}_01_{s}'] - rest[k('hand')]); t = 0; ax = Hh[:, 0]
        if f == 'thumb': th = norm(np.array([-sx * .55, .55, -.62]))
        for i in (1, 2, 3):
            n = f'{f}_0{i}_{s}'; nx = f'{f}_0{i+1}_{s}' if i < 3 else f'{f}_tip_{s}'; t += np.radians(c[i - 1]); Rf = about(ax, -t) @ Q
            if f == 'thumb': u0 = norm(Q @ (rest[nx] - rest[n])); Rf = align(u0, norm(th + np.array([0, .0 - .35 * i, -.10 * i]))) @ Q
            A[n] = (np.eye(3), rest[n]); B[n] = (Rf, p); p = p + Rf @ (rest[nx] - rest[n])
    hip = B['pelvis'][1] + B['pelvis'][0] @ (rest[k('thigh')] - rest['pelvis']); F = foot_axes(s); ank = PEDAL[s] + [0, 0, .030] - F @ (rest[k('ball')] - rest[k('foot')] + [0, 0, -.012]); a, b = np.linalg.norm(rest[k('calf')] - rest[k('thigh')]), np.linalg.norm(rest[k('foot')] - rest[k('calf')]); kn = two(hip, ank, a, b, np.array([sx * .42, 1., .25])); print(s, 'leg', round(a, 3), round(b, 3), 'reach', round(np.linalg.norm(ank - hip), 3), 'knee', np.round(kn, 3), 'ankle', np.round(ank, 3))
    A[k('foot')] = (np.eye(3), rest[k('foot')]); B[k('foot')] = (F, ank); A[k('ball')] = (np.eye(3), rest[k('ball')]); B[k('ball')] = (F, ank + F @ (rest[k('ball')] - rest[k('foot')])); A[k('thigh')] = limb(rest[k('thigh')], rest[k('calf')], rest[k('foot')], (1, 0, 0)); A[k('calf')] = limb2(rest[k('thigh')], rest[k('calf')], rest[k('foot')], (1, 0, 0)); B[k('thigh')] = limb(hip, kn, ank); B[k('calf')] = limb2(hip, kn, ank)
    for n in (k('thigh'), k('calf')): R_, t_ = B[n]; B[n] = (R_ * np.array([-1., 1, -1]) if R_[0, 0] < 0 else R_, t_)   # the hinge of the knee points to the right, as at rest; else the whole leg is wrung round
names = [k for k in wj if wj[k] and k in B]; WT = np.zeros((len(V), len(names)), 'f4')
for i, k in enumerate(names): q = np.array(wj[k]); WT[q[:, 0].astype(int), i] = q[:, 1]
print('without weight', int((WT.sum(1) < .01).sum()), 'of the tights', int((WT[np.unique(np.concatenate(G['helper-tights']))].sum(1) < .01).sum()))
def pose(P, w):
    o = np.zeros_like(P); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    for i, k in enumerate(names): R = B[k][0] @ A[k][0].T; o += w[:, i:i+1] * ((P - A[k][1]) @ R.T + B[k][1])
    return o
# pads under the cloth: the knees and shins, the outside of the elbows
V0 = V.copy()
for s in 'lr':
    kn, sh_ = rest[f'calf_{s}'], rest[f'foot_{s}']; d = V - kn; t = np.clip(-d[:, 2] / .30, 0, 1); on_leg = np.abs(V[:, 0] - kn[0]) < .10; front = np.clip((V[:, 1] - (kn[1] + (sh_[1] - kn[1]) * t) + .01) / .05, 0, 1); V[:, 1] += on_leg * front * (.017 * np.exp(-(d[:, 2] / .075) ** 4) + .008 * np.exp(-((d[:, 2] + .15) / .10) ** 4))
SK = pose(V, WT)
# --- cloth: cut out of the "tights" of the base mesh, or of the skin
def sub(F, P, w, n):
    """The faces F as a mesh of their own, every quad cut in four n times; places and weights are carried along."""
    ids, inv = np.unique(np.concatenate(F), return_inverse=True); F = inv.reshape(-1, 4); P = P[ids]; w = w[ids]
    for _ in range(n):
        e = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2); e.sort(1); u, i = np.unique(e, axis=0, return_inverse=True); i = i.reshape(-1, 4) + len(P); c = np.arange(len(F)) + len(P) + len(u); F2 = np.concatenate([np.stack([F[:, k], i[:, k], c, i[:, (k + 3) % 4]], 1) for k in range(4)]); mids = [(q[u[:, 0]] + q[u[:, 1]]) / 2 for q in (P, w)]; cen = [q[F].mean(1) for q in (P, w)]; P = np.concatenate([P, mids[0], cen[0]]); w = np.concatenate([w, mids[1], cen[1]]); F = F2
        nb = np.zeros_like(P); ct = np.zeros(len(P)); ee = np.concatenate([np.stack([F[:, k], F[:, (k+1) % 4]], 1) for k in range(4)]); np.add.at(nb, ee[:, 0], P[ee[:, 1]]); np.add.at(nb, ee[:, 1], P[ee[:, 0]]); np.add.at(ct, ee[:, 0], 1); np.add.at(ct, ee[:, 1], 1); eb = ee.copy(); eb.sort(1); ue, cn = np.unique(eb, axis=0, return_counts=True); rim = np.zeros(len(P), bool); rim[ue[cn == 1].ravel()] = True; nb = nb / ct[:, None]; P = np.where(rim[:, None], P, P * .5 + nb * .5)
    return P, w, F
def normals(P, F): n = np.zeros_like(P); c = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]); [np.add.at(n, F[:, k], c) for k in range(4)]; return norm(n)
T = np.array(G['helper-tights']); cen = V[T].mean(1); lab = np.array([names[i] for i in WT[T].mean(1).argmax(1)]); print({k: int((lab == k).sum()) for k in names if (lab == k).any()})
arm = np.array([k.startswith(('upperarm', 'lowerarm', 'clavicle', 'hand')) for k in lab]); waist = rest['spine_01'][2]
hand = np.array([k.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for k in lab]); foot = np.array([k.startswith(('foot', 'ball')) for k in lab])
top = (cen[:, 2] > waist - .085) & ~hand & (cen[:, 2] < rest['neck_01'][2] + .015) | arm & ~hand; low = (cen[:, 2] < waist + .035) & ~arm & ~foot & ~hand
def mesh(name, P, F): m = bpy.data.meshes.new(name); m.from_pydata(P.tolist(), [], F.tolist()); m.update(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
bpy.ops.wm.read_factory_settings(use_empty=True); SKF = [f for f in G['body']]; skin = mesh('skin', SK, np.array([f if len(f) == 4 else f + f[-1:] for f in SKF])[:, :4] if False else np.zeros((0, 4), int)) if False else None
m = bpy.data.meshes.new('skin'); ids, inv = np.unique(np.concatenate(SKF), return_inverse=True); at = np.cumsum([0] + [len(f) for f in SKF]); m.from_pydata(SK[ids].tolist(), [], [inv[a:b].tolist() for a, b in zip(at[:-1], at[1:])]); skin = bpy.data.objects.new('skin', m); bpy.context.scene.collection.objects.link(skin); c = skin.modifiers.new('c', 'COLLISION'); skin.collision.thickness_outer = .004; skin.collision.cloth_friction = 12
out = {}
def even(P, F, lo, hi):
    """The cloth was cut along the faces of the body: its lower and upper edge are drawn to one height."""
    ee = np.concatenate([np.stack([F[:, k], F[:, (k+1) % 4]], 1) for k in range(4)]); ee.sort(1); ue, cn = np.unique(ee, axis=0, return_counts=True); rim = np.unique(ue[cn == 1]); P = P.copy(); core = np.abs(P[rim, 0]) < .24
    for z, w in ((lo, .10), (hi, .10)):
        if z is None: continue
        i = rim[core & (np.abs(P[rim, 2] - z) < w)]; d = np.zeros(len(P)); d[i] = z - P[i, 2]; nb = np.zeros(len(P)); ct = np.maximum(np.bincount(ue.ravel(), minlength=len(P)), 1)
        for _ in range(14): nb[:] = 0; np.add.at(nb, ue[:, 0], d[ue[:, 1]]); np.add.at(nb, ue[:, 1], d[ue[:, 0]]); q = nb / ct; q[i] = z - P[i, 2]; d = q
        P[:, 2] += d
    return P
SUB = int(os.environ.get('SUB', 2)); FR = int(os.environ.get('FR', 45)); E_ = lambda k, d: float(os.environ.get(k, d))
def garment(name, sel, wide, ease, pins, bend, lines, frames=FR):
    """`wide`: how far it stands off the skin at rest, `ease`: how much longer the cloth is than it need be."""
    P, w, F = sub(T[sel].tolist(), V, WT, SUB); P = even(P, F, *lines); n = normals(P, F); lb = np.array(names)[w.argmax(1)]; off = wide(P, lb)[:, None]; LV = [len(sub(T[sel].tolist(), V, WT, k)[0]) for k in range(SUB + 1)]; FL = [sub(T[sel].tolist(), V, WT, k)[2] for k in range(SUB + 1)]; R0 = P + n * off; S0 = pose(P + n * np.minimum(off, .010), w); o = mesh(name, S0, F); o.shape_key_add(name='now'); k = o.shape_key_add(name='cut'); c = R0.mean(0); k.data.foreach_set('co', (R0 * [1., 1., 1.] + 0).astype('f4').ravel()); k.value = 0.
    pg = o.vertex_groups.new(name='pin'); pin = pins(P, lb); [pg.add([int(i)], float(pin[i]), 'REPLACE') for i in np.nonzero(pin > .01)[0]]
    cl = o.modifiers.new('cloth', 'CLOTH'); q = cl.settings; q.quality = 9; q.mass = .20; q.tension_stiffness = 18; q.compression_stiffness = 9; q.shear_stiffness = 4; q.bending_stiffness = bend; q.tension_damping = 8; q.compression_damping = 8; q.shear_damping = 5; q.air_damping = 1.5; q.shrink_min = -ease; q.shrink_max = -ease; q.vertex_group_mass = 'pin'; q.pin_stiffness = 1.; q.rest_shape_key = k; q.effector_weights.gravity = E_('GRAV', 1.); cl.collision_settings.distance_min = .003; cl.collision_settings.collision_quality = 3; cl.collision_settings.use_self_collision = True; cl.collision_settings.self_distance_min = .003; cl.point_cache.frame_end = frames
    for f in range(1, frames + 1): bpy.context.scene.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); d = np.empty(len(P) * 3, 'f4'); e.data.vertices.foreach_get('co', d); d = d.reshape(-1, 3); print(name, len(P), 'moved', round(float(np.linalg.norm(d - S0, axis=1).mean()), 4), 'most', round(float(np.linalg.norm(d - S0, axis=1).max()), 3)); out[name] = (d, P, w, F, LV, FL); o.hide_render = False; o.modifiers.remove(cl); o.shape_key_clear(); o.data.vertices.foreach_set('co', d.ravel()); o.data.update()
    return o
is_ = lambda lb, *k: np.array([q.startswith(k) for q in lb])
wr_ = lambda P: np.minimum(np.linalg.norm(P - rest['hand_l'], axis=1), np.linalg.norm(P - rest['hand_r'], axis=1)); an_ = lambda P: np.minimum(np.linalg.norm(P - rest['foot_l'], axis=1), np.linalg.norm(P - rest['foot_r'], axis=1))
jw = lambda P, lb: np.where(is_(lb, 'lowerarm', 'upperarm'), .011 + .036 * np.clip((wr_(P) - .03) / .16, 0, 1), .046 + .022 * np.clip((waist + .10 - P[:, 2]) / .2, 0, 1) - .028 * np.clip((P[:, 2] - rest['neck_01'][2] + .06) / .06, 0, 1))
pj = lambda P, lb: np.maximum((wr_(P) < .045) * 1., np.maximum(np.clip((P[:, 2] - rest['neck_01'][2] + .012) / .02, 0, 1) * (np.abs(P[:, 0]) < .1), .0 * P[:, 0]))
pw = lambda P, lb: np.where(is_(lb, 'pelvis', 'spine'), .026, .033) + .008 * np.exp(-((P[:, 2] - rest['calf_l'][2]) / .10) ** 2)
pp = lambda P, lb: np.maximum((an_(P) < .075) * 1., np.clip((P[:, 2] - waist - .0) / .02, 0, 1))
if 'FAST' not in os.environ: 
    PART = os.environ.get('PART', 'pants jersey')
    if 'pants' in PART: garment('pants', low, pw, E_('EP', .035), pp, E_('BP', .35), (None, waist + .03))
    if 'jersey' in PART: garment('jersey', top, jw, E_('EJ', .045), pj, E_('BJ', .22), (waist - .125, rest['neck_01'][2] + .012))
save = dict(rest_names=np.array(list(rest)), rest=np.array(list(rest.values())), names=np.array(names), A_R=np.array([A[k][0] for k in names]), A_t=np.array([A[k][1] for k in names]), B_R=np.array([B[k][0] for k in names]), B_t=np.array([B[k][1] for k in names]), skin=SK, skin0=V, skinW=WT, faces=np.array([f if len(f) == 4 else f + [f[-1]] for f in SKF]))
for k, (d, P, w, F, LV, FL) in out.items():
    for i, f in enumerate(FL): save[f'{k}F{i}'] = f
    save[k + 'N'] = np.array(LV); save[k] = d; save[k + '0'] = P; save[k + 'W'] = w; save[k + 'F'] = F
np.savez(f"{OUT}/human_{os.environ.get('PART', 'all')}.npz", **save)
# --- a look at it
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True; sc.display.shading.color_type = 'OBJECT'; sc.render.resolution_x = 900; sc.render.resolution_y = 900; cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
from mathutils import Vector
for o in bpy.data.objects:
    if o.type == 'MESH': [setattr(p, 'use_smooth', True) for p in o.data.polygons]; o.color = {'skin': (.75, .5, .4, 1), 'jersey': (.75, .15, .1, 1), 'pants': (.25, .28, .33, 1)}[o.name]
for i, e in enumerate(((2.6, 1.6, 1.3), (-2.4, -1.9, 1.7), (3.3, -.2, 1.1))): cam.location = e; cam.rotation_euler = (Vector((0, -.05, .85)) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f"{OUT}/{os.environ.get('PART', 'human')}{i}.png"; bpy.ops.render.render(write_still=True)
