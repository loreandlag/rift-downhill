/**
 * The ground as the wheels leave it, brought to the card: heights, slopes and what lies on top (see world/soil.ts), one
 * square of 16 m at a time, the ones nearest to the eye first and never more than a few in one picture.
 */
import { SLOPE } from '../core/lite.ts'; import { type Gpu, texture, TEX, COPY } from '../core/gpu.ts'; import { half, type V3 } from '../core/math.ts'; import type { World } from '../world/world.ts'; import { TILE, TILES } from '../world/soil.ts';
const /* points of the ground in one of what lies on it */ C = SLOPE, N = 2048, RIM = 4, WIDE = TILE + 2 * RIM;
export class Tread {
  /** Way the grass lies (x, y), earth freshly turned over, dirt brought here. */
  live: GPUTexture; private g: Gpu; private W: World; private hT: GPUTexture; private nT: GPUTexture; private hs = new Float32Array(TILE * TILE); private ls = new Int8Array((TILE / C) ** 2 * 4); private ns = [WIDE, WIDE / 2, WIDE / 4].map(n => ({ n, f: new Float32Array(n * n * 3), h: new Uint16Array(n * n * 4) }));
  constructor(g: Gpu, W: World, hT: GPUTexture, nT: GPUTexture) { this.g = g; this.W = W; this.hT = hT; this.nT = nT; this.live = texture(g, N / C, N / C, 'rgba8snorm', TEX | COPY); if (W.soil.used) g.device.queue.writeTexture({ texture: this.live }, this.thin(W.soil.live, 0, N, new Int8Array((N / C) ** 2 * 4)), { bytesPerRow: N / C * 4 }, [N / C, N / C]); }
  /** `wide` by `wide` points from `at` on, every C-th of them. */
  private thin(L: Int8Array, at: number, wide: number, to: Int8Array<ArrayBuffer>) { for (let j = 0, k = 0; j < wide; j += C) for (let i = 0; i < wide; i += C, k += 4) { const o = (at + j * N + i) * 4; to[k] = L[o]; to[k + 1] = L[o + 1]; to[k + 2] = L[o + 2]; to[k + 3] = L[o + 3]; } return to; }
  private odd = 0;
  /** Sends up to `most` squares, by turns the nearest and the one that has waited longest; those further than `reach` metres wait until somebody comes near. */
  send(eye: V3, most: number, reach = 260) {
    const Q = this.W.soil.stale; for (let k = 0; k < most && Q.length; k++) { let best = -1, bd = reach * reach; const old = this.odd++ & 1; for (let i = 0; i < Q.length; i++) { const t = Q[i], x = ((t % TILES) + .5) * 16 - 512 - eye[0], y = ((t / TILES | 0) + .5) * 16 - 512 - eye[1], d = x * x + y * y; if (d < bd) { best = i; if (old) break; bd = d; } } if (best < 0) return; this.one(this.W.soil.take(best)); }
  }
  private one(t: number) {
    const H = this.W.h, L = this.W.soil.live, q = this.g.device.queue, x0 = (t % TILES) * TILE, y0 = (t / TILES | 0) * TILE; for (let j = 0; j < TILE; j++) { const o = (y0 + j) * N + x0; this.hs.set(H.subarray(o, o + TILE), j * TILE); } this.thin(L, y0 * N + x0, TILE, this.ls);
    q.writeTexture({ texture: this.hT, origin: [x0, y0] }, this.hs, { bytesPerRow: TILE * 4 }, [TILE, TILE]); q.writeTexture({ texture: this.live, origin: [x0 / C, y0 / C] }, this.ls, { bytesPerRow: TILE / C * 4 }, [TILE / C, TILE / C]);
    // slopes, with a rim because they look at their neighbours, and the two smaller pictures of them that are seen from near
    const X = Math.min(Math.max(x0 - RIM, 0), N - WIDE), Y = Math.min(Math.max(y0 - RIM, 0), N - WIDE), S = this.ns; let f = S[0].f; for (let j = 0, k = 0; j < WIDE; j++) for (let i = 0; i < WIDE; i++, k += 3) { const x = X + i, y = Y + j, o = y * N + x, a = H[o - (x ? 1 : 0)] - H[o + (x < N - 1 ? 1 : 0)], b = H[o - (y ? N : 0)] - H[o + (y < N - 1 ? N : 0)], l = 1 / Math.sqrt(a * a + b * b + 1); f[k] = a * l; f[k + 1] = b * l; f[k + 2] = l; }
    const fine = SLOPE - 1 /* on a phone the finest of them is not kept */; for (let m = 0; m < 3; m++) { const s = S[m], n = s.n; if (m) { const b = S[m - 1].f, w = S[m - 1].n * 3; for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++, k++) { const o = j * 2 * w + i * 6 + c; s.f[k] = (b[o] + b[o + 3] + b[o + w] + b[o + w + 3]) * .25; } } if (m < fine) continue; f = s.f; const h = s.h; for (let i = 0, k = 0; i < h.length; i += 4, k += 3) { h[i] = half(f[k]); h[i + 1] = half(f[k + 1]); h[i + 2] = half(f[k + 2]); } q.writeTexture({ texture: this.nT, mipLevel: m - fine, origin: [X >> m, Y >> m] }, h, { bytesPerRow: n * 8 }, [n, n]); }
  }
}
