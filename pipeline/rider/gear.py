"""Helmet, goggles and visor of a downhill rider as distances, in the axes of the head: X right, Y forward, Z up, 0 in the middle of the skull; metres."""
from shapes import *
clip = np.clip; step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(clip((x - a) / (b - a), 0, 1))
def spline(pts, n=10):
    """Smooth curve through the points (Catmull-Rom)."""
    p = np.asarray(pts, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    for i in range(1, len(q) - 2): t = np.linspace(0, 1, n, endpoint=False)[:, None]; o.append(.5 * (2 * q[i] + (q[i+1] - q[i-1]) * t + (2 * q[i-1] - 5 * q[i] + 4 * q[i+1] - q[i+2]) * t ** 2 + (3 * q[i] - q[i-1] - 3 * q[i+1] + q[i+2]) * t ** 3))
    return np.concatenate(o + [p[-1:]])
def plan(pts):
    """Signed distance in the ground plan to a line through (|x|, y), and how far along it (0..1); positive on the outer side."""
    p = np.asarray(pts, float); d = np.diff(p, axis=0); L = np.linalg.norm(d, axis=1); run = np.concatenate([[0], np.cumsum(L)])
    def go(X, Y):
        a = np.abs(X); best = np.full(np.broadcast(a, Y).shape, 9., 'f4'); sg = np.ones_like(best); al = np.zeros_like(best)
        for i in range(len(d)):
            u = d[i] / L[i]; x, y = a - p[i, 0], Y - p[i, 1]; t = clip(x * u[0] + y * u[1], 0, L[i]); ex, ey = x - u[0] * t, y - u[1] * t; e = np.sqrt(ex * ex + ey * ey); m = e < best; best = np.where(m, e, best); c = x * u[1] - y * u[0]; sg = np.where(m, np.where(c >= 0, 1, -1), sg); al = np.where(m, (run[i] + t) / run[-1], al)
        return best * sg, al
    return go
# --- shell ------------------------------------------------------------------------------------------------------------------------------
def cranium(X, Y, Z, g=0.):   # long at the back, flat at the sides, straight down over the ears
    up = smin(.045, egg((0, -.010, .004), (.1165 - g, .1455 - g, .1290 - g))(X, Y, Z), egg((0, -.052, -.030), (.1050 - g, .1080 - g, .0980 - g))(X, Y, Z)); side = smax(.05, np.abs(X) - (.1085 - g - .10 * clip(-Z - .06, 0, 1) ** 1.2), ln(Y + .010, (Z + .035) * .9) - (.104 - g)); return smin(.05, up, side)
JAW = spline([(.1070, -.050), (.1085, .010), (.1020, .065), (.0800, .130), (.0500, .182), (.0230, .2085), (0, .2125)]); jaw = plan(JAW)
def chinbar(X, Y, Z):
    d, t = jaw(X, Y); zc = -.0915 + .016 * t * t + .006 * (1 - t) ** 2; hh = .0400 - .0075 * step(.25, .95, t); z = Z - zc; k = clip(1 - np.abs(z + .006) / hh, 0, 1); out = .0125 * k ** 1.0 - .0055 * step(.3, 1., np.abs(z) / hh); sec = ln(np.maximum(np.abs(d + .004 - out * .5) - .0070 - out * .5, 0), np.maximum(np.abs(z) - hh + .0075, 0)) - .0050; return sec
def port(X, Y, Z):   # the opening for the eyes: higher in the middle, pulled back at the temples
    a = np.abs(X); top = .0435 - .9 * a * a; low = -.0540 + .10 * a + 1.1 * np.maximum(a - .055, 0) ** 1.5; back = .034 + .20 * np.maximum(np.abs(Z + .004) - .02, 0); return smax(.022, smax(.022, Z - top, low - Z), smax(.022, back - Y, a - .1035 - .00 * Z))
hollow = lambda X, Y, Z: smin(.03, cranium(X, Y, Z, .0145), egg((0, .035, -.085), (.078, .122, .070))(X, Y, Z), egg((0, -.005, -.140), (.083, .100, .090))(X, Y, Z))
def slots(X, Y, Z):   # holes for the air: brow, crown, back, mouth and cheeks
    a = np.abs(X); q = [rod((.030, .088, .088), (.041, -.018, .121), .0062, .0056, (1.45, 1.), (1, 0, 0)), rod((.070, .045, .092), (.079, -.045, .080), .0055, .0048, (1., 1.6), (0, 0, 1)), rod((.036, -.115, .078), (.044, -.146, .020), .0062, .0050, (1.5, 1.), (1, 0, 0)),]; m = brick((0, .20, -.082 + 0), (.030, .05, .0100), .0060)(X, Y, Z); d, t = jaw(X, Y); u = t * .285; side = [smax(.003, smax(.003, np.abs(u - c - .55 * (Z + .086)) - w, np.abs(Z + .086 - .010 * t) - h), np.abs(d) - .03) for c, w, h in ((.128, .0075, .0150), (.155, .0075, .0140), (.182, .0065, .0125))]
    return np.minimum.reduce([f(a, Y, Z) for f in q] + [m] + side)
def lip(X, Y, Z, d, at, w, h): return d - h * step(w, 0, np.abs(at))
def shell(X, Y, Z):
    a = np.abs(X); d = cranium(X, Y, Z)
    # pressed shapes: a raised spine, a wing behind the temple, a crease down to the neck
    spine = .021 + .010 * step(.10, -.12, Y); d = d - .0038 * step(spine + .004, spine - .004, a) * step(.015, .055, Z + .3 * clip(-Y, 0, .2)); wing = Z - (.028 - .42 * (Y + .02)); d = d - .0045 * step(.0, -.007, np.abs(wing) - .024 - .10 * clip(-Y, 0, .12)) * step(.05, .02, Y) * step(.060, .085, a)
    d = smin(.020, d, chinbar(X, Y, Z)); d = smax(.0055, d, -port(X, Y, Z)); d = smax(.004, d, -np.minimum(hollow(X, Y, Z), 9)); low = -.1290 + .30 * clip(-Y + .02, 0, .3) * step(.07, -.10, Y) * .55; d = smax(.0045, d, low - Z); return smax(.0030, d, -slots(X, Y, Z))
def rimseal(X, Y, Z):   # rubber round the opening and along the lower edge
    return np.maximum(np.abs(port(X, Y, Z) - .0005) - .0032, np.abs(np.minimum(cranium(X, Y, Z), chinbar(X, Y, Z)) + .0010) - .0032)
# --- visor --------------------------------------------------------------------------------------------------------------------------------
def visor(X, Y, Z):
    a = np.abs(X); s = Y - .085; mid = .0880 + .26 * s - .45 * s * s - 2.0 * X * X - .95 * np.maximum(a - .070, 0) + .0065 * step(.024, .019, a) * step(-.02, .04, s) - .0045 * step(.034, .038, a) * step(.062, .058, a) * step(.01, .04, s); edge = smax(.02, a - (.1060 - .22 * np.maximum(s, 0) + .9 * np.minimum(s, 0) * 0), smax(.03, Y - (.250 - 2.2 * X * X), .030 + 1.0 * np.maximum(.075 - a, 0) - Y)); d = smax(.0022, np.abs(Z - mid) * .90 - .0016, edge); hole = smax(.006, np.abs(a - .047 + .12 * (Y - .13)) - .0080, np.abs(Y - .142) - .026); return smax(.0020, d, -hole)
screws = lambda X, Y, Z: rod((.094, .052, .052), (.108, .052, .056), .0068, .0060)(np.abs(X), Y, Z)
# --- goggles --------------------------------------------------------------------------------------------------------------------------------
arc = lambda X: .1290 - 4.1 * X * X
def outline(X, Z): a = np.abs(X); nose = .020 * np.exp(-(X / .0165) ** 2) * step(.0, -.035, Z); return smax(.030, smax(.030, a - .0850, Z - (.0385 - .7 * a * a)), -.0450 + 1.2 * a * a + nose * 1.0 + .10 * np.maximum(a - .05, 0) - Z)
def lens(X, Y, Z): return smax(.0015, np.abs(Y - arc(X) + 1.1 * Z * Z) * .80 - .0014, outline(X, Z) + .0075)
def frame(X, Y, Z): o = outline(X, Z); y = Y - arc(X) + 1.1 * Z * Z; ring = smax(.003, np.abs(o + .0045) - .0052, np.abs(y + .0060) * .85 - .0100); lipf = smax(.0015, np.abs(o + .0070) - .0025, np.abs(y - .0035) * .85 - .0020); return smin(.003, ring, lipf)
foam = lambda X, Y, Z: (lambda o, y: smax(.004, np.abs(o + .004) - .0065, np.abs(y + .024) * .85 - .0105))(outline(X, Z), Y - arc(X) + 1.1 * Z * Z)
def strap(X, Y, Z): h = Z + .004 + .06 * (Y - .05); return smax(.0012, smax(.0012, np.abs(cranium(X, Y, Z) - .0040) - .0013, np.abs(h) - .0200), Y - .080)
clips = lambda X, Y, Z: brick((.0935, .062, -.004), (.0045, .020, .0165), .003, rz(.35))(np.abs(X), Y, Z)
face = lambda X, Y, Z: smin(.03, egg((0, .005, -.01), (.080, .098, .095))(X, Y, Z), egg((0, .040, -.075), (.056, .070, .050))(X, Y, Z))
# --- shoe, right foot: Y forward, 0 at the ankle over the heel, sole at SOLEZ; a flat-pedal shoe with a stiff toe and a rubber wall
SOLEZ, HEEL, TOE = -.0820, -.062, .212
last = spline([(-.0300, .0 + HEEL + .012), (-.0345, -.020), (-.0320, .030), (-.0350, .085), (-.0450, .140), (-.0430, .172), (-.0270, .200), (.0, TOE), (.0255, .196), (.0440, .160), (.0505, .120), (.0420, .060), (.0345, .015), (.0350, -.025), (.0250, HEEL + .008), (0, HEEL - .002), (-.0300, HEEL + .012)], 8)
def footprint(X, Y):   # distance to the outline of the sole
    d = np.full(np.broadcast(X, Y).shape, 9., 'f4'); s = np.ones_like(d)
    for (ax, ay), (bx, by) in zip(last, np.roll(last, -1, 0)):
        ex, ey = bx - ax, by - ay; l = ex * ex + ey * ey
        if l < 1e-12: continue
        wx, wy = X - ax, Y - ay; t = clip((wx * ex + wy * ey) / l, 0, 1); d = np.minimum(d, ln(wx - ex * t, wy - ey * t)); c1, c2, c3 = Y >= ay, Y < by, ex * wy > ey * wx; s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return d * s
def topline(Y): return np.interp(Y, [-.09, -.045, 0, .030, .070, .110, .150, .185, .220], [.030, .036, .040, .036, .006, -.020, -.034, -.041, -.050]).astype('f4')
def upper(X, Y, Z):
    f = footprint(X, Y); z = Z - SOLEZ; h = topline(Y) - SOLEZ; u = clip(z / h, 0, 1.2); infl = f + .0035 + (.030 - .012 * step(.10, .19, Y)) * clip(u, 0, 1) ** 2.2 - .004 * np.sin(clip(u, 0, 1) * 3.14); cap = Z - topline(Y); d = smax(.034, infl, cap * .8)
    leg = rod((.0, -.008, -.03), (.0, -.016, .060), .0430, .0450, (.92, 1.12))(X, Y, Z); d = smin(.030, d, smax(.010, leg, Z - .052 + .12 * Y)); return d
def upper_d(X, Y, Z):   # with what is sewn on it
    d = upper(X, Y, Z); z = Z - SOLEZ; toe = step(.0008, -.0008, z - .028 - .55 * np.maximum(.178 - Y, 0) * 2) ; heel = step(.001, -.001, z - .055 - .4 * (Y + .06)) * step(.001, -.001, Y + .018 - .2 * z); d = d - .0016 * np.maximum(toe, heel); tongue = step(.0195, .0180, np.abs(X - .002)) * step(.028, .034, Y) * step(.138, .130, Y) * step(-.03, -.01, Z - topline(Y) + .012); d = d + .0022 * tongue * 0; lace = 0
    for i in range(6): y = .040 + i * .0165; lace = np.maximum(lace, step(.0036, .0020, np.abs(Y - y - .10 * (np.abs(X) - .01) * (-1 if i % 2 else 1))) * step(.029, .026, np.abs(X - .002)) * step(-.032, -.018, Z - topline(Y)))
    for sg in (-1, 1): d = d - .0011 * step(.0012, -.0004, np.abs(X - .002 - sg * .0285) - .0075) * step(.026, .030, Y) * step(.146, .140, Y) * step(-.040, -.028, Z - topline(Y))
    d = d - .0022 * lace; collar = step(.004, .0, np.abs(Z - .040 + .12 * Y) - .006); d = d - .0025 * collar; return smax(.004, d, -rod((0, -.012, .02), (0, -.018, .09), .0375, .0400, (.92, 1.12))(X, Y, Z))
def sole(X, Y, Z):
    f = footprint(X, Y); z = Z - SOLEZ; curve = .010 * step(.150, .215, Y) + .004 * step(-.03, -.07, Y); d = smax(.0045, f - .0040 + .0012 * np.cos(z * 900) * step(.004, .008, z) * 0, np.abs(z - .004 - curve) - .0135); groove = step(.0011, .0003, np.abs(z - .0085 - curve)); d = d + .0014 * groove; hx = np.minimum(np.abs(((X / .0085 + np.round(Y / .0075) * .5) % 1) - .5) * .0085, np.abs(((Y / .0075) % 1) - .5) * .0075); return d + .0024 * step(.0015, .0006, .0042 - hx) * step(-.0065, -.0080, z - curve) if False else d + .0026 * step(.0030, .0036, np.maximum(np.abs(((X / .0100 + np.round(Y / .0088) * .5) % 1) - .5) * .0100, np.abs(((Y / .0088 + .5) % 1) - .5) * .0088)) * step(-.0060, -.0085, z - curve)
PARTS = dict(upper=(upper_d, (-.08, -.09, -.09), (.08, .235, .065)), sole=(sole, (-.075, -.085, -.105), (.075, .235, -.045)),shell=(shell, (-.13, -.175, -.150), (.13, .215, .145)), visor=(visor, (-.115, .02, .02), (.115, .24, .145)), screws=(screws, (-.12, .035, .03), (.12, .07, .08)), rim=(rimseal, (-.12, .02, -.075), (.12, .20, .065)), lens=(lens, (-.095, .08, -.06), (.095, .14, .05)), frame=(frame, (-.10, .06, -.065), (.10, .145, .055)), foam=(foam, (-.10, .045, -.065), (.10, .125, .055)), strap=(strap, (-.135, -.175, -.05), (.135, .06, .045)), clips=(clips, (-.115, .03, -.035), (.115, .095, .025)), face=(face, (-.09, -.10, -.13), (.09, .12, .10)))
