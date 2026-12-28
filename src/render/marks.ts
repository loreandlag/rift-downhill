/**
 * Marks that stay until the event is over. Each square of 24 m has room for 256 stretches of rubber or torn-up earth, so
 * only squares in the view are drawn, each with one call. A straight mark is drawn out instead of being cut into pieces.
 * Light prints of rolling wheels go into a ring of their own and are overwritten in time.
 */
import type { V3 } from '../core/math.ts'; import { sphereIn } from '../core/math.ts';
export const RING = 6000, SIDE = 24, EACH = 256, SLOTS = 320, MARKS = RING + EACH * SLOTS;
/** The end of a mark that a wheel is drawing: left and right edge, metres run, and the stretch that may still be drawn out. */
export interface End { l: V3; r: V3; d: number; at: number; s: V3; e: V3; k: number; kind: number; old: boolean }
export class Marks {
  data = new Float32Array(16 * MARKS); private n = 0; private slot = new Map<number, number>(); private key = new Int32Array(SLOTS).fill(-1); private used = new Uint16Array(SLOTS); private many = new Uint32Array(SLOTS); private high = new Float32Array(SLOTS); private next = 0; private lo = new Int32Array(SLOTS + 1).fill(1e9); private hi = new Int32Array(SLOTS + 1).fill(-1);
  clear() { this.data.fill(0); this.n = 0; this.slot.clear(); this.key.fill(-1); this.used.fill(0); this.many.fill(0); this.next = 0; for (let i = 0; i <= SLOTS; i++) { this.lo[i] = i < SLOTS ? RING + i * EACH : 0; this.hi[i] = i < SLOTS ? RING + i * EACH + EACH - 1 : RING - 1; } }
  get count() { let n = Math.min(this.n, RING); for (const u of this.used) n += u; return n; }
  private place(p: V3): number {
    const k = Math.floor(p[1] / SIDE + 64) * 128 + Math.floor(p[0] / SIDE + 64); let s = this.slot.get(k); if (s === undefined) { s = this.next; this.next = (this.next + 1) % SLOTS; if (this.key[s] >= 0) this.slot.delete(this.key[s]); this.key[s] = k; this.slot.set(k, s); this.used[s] = 0; this.many[s] = 0; this.high[s] = p[2]; }
    const i = this.many[s]++ % EACH; this.used[s] = Math.min(EACH, this.used[s] + 1); return RING + s * EACH + i;
  }
  private touch(i: number) { const s = i < RING ? SLOTS : (i - RING) / EACH | 0; if (i < this.lo[s]) this.lo[s] = i; if (i > this.hi[s]) this.hi[s] = i; }
  /** Carries a mark on to l..r. `strength` 0..1, kind 0 earth, 1 rubber; `stay`: until the end of the event. Returns its new end. */
  draw(last: End | null, l: V3, r: V3, strength: number, kind: number, stay: boolean): End {
    const D = this.data; if (!last) return { l, r, d: 0, at: -1, s: l, e: l, k: strength, kind, old: !stay };
    const x = l[0] - last.l[0], y = l[1] - last.l[1], way = Math.hypot(x, y); let o = last.at * 16;
    if (last.at >= 0 && last.old === !stay && last.kind === kind && Math.abs(last.k - strength) < .14 && D[o + 15] < 2.2) {   // still straight?
      const a = last.l[0] - last.s[0], b = last.l[1] - last.s[1], q = Math.hypot(a, b) || 1; if (Math.abs(a * y - b * x) / q < .018 * way + .004 && Math.abs((l[2] - last.l[2]) / (way || 1) - (last.l[2] - last.s[2]) / q) < .03) { D[o + 8] = l[0]; D[o + 9] = l[1]; D[o + 10] = l[2]; D[o + 11] = last.d + way; D[o + 12] = r[0]; D[o + 13] = r[1]; D[o + 14] = r[2]; D[o + 15] += way; this.touch(last.at); last.l = l; last.r = r; last.d += way; return last; }
    }
    const i = stay ? this.place(l) : this.n++ % RING; o = i * 16; D[o] = last.l[0]; D[o + 1] = last.l[1]; D[o + 2] = last.l[2]; D[o + 3] = strength; D[o + 4] = last.r[0]; D[o + 5] = last.r[1]; D[o + 6] = last.r[2]; D[o + 7] = kind; D[o + 8] = l[0]; D[o + 9] = l[1]; D[o + 10] = l[2]; D[o + 11] = last.d + way; D[o + 12] = r[0]; D[o + 13] = r[1]; D[o + 14] = r[2]; D[o + 15] = way; this.touch(i); return { l, r, d: last.d + way, at: i, s: last.l, e: l, k: strength, kind, old: !stay };
  }
  send(q: GPUQueue, b: GPUBuffer) { for (let s = 0; s <= SLOTS; s++) if (this.hi[s] >= 0) { q.writeBuffer(b, this.lo[s] * 64, this.data, this.lo[s] * 16, (this.hi[s] - this.lo[s] + 1) * 16); this.lo[s] = 1e9; this.hi[s] = -1; } }
  show(p: GPURenderPassEncoder, planes: Float32Array, eye: V3, reach = 150) {
    for (let s = 0; s < SLOTS; s++) { if (!this.used[s]) continue; const k = this.key[s], x = ((k & 127) - 63.5) * SIDE, y = ((k >> 7) - 63.5) * SIDE; if ((x - eye[0]) ** 2 + (y - eye[1]) ** 2 > reach * reach || !sphereIn(planes, x, y, this.high[s], 20)) continue; p.draw(4, this.used[s], 0, RING + s * EACH); } if (this.n) p.draw(4, Math.min(this.n, RING), 0, 0);
  }
}
