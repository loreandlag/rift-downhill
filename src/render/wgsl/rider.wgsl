#include common
// Rider and bike in one mesh, hung on 40 bones: the first 24 are the body, the rest the parts of the bike (src/game/rig.ts).
struct Who { paint: vec4f, trim: vec4f, cloth: vec4f, metal: vec4f, k: vec4f }   // k: layer of the painted clothes, dirt, own number, turbo; trim.w: speed of the air
@group(1) @binding(0) var<storage, read> who: array<Who>; @group(1) @binding(1) var<storage, read> bones: array<vec4f>; @group(1) @binding(2) var kit: texture_2d_array<f32>; @group(1) @binding(3) var suit: texture_2d<f32>;   // suit: slope of the surface, hollows, gloss (pipeline/rider/wear.py)
struct V { @location(0) p: vec3f, @location(1) n: vec2f, @location(2) b: vec4u, @location(3) w: vec4f, @location(4) a: vec4u, @location(5) uv: vec2f }
struct O { @builtin(position) p: vec4f, @location(0) n: half3, @location(1) l: vec3f, @location(2) @interpolate(flat) a: vec4u, @location(3) uv: vec2f, @location(4) w: vec3f, @location(5) prev: vec3f, @location(6) ao: half2, @location(7) @interpolate(flat) id: u32 }
const NB = 40u;
fn at(p: vec4f, o: u32) -> vec3f { return vec3f(dot(bones[o], p), dot(bones[o + 1u], p), dot(bones[o + 2u], p)); }
@vertex fn vs(v: V, @builtin(instance_index) ii: u32) -> O {
  var o: O; let base = ii * NB * 6u; var w = vec3f(0); var w0 = vec3f(0); var n = vec3f(0); let N = octD(v.n); for (var i = 0; i < 4; i++) { if (v.w[i] <= 0) { continue; } let k = base + v.b[i] * 3u; w += at(vec4f(v.p, 1), k) * v.w[i]; w0 += at(vec4f(v.p, 1), k + NB * 3u) * v.w[i]; n += at(vec4f(N, 0), k) * v.w[i]; }
  if (v.a.x == 5u || v.a.x == 6u) {   // loose cloth shivers in the wind of the ride and bellies out at the back
    let W = who[ii]; let sp = W.trim.w; let loose = f32(v.a.z) / 255. * select(1., .55, v.a.x == 6u); let q = v.p.y * 21. + v.p.x * 9. + v.p.z * 6. + W.k.z * 40.; let f = 26. + sp * 1.5; let a = loose * smoothstep(3., 21., sp); let N1 = normalize(n);
    let s1 = sin(vec2f(F.time, F.time - F.dt) * f + q) + .6 * sin(vec2f(F.time, F.time - F.dt) * f * 1.63 - v.p.x * 27. + q * 1.7); w += N1 * a * (.0052 * s1.x + .006); w0 += N1 * a * (.0052 * s1.y + .006); n += normalize(vec3f(n.y, -n.x, .3)) * a * .16 * cos(F.time * f + q);
  }
  o.p = F.vp * vec4f(w, 1); o.prev = (F.pvp * vec4f(w0, 1)).xyw; o.w = w; o.l = v.p; o.n = half3(normalize(n)); o.a = v.a; o.ao = half2(vec2f(f32(v.a.y), f32(v.a.z)) / 255.); o.uv = v.uv; o.id = ii; return o;
}
@vertex fn vsShadow(v: V, @builtin(instance_index) ii: u32) -> @builtin(position) vec4f { let base = ii * NB * 6u; var w = vec3f(0); for (var i = 0; i < 4; i++) { if (v.w[i] > 0) { w += at(vec4f(v.p, 1), base + v.b[i] * 3u) * v.w[i]; } } return F.vp * vec4f(w, 1); }
// a slope of the surface from a height that changes over the picture
fn bump(n: vec3f, w: vec3f, h: f32, k: f32) -> vec3f { let x = dpdx(w); let y = dpdy(w); let a = cross(y, n); let b = cross(n, x); let d = dot(x, a); let g = sign(d) * (dpdx(h) * a + dpdy(h) * b); return normalize(abs(d) * n - k * g + 1e-12); }
fn weave(q: vec2f, fw: f32) -> f32 { let c = cos(q * 6.2832); return c.x * c.y * saturate(1.4 - fw * 3.); }
// the slope written in the picture, laid on the surface along the ways its u and v run
fn sewn(n: vec3f, x: vec3f, y: vec3f, t: vec2f, a: vec2f, b: vec2f, k: f32) -> vec3f { let d = a.x * b.y - a.y * b.x; if (abs(d) < 1e-16) { return n; } let T = (x * b.y - y * a.y) * sign(d); let B = (y * a.x - x * b.x) * sign(d); let q = T - n * dot(n, T); let l = length(q); if (l < 1e-9) { return n; } let t1 = q / l; var b1 = cross(n, t1); b1 *= select(1., -1., dot(b1, B) < 0); let m = (t * 2 - 1.00392) * k; return normalize(t1 * m.x + b1 * m.y + n * sqrt(max(.06, 1 - dot(m, m)))); }
@fragment fn fs(o: O) -> GB {
  let W = who[o.id]; let m = o.a.x; var n = normalize(vec3f(o.n)); let l = o.l; let ns = textureSampleLevel(tNoise, sRep, l.yz * 1.7 + l.x * .9 + W.k.z, 0); let fine = textureSampleLevel(tNoise, sRep, l.yz * 7.1 + l.xy * 3.3, 0); let ao = f32(o.ao.x);
  var c = vec3f(.03); var ro = .5; var me = 0.; var kind = 0.; var y = 0.; let fw = max(length(dpdx(l)), length(dpdy(l)));
  var bh = 0.; var bk = 0.; let dux = dpdx(o.uv); let duy = dpdy(o.uv); let dpdxl = length(dpdx(o.w)) * .7; let dpdyl = length(dpdy(o.w)) * .7; let dwx = dpdx(o.w); let dwy = dpdy(o.w); let wv = o.uv * 1350.; let wf = max(length(dux), length(duy)) * 1350.; var su = vec4f(.5, .5, 1, .5); let on = o.uv.x > 0 && m != 0u && m != 17u && m != 2u && m != 3u && m != 4u; if (on) { su = textureSampleGrad(suit, sRep, o.uv, dux * .8, duy * .8); n = sewn(n, dwx, dwy, su.xy, dux, duy, 1.15); } let gl = su.w - .5; let pt = textureSampleGrad(kit, sRep, o.uv, i32(W.k.x), dux * .8, duy * .8);
  switch m {
    case 0u: { c = vec3f(.018, .018, .019); ro = .86; let g = abs(fract(o.uv.x * 72.) - .5); bh = (smoothstep(.12, .2, g) + fine.r) * saturate(1.2 - fw * 160.); bk = .0009; }   // tyre
    case 1u: { c = vec3f(.62, .63, .65); ro = .30 + .18 * fine.r; me = 1.; }   // bright metal
    case 2u: { c = W.metal.rgb * .9 + .012; ro = .42 + .15 * fine.g; me = .35; if (o.uv.x > 0) { c = mix(c, pt.rgb * .9, pt.a); me *= 1 - pt.a; } }   // black parts, some with a name on them
    case 3u, 4u: {   // frame: two colours, with the name along the tube
      let q1 = l.y + .17 - (l.z - .55) * .30; let q2 = .474 + (l.y + .3) * .10 - l.z; let tail = max(q1, q2); let nose = abs(dot(l.yz - vec2f(.33, .83), vec2f(.80, .60)) + .055) - .011; let fe = max(length(vec2f(dpdxl, dpdyl)), 1e-5); let two = 1 - smoothstep(-fe, fe, tail); let edge = 1 - smoothstep(-fe, fe, abs(tail - .008) - .0032); c = mix(W.paint.rgb, W.trim.rgb, select(max(two, 1 - smoothstep(-fe, fe, nose)), 1., m == 4u)); if (m == 3u) { c = mix(c, vec3f(.015), edge); } if (o.uv.x > 0) { c = mix(c, pt.rgb, pt.a); } kind = 1.; y = .85; ro = .32; me = .10; let chip = smoothstep(.735, .76, textureSampleLevel(tNoise, sRep, l.yz * 9.3 + l.x * 4.1 + W.k.z * 7., 0).b * .6 + ns.a * .4) * smoothstep(.75, .35, l.z); c = mix(c, vec3f(.30, .30, .31), chip); me = mix(me, .8, chip); y *= 1 - chip; }
    case 5u, 6u: {   // jersey and trousers: printed cloth
      c = pt.rgb * (.90 + .16 * ns.g) * mix(.62, 1., su.z); ro = select(.84, .72, m == 6u) + gl * .5; bh = weave(wv, wf) + .8 * fine.b * saturate(1. - wf * .4); bk = .00022; kind = 5.; y = select(1., .55, m == 6u); }
    case 7u: { c = pt.rgb * mix(.45, 1., su.z); ro = .70 + gl * .5; bh = weave(wv * 1.3, wf * 1.3); bk = .00018; kind = 5.; y = .5; }   // gloves
    case 8u: { c = pt.rgb * mix(.45, 1., su.z); ro = .52 + gl * .8 + .12 * fine.g; bh = fine.g; bk = .0002; }   // shoes
    case 9u: { c = vec3f(.022); ro = .9; }   // rubber
    case 10u: {   // helmet: printed shell under clear lacquer, with fine scratches
      c = pt.rgb * mix(.6, 1., su.z); kind = 1.; let scr = smoothstep(.70, .78, textureSampleLevel(tNoise, sRep, vec2f(l.y * 3.1 + l.z * 1.3, l.z * 23. + l.x * 7.), 0).r); y = .95 - .45 * scr; ro = .26 + .22 * scr; c = mix(c, c * .8 + .05, scr * .5); }
    case 11u: { c = vec3f(.020); ro = .92; }   // lining, dark openings
    case 12u: { c = mix(vec3f(.35, .09, .015), vec3f(.02, .16, .32), saturate(l.z * 9. - 11. + n.z)) * .8; kind = 1.; y = 1.; ro = .07; me = .9; }   // mirrored lens
    case 13u: { if (o.uv.x > 0) { c = pt.rgb * mix(.5, 1., su.z); ro = .78; kind = 5.; y = .4; } else { c = W.trim.rgb * .8; ro = .55; } }   // strap
    case 14u: { c = mix(vec3f(.42, .23, .14), vec3f(.16, .078, .045), fract(W.k.z * 3.7)); ro = .5; }   // skin
    case 15u: { c = vec3f(.56, .36, .13); ro = .16; me = 1.; }   // golden fork tubes
    case 16u: { c = vec3f(.46, .46, .47); ro = .26; me = 1.; bh = fine.r; bk = .0002; }   // brake disc
    case 17u: { c = vec3f(.24, .22, .19); ro = .42; me = .9; let q = fract(o.uv.x * 116.); c *= .35 + .9 * smoothstep(.05, .3, abs(q - .5)); }   // chain
    case 18u: { c = vec3f(.10); ro = .35; me = .8; }   // spokes
    default: { c = vec3f(.03); ro = .8; bh = sin(l.x * 900.) * saturate(1. - fw * 400.); bk = .0004; }   // grips
  }
  n = bump(n, o.w, bh, bk);
  // dirt from below, more of it on what turns near the ground
  let low = smoothstep(.95, .05, l.z); let up = smoothstep(.2, .9, n.z) * .25; let k = saturate(W.k.y * (.25 + 1.25 * low + up) * (.45 + 1.1 * ns.r) * 1.35 - .12) * select(1., .55, m == 12u || m == 10u || m == 15u); let spots = smoothstep(.62, .70, fine.a * .6 + ns.g * .4) * saturate(W.k.y * 1.6 * (low + .25)); let d0 = saturate(k + spots * .8);
  let back = exp(-l.x * l.x * 60.) * smoothstep(-.22, -.42, l.y) * smoothstep(.75, .95, l.z) * smoothstep(1.35, 1.0, l.z); let dirt = mix(dustOf(o.w.xy), mud(), .45 + .4 * ns.b); let d = saturate(d0 + back * W.k.y * 2.2 * smoothstep(.40, .62, fine.a * .5 + ns.r * .5) + (1 - su.z) * W.k.y * .7); c = mix(c, dirt * (.75 + .4 * fine.g), d * .88); ro = mix(ro, .92, d); me *= 1 - d; y *= 1 - d;
  let g = clamp(o.w.z - ground(o.w.xy), 0., 1.); if (W.k.w > .02 && m == 0u) { let r = min(distance(l.yz, vec2f(.642, .368)), distance(l.yz, vec2f(-.628, .368))); let hot = W.k.w * exp(-sq((r - .3215) / .0042)); if (hot > .06) { return gb(mix(c, vec3f(1., .36, .06), hot), 3., n, ro, 0., ao, 0., hot * .05, 0., velocity(o.p, o.prev)); } }   // turbo: a thin hot line where tyre and rim meet
  return gb(c, kind, n, clamp(ro, .05, 1.), me, ao * mix(.7, 1., su.z) * mix(.62, 1., smoothstep(0., .5, g)), y, 0., 0., velocity(o.p, o.prev));
}
