#include common
#include env
// snow that falls round the eye: a box of air that goes with it, each flake a short streak from where it was to where it is
@group(1) @binding(2) var gD: texture_depth_2d;
struct O { @builtin(position) p: vec4f, @location(0) uv: vec2f, @location(2) at: vec3f, @location(1) @interpolate(flat) c: vec4f }
const BOX = vec3f(30, 30, 13);
fn drift(h: vec3f, t: f32) -> vec3f { let fall = vec3f(F.wind.xy * F.wind.z * 2.6, -(.85 + .7 * h.x)); return h * BOX * 17.3 + fall * t + vec3f(sin(t * (.9 + h.y) + h.z * 40), cos(t * (.8 + h.z) + h.x * 40), 0) * .28; }
@vertex fn vs(@builtin(vertex_index) vi: u32, @builtin(instance_index) ii: u32) -> O {
  var o: O; o.p = vec4f(0, 0, 0, 1); let h = vec3f(hash1(ii * 3u + 11u), hash1(ii * 3u + 12u), hash1(ii * 3u + 13u)); let q = drift(h, F.time) - F.eye; let w = F.eye + (fract(q / BOX) - .5) * BOX + vec3f(0, 0, 2.); let d = distance(w, F.eye); if (d < .6) { return o; }
  let w0 = w - (drift(h, F.time) - drift(h, F.time - F.dt * .5)); let a = F.vpn * vec4f(w, 1); let b = F.pvp * vec4f(mix(w, w0, 1.), 1); if (a.w < .3 || b.w < .3) { return o; } let pa = a.xy / a.w; var dv = (pa - b.xy / b.w) * F.res.xy * .5 * .5; let px = max(length(dv), 1e-3); let dir = select(vec2f(0, 1), dv / px, px > .5); let size = (.0065 + .0105 * h.y * h.y) * F.jit.z / a.w; let r = max(size, .62); let len = min(px, 90.);
  let c = vec2f(f32(vi & 1u), f32((vi >> 1u) & 1u)) * 2 - 1; let s = (dir * (c.y * (r + len * .5) - len * .5) + vec2f(-dir.y, dir.x) * c.x * r) / (F.res.xy * .5); o.p = vec4f((pa + s) * a.w, a.z, a.w); o.uv = c; o.at = vec3f(vec2f(.5 + .5 * o.p.x / a.w, .5 - .5 * o.p.y / a.w) * F.res.xy, a.w); var al = min(size / r, 1.) * min(1., (2.2 * r + 4.) / (2.2 * r + 4. + len)) * smoothstep(14.5, 9., d) * smoothstep(.6, 2., d); 
  let v = (w - F.eye) / d; let sh = shadowAt(w, vec3f(0), a.xy, 1) * cover(w); var l = F.sunCol * sh * (hg(dot(v, F.sun), .6) * 1.6 + .10) + irr(vec3f(0, 0, 1)) * .30; if (F.land.z > .5) { l += lampsOn(w, a.xy, 1.5) * .05; } o.c = vec4f(l * vec3f(.86, .90, .95), al * .85); return o;
}
@fragment fn fs(o: O) -> @location(0) vec4f { if (F.near / max(textureLoad(gD, vec2i(clamp(o.at.xy, vec2f(0), F.res.xy - 1)), 0), 1e-7) < o.at.z) { discard; } let a = o.c.a * smoothstep(1., .35, length(o.uv * vec2f(1, .96))); if (a < .004) { discard; } return vec4f(o.c.rgb * a, a * .8); }
