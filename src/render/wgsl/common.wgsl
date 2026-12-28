struct Frame {
  vp: mat4x4f, vpn: mat4x4f, pvp: mat4x4f, ivp: mat4x4f,
  eye: vec3f, time: f32, right: vec3f, near: f32, up: vec3f, dt: f32, fwd: vec3f, frame: f32,
  res: vec4f, jit: vec4f, sun: vec3f, day: f32, sunCol: vec3f, expo: f32,
  sh: array<vec4f, 9>, casc: array<mat4x4f, 4>, cinfo: array<vec4f, 4>, wind: vec4f, misc: vec4f, land: vec4f, sea: vec4f, gust: array<vec4f, 4>,   // gust: cars that stir the air, place and speed | land: place (0 red plateau, 1 quarry, 2 beach, 3 harbour, 4 speedway, 5 snow), night, number of lamps, 1 = there is a list of them for every square of the picture | sea: size of the waves, of the swell that runs up the shore, 1 = dark harbour water, 1 = there is a sea
}
struct Lamp { p: vec4f, c: vec4f, d: vec4f, k: vec4f }   // place, reach | colour, shadow picture + 1 | direction, cosine of the edge (-2: shines all round) | cosine of the full middle, strength of the shadow, pattern of headlamps
struct Lamps { l: array<Lamp, 48>, m: array<mat4x4f, 4> }
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var sRep: sampler; @group(0) @binding(2) var sCl: sampler;
@group(0) @binding(3) var tHeight: texture_2d<f32>; @group(0) @binding(4) var tFar: texture_2d<f32>;
@group(0) @binding(5) var tMaskA: texture_2d<f32>; @group(0) @binding(6) var tMaskB: texture_2d<f32>; @group(0) @binding(7) var tLat: texture_2d<f32>; @group(0) @binding(8) var tNrm: texture_2d<f32>; @group(0) @binding(9) var tNoise: texture_2d<f32>; @group(0) @binding(10) var tTread: texture_2d<f32>; @group(0) @binding(11) var sNear: sampler;   // tTread: what wheels did to the ground: way the grass lies (xy), earth turned over, dirt brought here
const PI = 3.14159265; const WORLD = 1024.;
fn sq(x: f32) -> f32 { return x * x; }
fn luma(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }
fn lumah(c: half3) -> half { return dot(c, half3(.2126, .7152, .0722)); }
fn hs(a: half, b: half, c: bool) -> half { return select(a, b, c); }
fn hash1(n: u32) -> f32 { var x = n * 747796405u + 2891336453u; x = ((x >> ((x >> 28u) + 4u)) ^ x) * 277803737u; return f32((x >> 22u) ^ x) / 4294967295.; }
fn hash2(p: vec2f) -> f32 { var q = fract(p * vec2f(.1031, .1030)); q += dot(q, q.yx + 33.33); return fract((q.x + q.y) * q.y); }
fn ign(p: vec2f) -> f32 { return fract(52.9829189 * fract(dot(p + 5.588238 * (F.frame % 64.), vec2f(.06711056, .00583715)))); }
fn octE(n: vec3f) -> vec2f { let q = n.xy / (abs(n.x) + abs(n.y) + abs(n.z)); return select(q, (1 - abs(q.yx)) * select(vec2f(-1), vec2f(1), q >= vec2f(0)), n.z < 0); }
fn octD(e: vec2f) -> vec3f { var v = vec3f(e, 1 - abs(e.x) - abs(e.y)); let t = max(-v.z, 0.); v.x += select(t, -t, v.x >= 0); v.y += select(t, -t, v.y >= 0); return normalize(v); }
fn hInner(p: vec2f) -> f32 { let u = clamp((p / WORLD + .5) * 2048 - .5, vec2f(0), vec2f(2046.99)); let i = vec2i(u); let f = u - vec2f(i); let h = textureGather(0, tHeight, sNear, vec2f(i + 1) / 2048); return mix(mix(h.w, h.z, f.x), mix(h.x, h.y, f.x), f.y); }
fn hFar(p: vec2f) -> f32 { let u = clamp((p / 8192 + .5) * 1024, vec2f(0), vec2f(1023.99)); let i = vec2i(u); var f = u - vec2f(i); f = f * f * (3 - 2 * f); return mix(mix(textureLoad(tFar, i, 0).r, textureLoad(tFar, i + vec2i(1, 0), 0).r, f.x), mix(textureLoad(tFar, i + vec2i(0, 1), 0).r, textureLoad(tFar, i + vec2i(1, 1), 0).r, f.x), f.y); }
fn ground(p: vec2f) -> f32 { let m = max(abs(p.x), abs(p.y)); let k = smoothstep(470., 508., m); if (k <= 0) { return hInner(p); } if (k >= 1) { return hFar(p); } return mix(hInner(p), hFar(p), k); }
// wheel ruts: only a function of the distance from the middle of the track, bent a little, so they run along it
fn bend(p: vec2f) -> f32 { return (textureSampleLevel(tNoise, sRep, p * .011, 0).r - .5) * 2.6; }
fn rut(x: f32, p: vec2f) -> f32 { let a = textureSampleLevel(tNoise, sRep, vec2f(x * .043, .37 + p.x * .00041), 0).b; let b = textureSampleLevel(tNoise, sRep, vec2f(x * .15, .81 + p.y * .0006), 0).a; return a * .65 + b * .35; }
// The ground as it is drawn near the eye stands higher than the one the wheels run on: ridges between the ruts, clods where it was turned over. So wheels sink into soft ground instead of rolling over a flat plate. d: how far from the eye. Gives the height and the slope of the clods
fn clod(p: vec2f) -> f32 { return textureSampleLevel(tNoise, sRep, p * .83, 1.6).b * .65 + textureSampleLevel(tNoise, sRep, p.yx * 1.9 + .3, 1.6).g * .35 - .42; }
fn heaped(a: vec4f, b: vec4f, t: vec4f) -> vec2f { let e = b.b * (1 - a.r); let soft = b.r * e; return vec2f(.075 * e + .11 * soft, (.03 * e + .11 * soft + .17 * saturate(t.z * 1.5 - .1)) * (1 - a.r)); }   // how much of the ridges, how much of the clods
fn relief(p: vec2f, d: f32) -> vec3f {
  if (d > 27 || F.land.x == 4 || max(abs(p.x), abs(p.y)) > 470) { return vec3f(0); } let uv = p / WORLD + .5; let b = textureSampleLevel(tMaskB, sCl, uv, 0); let k = heaped(textureSampleLevel(tMaskA, sCl, uv, 0), b, textureSampleLevel(tTread, sCl, uv, 0)); if (k.x + k.y < .004) { return vec3f(0); }
  var z = 0.; var r = .5; var g = vec2f(0); if (k.x > .002) { r = rut(textureSampleLevel(tLat, sCl, uv, 0).r + bend(p), p); z = smoothstep(.36, .62, r) * k.x; } if (k.y > .002) { let c = clod(p); z += max(c + .08, 0.) * k.y; g = vec2f(clod(p + vec2f(.1, 0)) - c, clod(p + vec2f(0, .1)) - c) * 10. * k.y; } if (b.r * b.b > .3) { z *= smoothstep(.78, .52, b.r * .72 + .02 + (.5 - r) * .95 + (textureSampleLevel(tNoise, sRep, p * .031, 0).a - .5) * .5); } /* water lies level */ return vec3f(min(z, .19), g) * smoothstep(27., 15., d);
}
fn farNormal(p: vec2f) -> vec3f { return normalize(vec3f(hFar(p - vec2f(8, 0)) - hFar(p + vec2f(8, 0)), hFar(p - vec2f(0, 8)) - hFar(p + vec2f(0, 8)), 16)); }
// how far a point moved over the picture since the last one. p: the point that is painted (the picture's own shake taken off, it is where the thing stands now), prev: x, y and w of where it stood
fn velocity(p: vec4f, prev: vec3f) -> vec2f { return (p.xy - F.jit.xy) * F.res.zw - .5 - prev.xy / prev.z * vec2f(.5, -.5); }
struct GB { @location(0) a: vec4f, @location(1) n: vec4f, @location(2) m: vec4f, @location(3) v: vec2f }
// kinds of matter: 0 plain, 1 paint with clear coat (m.y = strength), 2 leaves (m.y = light through; .46: twigs of a crown, where light goes from leaf to leaf and the shade is green, not black), 3 glowing (m.z)
fn octEh(n: half3) -> half2 { let q = n.xy / (abs(n.x) + abs(n.y) + abs(n.z)); return select(q, (1 - abs(q.yx)) * select(half2(-1), half2(1), q >= half2(0)), n.z < 0); }
fn gbh(albedo: half3, kind: half, n: half3, rough: half, metal: half, ao: half, y: half, glow: half, wet: half, vel: vec2f) -> GB { return GB(vec4f(half4(albedo, kind / 255.)), vec4f(half4(octEh(n), rough, metal)), vec4f(half4(ao, y, glow, wet)), vel); }
fn gb(albedo: vec3f, kind: f32, n: vec3f, rough: f32, metal: f32, ao: f32, y: f32, glow: f32, wet: f32, vel: vec2f) -> GB { return GB(vec4f(albedo, kind / 255.), vec4f(octE(n), rough, metal), vec4f(ao, y, glow, wet), vel); }
// the air that a car pushes aside and drags along behind it, about a third of a second long
fn wake(p: vec2f) -> vec2f { var o = vec2f(0); for (var i = 0; i < 4; i++) { let g = F.gust[i]; let v2 = dot(g.zw, g.zw); if (v2 < 4.) { break; } let d0 = p - g.xy; if (dot(d0, d0) > 400.) { continue; } let s = clamp(dot(d0, g.zw) / v2, -.34, 0.); let d = d0 - g.zw * s; let q = dot(d, d); if (q > 20.) { continue; } let k = (1 - q / 20.) * (1 + s * 2.); let sp = min(sqrt(v2), 40.); o += (d * .10 + g.zw / sp * .55) * k * sp * .05; } return o; }
fn breeze(p: vec3f, w: f32, t: f32) -> vec3f { let g = textureSampleLevel(tNoise, sRep, p.xy * .006 - F.wind.xy * t * .035, 0).rg - .5; let s = sin(t * 2.3 + p.x * .7 + p.y * .9) * .3 + sin(t * 5.1 + p.x * 2.1 - p.y * 1.7) * .12; return vec3f(F.wind.xy * (g.x * 1.4 + .25 + s * (.5 + g.y)), -.15 * abs(g.x)) * w * F.wind.z; }
// the same for this picture and the one before it, with one look at the gusts: in a sixtieth of a second they move less than a thousandth of the noise
struct Airs { now: vec3f, was: vec3f }
// what the wind does at a place, for all heights: along it now, along it in the picture before, down
fn gusts(p: vec3f) -> vec3f { let t = F.time; let g = textureSampleLevel(tNoise, sRep, p.xy * .006 - F.wind.xy * t * .035, 0).rg - .5; let k = p.x * .7 + p.y * .9; let j = p.x * 2.1 - p.y * 1.7; let s = sin(vec2f(t, t - F.dt) * 2.3 + k) * .3 + sin(vec2f(t, t - F.dt) * 5.1 + j) * .12; return vec3f(g.x * 1.4 + .25 + s * (.5 + g.y), -.15 * abs(g.x)); }
fn breezes(p: vec3f, w: f32) -> Airs { let g = gusts(p); let m = w * F.wind.z; return Airs(vec3f(F.wind.xy * g.x, g.z) * m, vec3f(F.wind.xy * g.y, g.z) * m); }
fn stir(p: vec3f) -> vec3f { let wk = wake(p.xy); return vec3f(wk * (1 + .35 * sin(F.time * 19 + p.x * 2.3 + p.y * 3.1)), -.35 * length(wk)); }
// pale dust of the quarry, 0 on the red plateau
fn snowy() -> bool { return F.land.x == 5; }
fn later(a: vec3f, b: vec3f) -> vec3f { if (F.land.x < 6.5) { return a; } return b; }   // the places from number 6 on
#include place6
#include place7
fn pale(p: vec2f) -> f32 { if (F.land.x < .5 || F.land.x > 1.5) { return 0; } let u = p / WORLD + .5; let m = max(abs(p.x), abs(p.y)); return textureSampleLevel(tMaskB, sCl, u, 0).a * saturate(1 - textureSampleLevel(tMaskA, sCl, u, 0).b * 1.6) * smoothstep(505., 470., m); }

