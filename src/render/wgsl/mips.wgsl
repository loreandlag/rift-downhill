@group(0) @binding(0) var t: texture_2d<f32>; @group(0) @binding(1) var s: sampler;
struct O { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> O { let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return O(vec4f(p.x * 2 - 1, 1 - p.y * 2, 0, 1), p); }
@fragment fn fs(o: O) -> @location(0) vec4f { return textureSampleLevel(t, s, o.uv, 0); }
// leaves: colour weighted by coverage, coverage a little stronger with every step so that crowns do not get thin far away
@fragment fn fsAlpha(o: O) -> @location(0) vec4f { let q = .5 / vec2f(textureDimensions(t)); var c = vec4f(0); for (var i = 0u; i < 4u; i++) { let a = textureSampleLevel(t, s, o.uv + q * (vec2f(f32(i & 1u), f32(i >> 1u)) * 2 - 1), 0); c += vec4f(a.rgb * (a.a + .004), a.a); } return vec4f(c.rgb / (c.a + .016), min(1., c.a * .25 * 1.07)); }
