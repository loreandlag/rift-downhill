"""Pictures of twigs for the trees of the three mountains: real needles as geometry, photographed from the front.
blender -b --factory-startup --python twigs.py -- cell=1   -> build/twig_<cell>_{c,n}.png   Cells: 0 juniper, 1 bough of spruce from above, 3 the curtain of twigs that hangs below a bough (limb on the left edge), 13 fern"""
import bpy, sys, os, numpy as np
A = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]); cell = int(A['cell']); H = os.path.dirname(os.path.abspath(__file__)); OUT = f'{H}/../build'; r = np.random.default_rng(300 + cell); c = lambda *x: np.array(x, float); norm = lambda v: v / max(np.linalg.norm(v), 1e-9)
V, F, C = [], [], []; nv = 0
def needle(p, d, l, w, col, bend=0.):
    """A flat needle, three points wide at its root, one at its tip."""
    global nv; s = norm(np.cross(d, c(0, 0, 1) + r.normal(0, .5, 3))); u = np.cross(s, d); q = p + d * l * .55 - u * bend * l * .3; e = p + d * l - u * bend * l; V.extend([p - s * w * .35, p + s * w * .35, q - s * w * .5, q + s * w * .5, e]); C.extend([col * .7, col * .7, col, col * 1.06, col * 1.3]); F.extend([(nv, nv + 1, nv + 3, nv + 2), (nv + 2, nv + 3, nv + 4)]); nv += 5
def stick(p, r0, r1, col, k=5):
    global nv; p = np.asarray(p, float); m = len(p); a = np.arange(k) / k * 2 * np.pi
    for i in range(m): d = norm(p[min(i+1, m-1)] - p[max(i-1, 0)]); s = norm(np.cross(d, [0, 0, 1.])); u = np.cross(s, d); q = r0 + (r1 - r0) * i / (m - 1); V.extend(p[i] + (s * np.cos(x) + u * np.sin(x)) * q for x in a); C.extend([col * r.uniform(.7, 1.25)] * k)
    F.extend((nv + i * k + j, nv + i * k + (j + 1) % k, nv + (i + 1) * k + (j + 1) % k, nv + (i + 1) * k + j) for i in range(m - 1) for j in range(k)); nv += m * k
def line(p, d, l, bend, n=9, wob=0.):
    o = [np.asarray(p, float)]; d = norm(np.asarray(d, float))
    for _ in range(n - 1): o.append(o[-1] + d * l / (n - 1)); d = norm(d + np.asarray(bend) / (n - 1) + r.normal(0, wob, 3))
    return np.array(o)
def brush(st, per, ln, w, col, open_=.85, tip=c(.050, .092, .026)):
    """Needles all round a twig; those of this year, at its end, are lighter."""
    L = np.linalg.norm(np.diff(st, axis=0), axis=1).sum(); n = int(L * per); m = len(st) - 1; shade = r.uniform(.70, 1.25)
    for j in range(n):
        t = (j + r.random()) / n; q = min(t, .999) * m; i = int(q); p = st[i] + (st[i + 1] - st[i]) * (q - i); d = norm(st[i + 1] - st[i]); o = norm(np.cross(d, r.normal(size=3))); k = col * (1 - t ** 3) + tip * t ** 3; needle(p, norm(o * open_ + d * 1.05), ln * r.uniform(.75, 1.15), w, k * shade * r.uniform(.62, 1.4), r.uniform(-.2, .15))
