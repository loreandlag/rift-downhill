/** The clouds of noise the pictures of the ground are made with, as numbers, so that the wheels feel what the eye sees. */
import { clamp, lerp, rng } from '../core/math.ts';
export const SIDE = 256;
let tile: Uint8Array | null = null;
/** The tile itself: 256 x 256 places with four values each. Made once. */
export const noise = () => tile ??= noiseTile(SIDE);
/** Cloud `c` at (u, v), one tile to each unit, smoothed as the graphics card does it: 0 to 1. */
export function cloud(u: number, v: number, c: number): number {
  const T = tile ?? noise(), x = u * SIDE - .5, y = v * SIDE - .5, i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, i0 = i & 255, i1 = i + 1 & 255, a = (j & 255) << 8, b = (j + 1 & 255) << 8;
  return ((T[(a + i0) * 4 + c] * (1 - f) + T[(a + i1) * 4 + c] * f) * (1 - g) + (T[(b + i0) * 4 + c] * (1 - f) + T[(b + i1) * 4 + c] * f) * g) / 255;
}
/** Four different clouds of noise that repeat without a seam. */
function noiseTile(n: number): Uint8Array {
  const o = new Uint8Array(n * n * 4), r = rng(77); for (let c = 0; c < 4; c++) { const v = new Float32Array(n * n); let amp = 1; for (let k = 0; k < 6; k++) { const m = 4 << k; if (m > n) break; const l = new Float32Array(m * m).map(() => r() * 2 - 1); for (let y = 0; y < n; y++) { const fy = y / n * m, j = fy | 0, gy = fy - j, ty = gy * gy * (3 - 2 * gy), a = j * m, b = ((j + 1) % m) * m; for (let x = 0; x < n; x++) { const fx = x / n * m, i = fx | 0, gx = fx - i, tx = gx * gx * (3 - 2 * gx), i2 = (i + 1) % m; v[y * n + x] += amp * lerp(lerp(l[a + i], l[a + i2], tx), lerp(l[b + i], l[b + i2], tx), ty); } } amp *= [.55, .55, .75, .9][c]; } let s = 0; for (const x of v) s += x * x; s = Math.sqrt(s / v.length); for (let i = 0; i < v.length; i++) o[i * 4 + c] = clamp(.5 + v[i] / s * .19, 0, 1) * 255; } return o;
}
