"""The three mountains. Read by world.py; every course says how it runs, what the land beside it looks like, what grows there and what stands on the horizon."""
import numpy as np
# --- horizon: the real relief round the Jungfrau, shrunk, turned so that its great wall stands ahead of the riders
def peaks(x, y, w, turn, shrink, lift, up=1.):
    Z = np.load(w['here'] + '/source/peaks.npy').astype('f4'); n = len(Z); c, s = np.cos(turn), np.sin(turn); u, v = (x * c - y * s) / shrink, (x * s + y * c) / shrink; a, b = np.clip((u / 28000 + .5) * n - .5, 0, n - 1.001), np.clip((v / 28000 + .5) * n - .5, 0, n - 1.001); i, j = a.astype(int), b.astype(int); f, g = a - i, b - j; f, g = f*f*(3-2*f), g*g*(3-2*g)
    h = (Z[j, i] * (1-f) + Z[j, i+1] * f) * (1-g) + (Z[j+1, i] * (1-f) + Z[j+1, i+1] * f) * g; return (h - 1500) * shrink * up + lift
def alps(turn, shrink, lift, r0=700, r1=2300, rough=1.):
    def far(x, y, w):
        r = np.hypot(x, y); sm = w['sm']; k = sm(r0, r1, r); z = w['base'](x, y) + 26 * w['fbm'](x, y, 1/330, 4, 70) * sm(500, 900, r); p = peaks(x, y, w, turn, shrink, lift); hi = sm(lift + 150, lift + 900, p)
        p = p + rough * (.25 + hi) * (150 * (w['ridge'](x, y, 1/520, 5, 74) - .45) + 38 * (w['ridge'](x, y, 1/130, 4, 79) - .4)); return z * (1 - k) + p * k
    return far
# --- Serra do Vento: spruce forest and meadows under the great wall, evening light
def serra_land(x, y, e, w):
    sm, f = w['sm'], w['fbm']; a = sm(5, 85, e); z = a * (17 * f(x, y, 1/170, 4, 20) + 9 * (w['ridge'](x, y, 1/120, 4, 24) - .4)) + sm(2, 26, e) * 2.0 * f(x, y, 1/24, 3, 28)
    c = sm(.16, .42, w['noise'](x, y, 1/140, 33)) * sm(7, 30, e); t = 11.; h = (w['H'] + z) / t; k = np.floor(h); u = h - k; return z + c * ((k + sm(.36, .70, u)) * t - h * t)   # bands of rock where the forest leaves off
def serra_cover(x, y, w):
    sm = w['sm']; n = w['fbm'](x, y, 1/130, 4, 40); fo = sm(-.16, .10, n + .10 * w['grain']); open_ = sm(90, 0, w['s']) + sm(w['s'].max() - 120, w['s'].max() - 20, w['s']); fo = fo * (1 - np.clip(open_, 0, 1) * sm(60, 25, w['E'])); return dict(grass=np.ones_like(x), wood=fo * sm(.6, 4, w['E']))
def spruce(r, e, wood, z):
    q = r.random()
    if q < .30 and wood > .35: return 3, .75 + .75 * r.random(), .55   # ferns below the trees
    if q < .38: return 4, .35 + .5 * r.random(), .7
    if q < .53: return 8, .55 + .5 * r.random(), .8
    if q < .56 and e > 5: return 6, .55 + .5 * r.random(), 1.1   # dead ones
    if q < .61 and wood < .9: return 2, .5 + .4 * r.random(), 2.2
    return 7, .72 + .62 * r.random() ** 1.3, 1.25
# --- Red Canyon: ribs and walls of red rock, noon
def canyon_land(x, y, e, w):
    sm, f = w['sm'], w['fbm']; a = sm(4, 60, e); z = a * (30 * (w['ridge'](x, y, 1/190, 4, 20) - .42) + 7 * f(x, y, 1/70, 3, 24)) + sm(2, 18, e) * 1.6 * f(x, y, 1/20, 3, 28); c = sm(-.30, .05, w['noise'](x, y, 1/170, 33)) * sm(3.5, 16, e); t = 15.; h = (w['H'] + z + 3 * f(x, y, 1/60, 2, 36)) / t; k = np.floor(h); u = h - k; return z + c * ((k + .22 * sm(0, .55, u) + .78 * sm(.60, .80, u)) * t - h * t)