BARK, DARK = c(.105, .074, .050), c(.018, .042, .020)
if cell == 1:   # a bough from above: the limb, side twigs that leave air between them, on each some shorter ones
    st = line([.5, 0, 0], [0, 1, 0], .985, [r.normal(0, .05), 0, 0], 24, .012); stick(st, .0085, .002, BARK); brush(st[6:], 1000, .026, .0060, DARK)
    for k in range(23):
        t = .07 + .90 * k / 23; i = min(int(t * 23), 22); s = 1 if k % 2 else -1; a = s * r.uniform(.78, 1.05) * (1 - .30 * t); d = c(np.sin(a), np.cos(a), r.normal(0, .06)); l = .455 * (1 - .74 * t) * (.55 + .45 * min(1, t * 5)) * r.uniform(.78, 1.12); b = line(st[i], d, l, [-s * .10, .34, 0], 9, .03); stick(b, .0042, .0014, BARK); brush(b, 1100, .026, .0060, DARK)
        for j in range(max(1, int(l / .058))):
            u = .16 + .78 * (j + .5) / max(1, int(l / .058)); i2 = min(int(u * 8), 7); e = norm(b[i2 + 1] - b[i2]); a2 = (1 if j % 2 else -1) * r.uniform(.55, .85); d2 = c(e[0] * np.cos(a2) - e[1] * np.sin(a2), e[0] * np.sin(a2) + e[1] * np.cos(a2), r.normal(0, .12)); b2 = line(b[i2], d2, .115 * (1.2 - u * .7) * r.uniform(.65, 1.2), [0, .15, 0], 5, .03); stick(b2, .0022, .0010, BARK, 4); brush(b2, 1100, .025, .0060, DARK)
if cell == 3:   # what hangs from a bough: strings of twigs of very different length; limb on the left edge, down is to the right
    st = line([.015, 0, 0], [0, 1, 0], .99, [0, 0, 0], 20); stick(st, .010, .003, BARK)
    for k in range(27):
        t = (k + r.random() * .8) / 27; y = .01 + .95 * t; l = (.90 * (1 - .62 * t) * (.45 + .55 * min(1, t * 6))) * r.uniform(.42, 1.); b = line([.012, y, r.normal(0, .03)], [1, .42 + r.normal(0, .18), 0], l, [0, -.34 + r.normal(0, .1), 0], 11, .03); stick(b, .0038, .0012, BARK); brush(b, 1050, .026, .0060, DARK * .92)
        for j in range(int(l / .085)):
            u = .10 + .82 * (j + .5) / max(1, int(l / .085)); i2 = min(int(u * 10), 9); e = norm(b[i2 + 1] - b[i2]); a2 = (1 if j % 2 else -1) * r.uniform(.45, .8); d2 = c(e[0] * np.cos(a2) - e[1] * np.sin(a2), e[0] * np.sin(a2) + e[1] * np.cos(a2), r.normal(0, .15)); b2 = line(b[i2], d2, .085 * r.uniform(.6, 1.35), [.25, 0, 0], 5, .03); stick(b2, .0018, .0009, BARK, 4); brush(b2, 1100, .024, .0060, DARK * .92)
if cell == 0:   # juniper: a clump of cords covered with tight scales, some brown, blue berries
    for k in range(34):
        a = (k / 33 - .5) * 2.7 + r.normal(0, .14); st = line([.5 + r.normal(0, .03), .02 + .2 * r.random(), r.normal(0, .08)], [np.sin(a), np.cos(a), r.normal(0, .25)], (.90 - .20 * abs(a)) * r.uniform(.55, 1.02), [0, .5, 0], 11, .06); stick(st, .0065, .0015, c(.16, .115, .080)); old = r.random() < .07; col = c(.13, .085, .035) if old else c(.062, .084, .034)
        for j in range(26):
            u = .22 + .78 * r.random() ** .8; i2 = min(int(u * 10), 9); e = norm(st[i2 + 1] - st[i2]); a2 = r.normal(0, .75); d2 = c(e[0] * np.cos(a2) - e[1] * np.sin(a2), e[0] * np.sin(a2) + e[1] * np.cos(a2), r.normal(0, .35)); b2 = line(st[i2], d2, r.uniform(.05, .125), [0, .5, 0], 6, .05); brush(b2, 1500, .0125, .0056, col, .38, col * 1.5 + c(.01, .012, 0))
