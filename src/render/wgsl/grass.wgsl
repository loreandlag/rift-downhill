#include common
#include tuft
struct O { @builtin(position) p: vec4f, @location(0) n: half3, @location(1) c: half3, @location(2) k: half2, @location(3) prev: vec3f }
@group(1) @binding(1) var<storage, read> live: array<Blade>;   // blades that stand in the view (grasscull)
override SEG: u32 = 4u; override BASE: u32 = 0u;
@vertex fn vs(@builtin(vertex_index) vi: u32, @builtin(instance_index) ii: u32) -> O {
  var o: O; let B = live[ii + BASE]; let q = B.q.xy; let t = f32(vi / 2u) / f32(SEG); let side = f32(vi % 2u) * 2 - 1; let f = unpack2x16snorm(B.f); let hl = unpack2x16float(B.shape); let H = hl.x; let lean = hl.y; let fw = unpack2x16float(B.lay); let fl = fw.x; let er = unpack2x16snorm(B.e); let dry = unpack2x16unorm(B.dry); let gd = dry.x; let tt = unpack2x16unorm(B.tint); let dice = unpack2x16unorm(B.dice); let lawn = select(0., smoothstep(62., 30., ring(q)), F.land.x == 4);
  let L = H * mix(lean * t * (.55 + .75 * t), t * .96, fl); let up = H * t * mix(1 - .42 * lean * t * t, .16, fl); let wd = fw.y * (1 - t * t * .95); let vw = normalize(F.eye.xy - q); let ac = normalize(mix(vec2f(-f.y, f.x), vec2f(-vw.y, vw.x), .55));
  let gw = t * t * H * 1.5 * (1 - .8 * fl); let w1 = B.q + vec3f(f * L + ac * side * wd, up) + B.push * gw; let sw = unpack2x16float(B.sway); let dn = unpack2x16float(B.sink).x; let g = gw * F.wind.z; let w0 = w1 + vec3f(F.wind.xy * sw.y, dn) * g; let w = w1 + vec3f(F.wind.xy * sw.x, dn) * g;
  o.p = F.vp * vec4f(w, 1); o.prev = (F.pvp * vec4f(w0, 1)).xyw;
  // lit as a part of the tuft: light on the side that looks at the sun, shade on the other, dark between the roots
  let nxy = unpack2x16snorm(B.n); let gn = vec3f(nxy, sqrt(max(0., 1 - dot(nxy, nxy)))); o.n = half3(normalize(gn * .72 + vec3f(er * .42 + f * .26 + ac * side * .40, .22)));
  let green = mix(vec3f(.030, .041, .012), vec3f(.150, .182, .048), t) * mix(vec3f(1.16, 1.0, .82), vec3f(.80, .96, 1.02), tt.x); let straw = mix(vec3f(.070, .054, .026), vec3f(.370, .292, .146), t); let gc = mix(green, straw, gd) * (.74 + .40 * dice.x + .24 * tt.y);
  var C = gc * select(vec3f(1), mix(vec3f(.98, 1.0, .84), vec3f(.92, 1.0, .86) * (.72 + .60 * dice.y), lawn) * (1 + .035 * lawn * (smoothstep(-.12, .12, sin(q.x * .6283 + q.y * .02)) * 2 - 1)), F.land.x == 4); if (F.land.x > 5.5) { let v = vec3f(gd, dice.x, t); if (F.land.x < 6.5) { C = blade6(C, v); } else { C = blade7(C, v); } } o.c = half3(C);
  o.k = half2(vec2f(mix(.16, 1., smoothstep(0., .85, t + .12 * length(er))) * (1 - .55 * dry.y), t)); return o;
}
@fragment fn fs(o: O, @builtin(front_facing) ff: bool) -> GB { return gbh(o.c, 2, normalize(o.n), .62, 0, o.k.x, .55, 0, 0, velocity(o.p, o.prev)); }
