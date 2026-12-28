/** Small unevenness of unpaved ground, too fine for the models of the places: undulations, pot-holes, small rises, gullies where water ran down. Written into the heights once, so that it is seen where it is felt. */
import type { World } from './world.ts'; import { rng, sat } from '../core/math.ts'; import { cloud } from './noise.ts';
/** Tuning (m): height of the undulations on loose ground, grass, packed track; long swell; how far apart holes and rises are, along the track. */
export const ROUGH = { loose: .024, grass: .018, road: .009, swell: .030, holes: 34, rises: 52, gully: .07, berm: .24 };
/** Loose earth that wheels have thrown out and that lies in low banks along both edges of a dirt road, higher outside of the bends, with gaps. */
function berms(W: World) {
  const n = 2048, sum = new Map<number, [number, number]>(), tall = W.land === 5 ? .7 : W.land === 2 ? .75 : 1; if (W.land === 4 || W.meta.wall) return;   // in a valley the walls hold the way, not banks
  for (let i = 40; i < W.meta.finish - 30; i++) { const j = i + 1;
    for (let f = 0; f < 1; f += .34) for (const s of [1, -1]) { const x0 = W.tx[i] + (W.tx[j] - W.tx[i]) * f, y0 = W.ty[i] + (W.ty[j] - W.ty[i]) * f, bend = sat(W.k[i] * s * 60), hw = W.hw[i] + .2;
      for (let e = 0; e <= 2.8; e += .35) {
        const x = x0 + W.dy[i] * s * (hw + e), y = y0 - W.dx[i] * s * (hw + e), u = (x + 512) * 2 - .5, v = (y + 512) * 2 - .5, a = Math.floor(u), b = Math.floor(v); if (a < 2 || b < 2 || a > n - 3 || b > n - 3) continue;
        const c = ((b >> 1) * 1024 + (a >> 1)) * 4, w = (1 - W.a[c] / 255) * (1 - sat(W.b[c + 2] / 255 * 1.3 - .3)); if (w <= 0) continue;
        const z = ROUGH.berm * tall * w * Math.sin(e / 2.8 * Math.PI) ** 2 * sat((cloud(x * .021 + s * .3, y * .021, 1) - .38 + bend * .22) * 4) * (.55 + .9 * cloud(x * .11, y * .11, 2)) * (.7 + .5 * bend);
        for (let q = 0; q < 4; q++) { const p = q & 1, o = q >> 1, k = (b + o) * n + a + p, g = (p ? u - a : 1 - u + a) * (o ? v - b : 1 - v + b), m = sum.get(k); if (m) { m[0] += z * g; m[1] += g; } else sum.set(k, [z * g, g]); }
      } } }
  for (const [k, [z, g]] of sum) { const d = z / Math.max(g, .5); if (d < .004) continue; W.h[k] += d; const c = ((k >> 12) * 1024 + ((k & 2047) >> 1)) * 4, t = sat(d / .13); W.a[c + 1] = Math.max(W.a[c + 1], t * 215); W.a[c + 2] = Math.min(W.a[c + 2], 255 - t * 190); }
}
export function roughen(W: World) {
  const n = W.meta.n, H = W.h, A = W.a, B = W.b, keep = new Uint8Array(W.n); for (const f of W.meta.feats) keep.fill(1, Math.max(0, f.s - 12), Math.min(W.n, f.s + 40)); if (n !== 2048) return;
  for (let j = 24; j < 1000; j++) for (let i = 24; i < 1000; i++) {   // metre by metre, four heights in each
    const c = j * 1024 + i, asph = A[c * 4] / 255, x0 = i - 512, y0 = j - 512; if (asph > .92) continue; const lat = Math.abs(W.lat[c]) / 400, near = lat < 34 ? sat((34 - lat) / 8) : 0; if (!near) continue;
    const road = B[c * 4 + 2] / 255, amp = (A[c * 4 + 1] / 255 * ROUGH.loose + A[c * 4 + 2] / 255 * ROUGH.grass + (1 - asph) * road * ROUGH.road) * 4.2 * near, o = j * 2 * n + i * 2, gx = (H[o + 2] - H[o - 2]) / 2, gy = (H[o + 2 * n] - H[o - 2 * n]) / 2, sl = Math.hypot(gx, gy), wash = (1 - road) * sat((sl - .14) / .25) * ROUGH.gully * near * (1 - asph);
    for (let q = 0; q < 4; q++) { const x = x0 + (q & 1) * .5 + .25, y = y0 + (q >> 1) * .5 + .25; let d = amp * (cloud(x * .09, y * .09, 2) - .5) + (1 - asph) * road * near * ROUGH.swell * (cloud(x * .017 + .3, y * .017, 0) - .5); if (wash > .002) { const s = (x * gy - y * gx) / sl, t = (x * gx + y * gy) / sl, r = Math.abs(cloud(s * .055, t * .006, 1) - .5) * 2; d -= wash * sat(1 - r * 3.2); } H[o + (q & 1) + (q >> 1) * n] += d; }
  }
  berms(W);
  const bowl = (x: number, y: number, r: number, d: number) => { const u = (x + 512) * 2 - .5, v = (y + 512) * 2 - .5, R = r * 3.2; for (let j = Math.ceil(v - R); j <= v + R; j++) for (let i = Math.ceil(u - R); i <= u + R; i++) { if (i < 1 || j < 1 || i > n - 2 || j > n - 2) continue; const q = Math.hypot(i - u, j - v) / (r * 2), dry = 1 - A[((j >> 1) * 1024 + (i >> 1)) * 4] / 255; H[j * n + i] += dry * (q < 1 ? -d * (1 - q * q) ** 2 : d > 0 && q < 1.6 ? d * .22 * Math.sin((q - 1) / .6 * Math.PI) : 0); } };
  const r = rng(W.n * 7 + 3); for (let i = 0; i < W.n; i++) {
    const a = r(), b = r(), l = (r() * 2 - 1) * (W.hw[i] - .8), x = W.tx[i] + W.dy[i] * l, y = W.ty[i] - W.dx[i] * l; if (i < 45 || i > W.meta.finish - 20 || keep[i]) continue;
    if (a < 1 / ROUGH.holes) bowl(x, y, .5 + b * .6, .025 + .03 * r()); else if (a > 1 - 1 / ROUGH.rises) bowl(x, y, 1.3 + b * 1.2, -(.020 + .030 * r()));
  }
}