def canyon_cover(x, y, w): sm = w['sm']; g = sm(.12, .5, w['fbm'](x, y, 1/50, 3, 40)) * .5; return dict(grass=g * sm(1.5, 5, w['E']), wood=sm(.25, .6, w['fbm'](x, y, 1/40, 3, 44)) * .35, loose=.42 * sm(.5, 4, w['E']) * sm(12, 6, w['E']))
def scrub(r, e, wood, z):
    q = r.random()
    if q < .17 and e > 5: return 0, .55 + .65 * r.random() ** 1.4, 3.   # junipers
    if q < .19 and e > 4: return 6, .28 + .25 * r.random(), 1.
    return 4, .22 + .55 * r.random() ** 2, 1.2
def mesas(x, y, w):
    sm = w['sm']; r = np.hypot(x, y); z = w['base'](x, y) * sm(2600, 900, r) - 215 * sm(900, 2600, r); n = w['fbm'](x, y, 1/900, 4, 70); m = 0
    for a, h in ((.02, 120), (.16, 130), (.30, 110)): m = m + h * sm(a, a + .035, n) + 18 * sm(a + .035, a + .14, n)
    return z + sm(700, 1500, r) * (m + 14 * w['fbm'](x, y, 1/210, 4, 75)) + sm(2500, 4000, r) * 240 * w['ridge'](x, y, 1/1500, 5, 77)
# --- White Ridge: the high ridge in the snow
def crista_land(x, y, e, w):
    sm, f = w['sm'], w['fbm']; a = sm(5, 80, e); z = a * (22 * (w['ridge'](x, y, 1/210, 4, 20) - .45) + 10 * f(x, y, 1/90, 3, 24)) + sm(2, 24, e) * 1.1 * f(x, y, 1/30, 2, 28); c = sm(.05, .36, w['noise'](x, y, 1/150, 33)) * sm(7, 28, e); t = 17.; h = (w['H'] + z) / t; k = np.floor(h); u = h - k; return z + c * ((k + sm(.40, .66, u)) * t - h * t)
def crista_cover(x, y, w): sm = w['sm']; n = w['fbm'](x, y, 1/110, 4, 40); fo = sm(-.02, .22, n + .1 * w['grain']) * sm(150, 40, w['H']); return dict(grass=np.zeros_like(x), wood=fo * sm(.6, 5, w['E']))
def snowspruce(r, e, wood, z):
    if e > 5 and r.random() < .035: return 6, .5 + .5 * r.random(), 1.2
    return (8, .5 + .5 * r.random(), .9) if r.random() < .34 else (7, .55 + .6 * r.random(), 1.5)
# --- how a course is built: a valley that swings down the mountain in long legs and wide bowls, cut into stretches of 60 to 300 m, each with a shape of its own
def valley(seed, side, rows, ends, wig, wave, bowl=1.):
    """Corners of the way: one leg for every row (y left, y right), joined by bowls; `wig` how far it swings to the sides (m), `wave` how long the swings are."""
    r = np.random.default_rng(seed); p = []; sg = side; n = len(rows)
    for i, (ya, yb) in enumerate(rows):
        x0, x1 = (sg * ends[i], -sg * ends[i + 1]); L = abs(x1 - x0); k = max(2, int(round(L / wave * 2))); ph = 1 if r.random() < .5 else -1; y0, y1 = (yb, ya) if sg > 0 else (ya, yb)
        for j in range(k + 1): u = j / k; e = np.sin(np.pi * np.clip(u, .0, 1.)) ** .5 if 0 < j < k else 0; p.append((x0 + (x1 - x0) * u + (r.uniform(-.12, .12) * L / k if 0 < j < k else 0), y0 + (y1 - y0) * u + ph * (-1) ** j * wig * r.uniform(.55, 1.15) * e))
        if i < n - 1:
            nx = rows[i + 1][0] if sg > 0 else rows[i + 1][1]; yc, R = (y1 + nx) / 2, (y1 - nx) / 2
            for a in ((-48, 0, 48) if R > 85 else (-36, 36)): t = np.radians(a); q = R * bowl * r.uniform(.80, 1.05); p.append((x1 - sg * np.cos(t) * q * .92, yc - np.sin(t) * R * .92))
        sg = -sg
    return p
