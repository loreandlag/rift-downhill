/**
 * What falls: a rider and a bike made of points that keep their distances. Joints bend only the way joints bend, everything that touches the ground is held up and
 * slowed by it. Points of the rider: 0 pelvis, 1 neck, 2 skull, then left and right each: 3 shoulder, 5 elbow, 7 wrist, 9 hip, 11 knee, 13 ankle, 15 toes.
 * Points of the bike: 0 front axle, 1 rear axle, 2 and 3 ends of the bar, 4 saddle, 5 crank.
 */
import { clamp } from '../core/math.ts'; import type { World } from '../world/world.ts';
/** a, b, shortest, longest, how firmly. */ type Link = [number, number, number, number, number];
abstract class Heap {
  /** Places and speeds. */ x: Float64Array; v: Float64Array; private p: Float64Array; protected w: number[]; r: number[]; links: Link[] = []; private deep: Float64Array; rough = .55; /** Something touched the ground, and how hard. */ knock = 0;
  constructor(at: ArrayLike<number>, mass: number[], r: number[]) { this.x = Float64Array.from(at); this.v = new Float64Array(this.x.length); this.p = new Float64Array(this.x.length); this.w = mass.map(m => 1 / m); this.r = r; this.deep = new Float64Array(mass.length); }
  dist(a: number, b: number) { const x = this.x; return Math.hypot(x[a * 3] - x[b * 3], x[a * 3 + 1] - x[b * 3 + 1], x[a * 3 + 2] - x[b * 3 + 2]); }
  /** Flies off with this speed and turns about an axis through the middle. */
  throw(v: number[], axis: number[], w: number) { let mx = 0, my = 0, mz = 0, m = 0; const X = this.x, n = this.w.length; for (let i = 0; i < n; i++) { const k = 1 / this.w[i]; mx += X[i * 3] * k; my += X[i * 3 + 1] * k; mz += X[i * 3 + 2] * k; m += k; } mx /= m; my /= m; mz /= m; for (let i = 0; i < n; i++) { const a = X[i * 3] - mx, b = X[i * 3 + 1] - my, c = X[i * 3 + 2] - mz; this.v[i * 3] = v[0] + w * (axis[1] * c - axis[2] * b); this.v[i * 3 + 1] = v[1] + w * (axis[2] * a - axis[0] * c); this.v[i * 3 + 2] = v[2] + w * (axis[0] * b - axis[1] * a); } }
  /** Two heaps do not lie inside each other. */ part(o: Heap, gap = .30) { for (let i = 0; i < this.w.length; i++) for (let j = 0; j < o.w.length; j++) { const I = i * 3, J = j * 3, x = this.x[I] - o.x[J], y = this.x[I + 1] - o.x[J + 1], z = this.x[I + 2] - o.x[J + 2], d = Math.hypot(x, y, z); if (d >= gap || d < 1e-4) continue; const m = this.w[i] + o.w[j], e = (gap - d) / d * 3.2, a = e * this.w[i] / m, b = e * o.w[j] / m; this.v[I] += x * a; this.v[I + 1] += y * a; this.v[I + 2] += Math.max(0, z) * a; o.v[J] -= x * b; o.v[J + 1] -= y * b; o.v[J + 2] -= Math.max(0, z) * b; } }
  protected abstract joints(p: Float64Array): void; /** Height of the middle of point i over what it stands on; share of its speed the ground lets through along the bike. */ protected stand(i: number, _p: Float64Array): number { return this.r[i]; } protected drag(_i: number): [number, number, number, number] | undefined { return undefined; }
  protected push(p: Float64Array, i: number, x: number, y: number, z: number) { p[i * 3] += x; p[i * 3 + 1] += y; p[i * 3 + 2] += z; }
  step(dt: number, W: World) {
    const n = Math.max(1, Math.ceil(dt * 150)), h = dt / n, x = this.x, v = this.v, p = this.p, w = this.w, N = w.length; this.knock *= Math.exp(-8 * dt); for (let q = 0; q < n; q++) {
      const k = 1 - .25 * h; for (let i = 0; i < N * 3; i += 3) { v[i] *= k; v[i + 1] *= k; v[i + 2] = v[i + 2] * k - 9.81 * h; p[i] = x[i] + v[i] * h; p[i + 1] = x[i + 1] + v[i + 1] * h; p[i + 2] = x[i + 2] + v[i + 2] * h; } this.deep.fill(0);
      for (let t = 0; t < 9; t++) {
        for (const [a, b, lo, hi, s] of this.links) { const A = a * 3, B = b * 3, dx = p[B] - p[A], dy = p[B + 1] - p[A + 1], dz = p[B + 2] - p[A + 2], d = Math.hypot(dx, dy, dz) || 1e-6, to = d < lo ? lo : d > hi ? hi : d; if (to === d) continue; const e = (d - to) / d * s / (w[a] + w[b]), wa = e * w[a], wb = e * w[b]; p[A] += dx * wa; p[A + 1] += dy * wa; p[A + 2] += dz * wa; p[B] -= dx * wb; p[B + 1] -= dy * wb; p[B + 2] -= dz * wb; }
        this.joints(p); for (let i = 0; i < N; i++) { const I = i * 3, d = W.height(p[I], p[I + 1]) + this.stand(i, p) - p[I + 2]; if (d > 0) { const g = W.normal(p[I], p[I + 1]), e = d * g[2]; p[I] += g[0] * e; p[I + 1] += g[1] * e; p[I + 2] += g[2] * e; this.deep[i] += e; } }
      }
      for (let i = 0; i < N; i++) { const I = i * 3; for (let c = 0; c < 3; c++) { v[I + c] = clamp((p[I + c] - x[I + c]) / h, -40, 40); x[I + c] = p[I + c]; } const d = this.deep[i]; if (!d) continue; const g = W.normal(x[I], x[I + 1]), vn = v[I] * g[0] + v[I + 1] * g[1] + v[I + 2] * g[2]; let a = v[I] - g[0] * vn, b = v[I + 1] - g[1] * vn, c = v[I + 2] - g[2] * vn; const l = Math.hypot(a, b, c), hit = d / h; this.knock = Math.max(this.knock, Math.min(hit, 12)); const D = this.drag(i); if (D) { const u = a * D[0] + b * D[1] + c * D[2], s = 1 - Math.min(1, this.rough * hit * (1 - D[3]) / (l + 1e-6)), q = 1 - Math.min(1, this.rough * hit / (l + 1e-6)); a = (a - D[0] * u) * q + D[0] * u * s; b = (b - D[1] * u) * q + D[1] * u * s; c = (c - D[2] * u) * q + D[2] * u * s; } else if (l > 1e-6) { const s = 1 - Math.min(1, this.rough * hit / l); a *= s; b *= s; c *= s; } const up = vn > 0 ? vn * .55 : 0; v[I] = a + g[0] * up; v[I + 1] = b + g[1] * up; v[I + 2] = c + g[2] * up; }
    }
  }
}
const sub = (p: Float64Array, a: number, b: number): [number, number, number] => [p[a * 3] - p[b * 3], p[a * 3 + 1] - p[b * 3 + 1], p[a * 3 + 2] - p[b * 3 + 2]], cross = (a: number[], b: number[]) => { const x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0], l = Math.hypot(x, y, z) || 1e-6; return [x / l, y / l, z / l]; }, dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export class LimpRider extends Heap {
  /** 1 while someone still tries to save themselves: arms before the face, legs drawn in. */ will = 1; private soft: Link[];
  constructor(at: ArrayLike<number>, rest: Float64Array) {
    super(at, [13, 9, 7, 6, 6, 2.6, 2.6, 1.4, 1.4, 8, 8, 4.5, 4.5, 2.4, 2.4, .8, .8], [.125, .11, .165, .095, .095, .055, .055, .05, .05, .125, .125, .072, .072, .058, .058, .042, .042]);
    const L = (a: number, b: number) => Math.hypot(rest[a * 3] - rest[b * 3], rest[a * 3 + 1] - rest[b * 3 + 1], rest[a * 3 + 2] - rest[b * 3 + 2]), l = (a: number, b: number, lo = 1, hi = 1, s = 1) => { const d = L(a, b); this.links.push([a, b, d * lo, d * hi, s]); };
    l(0, 9); l(0, 10); l(9, 10); l(1, 3); l(1, 4); l(3, 4); l(0, 1, .86, 1); l(1, 2); l(3, 9, .74, 1.05); l(4, 10, .74, 1.05); l(3, 10, .80, 1.04); l(4, 9, .80, 1.04); l(0, 3, .82, 1.04); l(0, 4, .82, 1.04); l(2, 0, .84, 1.02); for (const s of [0, 1]) { l(3 + s, 5 + s); l(5 + s, 7 + s); l(9 + s, 11 + s); l(11 + s, 13 + s); l(13 + s, 15 + s); l(11 + s, 15 + s, .92, 1.10); this.links.push([3 + s, 7 + s, .17, 9, .8], [9 + s, 13 + s, .36, 9, .9], [2, 3 + s, L(2, 3 + s) * .84, L(2, 3 + s) * 1.16, .8], [2, 11 + s, .40, 9, .7], [2, 5 + s, .19, 9, .6], [2, 7 + s, .19, 9, .6], [1, 11 + s, .34, 9, .8], [7 + s, 0, .17, 9, .5]); }
    this.links.push([11, 12, .13, .72, .7], [13, 14, .12, .95, .6], [5, 6, .20, 9, .5], [7, 8, .10, 9, .4]); this.soft = [[7, 2, .24, .40, .030], [8, 2, .24, .40, .030], [9, 13, .52, .66, .035], [10, 14, .52, .70, .035], [11, 12, .20, .34, .03]];
  }
  protected joints(p: Float64Array) {
    const x = sub(p, 10, 9), up = sub(p, 1, 0), f = cross(up, x), xs = sub(p, 4, 3), g = cross(up, xs), w = this.will; if (w > 0) for (const [a, b, lo, hi, s] of this.soft) { const d3 = sub(p, b, a), d = Math.hypot(...d3) || 1e-6, to = d < lo ? lo : d > hi ? hi : d; if (to === d) continue; const e = (d - to) / d * s * w / (this.w[a] + this.w[b]); this.push(p, a, d3[0] * e * this.w[a], d3[1] * e * this.w[a], d3[2] * e * this.w[a]); this.push(p, b, -d3[0] * e * this.w[b], -d3[1] * e * this.w[b], -d3[2] * e * this.w[b]); }
    for (const s of [0, 1]) {
      const sx = s ? 1 : -1, bend = (a: number, b: number, c: number, n: number[], least: number, k: number) => { const m = [(p[a * 3] + p[c * 3]) / 2, (p[a * 3 + 1] + p[c * 3 + 1]) / 2, (p[a * 3 + 2] + p[c * 3 + 2]) / 2], e = least - ((p[b * 3] - m[0]) * n[0] + (p[b * 3 + 1] - m[1]) * n[1] + (p[b * 3 + 2] - m[2]) * n[2]); if (e > 0) { const q = Math.min(e, .06) * k; this.push(p, b, n[0] * q, n[1] * q, n[2] * q); this.push(p, a, -n[0] * q * .35, -n[1] * q * .35, -n[2] * q * .35); this.push(p, c, -n[0] * q * .6, -n[1] * q * .6, -n[2] * q * .6); } };
      // knees to the front, elbows to the back and out
      bend(9 + s, 11 + s, 13 + s, f, .012, .5); bend(3 + s, 5 + s, 7 + s, [-g[0] * .8 + xs[0] * sx * 1.2, -g[1] * .8 + xs[1] * sx * 1.2, -g[2] * .8 + xs[2] * sx * 1.2], .006, .4);
      const limit = (a: number, b: number, n: number[], least: number, k: number) => { const d = sub(p, b, a), e = least - dot(d, n); if (e > 0) { const q = Math.min(e, .08) * k; this.push(p, b, n[0] * q, n[1] * q, n[2] * q); this.push(p, a, -n[0] * q * .3, -n[1] * q * .3, -n[2] * q * .3); } };
      const X = cross(f, up).map(v => v * 1), l = Math.hypot(...x) || 1e-6, xn = [x[0] / l * sx, x[1] / l * sx, x[2] / l * sx]; void X; limit(9 + s, 11 + s, f, -.10, .6); limit(9 + s, 11 + s, xn, -.13, .5); limit(3 + s, 5 + s, g, -.20, .4); limit(3 + s, 5 + s, xn, -.12, .4); limit(13 + s, 15 + s, f, -.02, .3);
    }
    // the head stays on the neck
    const n = Math.hypot(...up) || 1e-6, d = sub(p, 2, 1), a = dot(d, up) / n; if (a < .10) { const q = (.10 - a) * .5; this.push(p, 2, up[0] / n * q, up[1] / n * q, up[2] / n * q); } const b = dot(d, f); if (b < -.07 || b > .20) { const q = (b < 0 ? -.07 - b : .20 - b) * .5; this.push(p, 2, f[0] * q, f[1] * q, f[2] * q); }
  }
}
export class LimpBike extends Heap {
  private R: number; constructor(at: ArrayLike<number>, R: number) { super(at, [2.6, 3.2, 1.3, 1.3, 1.4, 7], [0, 0, .03, .03, .05, .16]); this.R = R; for (let a = 0; a < 6; a++) for (let b = a + 1; b < 6; b++) { const d = this.dist(a, b); this.links.push([a, b, d, d, 1]); } this.rough = .42; }
  protected joints() { }
  /** Sine of the angle between the axles and the plumb line: 1 the wheels stand, 0 they lie. */ private tall(p: Float64Array) { const a = sub(p, 3, 2), l = Math.hypot(...a) || 1e-6; return Math.sqrt(Math.max(0, 1 - (a[2] / l) ** 2)); }
  protected override stand(i: number, p: Float64Array) { return i < 2 ? this.R * this.tall(p) + .03 : this.r[i]; }
  protected override drag(i: number): [number, number, number, number] | undefined { if (i > 1) return undefined; const f = sub(this.x, 0, 1), l = Math.hypot(...f) || 1e-6; return [f[0] / l, f[1] / l, f[2] / l, .97 * this.tall(this.x) ** 2]; }
}
