/** Puts the bytes of a packed file back as they were; how they were packed stands in pipeline/pack.mjs. */
const back = (s: Uint8Array, at: number, n: number): Uint32Array => { const o = new Uint32Array(n), b = new Uint8Array(o.buffer); for (let j = 0; j < 4; j++) for (let i = j, e = n * 4; i < e; i += 4) b[i] = s[at++]; return o; };
function steps(z: ArrayBuffer): ArrayBuffer {
  const s = new Uint8Array(z), h = new DataView(z), out = new ArrayBuffer(h.getUint32(4, true)), o = new Uint8Array(out), f = new Float32Array(out, 0, out.byteLength >> 2), u = new Uint32Array(out, 0, out.byteLength >> 2), k = h.getUint32(8, true); let q = 12 + k * 20;
  for (let i = 0; i < k; i++) { const [what, at, n, st, x] = [0, 4, 8, 12, 16].map(c => h.getUint32(12 + i * 20 + c, true));
    if (what === 0) { o.set(s.subarray(q, q + n), at); q += n; } else if (what === 1) { let v = 0; for (let j = 0; j < x; j++) for (let r = at + j, e = r + n * st; r < e; r += st) o[r] = v = v + s[q++] & 255; }
    else { const d = back(s, q, n); q += n * 4; if (what === 2) for (let r = 0, a = at >> 2, v = 0, w = st >> 2; r < n; r++, a += w) f[a] = (v += d[r] >>> 1 ^ -(d[r] & 1)) / x; else if (what === 3) for (let r = 0, a = at >> 2, hi = -1; r < n; r++) { const v = hi + 1 - d[r] >>> 0; u[a + r] = v; if (v > hi) hi = v; }
      else { const a = new Int32Array(n); for (let r = 0; r < n; r++) { a[r] = (d[r] >>> 1 ^ -(d[r] & 1)) + (r % st ? a[r - 1] : 0) + (r >= st ? a[r - st] : 0) - (r % st && r >= st ? a[r - st - 1] : 0); f[(at >> 2) + r] = a[r] / x; } } } } return out;
}
export function unpack(z: ArrayBuffer): ArrayBuffer {
  const s = new Uint8Array(z); if (s[0] !== 82 || s[1] !== 70 && s[1] !== 83) throw Error('unknown packing'); if (s[1] === 83) return steps(z); const way = s[2], k = s[3], w = new DataView(z).getUint32(4, true), b = s.subarray(8), N = b.length; if (!way) return z.slice(8); if (way === 2) for (let i = 1; i < N; i++) b[i] += b[i - 1];
  const n = Math.floor(N / k), o = new Uint8Array(N); for (let j = 0, q = 0; j < k; j++) for (let i = j, e = n * k; i < e; i += k) o[i] = b[q++]; o.set(b.subarray(n * k), n * k);
  if (way > 2) { const a = new Uint16Array(o.buffer); if (way === 3) for (let i = w; i < a.length; i++) a[i] += a[i - w]; else for (let i = 1; i < a.length; i++) a[i] += a[i - 1] + (i >= w ? a[i - w] : 0) - (i > w ? a[i - w - 1] : 0); } return o.buffer;
}
