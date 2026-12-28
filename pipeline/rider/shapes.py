"""Shapes as distances (negative inside) and their surface as a mesh."""
import openvdb, numpy as np
from rig import *
def field(lo, hi, h, f):
    """Meshes the surface f(x, y, z) = 0, negative inside; normals are the slope of f."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]; X, Y, Z = np.meshgrid(*[a.astype('f4') for a in ax], indexing='ij', sparse=True); D = np.broadcast_to(f(X, Y, Z), n).astype('f4'); D = np.ascontiguousarray(np.clip(D, -3 * h, 3 * h)); g = openvdb.FloatGrid(3 * h); g.copyFromArray(D); P, T, Q = g.convertToPolygons(0., 0.0); F = np.concatenate([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T; P = P.astype(float)
    i = np.clip(P.astype(int), 1, n - 3); u = P - i
    def tri(A): o = 0; [o := o + A[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * np.where(a, u[:, 0], 1 - u[:, 0]) * np.where(b, u[:, 1], 1 - u[:, 1]) * np.where(c, u[:, 2], 1 - u[:, 2]) for a in (0, 1) for b in (0, 1) for c in (0, 1)]; return o
    N = norm(np.stack([tri(q) for q in np.gradient(D)], 1)); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); (np.einsum('ij,ij->i', fn, N[F[:, 0]]).sum() < 0) and (F := F[:, ::-1]); return P * h + lo, N, np.ascontiguousarray(F)
ln = lambda *q: np.sqrt(sum(a * a for a in q))
def rod(a, b, r0, r1=None, sq=(1., 1.), up=(1, 0, 0)):
    """Bar from a to b; sq: how much wider it is across `up` and across the third side."""
    a, b = np.asarray(a, float), np.asarray(b, float); r1 = r0 if r1 is None else r1; L = np.linalg.norm(b - a); d = (b - a) / L; up = (0, 0, 1) if abs(d @ np.asarray(up, float)) > .99 else up; e = norm(np.asarray(up, float) - d * (np.asarray(up, float) @ d)); f = np.cross(d, e)
    def go(X, Y, Z): x, y, z = X - a[0], Y - a[1], Z - a[2]; t = np.clip((x * d[0] + y * d[1] + z * d[2]) / L, 0, 1); x, y, z = x - d[0] * L * t, y - d[1] * L * t, z - d[2] * L * t; u, v, w = (x * e[0] + y * e[1] + z * e[2]) / sq[0], (x * f[0] + y * f[1] + z * f[2]) / sq[1], x * d[0] + y * d[1] + z * d[2]; return (ln(u, v, w) - (r0 + (r1 - r0) * t)) * min(sq)
    return go
def bow(pts, rs, sq=(1., 1.), k=.012, up=(1, 0, 0)):
    q = [rod(pts[i], pts[i+1], rs[i], rs[i+1], sq, up) for i in range(len(pts) - 1)]; return lambda *p: smin(k, *[f(*p) for f in q])
def brick(c, half, r=.004, R=None):
    c = np.asarray(c, float); R = np.eye(3) if R is None else R; h = np.asarray(half, float) - r
    def go(X, Y, Z): x, y, z = X - c[0], Y - c[1], Z - c[2]; q = [np.abs(x * R[0, i] + y * R[1, i] + z * R[2, i]) - h[i] for i in range(3)]; return ln(*[np.maximum(a, 0) for a in q]) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
    return go
def egg(c, r): c = np.asarray(c, float); r = np.asarray(r, float); return lambda X, Y, Z: (lambda k0, k1: k0 * (k0 - 1) / np.maximum(k1, 1e-9))(ln((X - c[0]) / r[0], (Y - c[1]) / r[1], (Z - c[2]) / r[2]), ln((X - c[0]) / r[0]**2, (Y - c[1]) / r[1]**2, (Z - c[2]) / r[2]**2))
def smin(k, *q):
    o = q[0]
    for b in q[1:]: h = np.maximum(k - np.abs(o - b), 0) / k; o = np.minimum(o, b) - h * h * k * .25
    return o
smax = lambda k, a, b: -smin(k, -a, -b)
any_ = lambda k, *f: (lambda *p: smin(k, *[g(*p) for g in f]))
def pipe(pts, a, b, r, x=0., n=26):
    """Shaped tube that lies along the bike: pts (y, z) its middle line, a half width, b half height, r how round its edges are, x how far from the middle plane; one smooth curve, so that it does not swell where the points are."""
    pts = np.asarray(pts, float); m = len(pts); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); t = np.linspace(0, s[-1], n)
    def curve(v):
        v = np.broadcast_to(np.asarray(v, float), (m,)) if np.ndim(v) < 1 else np.asarray(v, float); d = np.gradient(v, s) if m > 2 else np.full(m, (v[-1] - v[0]) / s[-1]); i = np.clip(np.searchsorted(s, t) - 1, 0, m - 2); h = s[i+1] - s[i]; u = (t - s[i]) / h; return (2*u**3 - 3*u*u + 1) * v[i] + (u**3 - 2*u*u + u) * h * d[i] + (3*u*u - 2*u**3) * v[i+1] + (u**3 - u*u) * h * d[i+1]
    y, z, A, B, R, C = (curve(v).astype('f4') for v in (pts[:, 0], pts[:, 1], a, b, r, x))
    def go(X, Y, Z):
        best, par = np.float32(9), 0
        for i in range(n - 1): dy, dz = y[i+1] - y[i], z[i+1] - z[i]; k = np.clip(((Y - y[i]) * dy + (Z - z[i]) * dz) / (dy * dy + dz * dz), 0, 1); d = ln(Y - y[i] - dy * k, Z - z[i] - dz * k); w = d < best; par = np.where(w, i + k, par); best = np.where(w, d, best)
        j = np.minimum(par.astype(int), n - 2); f = (par - j).astype('f4'); g = lambda v: v[j] * (1 - f) + v[j+1] * f; q = g(R); u, v = np.abs(X - g(C)) - g(A) + q, best - g(B) + q; return ln(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - q
    return go
