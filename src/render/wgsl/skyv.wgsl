#include common
// how far each point of the bare sky moved since the last picture; the passes behind only look it up
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32((i << 1u) & 2u) * 2 - 1, 1 - f32(i & 2u) * 2, 0, 1); }
@fragment fn fs(@builtin(position) p: vec4f) -> @location(3) vec2f { let uv = p.xy * F.res.zw; let h = F.ivp * vec4f(uv.x * 2 - 1, 1 - uv.y * 2, 1e-4, 1); let w = normalize(h.xyz / h.w - F.eye) * 4000 + F.eye; return velocity(p, (F.pvp * vec4f(w, 1)).xyw); }
