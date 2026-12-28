#include common
#include env
@group(1) @binding(0) var<uniform> Q: vec4f; @group(1) @binding(1) var tIn: texture_cube<f32>; @group(1) @binding(2) var<uniform> GR: vec4f;
struct O { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> O { let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return O(vec4f(p.x * 2 - 1, 1 - p.y * 2, 0, 1), p); }
fn dirOf(f: f32, uv: vec2f) -> vec3f { let a = uv.x * 2 - 1; let b = 1 - uv.y * 2; switch i32(f) { case 0: { return normalize(vec3f(1, b, -a)); } case 1: { return normalize(vec3f(-1, b, a)); } case 2: { return normalize(vec3f(a, 1, -b)); } case 3: { return normalize(vec3f(a, -1, b)); } case 4: { return normalize(vec3f(a, b, 1)); } default: { return normalize(vec3f(-a, b, -1)); } } }
@fragment fn fsSky(o: O) -> @location(0) vec4f { let d = dirOf(Q.x, o.uv); var s = vec3f(0); for (var i = 0; i < 4; i++) { s += min(sky(normalize(d + vec3f(f32(i & 1) - .5, f32(i >> 1) - .5, .3 * f32(i & 1)) * .006)), vec3f(24)); } return vec4f(mix(GR.rgb, s / 4, smoothstep(-.05, .02, d.z)), 1); }
// GGX lobe, 28 directions round the normal, each read from a smaller copy. They are the same for every point, so the renderer works them out once: way (z = weight), size of the copy
struct Lobe { q: vec4f, l: array<vec4f, 28> }   // q: face, how many, 1 / sum of the weights
@group(1) @binding(0) var<uniform> LB: Lobe;
@fragment fn fsBlur(o: O) -> @location(0) vec4f { let n = dirOf(LB.q.x, o.uv); let up = select(vec3f(0, 0, 1), vec3f(1, 0, 0), abs(n.z) > .9); let t = normalize(cross(up, n)); let b = cross(n, t); var s = vec3f(0); let N = i32(LB.q.y);
  for (var i = 0; i < N; i++) { let q = LB.l[i]; s += min(textureSampleLevel(tIn, sCl, t * q.x + b * q.y + n * q.z, q.w).rgb, vec3f(40)) * q.z; } return vec4f(s * LB.q.z, 1); }
@fragment fn fsHalf(o: O) -> @location(0) vec4f { return vec4f(textureSampleLevel(tIn, sCl, dirOf(Q.x, o.uv), Q.y).rgb, 1); }
