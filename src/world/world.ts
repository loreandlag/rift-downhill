/** The place as numbers: heights, materials, track, things. Used by the physics and by the pictures; needs no browser. */
import { clamp, lerp, sat, smooth, rng, type V3, type Breath } from '../core/math.ts'; import { cloud } from './noise.ts'; import { Soil } from './soil.ts'; import { placeOf } from './places/index.ts'; import { roughen } from './rough.ts';
/** A short way down between two bends: leaves the trail at metre `a`, comes back at metre `b`; `jump` is where the ground drops away on it. */
export interface Cut { a: number; b: number; jump: number; x: number[]; y: number[]; hw: number[] }
/** Something built into the trail at metre `s`; `a` its height. */
export interface Feat { k: 'table' | 'kicker' | 'drop' | 'rollers' | 'whoops' | 'step' | 'gap' | 'high'; s: number; a: number; /** Middle and half width (m) of what does not reach right across; `high`: which side of the spine. */ c?: number; w?: number }
/** Planks above the ground: heights every half metre from corner i, j; null where there are none. */
export interface Deck { i: number; j: number; w: number; h: number; a: number; b: number; z: (number | null)[] }
export interface Meta { size: number; n: number; lo: number; hi: number; length: number; start: number; finish: number; /** 5 snow, 6 canyon, 7 green mountains. */ land: number; /** Height of the sea, size of its waves, of the swell on the shore. */ sea?: number[]; cuts: Cut[]; feats: Feat[];
  /** Metres where one passes under an arch; bridges; crevasses (from, to, middle and half width of the snow that spans them); the spine that parts the way (middle, half width at each metre); the quick lines left and right of it; height of the walls left and right; the stretches. */
  /** What lies across a part of the trail: metre, side it comes from, metres from the middle to where it ends (towards its own side), what (0 trunk, 1 rock, 2 ice, 3 board); where something rolls down: metre, side. */ traps?: number[][]; rolls?: number[][]; hooks?: number[][];
  gates: number[]; decks: Deck[]; holes: { a: number; b: number; c: number; w: number }[]; isl: { c: number[]; w: number[] }; line: number[][]; wall: number[][]; sec: { k: string; a: number; b: number; name: string }[]; track: { x: number[]; y: number[]; z: number[]; hw: number[]; k: number[]; bank: number[]; a: number[] } }
