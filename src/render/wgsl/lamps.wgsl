#include common
// which lamps can reach each square of 32 x 32 points of the picture: its shallowest and deepest point make a slab, every lamp's ball and cone is tried against it
@group(1) @binding(0) var<uniform> LA: Lamps; @group(1) @binding(1) var gD: texture_depth_2d; @group(1) @binding(2) var<storage, read_write> tiles: array<vec4u>;
var<workgroup> lo: atomic<u32>; var<workgroup> hi: atomic<u32>; var<workgroup> sky: atomic<u32>; var<workgroup> m: array<atomic<u32>, 4>;
fn far(p: vec2f) -> vec3f { let h = F.ivp * vec4f(p.x * F.res.z * 2 - 1, 1 - p.y * F.res.w * 2, 1e-5, 1); return normalize(h.xyz / h.w - F.eye); }
@compute @workgroup_size(8, 8) fn main(@builtin(workgroup_id) id: vec3u, @builtin(local_invocation_id) q: vec3u, @builtin(local_invocation_index) li: u32) {
  if (li == 0) { atomicStore(&lo, 0xffffffffu); atomicStore(&hi, 0u); } workgroupBarrier(); let size = vec2u(F.res.xy); let o = id.xy * 32u; let at = o + q.xy * 4u;
  for (var i = 0u; i < 16u; i++) { let p = at + vec2u(i & 3u, i >> 2u); if (any(p >= size)) { continue; } let z = textureLoad(gD, p, 0); if (z <= 0) { atomicStore(&sky, 1u); } else { let b = bitcast<u32>(z); atomicMin(&lo, b); atomicMax(&hi, b); } }
  workgroupBarrier(); let near = F.near / bitcast<f32>(max(atomicLoad(&hi), 1u)); let deep = F.near / bitcast<f32>(min(atomicLoad(&lo), 0x7f000000u)); let some = atomicLoad(&hi) > 0u; let end = select(deep, 400., atomicLoad(&sky) > 0u);
  let a = vec2f(o); let b = min(a + 32, F.res.xy); let c = array<vec3f, 4>(far(a), far(vec2f(b.x, a.y)), far(vec2f(a.x, b.y)), far(b)); let t = normalize(c[0] + c[1] + c[2] + c[3]); var cs = 1.; let mid = t * (near + deep) * .5 / dot(t, F.fwd); var R = 0.;
  for (var i = 0; i < 4; i++) { cs = min(cs, dot(c[i], t)); let k = 1 / dot(c[i], F.fwd); R = max(R, max(distance(c[i] * near * k, mid), distance(c[i] * deep * k, mid))); } cs -= 1e-5; let sn = sqrt(max(1 - cs * cs, 0.)); R += .05;
  for (var i = li; i < u32(F.land.z); i += 64u) {
    let P = LA.l[i].p; let D = LA.l[i].d; let v = P.xyz - F.eye; let along = dot(v, t); if (sqrt(max(dot(v, v) - along * along, 0.)) * cs - along * sn > P.w) { continue; } let z = dot(v, F.fwd); let bit = 1u << (i & 31u); let w = i >> 5u;
    if (D.w > 0 && z - P.w < end) { atomicOr(&m[w + 2u], bit); } if (!some || z + P.w < near || z - P.w > deep) { continue; } let e = mid - v; let e2 = dot(e, e); if (e2 > sq(P.w + R)) { continue; }
    if (D.w > 0) { let s = dot(e, D.xyz); if (s < -R || D.w * sqrt(max(e2 - s * s, 0.)) - s * sqrt(1 - D.w * D.w) > R) { continue; } } atomicOr(&m[w], bit);
  }
  workgroupBarrier(); if (li == 0) { tiles[id.y * ((size.x + 31u) >> 5u) + id.x] = vec4u(atomicLoad(&m[0]), atomicLoad(&m[1]), atomicLoad(&m[2]), atomicLoad(&m[3])); }
}