// what the ground of the place leaves on things that stand on it, and on cars
fn dustOf(p: vec2f) -> vec3f { if (F.land.x > 5.5) { return later(DUST6, DUST7); } if (F.land.x > 4.5) { return vec3f(.70, .74, .80); } if (F.land.x > 3.5) { return vec3f(.255, .190, .122); } if (F.land.x > 2.5) { return vec3f(.155, .135, .112); } if (F.land.x > 1.5) { return vec3f(.49, .385, .255); } return mix(vec3f(.215, .098, .046), vec3f(.36, .315, .255), pale(p)); }
fn mud() -> vec3f { if (F.land.x > 5.5) { return later(MUD6, MUD7); } if (F.land.x > 4.5) { return vec3f(.30, .305, .315); } if (F.land.x > 3.5) { return vec3f(.175, .118, .070); } if (F.land.x > 2.5) { return vec3f(.105, .088, .070); } if (F.land.x > 1.5) { return vec3f(.44, .345, .225); } if (F.land.x > .5) { return vec3f(.285, .215, .150); } return vec3f(.225, .098, .045); }
// the speedway: metres outside the middle of its paving (negative: the infield)
fn ring(p: vec2f) -> f32 { return length(vec2f(max(abs(p.x) - 165., 0.), p.y)) - 105.; }
// --- the sea lies at height 0 and comes from the west-north-west: way, length and height of its waves
const WV = array<vec4f, 6>(vec4f(.9135, -.4067, 27., .20), vec4f(.6293, -.7771, 15.5, .11), vec4f(.9998, .0175, 9.1, .060), vec4f(.2924, -.9563, 5.3, .034), vec4f(.8660, .5, 3.1, .020), vec4f(.7660, -.6428, 1.9, .012));
fn offshore(d: f32) -> f32 { return (sqrt(.0016 + .00064 * max(d, 0.)) - .04) / .00032; }   // metres from the water's edge, from the depth
// the swell that breaks on the beach: height, slope towards the sea, foam; `s` metres from the edge
fn swell(s: f32, p: vec2f) -> vec3f {
  let n = textureSampleLevel(tNoise, sRep, p * .0031, 0).rg; let x = fract(s / 23. + F.time / 7.4 + n.r * 2.6); let e = smoothstep(0., 9., s) * smoothstep(175., 45., s) * (.55 + .9 * n.g) * .42 * F.sea.y;
  let back = exp(-x * 3.6); let front = smoothstep(.84, 1., x); let h = max(back - .027, front); let q = select(-3.6 * back, 6 * (x - .84) * (1 - (x - .84) / .16) / .0256, front > back - .027) / 23.; let br = smoothstep(60., 20., s) * smoothstep(0., 3., s) * F.sea.y; return vec3f(h * e, q * e, max(exp(-x * 2.4) * smoothstep(1., .8, x), smoothstep(.93, 1., x)) * br * smoothstep(.25, .75, n.g + .15));
}
fn runup(p: vec2f) -> f32 { let n = textureSampleLevel(tNoise, sRep, p * .0031, 0).r; return .045 + .10 * sin(F.time * .8491 + n * 16.3 + 2.2); }
fn waveShift(p: vec2f) -> f32 { return textureSampleLevel(tNoise, sRep, p * .0021, 0).a * 11; }   // no two crests run quite parallel
/** Height of the water at a place whose ground lies at `g`, `d` metres from the eye. */
fn seaZ(p: vec2f, g: f32, d: f32) -> f32 {
  if (g > 1.) { return -9.; } let s = offshore(-g); var h = 0.; let a = F.sea.x * smoothstep(.2, 5., -g) * smoothstep(420., 160., d); if (a > 0) { let ph = waveShift(p); for (var i = 0; i < 3; i++) { let w = WV[i]; let k = 6.28318 / w.z; h += sin(dot(w.xy, p) * k - sqrt(9.81 * k) * F.time + ph * (1 + f32(i) * .4)) * w.w; } h *= a; }
  if (F.sea.y > .5 && s < 180) { h += swell(s, p).x + runup(p) * exp(-s * .07); } return h;
}
// clouds between the sun and a place: their shadows drift over the land
fn cover(w: vec3f) -> f32 { if (F.land.y > .5) { return 1; } let q = w.xy - F.sun.xy * (w.z / F.sun.z) + F.time * vec2f(5.5, 3.); let n = textureSampleLevel(tNoise, sRep, q * .00171, 0).r * .72 + textureSampleLevel(tNoise, sRep, q * .0067 + .3, 0).g * .28; return 1 - select(.36, .62, F.day > .5) * smoothstep(.55, .66, n); }