/** Corners of the far map along one side; its cells are 8 m wide. */
export const FARN = 1025;
export interface Files { meta: Meta; height: ArrayBuffer; far: ArrayBuffer; maskA: ArrayBuffer; maskB: ArrayBuffer; lateral: ArrayBuffer; trees: ArrayBuffer; things: ArrayBuffer; solids: number[][] }
export interface Ground {
  asph: number; loose: number; grass: number; wet: number; road: number;
  /** Shares of the bare ground that are sand and gravel; water film on hard ground (0..1); depth of standing water (m); mud lying on hard ground (0..1); deepest that ruts have gone here (m). */
  sand?: number; gravel?: number; film?: number; water?: number; dirty?: number; rut?: number;
  /** Share of snow in the ground, and how much of that is bare ice. */ snow?: number; ice?: number;
}
export const THING = { tyre: 0, barrier: 1, post: 2, barrel: 3, barrelb: 4, cone: 5, hay: 6, rock: 7 } as const;
export class World {
  land: number; sea: boolean; h: Float32Array; far: Float32Array; a: Uint8Array; b: Uint8Array; lat: Int16Array; trees: Float32Array; things: Float32Array; meta: Meta; solids: number[][]; n: number;
  tx: Float32Array; ty: Float32Array; tz: Float32Array; hw: Float32Array; k: Float32Array; dx: Float32Array; dy: Float32Array; as: Float32Array; /** How sharply the trail turns at each metre (1/m), to the right positive. */ bend: Float32Array;
  constructor(f: Files) {
    const m = this.meta = f.meta; this.land = m.land; this.sea = !!m.sea; const q = new Uint16Array(f.height); this.h = new Float32Array(q.length); const s = (m.hi - m.lo) / 65535; for (let i = 0; i < q.length; i++) this.h[i] = m.lo + q[i] * s;
    this.far = new Float32Array(f.far); this.a = new Uint8Array(f.maskA); this.b = new Uint8Array(f.maskB); this.lat = new Int16Array(f.lateral); this.trees = new Float32Array(f.trees); this.things = stacks(new Float32Array(f.things)); this.solids = f.solids; const t = m.track; this.n = t.x.length;
    const F = (a: number[]) => new Float32Array(a); this.tx = F(t.x); this.ty = F(t.y); this.tz = F(t.z); this.hw = F(t.hw); this.k = F(t.k); this.as = F(t.a); this.dx = new Float32Array(this.n); this.dy = new Float32Array(this.n);
    for (let i = 0; i < this.n; i++) { const a = Math.min(i + 1, this.n - 1), b = Math.max(i - 1, 0), x = this.tx[a] - this.tx[b], y = this.ty[a] - this.ty[b], l = Math.hypot(x, y); this.dx[i] = x / l; this.dy[i] = y / l; }
    this.bend = new Float32Array(this.n); for (let i = 4; i < this.n - 4; i++) this.bend[i] = -Math.atan2(this.dx[i - 4] * this.dy[i + 4] - this.dy[i - 4] * this.dx[i + 4], this.dx[i - 4] * this.dx[i + 4] + this.dy[i - 4] * this.dy[i + 4]) / 8;
    for (const d of m.decks ?? []) { this.planks.push({ ...d, z: Float32Array.from(d.z, v => v ?? NaN) }); for (let j = d.j >> 4; j <= (d.j + d.h) >> 4; j++) for (let i = d.i >> 4; i <= (d.i + d.w) >> 4; i++) this.boards[j << 7 | i] = 1; }
    roughen(this); this.soil = new Soil(this);
  }
  /** Bridges, and which squares of 8 m have any. */ private planks: { i: number; j: number; w: number; h: number; a: number; b: number; z: Float32Array }[] = []; private boards = new Uint8Array(128 * 128);
  private plank(x: number, y: number, top: number): number {
    for (const d of this.planks) { const u = (x + 512) * 2 - .5 - d.i, v = (y + 512) * 2 - .5 - d.j; if (u < 0 || v < 0 || u >= d.w - 1 || v >= d.h - 1) continue; const i = u | 0, j = v | 0, f = u - i, g = v - j; if (Number.isNaN(d.z[(j + +(g > .5)) * d.w + i + +(f > .5)])) continue; let z = 0, n = 0; for (let q = 0; q < 4; q++) { const h = d.z[(j + (q >> 1)) * d.w + i + (q & 1)], w = (q & 1 ? f : 1 - f) * (q >> 1 ? g : 1 - g); if (h === h) { z += h * w; n += w; } } if (n > 0 && z / n < top) return z / n; }
    return NaN;
  }
  /** A place to set a bike down near metre s: beside a spine, behind a crevasse. */
  safe(s: number, lat: number): [number, number] {
    const m = this.meta; s = clamp(Math.round(s), 3, this.n - 4); for (const h of m.holes ?? []) if (s > h.a - 5 && s < h.b + 2) s = Math.ceil(h.b) + 3; let hw = Math.max(1, this.hw[s] * .5); for (const d of this.planks) if (s > d.a - 4 && s < d.b + 4) hw = 1.6; lat = clamp(lat, -hw, hw);
    const w = m.isl?.w[s] ?? 0; if (w > .03) { const c = m.isl.c[s], o = w + 2.2; if (Math.abs(lat - c) < o) lat = c + (lat >= c ? o : -o); } return [s, lat];
  }
  /** Has one who is at height z beside metre s fallen off the course: down a cliff, under a bridge, into a crevasse? */
  fallen(s: number, z: number) { const i = clamp(Math.round(s), 0, this.n - 1), low = this.tz[i] - z; if (low > 16) return true; if (low < 3.2) return false; for (const d of this.planks) if (i > d.a - 5 && i < d.b + 5) return true; for (const h of this.meta.holes ?? []) if (i > h.a - 4 && i < h.b + 4) return true; return false; }
  /** The ground that changes under the wheels. */
  soil: Soil;
  /** Works out ahead what the pictures will ask of this place, in short pieces. */
  async ready(breathe: Breath) { this.sp ??= this.spans(); await breathe(); if (!this.st) { const o = this.slopes(); for (let j = 0; j < 1024; j += 32) { this.slope(o, j, j + 32); await breathe(); } this.st = this.up(o); await breathe(); } const g = this.grow(); let q; while (!(q = g.next()).done) await breathe(); return q.value; }
  /** Lowest and highest ground of each square of a tree of squares: level L has 2^L by 2^L of 8192 / 2^L metres. Made when first asked for. */
  get span(): Float32Array[] { return this.sp ??= this.spans(); } private sp?: Float32Array[];
  private spans(): Float32Array[] {
    const o = Array.from({ length: 11 }, (_, L) => new Float32Array(2 * 4 ** L)), n = this.meta.n, put = (L: number, i: number, j: number, a: number, b: number) => { const k = (j << L | i) * 2; if (this.sea) { a = Math.max(a, -1.2); b = Math.max(b, a, a < 1 ? .9 : -9); } o[L][k] = a; o[L][k + 1] = b; };
    const far = (x: number, y: number, s: number): [number, number] => { let a = 1e9, b = -1e9; const c = (v: number) => clamp(Math.floor((v + 4096) / 8), 0, FARN - 1); for (let v = c(y); v <= Math.min(FARN - 1, c(y + s) + 1); v++) for (let u = c(x); u <= Math.min(FARN - 1, c(x + s) + 1); u++) { const h = this.far[v * FARN + u]; if (h < a) a = h; if (h > b) b = h; } return [a, b]; };
    const go = (L: number, i: number, j: number): [number, number] => {
      const s = 8192 >> L, x = i * s - 4096, y = j * s - 4096, m = Math.max(Math.abs(x + s / 2), Math.abs(y + s / 2)), inner = m - s / 2 < 512; let a = 1e9, b = -1e9;
      if (s === 8) { if (m + s / 2 > 470) [a, b] = far(x, y, s); if (inner) { const c = (v: number) => clamp(Math.floor((v / 1024 + .5) * n - .5), 0, n - 1), u1 = Math.min(n - 1, c(x + s) + 1), v1 = Math.min(n - 1, c(y + s) + 1); for (let v = c(y); v <= v1; v++) for (let u = c(x); u <= u1; u++) { const h = this.h[v * n + u]; if (h < a) a = h; if (h > b) b = h; } } if (s > 8) for (let l = L + 1, w = 2; l < 11; l++, w *= 2) for (let q = 0; q < w; q++) for (let p = 0; p < w; p++) put(l, i * w + p, j * w + q, a, b); }
      else for (let q = 0; q < 4; q++) { const [c, d] = go(L + 1, i * 2 + (q & 1), j * 2 + (q >> 1)); if (c < a) a = c; if (d > b) b = d; } put(L, i, j, a, b); return [a, b];
    }; go(0, 0, 0); return o;
  }
  /** The steepest slope (rise over run) in each square of the same tree. Where no slope is steeper than the sun stands high, ground throws no shadow. */
  get steep(): Float32Array[] { return this.st ??= this.steeps(); } private st?: Float32Array[];
  private steeps(): Float32Array[] { const o = this.slopes(); this.slope(o, 0, 1024); return this.up(o); }
  private slopes() { return Array.from({ length: 11 }, (_, L) => new Float32Array(4 ** L)); }
  private slope(o: Float32Array[], from: number, to: number) {
    const n = this.meta.n, per = n / 1024, H = this.h, F = this.far, /* squared */ bend = (a: number, b: number, c: number, d: number, s: number) => { const p = Math.max(Math.abs(b - a), Math.abs(d - c)), q = Math.max(Math.abs(c - a), Math.abs(d - b)); return (p * p + q * q) / (s * s); };
    for (let j = from; j < to; j++) for (let i = 0; i < 1024; i++) {
      const x = i * 8 - 4096, y = j * 8 - 4096, m = Math.max(Math.abs(x + 4), Math.abs(y + 4)); let k = 0; if (m > 460 && m < 520) k = 9;   // here the inner ground passes into the outer one
      else if (m > 500) { const u = Math.min(1023, (x + 4096) >> 3), v = Math.min(1023, (y + 4096) >> 3), q = v * FARN + u; k = Math.sqrt(bend(F[q], F[q + 1], F[q + FARN], F[q + FARN + 1], 8)) * 1.5; /* its curve is smoothed: steeper in the middle */ }
      else { const a = Math.floor((x + 512) * per - .5), b = Math.floor((y + 512) * per - .5), w = 8 * per + 1; for (let v = Math.max(0, b); v < Math.min(n - 1, b + w); v++) for (let u = Math.max(0, a); u < Math.min(n - 1, a + w); u++) { const q = v * n + u, s = bend(H[q], H[q + 1], H[q + n], H[q + n + 1], 1 / per); if (s > k) k = s; } k = Math.sqrt(k); }
      o[10][j << 10 | i] = k;
    }
  }
  private up(o: Float32Array[]) {
    for (let L = 9; L >= 0; L--) for (let j = 0; j < 1 << L; j++) for (let i = 0; i < 1 << L; i++) { const P = o[L + 1], q = (j * 2 << L + 1) + i * 2, r = q + (2 << L); o[L][(j << L) + i] = Math.max(P[q], P[q + 1], P[r], P[r + 1]); }
    return o;
  }
  /** Height of the ground, the same as `ground()` of the shaders. */
  height(x: number, y: number, z = 1e9): number {
    const m = Math.max(Math.abs(x), Math.abs(y)); if (m >= 508) return this.farHeight(x, y); if (this.boards[(y + 512) >> 3 << 7 | (x + 512) >> 3]) { const q = this.plank(x, y, z + 1.1); if (q === q) return q; }
    const n = this.meta.n, u = clamp((x / 1024 + .5) * n - .5, 0, n - 1.001), v = clamp((y / 1024 + .5) * n - .5, 0, n - 1.001), i = u | 0, j = v | 0, f = u - i, g = v - j, o = j * n + i, h = this.h, r = (h[o] * (1 - f) + h[o + 1] * f) * (1 - g) + (h[o + n] * (1 - f) + h[o + n + 1] * f) * g; return m <= 470 ? r : lerp(r, this.farHeight(x, y), smooth(470, 508, m));
  }
  farHeight(x: number, y: number): number { const u = clamp((x / 8192 + .5) * 1024, 0, 1023.99), v = clamp((y / 8192 + .5) * 1024, 0, 1023.99), i = u | 0, j = v | 0; let f = u - i, g = v - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); const o = j * FARN + i, h = this.far; return (h[o] * (1 - f) + h[o + 1] * f) * (1 - g) + (h[o + FARN] * (1 - f) + h[o + FARN + 1] * f) * g; }
  /** Ground, or the water above it. */
  top(x: number, y: number) { const h = this.height(x, y); return this.sea && h < .1 ? .1 : h; }
  normal(x: number, y: number, e = .45, o: V3 = [0, 0, 0]): V3 { const a = this.height(x - e, y) - this.height(x + e, y), b = this.height(x, y - e) - this.height(x, y + e), l = Math.hypot(a, b, 2 * e); o[0] = a / l; o[1] = b / l; o[2] = 2 * e / l; return o; }
  cell(x: number, y: number) { return (clamp((y + 512) | 0, 0, 1023) * 1024 + clamp((x + 512) | 0, 0, 1023)); }
  surface(x: number, y: number, o: Ground): Ground {
    const c = this.cell(x, y) * 4, a = this.a, b = this.b, L = this.land, P = L > 5 ? placeOf(L) : undefined, asph = a[c] / 255; let loose = a[c + 1] / 255, grass = a[c + 2] / 255; const road = b[c + 2] / 255; o.asph = asph; o.road = road; o.wet = b[c] / 255; o.rut = o.water = o.film = o.dirty = 0;
    if (x > -511 && x < 511 && y > -511 && y < 511) { const k = ((y + 512) * 2 | 0) * 2048 + ((x + 512) * 2 | 0), m = this.soil.live, turned = m[k * 4 + 2]; if (turned) { const t = turned / 127; loose += (1 - loose) * t * .30; if (grass > 0) grass *= 1 - .45 * t; } o.dirty = m[k * 4 + 3] / 127; if (this.soil.used) o.rut = this.soil.dug(k); if (L === 5) { o.snow = 1; o.ice = smooth(.34, .72, o.wet) * sat(road * 2.2); o.wet = 0; } if ((L === 3 || P?.film) && o.wet > .2 && road > .1) o.film = .85 * smooth(.15, .85, o.wet); if (o.wet > .2 && road > .02 && L !== 2 && L !== 5) o.water = this.pool(x, y, asph, road) * (1 - .55 * turned / 127) + (o.wet > .5 ? Math.max(0, o.rut) * .6 * (L === 3 || P?.film ? 1 : 1 - asph) : 0); }
    if (this.sea) { const h = .05 - this.height(x, y); if (h > 0) o.water = Math.max(o.water, h); }
    o.loose = loose; o.grass = grass; o.sand = P ? P.sand : L === 2 ? 1 : 0; o.gravel = P ? loose * P.gravel : L === 1 || L === 3 ? loose : 0; return o;
  }
  /** Depth of a puddle (m): where the pictures draw one, by the same clouds of noise. */
  pool(x: number, y: number, asph: number, road: number): number {
    const u = clamp(x + 511.5, 0, 1022.999), v = clamp(y + 511.5, 0, 1022.999), i = u | 0, j = v | 0, f = u - i, g = v - j, o = (j * 1024 + i) * 4, B = this.b, wet = ((B[o] * (1 - f) + B[o + 4] * f) * (1 - g) + (B[o + 4096] * (1 - f) + B[o + 4100] * f) * g) / 255; if (wet < .22) return 0;
    const lat = this.lat[this.cell(x, y)] / 400 + (cloud(x * .011, y * .011, 0) - .5) * 2.6, r = cloud(lat * .043, .37 + x * .00041, 2) * .65 + cloud(lat * .15, .81 + y * .0006, 3) * .35, p = wet * .72 + .02 + (.5 - r) * .65 + (cloud(x * .031, y * .031, 3) - .5) * .5;
    return p < .6 ? 0 : Math.min(.07, (p - .6) * .22) * (1 - .66 * asph) *   // hard ground is flatter than earth: shallow water
      smooth(0, .42, road) * (this.land === 3 || placeOf(this.land)?.film ? .85 : 1 - asph);
  }
  /** Pale dust of the quarry underfoot: 0 on the red plateau, as `pale()` of the shaders. */
  pale(x: number, y: number): number { if (this.land !== 1) return 0; const c = this.cell(x, y) * 4; return this.b[c + 3] / 255 * sat(1 - this.a[c + 2] / 255 * 1.6); }
  lateral(x: number, y: number) { return this.lat[this.cell(x, y)] / 400; }
  /** Nearest metre of the trail; `hint`: look only `span` metres up and down from there, so that a trail that doubles back is not mixed up. */
  nearest(x: number, y: number, hint = -1, span = 30): number { let b = 0, d = 1e18; const n = this.n; if (hint < 0) { for (let i = 0; i < n; i += 4) { const e = (this.tx[i] - x) ** 2 + (this.ty[i] - y) ** 2; if (e < d) { d = e; b = i; } } hint = b; span = 5; } d = 1e18; for (let i = Math.max(0, hint - span), t = Math.min(n - 1, hint + span); i <= t; i++) { const e = (this.tx[i] - x) ** 2 + (this.ty[i] - y) ** 2; if (e < d) { d = e; b = i; } } return b; }
  /** Trees of the far hills, shrubs and tall grass: x y z turn | size, row, colour, 0. */
  /** What nobody mows: weeds, brushwood and young trees along the road, and tufts round the foot of everything that stands. */
  private verge(o: number[], r: () => number, nz: (x: number, y: number) => number) {
    const L = this.land, T = this.things, soil = (x: number, y: number) => { const c = this.cell(x, y) * 4; return { asph: this.a[c] / 255, grass: this.a[c + 2] / 255, wood: this.a[c + 3] / 255, road: this.b[c + 2] / 255 }; };
    const box = new Map<number, number[][]>(); for (const s of this.solids) { const R = Math.hypot(s[2], s[3]); if (R > 60) continue; for (let a = Math.floor((s[0] - R) / 16); a <= (s[0] + R) / 16; a++) for (let b = Math.floor((s[1] - R) / 16); b <= (s[1] + R) / 16; b++) { const k = a * 1000 + b, l = box.get(k); if (l) l.push(s); else box.set(k, [s]); } }
    const inside = (x: number, y: number, m: number) => { for (const s of box.get(Math.floor(x / 16) * 1000 + Math.floor(y / 16)) ?? []) { const c = Math.cos(s[4]), q = Math.sin(s[4]), a = x - s[0], b = y - s[1]; if (Math.abs(a * c + b * q) < s[2] + m && Math.abs(b * c - a * q) < s[3] + m) return true; } return false; };
    const board = (x: number, y: number) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const s of box.get((Math.floor(x / 16) + a) * 1000 + Math.floor(y / 16) + b) ?? []) if (s[2] < .36 && s[3] < .36 && Math.hypot(s[0] - x, s[1] - y) < 15) return true; return false; };   // boards want to be read
    const put = (x: number, y: number, row: number, size: number) => { const z = this.height(x, y); if (this.sea && z < 1.5) return; o.push(x, y, z - .04, r() * 6.28, size, row, r(), 0); };
    const weed = (x: number, y: number, k: number) => { if (L === 5 ? r() < .8 : inside(x, y, .05)) return; put(x, y, 10 + (r() < (L === 2 || L === 5 ? .9 : .55) ? 1 : 0), (.42 + r() * .55) * k); };
    const roof = placeOf(L)?.indoors, ways = this.meta.cuts, onCut = (x: number, y: number) => ways.some(c => c.x.some((u, i) => (u - x) ** 2 + (c.y[i] - y) ** 2 < (c.hw[i] + 1.1) ** 2));
    for (let i = 0; i < this.n; i++) for (const s of [1, -1]) for (let k = 0; k < 7; k++) {
      const e = 1.5 + 19 * Math.pow(r(), 1.5), l = s * (this.hw[i] + e), x = this.tx[i] + this.dy[i] * l + r() - .5, y = this.ty[i] - this.dx[i] * l + r() - .5; if (Math.max(Math.abs(x), Math.abs(y)) > 500 || roof && x > roof[0] && y > roof[1] && x < roof[2] && y < roof[3]) continue; const g = soil(x, y); if (g.road > .12 || g.asph > .45) continue; const j = this.nearest(x, y); if (Math.hypot(this.tx[j] - x, this.ty[j] - y) < this.hw[j] + 1.3 || onCut(x, y)) continue;
      const p = nz(x * 6 + 31, y * 6 - 12), c = r();
      if (L === 5) { if (e > 5.5 && c < .20 && p > -.6 && !inside(x, y, .7)) put(x, y, (r() < .5 ? 14 : 16) + (r() < .5 ? 1 : 0), .07 + .15 * r() * r()); continue; }
      const own = placeOf(L)?.wild, wild = own ? g.grass > .25 ? own[1] * (.55 + .45 * sat(p + .4)) : own[0] : L === 4 ? 0 : g.grass > .25 ? .45 + .55 * sat(p + .4) : L === 2 ? .05 : .16; if (c > wild) continue;
      const seen = i < 60 || i > this.meta.finish - 90;   // nothing tall in front of the stands
      if (!seen && e > 5 && !board(x, y) && r() < (L === 4 ? .02 : .06 + .10 * sat(p)) && !inside(x, y, .8)) put(x, y, r() < .62 ? 8 + (r() < .5 ? 1 : 0) : L === 2 ? 8 : 4 + (r() < .5 ? 1 : 0), L === 2 ? .5 + r() * .5 : r() < .5 ? .45 + r() * .7 : .22 + r() * .16); else weed(x, y, e < 5 ? .75 : 1.05);
    }
    const foot = (x: number, y: number, R: number, n: number) => { for (let k = 0; k < n; k++) { const a = r() * 6.283, d = R * (.9 + r() * .5), X = x + Math.cos(a) * d, Y = y + Math.sin(a) * d, g = soil(X, Y); if (g.road > .12 || g.asph > .85 && r() < .8 || g.grass < .1 && r() < .55 || L === 4 && r() < .75) continue; weed(X, Y, .8); } };
    for (let i = 0; i < T.length; i += 6) { const k = T[i]; if (k === THING.barrier ? r() < .55 : k === THING.post ? r() < .7 : k === THING.rock) foot(T[i + 1], T[i + 2], k === THING.barrier ? .75 : k === THING.rock ? .55 * T[i + 5] : .3, 2); }
    for (const s of this.solids) { const R = Math.hypot(s[2], s[3]); if (R > 9) continue; const c = Math.cos(s[4]), q = Math.sin(s[4]), n = Math.min(9, 2 + R * 2.2); for (let k = 0; k < n; k++) { const u = r() < s[2] / (s[2] + s[3]), a = (u ? r() * 2 - 1 : Math.sign(r() - .5)) * (s[2] + .15 * +!u + .1), b = (u ? Math.sign(r() - .5) : r() * 2 - 1) * (s[3] + .15 * +u + .1); foot(s[0] + a * c - b * q, s[1] + a * q + b * c, .1, 1); } }
  }
  plants(): { data: Float32Array<ArrayBuffer>; near: number } { const g = this.grow(); let q; while (!(q = g.next()).done); return q.value; }
  private *grow(): Generator<void, { data: Float32Array<ArrayBuffer>; near: number }> {
    const o: number[] = [], r = rng(5), t = this.trees; for (let i = 0; i < t.length; i += 6) o.push(t[i], t[i + 1], t[i + 2], t[i + 3], t[i + 4], t[i + 5] * 2 + (r() < .5 ? 1 : 0), r(), 0);
    const nz = (x: number, y: number) => Math.sin(x * .011 + 1.3 * Math.sin(y * .007)) + Math.sin(y * .013 + 1.7 * Math.sin(x * .006 + 2)) + .6 * Math.sin((x + y) * .031);
    const early = this.land < 6 && this.land !== 5;   // woods on the far hills stand where the ground is drawn dark: `groves` in terrain.wgsl is the same function
    for (let k = 0; k < (early ? 64000 : 30000); k++) { if (!(k & 2047)) yield; const a = r() * 6.2832, d = 500 + (early ? 1250 * Math.pow(r(), 1.45) : 1500 * Math.pow(r(), 1.25)), x = Math.cos(a) * d, y = Math.sin(a) * d; if (Math.max(Math.abs(x), Math.abs(y)) < 505 || nz(x, y) < (early ? -.35 + r() * .3 : -.1)) continue; const fh = this.farHeight(x, y); if (this.sea && fh < 1.6) continue; const own = placeOf(this.land), kind = own ? own.far(x, y, fh, nz) : this.land === 5 ? (nz(x * 9, y * 9) > .5 ? 8 : 7) : this.land === 4 ? (nz(x * 1.7 + 50, y * 1.7) > .55 ? 0 : 2) : this.sea && fh < 9 + 4 * nz(x * 3, y * 3) ? 6 : nz(x * 2 + 90, y * 2) > .7 ? 1 : nz(x * 1.5, y + 400) > .2 ? 0 : 2; if (kind < 0) continue; o.push(x, y, fh - .3, r() * 6.28, .85 + r() * .5, kind * 2 + (r() < .5 ? 1 : 0), r(), 0); }
    const near = o.length / 8, g: Ground = { asph: 0, loose: 0, grass: 0, wet: 0, road: 0 };
    for (let k = 0; k < 210000; k++) { if (!(k & 4095)) yield; const x = (r() - .5) * 1000, y = (r() - .5) * 1000; const c = this.cell(x, y) * 4, gr = this.a[c + 2] / 255, fo = this.a[c + 3] / 255; if (gr < .55 || this.land === 4 && Math.hypot(Math.max(Math.abs(x) - 165, 0), y) < 150 && fo < .2) continue; const p = nz(x * 5 + 70, y * 5), sh = r(); if (fo > .3 ? sh < .28 : p > .9 && sh < .06) o.push(x, y, this.height(x, y) - .05, r() * 6.28, .7 + r() * .9, 8 + (r() < .5 ? 1 : 0), r(), 0); else if (p > -.2 && sh < .30 + .4 * sat(p)) o.push(x, y, this.height(x, y) - .03, r() * 6.28, .45 + r() * .65, 10 + (p + r() * .8 > 1.15 ? 1 : 0), r(), 0); }
    yield; this.verge(o, r, nz); yield; return { data: new Float32Array(o), near };
  }
}
/** Every stack of tyres becomes three loose tyres; drums and cones stand on the ground, their origin is their middle. */
const BASE: Record<number, number> = { [THING.barrel]: .44, [THING.barrelb]: .44, [THING.cone]: .3 };
function stacks(t: Float32Array): Float32Array { const o: number[] = [], r = rng(31); for (let i = 0; i < t.length; i += 6) { const [k, x, y, z, a, s] = t.subarray(i, i + 6); if (k !== 0) { o.push(k, x, y, z + (BASE[k] ?? 0) * s, a, s); continue; } for (let j = 0; j < 3; j++) o.push(0, x + (r() - .5) * .05 * j, y + (r() - .5) * .05 * j, z + .088 + j * .180, a + r() * 6, 1); } return new Float32Array(o); }
