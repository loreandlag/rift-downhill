/** Small maths kit. Matrices are column-major Float32Array (WGSL order); quaternions x y z w. Z is up. */
export type V3 = [number, number, number];
export const clamp = (x: number, a: number, b: number) => x < a ? a : x > b ? b : x, lerp = (a: number, b: number, t: number) => a + (b - a) * t, sat = (x: number) => x < 0 ? 0 : x > 1 ? 1 : x;
export const smooth = (a: number, b: number, x: number) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a: V3, s: number): V3 => [a[0] * s, a[1] * s, a[2] * s], mad = (a: V3, b: V3, s: number): V3 => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
export const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = (a: V3) => Math.hypot(a[0], a[1], a[2]), norm = (a: V3): V3 => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mix3 = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const damp = (a: number, b: number, k: number, dt: number) => lerp(b, a, Math.exp(-k * dt));
export const wrapPi = (a: number) => { a = (a + Math.PI) % (2 * Math.PI); return a < 0 ? a + Math.PI : a - Math.PI; };
export type Q = [number, number, number, number];
export const qmul = (a: Q, b: Q): Q => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export const qaxis = (x: number, y: number, z: number, a: number): Q => { const s = Math.sin(a / 2); return [x * s, y * s, z * s, Math.cos(a / 2)]; };
export const qnorm = (q: Q): Q => { const l = 1 / Math.hypot(q[0], q[1], q[2], q[3]); return [q[0] * l, q[1] * l, q[2] * l, q[3] * l]; };
export const qrot = (q: Q, v: V3): V3 => { const [x, y, z, w] = q, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]); return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx]; };
/** The same without a new list: turns (a, b, c) into o. */
export function qrotTo(q: Q, a: number, b: number, c: number, o: V3): V3 { const x = q[0], y = q[1], z = q[2], w = q[3], tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); o[0] = a + w * tx + y * tz - z * ty; o[1] = b + w * ty + z * tx - x * tz; o[2] = c + w * tz + x * ty - y * tx; return o; }
/** The turn (a, b, c, d) brought to length one, into o. */
export function qnormTo(a: number, b: number, c: number, d: number, o: Q): Q { const l = 1 / Math.hypot(a, b, c, d); o[0] = a * l; o[1] = b * l; o[2] = c * l; o[3] = d * l; return o; }
export const qinv = (q: Q): Q => [-q[0], -q[1], -q[2], q[3]];
export const qslerp = (a: Q, b: Q, t: number): Q => { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1; return qnorm([lerp(a[0], b[0] * s, t), lerp(a[1], b[1] * s, t), lerp(a[2], b[2] * s, t), lerp(a[3], b[3] * s, t)]); };
export type M4 = Float32Array;
export const ident = (): M4 => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
export function mmul(a: M4, b: M4, o: M4 = new Float32Array(16)): M4 { const r = o === a || o === b ? new Float32Array(16) : o; for (let c = 0; c < 4; c++) for (let i = 0; i < 4; i++) r[c * 4 + i] = a[i] * b[c * 4] + a[4 + i] * b[c * 4 + 1] + a[8 + i] * b[c * 4 + 2] + a[12 + i] * b[c * 4 + 3]; if (r !== o) o.set(r); return o; }
export function fromQT(q: Q, t: V3, o: M4 = new Float32Array(16), at = 0, s = 1): M4 {
  const [x, y, z, w] = q; o[at] = (1 - 2 * (y * y + z * z)) * s; o[at + 1] = 2 * (x * y + z * w) * s; o[at + 2] = 2 * (x * z - y * w) * s; o[at + 3] = 0; o[at + 4] = 2 * (x * y - z * w) * s; o[at + 5] = (1 - 2 * (x * x + z * z)) * s; o[at + 6] = 2 * (y * z + x * w) * s; o[at + 7] = 0; o[at + 8] = 2 * (x * z + y * w) * s; o[at + 9] = 2 * (y * z - x * w) * s; o[at + 10] = (1 - 2 * (x * x + y * y)) * s; o[at + 11] = 0; o[at + 12] = t[0]; o[at + 13] = t[1]; o[at + 14] = t[2]; o[at + 15] = 1; return o;
}
/** World -> view: x right, y up, z towards the eye. */
export function lookAt(eye: V3, fwd: V3, up: V3 = [0, 0, 1]): M4 { const f = norm(fwd), s = norm(cross(f, up)), u = cross(s, f); return new Float32Array([s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, -dot(s, eye), -dot(u, eye), dot(f, eye), 1]); }
/** Reversed depth without a far end: near = 1, infinity = 0. */
export function perspective(fovy: number, aspect: number, near: number): M4 { const f = 1 / Math.tan(fovy / 2); return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, 0, -1, 0, 0, near, 0]); }
export function ortho(w: number, h: number, n: number, f: number): M4 { return new Float32Array([2 / w, 0, 0, 0, 0, 2 / h, 0, 0, 0, 0, 1 / (f - n), 0, 0, 0, f / (f - n), 1]); }
export function inverse(m: M4): M4 {
  const o = new Float32Array(16), [a, b, c, d, e, f, g, h, i, j, k, l, p, q, r, s] = m, A = a * f - b * e, B = a * g - c * e, C = a * h - d * e, D = b * g - c * f, E = b * h - d * f, G = c * h - d * g, H = i * q - j * p, I = i * r - k * p, J = i * s - l * p, K = j * r - k * q, L = j * s - l * q, M = k * s - l * r, t = 1 / (A * M - B * L + C * K + D * J - E * I + G * H);
  o[0] = (f * M - g * L + h * K) * t; o[1] = (c * L - b * M - d * K) * t; o[2] = (q * G - r * E + s * D) * t; o[3] = (k * E - j * G - l * D) * t; o[4] = (g * J - e * M - h * I) * t; o[5] = (a * M - c * J + d * I) * t; o[6] = (r * C - p * G - s * B) * t; o[7] = (i * G - k * C + l * B) * t; o[8] = (e * L - f * J + h * H) * t; o[9] = (b * J - a * L - d * H) * t; o[10] = (p * E - q * C + s * A) * t; o[11] = (j * C - i * E - l * A) * t; o[12] = (f * I - e * K - g * H) * t; o[13] = (a * K - b * I + c * H) * t; o[14] = (q * B - p * D - r * A) * t; o[15] = (i * D - j * B + k * A) * t; return o;
}
export const apply = (m: M4, p: V3): V3 => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];
/** Planes of a view volume (left right bottom top near), pointing inwards; made for an endless reversed depth as well. */
export function frustum(m: M4): Float32Array { const o = new Float32Array(20), r = (i: number) => [m[i], m[4 + i], m[8 + i], m[12 + i]], w = r(3), put = (k: number, a: number[], s: number) => { const p = [0, 1, 2, 3].map(j => w[j] + a[j] * s), l = Math.hypot(p[0], p[1], p[2]); for (let j = 0; j < 4; j++) o[k * 4 + j] = p[j] / l; }; put(0, r(0), 1); put(1, r(0), -1); put(2, r(1), 1); put(3, r(1), -1); put(4, r(2), -1); return o; }
export const sphereIn = (f: Float32Array, x: number, y: number, z: number, r: number, n = 5) => { for (let k = 0; k < n * 4; k += 4) if (f[k] * x + f[k + 1] * y + f[k + 2] * z + f[k + 3] < -r) return false; return true; };
/** Random numbers that are the same every time. */
export function rng(seed: number) { let a = seed >>> 0; return () => { a = a + 0x6d2b79f5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
/** Many numbers at once in half precision; the engine's own conversion where it has one. */
const F16 = (globalThis as any).Float16Array as undefined | (new (b: ArrayBufferLike) => { [i: number]: number }); export const halves = (n: number): { to: { [i: number]: number }; raw: Uint16Array<ArrayBuffer>; put: (v: number) => number } => { const raw = new Uint16Array(n); return F16 ? { to: new F16(raw.buffer), raw, put: v => v } : { to: raw, raw, put: half }; };
/** Long work in short pieces: `await breathe()` now and then, and every few milliseconds pictures and keys get their turn. */
export const breaths = (ms = 6) => { let t = performance.now(); return (): Promise<void> | undefined => { if (performance.now() - t < ms) return undefined; return new Promise(f => setTimeout(() => { t = performance.now(); f(); })); }; }; export type Breath = ReturnType<typeof breaths>;
export function half(v: number): number { f32[0] = v; const x = u32[0], s = x >>> 16 & 0x8000, e = (x >>> 23 & 255) - 112, m = x >>> 13 & 0x3ff; return e <= 0 ? s : e > 30 ? s | 0x7bff : s | e << 10 | m; }