if cell == 13:   # fern: one frond, its feathers narrowing to the tip
    st = line([.5, 0, 0], [0, 1, 0], .985, [0, 0, 0], 30); stick(st, .0075, .002, c(.12, .13, .045))
    for k in range(44):
        t = .10 + .88 * k / 44; i = min(int(t * 29), 28); w = .46 * min(1., (1 - t) / .72) ** .85 * (1 if t > .28 else .40 + 2.14 * t)
        for s in (-1, 1):
            b = line(st[i], [s, .30 + r.normal(0, .06), r.normal(0, .12)], w * r.uniform(.9, 1.05), [0, .22, -.15], 9); stick(b, .0020, .0008, c(.10, .13, .04), 4); g = c(.078, .150, .034) * r.uniform(.72, 1.25)
            for j in range(20):
                u = (j + .5) / 20; q = u * 8; m = min(int(q), 7); p = b[m] + (b[m + 1] - b[m]) * (q - m); e = norm(b[m + 1] - b[m])
                for z in (-1, 1): needle(p, norm(c(-e[1], e[0], 0) * z + e * .45), .023 * (1 - u) ** .5 * (.5 + w * 1.4) + .004, .0105 * (1 - .5 * u), g * r.uniform(.8, 1.2), .1)
# the picture is filled to its edges; trees.py knows the true shape
V = np.array(V); lo, hi = np.quantile(V[:, 0], .003), np.quantile(V[:, 0], .997); V[:, 0] = np.clip((V[:, 0] - .5) / max(hi - .5, .5 - lo) * .49 + .5 if cell != 3 else V[:, 0] / hi * .985, .003, .997); print('wide', cell, round(2 * max(hi - .5, .5 - lo) if cell != 3 else hi, 2))
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; me = bpy.data.meshes.new('l'); me.from_pydata([list(v) for v in V], [], F); ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.concatenate([np.clip(np.array(C), 0, 1), np.ones((len(C), 1))], 1).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(F)); ob = bpy.data.objects.new('l', me); s.collection.objects.link(ob)
m = bpy.data.materials.new('m'); m.use_nodes = True; n, L = m.node_tree.nodes, m.node_tree.links; n.clear(); em = n.new('ShaderNodeEmission'); o = n.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0], o.inputs[0]); at = n.new('ShaderNodeAttribute'); at.attribute_name = 'col'; me.materials.append(m)
ge = n.new('ShaderNodeNewGeometry'); ao = n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .05; ao.samples = 8; mp = n.new('ShaderNodeVectorMath'); mp.operation = 'MULTIPLY_ADD'; mp.inputs[1].default_value = (.5, .5, .5); mp.inputs[2].default_value = (.5, .5, .5); L.new(ge.outputs['Normal'], mp.inputs[0]); mr = n.new('ShaderNodeMix'); mr.data_type = 'RGBA'; mr.blend_type = 'MULTIPLY'; mr.inputs[0].default_value = .9
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); cd.type = 'ORTHO'; cd.ortho_scale = 1.; cam.location = (.5, .5, 3); s.collection.objects.link(cam); s.camera = cam; s.render.engine = 'CYCLES'; s.cycles.samples = 16; s.cycles.use_denoising = False; s.cycles.max_bounces = 0; s.render.resolution_x = s.render.resolution_y = 1024; s.render.film_transparent = True; s.cycles.filter_width = 1.; s.view_settings.view_transform = 'Raw'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '16'; s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 3
L.new(at.outputs['Color'], mr.inputs[6]); L.new(ao.outputs['AO'], mr.inputs[7]); L.new(mr.outputs[2], em.inputs[0]); s.render.filepath = f'{OUT}/twig_{cell}_c.png'; bpy.ops.render.render(write_still=True)
L.new(mp.outputs[0], em.inputs[0]); s.render.filepath = f'{OUT}/twig_{cell}_n.png'; bpy.ops.render.render(write_still=True); print('twig', cell, 'faces', len(F))
