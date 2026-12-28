#include common
@group(1) @binding(0) var tSoft: texture_2d<f32>; @group(1) @binding(1) var gD: texture_depth_2d;
struct O { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> O { let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return O(vec4f(p.x * 2 - 1, 1 - p.y * 2, 0, 1), p); }
// half-size clouds onto the picture; at edges in depth take the neighbour that lies at the same distance
@fragment fn fs(o: O) -> @location(0) vec4f { let sz = vec2f(textureDimensions(tSoft)); let q = o.uv * sz - .5; let i = floor(q); let f = q - i; let far = vec2i(sz) - 1; let i0 = clamp(vec2i(i), vec2i(0), far); let i1 = clamp(vec2i(i) + 1, vec2i(0), far);
  var S = array<vec4f, 4>(textureLoad(tSoft, i0, 0), textureLoad(tSoft, vec2i(i1.x, i0.y), 0), textureLoad(tSoft, vec2i(i0.x, i1.y), 0), textureLoad(tSoft, i1, 0)); if (all(S[0] + S[1] + S[2] + S[3] == vec4f(0))) { return vec4f(0); }   // no dust here, nothing to weigh
  let z = F.near / max(textureLoad(gD, vec2i(o.p.xy), 0), 1e-6); var s = vec4f(0); var k = 0.; for (var c = 0; c < 4; c++) { let d = vec2f(f32(c & 1), f32(c >> 1)); let t = clamp(vec2i(i + d), vec2i(0), far); let zz = F.near / max(textureLoad(gD, min(vec2i((vec2f(t) + .5) / sz * F.res.xy), vec2i(F.res.xy) - 1), 0), 1e-6); let b = mix(1 - f.x, f.x, d.x) * mix(1 - f.y, f.y, d.y); let w = b / (.02 + abs(zz - z) / z) + 1e-5; s += S[c] * w; k += w; } return s / k; }