# hw: half of what can be ridden (m); w: height of the walls left and right, minus = falls away; run: over how many metres they rise; cup: how hollow the floor; g: how steep; dirt: half of the worn line
KIND = {
    'cume':     dict(hw=9.5, w=(-2., -2.), run=16., cup=0., g=.85),            # open crest at the top
    'garganta': dict(hw=7.6, w=(18., 18.), run=7., cup=1.0, g=1.25),           # gorge between walls of rock
    'calha':    dict(hw=8.6, w=(10., 10.), run=14., cup=1.9, g=1.05),          # natural half pipe: its sides can be ridden
    'campo':    dict(hw=15., w=(6., 6.), run=26., cup=.9, g=.85),              # wide meadow
    'beira':    dict(hw=7.4, w=(17., -15.), run=9., cup=.3, g=1.),             # ledge: wall uphill, drop downhill
    'mata':     dict(hw=12., w=(8., 8.), run=20., cup=.8, g=1.),               # wood with trees in the way
    'racha':    dict(hw=17., w=(11., 11.), run=10., cup=.5, g=1.05, isl=(4.4, 7.5)),   # a spine of rock parts the way in two
    'fenda':    dict(hw=5.0, w=(22., 22.), run=4.2, cup=1.0, g=1.2),           # narrow cleft
    'vila':     dict(hw=8.0, w=(1.2, 1.2), run=34., cup=0., g=.55),            # between houses
    'ponte':    dict(hw=3.8, w=(8., 8.), run=7., cup=0., g=.45, deck=1),       # bridge of planks over a ravine
    'tunel':    dict(hw=4.8, w=(15., 15.), run=2.4, cup=.3, g=1.1, roof=1),    # mine, cave in the ice
    'gelo':     dict(hw=10., w=(16., 16.), run=13., cup=2.4, g=1.35, ice=1),   # trough of a glacier
}
# stretches: (kind, metres, [(what is built, where 0..1, size, middle in half widths, half width in m), ...], {what differs}); no middle = right across.   step: natural ledge with a landing that falls away; gap: crevasse
SERRA = [
    ('cume', 150, [('table', .62, 1.3)]), ('garganta', 230, [('step', .22, 3.2), ('hook', .78, 25., 1)]), ('calha', 250, [('kicker', .55, 1.2, -.3, 2.4)]), ('campo', 290, [('kicker', .16, 1.7, 0., 3.2), ('hook', .62, -22., 2)]), ('ponte', 58, []),
    ('mata', 290, [('drop', .22, 2.0), ('hook', .72, 26., 1)]), ('racha', 230, [('high', .52, 4.6, -1), ('rollers', .40, .7, .62, 5.)]), ('beira', 230, [('kicker', .45, 1.5)]), ('vila', 190, [('table', .45, 1.6, 0., 3.6)], dict(name='village')),
    ('calha', 260, [('hook', .28, -25., 1, 13.), ('step', .72, 3.8)]), ('campo', 200, [('kicker', .45, 1.6, -.35, 3.), ('kicker', .62, 1.6, .35, 3.)]), ('garganta', 230, [('step', .42, 7.6)]), ('mata', 260, [('drop', .18, 2.4), ('hook', .70, 22., 2)]), ('racha', 230, [('high', .55, 4.2, 1), ('whoops', .42, .45, -.62, 5.)]), ('beira', 180, [('hook', .52, -24., 1)]), ('campo', 260, [('table', .30, 1.8)], dict(hw=11.))]
