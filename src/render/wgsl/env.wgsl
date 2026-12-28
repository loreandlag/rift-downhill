@group(2) @binding(0) var tShadow: texture_depth_2d_array; @group(2) @binding(1) var sCmp: sampler_comparison; @group(2) @binding(2) var tSkyC: texture_cube<f32>; @group(2) @binding(3) var tProbe: texture_cube<f32>; @group(2) @binding(4) var tSky: texture_2d<f32>; @group(2) @binding(5) var<uniform> LA: Lamps; @group(2) @binding(6) var tSpot: texture_depth_2d_array;
struct Ray { l: vec3f, c: vec3f }   // towards the lamp, light that arrives
// `soft` > 0: for clouds and haze, metres squared the light is spread over; the edges of the headlamp pattern melt too
fn lampAt(i: u32, w: vec3f, soft: f32) -> Ray {
  let P = LA.l[i].p; let D = LA.l[i].d; let d = P.xyz - w; let d2 = dot(d, d); let r2 = P.w * P.w; let cd = -dot(d, D.xyz); if (d2 > r2 || (D.w > 0 && (cd <= 0 || cd * cd <= D.w * D.w * d2))) { return Ray(vec3f(0, 0, 1), vec3f(0)); }   // too far, or outside the cone
  let l = d / sqrt(d2 + 1e-4); var at = sq(saturate(1 - sq(d2 / r2))) / (d2 + .25 + soft);
  if (D.w > -1.5) { let k = LA.l[i].k; let c = max(dot(-l, D.xyz), D.w);
    if (k.z > .5) { let s = normalize(vec2f(D.y, -D.x)); let x = dot(-l.xy, s) / c; let y = (-l.z - D.z * c) / c; at *= (d2 + .25 + soft) / (d2 + 14 + soft); let hi = select(.075, .17, soft > 0); at *= 1.25 * exp(-sq(x / .24) - sq((y + .035) / hi)) * select(1., .55, soft > 0) + (.42 * exp(-sq(x / .62)) + .06) * smoothstep(.10, -.03, y) * exp(min(y, 0.) / .34) + .018; at *= smoothstep(D.w, D.w + .15, c); } else { at *= sq(smoothstep(D.w, k.x, c)) * .92 + .08 * smoothstep(D.w, D.w + .1, c); } }
  return Ray(l, LA.l[i].c.rgb * at);
}
fn lampShadow(i: u32, w: vec3f, n: vec3f, l: vec3f, px: vec2f, taps: i32) -> f32 {
  let s = i32(LA.l[i].c.w) - 1; if (s < 0) { return 1; } let q = LA.m[s] * vec4f(w + n * .05 + l * .07, 1); if (q.w <= 0) { return 1; } let p = q.xy / q.w; if (max(abs(p.x), abs(p.y)) > .995) { return 1; } let uv = p * vec2f(.5, -.5) + .5; let z = q.z / q.w; if (taps == 1) { return mix(1, textureSampleCompareLevel(tSpot, sCmp, uv, s, z), LA.l[i].k.y); }
  let a = ign(px + 5.) * 6.2832; let tu = mat2x2f(cos(a), sin(a), -sin(a), cos(a)) * (1.9 / 1024); var o = 0.; for (var k = 0; k < 6; k++) { o += textureSampleCompareLevel(tSpot, sCmp, uv + tu * V6[k], s, z); } return mix(1, o / 6, LA.l[i].k.y);
}
// all lamps on a cloud or a crumb: no face, only the place
fn lampsOn(w: vec3f, px: vec2f, soft: f32) -> vec3f { var o = vec3f(0); for (var i = 0u; i < u32(F.land.z); i++) { let r = lampAt(i, w, soft); if (r.c.r + r.c.b > 1e-4) { o += r.c * lampShadow(i, w, vec3f(0), r.l, px, 1); } } return o; }
// points of a disc along a golden spiral: 6 and 9 of them, turned as a whole by the caller
const V6 = array<vec2f, 6>(vec2f(0.2886751, 0.0000000), vec2f(-0.3686833, 0.3377463), vec2f(0.0564289, -0.6430260), vec2f(0.4647087, 0.6061181), vec2f(-0.8527888, -0.1508350), vec2f(0.8078259, -0.5138910));
const V9 = array<vec2f, 9>(vec2f(0.2357023, 0.0000000), vec2f(-0.3010287, 0.2757687), vec2f(0.0460740, -0.5250285), vec2f(0.3794331, 0.4948933), vec2f(-0.6962992, -0.1231562), vec2f(0.6595871, -0.4195903), vec2f(-0.2206053, 0.8207043), vec2f(-0.4207669, -0.8101164), vec2f(0.9128648, 0.3333500));
const V4 = array<vec2f, 4>(vec2f(0.3535534, 0.0000000), vec2f(-0.4515430, 0.4136531), vec2f(0.0691110, -0.7875428), vec2f(0.5691496, 0.7423400));
fn shadowAt(w0: vec3f, n: vec3f, px: vec2f, taps: i32) -> f32 {
  let a = ign(px) * 6.2832; let rim = .985 - ign(px + 7.) * .05; for (var i = 0; i < 4; i++) {
    let ci = F.cinfo[i]; let w = w0 + n * ci.y * (1.6 - dot(n, F.sun)) * 1.3; let q = F.casc[i] * vec4f(w, 1); if (max(abs(q.x), abs(q.y)) > rim || q.z < 0 || q.z > 1) { continue; }
    let uv = q.xy * vec2f(.5, -.5) + .5; let bias = ci.z * (1 + f32(i)); if (taps == 1) { return textureSampleCompareLevel(tShadow, sCmp, uv, i, q.z + bias); }
    // how far away is what throws the shadow: the farther, the softer the edge
    var zb = 0.; var nb = 0.; let R = .32 / ci.x; let tu = mat2x2f(cos(a), sin(a), -sin(a), cos(a)); for (var k = 0; k < 6; k++) { let t = uv + tu * V6[k] * R; let z = textureLoad(tShadow, vec2i(clamp(t, vec2f(0), vec2f(.9999)) * $SHADOW), i, 0); if (z > q.z + bias * 1.5) { zb += z; nb += 1; } }
    if (nb < .5) { if (i < 2) { return 1; } zb = q.z; nb = 1; } let gap = max(zb / nb - q.z, 0) * ci.w; let r = clamp(gap * .011 / ci.x, 1.1 / $SHADOW, R); var s = 0.; let tr = tu * r; for (var k = 0; k < taps; k++) { s += textureSampleCompareLevel(tShadow, sCmp, uv + tr * select(V4[k & 3], V9[k], taps == 9), i, q.z + bias); } return s / f32(taps);
  } return 1;
}
fn skyUV(d: vec3f) -> vec2f { let u = F.wind.w - atan2(d.y, d.x) / (2 * PI); return vec2f(fract(u), min((.5 - asin(clamp(d.z, -1., 1.)) / PI) * 2048. / 1088., .985)); }
fn sky(d: vec3f) -> vec3f { return textureSampleLevel(tSky, sRep, skyUV(d), 0).rgb; }
fn irr(n: vec3f) -> vec3f { let s = F.sh; return max(s[0].rgb + s[1].rgb * n.y + s[2].rgb * n.z + s[3].rgb * n.x + s[4].rgb * n.x * n.y + s[5].rgb * n.y * n.z + s[6].rgb * (3 * n.z * n.z - 1) + s[7].rgb * n.x * n.z + s[8].rgb * (n.x * n.x - n.y * n.y), vec3f(.002)); }
fn envSpec(r: vec3f, rough: f32) -> vec3f { return textureSampleLevel(tProbe, sCl, r, sqrt(rough) * 5.2 * sqrt(rough)).rgb; }
fn envBrdf(f0: vec3f, rough: f32, nv: f32) -> vec3f { let c0 = vec4f(-1, -.0275, -.572, .022); let c1 = vec4f(1, .0425, 1.04, -.04); let r = rough * c0 + c1; let a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; let ab = vec2f(-1.04, 1.04) * a + r.zw; return f0 * ab.x + ab.y; }
fn ggx(n: vec3f, v: vec3f, l: vec3f, rough: f32, f0: vec3f) -> vec3f { let h = normalize(v + l); let a = max(rough * rough, .0022); let a2 = a * a; let nh = saturate(dot(n, h)); let nl = saturate(dot(n, l)); let nv = max(dot(n, v), 1e-3); let d = a2 / (PI * sq(nh * nh * (a2 - 1) + 1)); let vis = .5 / (nl * sqrt(nv * nv * (1 - a2) + a2) + nv * sqrt(nl * nl * (1 - a2) + a2) + 1e-5); let f = f0 + (1 - f0) * pow(1 - saturate(dot(v, h)), 5.); return d * vis * f * nl; }
fn hg(c: f32, g: f32) -> f32 { return (1 - g * g) / (4 * PI * pow(1 + g * g - 2 * g * c, 1.5)); }
// a harbour never gets dark: the lamps of the town and the quays stand as a warm haze over the horizon, and wet ground mirrors it
fn town(d: vec3f) -> vec3f { if (F.land.x != 3 || F.land.y < .5) { return vec3f(0); } let side = .62 + .38 * dot(normalize(d.xy + 1e-4), vec2f(.80, -.60)); return vec3f(1., .60, .32) * side * (exp(-max(d.z, 0.) * 9.) * .105 + exp(-max(d.z, 0.) * 3.) * .012); }
fn townUp(n: vec3f) -> vec3f { if (F.land.x != 3 || F.land.y < .5) { return vec3f(0); } return vec3f(1., .70, .44) * (.30 + .70 * n.z * abs(n.z)) * 1.05; }
fn hazeColor(d: vec3f) -> vec3f { if (snowy() && F.day > .5) { return hazeOf(d) * vec3f(.80, .98, 1.26); } return hazeOf(d); }   // clear mountain air over snow is blue
fn hazeOf(d: vec3f) -> vec3f { let c = dot(d, F.sun); let f = normalize(vec3f(d.xy, max(d.z, .0) * .6 + .07)); return textureSampleLevel(tSkyC, sCl, f, 4.2).rgb * .82 + F.sunCol * (hg(c, .72) * .20 + hg(c, .2) * .09) * F.misc.y + town(d); }
fn fogAmount(a: vec3f, b: vec3f) -> f32 { let d = distance(a, b); let H = 95.; let z0 = (a.z + 6) / H; let z1 = (b.z + 6) / H; let k = z1 - z0; let m = select((exp(-z0) - exp(-z1)) / k, exp(-z0), abs(k) < 1e-3); return 1 - exp(-F.wind.z * 0 - d * .00052 * clamp(m, 0., 1.35)); }
