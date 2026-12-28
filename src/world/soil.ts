/**
 * Ground that gives way: wheels press ruts into it and push up its edges, turn it over, lay the grass flat and carry
 * dirt from one place to another. It writes into the very heights the wheels run on and the pictures are drawn from, so
 * the next car feels and shows what the one before has left. Put back as it was for the next event.
 */
import type { World } from './world.ts'; import { sat, clamp } from '../core/math.ts';
export const TILE = 32, TILES = 64;
/** Tuning: share of the deepest rut that one rolling, and one sliding pass digs; how much of it goes into each rim; highest rim (m). */
export const DIG = { roll: .085, slide: .42, rim: .30, high: .035 };
const N = 2048, Z = (v: number) => (v * 127 + (v < 0 ? -.5 : .5)) | 0;
export class Soil {
  /** Four numbers for each half metre (-127..127): the way the grass was laid (x, y), ground freshly turned over, dirt brought here. */
  live = new Int8Array(N * N * 4);
  /** Heights before the first wheel came, for every square of 16 m that has been touched. */
  private was: (Float32Array | undefined)[] = new Array(TILES * TILES); private mark = new Uint8Array(TILES * TILES);
  /** Squares whose picture is older than their numbers. */
  stale: number[] = []; used = 0;
  private W: World; constructor(W: World) { this.W = W; }
  /** How far a cell lies below where it once was (m). */
  dug(i: number): number { const x = i & N - 1, y = i >> 11, b = this.was[(y >> 5) * TILES + (x >> 5)]; return b ? b[(y & 31) * TILE + (x & 31)] - this.W.h[i] : 0; }
  private touch(x: number, y: number) {
    const t = (y >> 5) * TILES + (x >> 5); if (!this.was[t]) { const b = this.was[t] = new Float32Array(TILE * TILE), x0 = x & ~31, y0 = y & ~31; for (let j = 0; j < TILE; j++) b.set(this.W.h.subarray((y0 + j) * N + x0, (y0 + j) * N + x0 + TILE), j * TILE); this.used++; }
    if (!this.mark[t]) { this.mark[t] = 1; this.stale.push(t); }
  }
  /** Takes the i-th of the stale squares off the list (the first has waited longest), to be sent to the pictures now. */
  take(i: number): number { const t = this.stale.splice(i, 1)[0]; this.mark[t] = 0; return t; }
  private lower(i: number, j: number, d: number, cut: number) { if (i < 1 || j < 1 || i > N - 2 || j > N - 2) return; this.touch(i, j); const k = j * N + i, g = this.dug(k); if (d > 0) d *= Math.max(0, 1 - Math.max(0, g) / cut); else d = Math.max(d, -Math.max(0, DIG.high + g)); this.W.h[k] -= d; }
  /**
   * One wheel at (x, y) rolling along (fx, fy) for `way` metres: `load` 1 = its share of a standing car, `slide` how fast the
   * tread rubs over the ground (m/s), `cut` the deepest rut this ground takes, `grass` and `bare` what lies there, `mud` what the tread carries.
   */
  press(x: number, y: number, fx: number, fy: number, way: number, load: number, slide: number, cut: number, grass: number, bare: number, mud: number) {
    if (Math.abs(x) > 500 || Math.abs(y) > 500) return; const u = (x + 512) * 2 - .5, v = (y + 512) * 2 - .5, i = u | 0, j = v | 0, f = u - i, g = v - j, rub = sat(slide / 6), run = Math.min(2, way * 2);
    if (cut > .002) {
      const d = cut * (DIG.roll + DIG.slide * rub) * run * clamp(load, .2, 2), sx = Math.abs(fy) > Math.abs(fx) ? 1 : 0, sy = 1 - sx;
      this.lower(i, j, d * (1 - f) * (1 - g), cut); this.lower(i + 1, j, d * f * (1 - g), cut); this.lower(i, j + 1, d * (1 - f) * g, cut); this.lower(i + 1, j + 1, d * f * g, cut);
      const r = -d * DIG.rim, a = i + (f > .5 ? 1 : 0), b = j + (g > .5 ? 1 : 0); this.lower(a + 2 * sx, b + 2 * sy, r, cut); this.lower(a - 2 * sx, b - 2 * sy, r, cut);
    }
    const a = i + (f > .5 ? 1 : 0), b = j + (g > .5 ? 1 : 0), L = this.live, k = (b * N + a) * 4; let ch = false;
    if (grass > .15) { const t = Math.min(1, run * 1.6 * clamp(load, .3, 1.5)); L[k] += Z(fx - L[k] / 127) * t; L[k + 1] += Z(fy - L[k + 1] / 127) * t; ch = true; }
    if (bare > .1 || grass > .15) { const t = run * (.05 + .30 * rub) * (grass > .15 ? .5 : 1); if (L[k + 2] < 126) { L[k + 2] = Math.min(127, L[k + 2] + Math.max(1, t * (127 - L[k + 2]))); ch = true; } if (L[k + 3] > 0) L[k + 3] = L[k + 3] * (1 - .3 * run); }
    else if (mud > .04) { const m = L[k + 3], want = mud * 127; if (m < want) { L[k + 3] = Math.min(want, m + Math.max(1, (want - m) * .35 * run)); ch = true; } }
    else if (L[k + 3] > 0 && rub > .3) { L[k + 3] = L[k + 3] * (1 - .10 * run); ch = true; }   // clean tyres scrub the road clean again
    if (ch) this.touch(a, b);
  }
  /** Everything as it was before the event. */
  heal() {
    if (!this.used) return; const h = this.W.h; for (let t = 0; t < this.was.length; t++) { const b = this.was[t]; if (!b) continue; const x0 = (t & 63) * TILE, y0 = (t >> 6) * TILE; for (let j = 0; j < TILE; j++) { const o = (y0 + j) * N + x0; h.set(b.subarray(j * TILE, j * TILE + TILE), o); this.live.fill(0, o * 4, (o + TILE) * 4); } this.was[t] = undefined; if (!this.mark[t]) { this.mark[t] = 1; this.stale.push(t); } } this.used = 0;
  }
}