CANYON = [
    ('cume', 140, [('kicker', .66, 1.4)]), ('fenda', 230, [('step', .28, 3.4), ('hook', .80, 24., 1)]), ('beira', 230, [('kicker', .42, 1.7)]), ('racha', 240, [('high', .50, 5.2, 1), ('rollers', .42, .7, -.62, 5.)]), ('calha', 250, [('hook', .26, -23., 1), ('step', .70, 3.)]), ('campo', 290, [('kicker', .16, 1.4, 0., 3.4), ('hook', .62, -22., 2)], dict(name='pillars')),
    ('tunel', 100, [], dict(name='mine')), ('garganta', 240, [('step', .48, 8.4)], dict(name='arch')), ('calha', 230, [('hook', .50, 26., 1, 13.)]), ('ponte', 64, []), ('beira', 230, [('hook', .30, -24., 1), ('drop', .74, 2.4)]), ('racha', 230, [('high', .52, 5., -1), ('whoops', .44, .45, .62, 5.)]),
    ('fenda', 200, [('step', .40, 4.)]), ('campo', 260, [('table', .20, 1.7, -.3, 3.6), ('hook', .66, 22., 2)], dict(name='pillars')), ('garganta', 190, [('step', .40, 4.4)], dict(name='arch')), ('campo', 260, [('kicker', .30, 1.8)], dict(hw=11.))]
CRISTA = [
    ('cume', 140, [('table', .64, 1.4)]), ('gelo', 280, [('hook', .28, 24., 1), ('step', .70, 3.6)]), ('campo', 200, [('gap', .55, 6.5, .72, 2.4)]), ('mata', 280, [('hook', .42, -22., 2), ('drop', .86, 2.2)]), ('beira', 230, [('kicker', .30, 1.7), ('hook', .76, 23., 1)]), ('tunel', 100, [], dict(name='icecave')),
    ('gelo', 260, [('kicker', .52, 1.5, 0., 3.4)]), ('racha', 240, [('high', .52, 5., -1), ('rollers', .42, .7, .62, 5.)]), ('vila', 170, [('table', .48, 1.5, 0., 3.6)], dict(name='village')), ('garganta', 230, [('step', .45, 8.8)]), ('calha', 250, [('hook', .30, -25., 1, 13.), ('step', .74, 3.2)]), ('ponte', 60, []),
    ('campo', 270, [('gap', .24, 7.5, -.72, 2.4), ('hook', .72, 22., 2)]), ('racha', 230, [('high', .52, 4.6, 1), ('whoops', .44, .45, -.62, 5.)]), ('mata', 230, [('drop', .20, 2.2), ('hook', .70, -24., 1)]), ('campo', 260, [('table', .30, 1.8)], dict(hw=11.))]
CP1 = valley(5, 1, ((372, 392), (112, 140), (-138, -106), (-392, -366)), (412, 268, 276, 262, 412), 29., 220)
CP2 = valley(12, -1, ((394, 366), (136, 104), (-112, -146), (-366, -394)), (412, 262, 280, 270, 412), 29., 215)
CP3 = valley(21, 1, ((366, 394), (106, 138), (-142, -108), (-394, -368)), (412, 276, 262, 272, 412), 29., 225)
COURSES = {
    'serra': dict(keep=[(1985, 2090), (2540, 2650), (2880, 2950)], seed=11, land_id=7, cp=CP1, plan=SERRA, drop=660., crest=(42, 96), land=serra_land, cover=serra_cover, far=alps(np.pi * .98, .52, -420), cliff=(.80, 1.12), trees=(27000, 22000), tree=spruce, mud=.8, rocks=(160, 320)),
    'canyon': dict(keep=[(1950, 2065)], seed=29, land_id=6, cp=CP2, plan=CANYON, drop=650., crest=(48, 104), land=canyon_land, cover=canyon_cover, far=mesas, cliff=(.72, .98), trees=(5600, 6000), tree=scrub, mud=0., rocks=(130, 280), stones=.6, lumps=.8),
    'crista': dict(keep=[(430, 480), (1365, 1415), (3545, 3605)], seed=47, bow=.89, skip=1, land_id=5, cp=CP3, plan=CRISTA, drop=670., crest=(44, 98), land=crista_land, cover=crista_cover, far=alps(np.pi * .55, .56, -470, 600, 2000), cliff=(.95, 1.25), trees=(11000, 9000), tree=snowspruce, mud=.55, rocks=(200, 380), stones=.3, lumps=.6),
}
