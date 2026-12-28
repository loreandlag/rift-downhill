#include common
// the people along the trail: eight figures (pipeline/people.py), each of them with colours, patterns, a cap or sunglasses of their own. How they stand comes from people.wgsl
@group(1) @binding(0) var<storage, read> fans: array<vec4f>;
@group(1) @binding(1) var<storage, read> figs: array<vec4f>;
@group(1) @binding(2) var<storage, read> bones: array<vec4f>;
@group(1) @binding(3) var<storage, read> who: array<u32>;   // which of them are drawn with this mesh
struct V { @location(0) p: vec3f, @location(1) n: vec2f, @location(2) b: vec4u, @location(3) w: vec4f, @location(4) a: vec4u, @location(5) uv: vec2f }   // a: what it is (0 skin, 1 hair, 2 top, 3 trousers, 4 shoes, 5 cap, 6 sleeves, 7 eyes, 8 soles, 9 sunglasses, 10 woollen hat, 11 phone, 12 bell, 13 flag, 14 its pole), light, how loose, how far behind the hairline
struct O { @builtin(position) p: vec4f, @location(0) n: half3, @location(1) @interpolate(flat) part: vec2u, @location(2) prev: vec3f, @location(3) uv: vec2f, @location(4) l: vec3f, @location(5) w: vec3f, @location(6) ao: f32, @location(7) @interpolate(flat) h: vec4f, @location(8) rn: half3, @location(9) edge: f32 }
fn at(p: vec4f, o: u32) -> vec3f { return vec3f(dot(bones[o], p), dot(bones[o + 1u], p), dot(bones[o + 2u], p)); }
fn cloth(h: f32, k: f32) -> vec3f { var P = array<vec3f, 16>(vec3f(.66, .65, .62), vec3f(.028, .030, .036), vec3f(.44, .040, .032), vec3f(.040, .075, .22), vec3f(.62, .40, .05), vec3f(.07, .16, .09), vec3f(.19, .20, .22), vec3f(.60, .19, .045), vec3f(.11, .26, .44), vec3f(.34, .26, .17), vec3f(.05, .055, .085), vec3f(.46, .45, .44), vec3f(.52, .16, .22), vec3f(.06, .30, .30), vec3f(.70, .69, .66), vec3f(.20, .085, .19)); let c = P[u32(h * 15.99)]; return mix(vec3f(luma(c)), c, .84) * (.66 + .42 * k); }
fn has(part: u32, n: u32, fg: u32) -> bool {   // who wears or holds it
  let h5 = hash1(n + 32452843u); let h6 = hash1(n + 49979687u); let h7 = hash1(n + 67867967u);
  switch part { case 5u: { return !snowy() && h6 < .38; } case 10u: { return snowy() && h6 < .78; } case 9u: { return h7 < .30 && F.day > .5; } case 11u: { return h5 < .09; } case 12u: { return h5 >= .09 && h5 < .15; } case 13u, 14u: { return h5 >= .15 && h5 < .20; } default: { return true; } }
}
@vertex fn vs(v: V, @builtin(instance_index) k: u32) -> O {
  let ii = who[k]; let b = fans[ii * 2u + 1u]; let n = u32(b.x); let fg = u32(b.w); let N = octD(v.n); let base = ii * 108u; var o: O; if (!has(v.a.x, n, fg)) { return o; }
  var p = v.p; let ey = figs[fg * 32u + 26u]; if (v.a.x == 1u && (has(5u, n, fg) || has(10u, n, fg))) { p -= N * .020 * smoothstep(ey.y + .015, ey.y + .05, p.z + (ey.z - p.y) * .22); }   // pressed down by the cap
  if (v.a.x == 13u) { let u = v.uv; let q = F.time * 7.4 - u.x * 6.2 + b.x; p += N * select(-1., 1., dot(N, figs[fg * 32u + 25u].xyz) > 0.) * u.x * .10 * sin(q + u.y * 1.4); p.z -= u.x * u.x * .10; }
  var w = vec3f(0); var w0 = vec3f(0); var m = vec3f(0); for (var i = 0; i < 4; i++) { if (v.w[i] <= 0) { continue; } let q = base + v.b[i] * 3u; w += at(vec4f(p, 1), q) * v.w[i]; w0 += at(vec4f(p, 1), q + 54u) * v.w[i]; m += at(vec4f(N, 0), q) * v.w[i]; }
  let wind = f32(v.a.z) / 255. * .006; let f = sin(F.time * 5.1 + v.p.x * 14. + v.p.z * 9. + b.x) + .5 * sin(F.time * 11.3 + v.p.x * 31. + b.x); w += normalize(m) * wind * f; w0 += normalize(m) * wind * f;
  o.p = F.vp * vec4f(w, 1); o.prev = (F.pvp * vec4f(w0, 1)).xyw; o.w = w; o.l = v.p; o.n = half3(normalize(m)); o.rn = half3(N); o.part = vec2u(v.a.x, ii); o.uv = v.uv; o.ao = f32(v.a.y) / 255.; o.edge = f32(v.a.w) / 255.; o.h = vec4f(hash1(n), hash1(n + 7919u), hash1(n + 104729u), hash1(n + 1299709u)); return o;
}
@vertex fn vsShadow(v: V, @builtin(instance_index) k: u32) -> @builtin(position) vec4f { let ii = who[k]; let b = fans[ii * 2u + 1u]; if (!has(v.a.x, u32(b.x), u32(b.w))) { return vec4f(0); } var w = vec3f(0); for (var i = 0; i < 4; i++) { if (v.w[i] > 0) { w += at(vec4f(v.p, 1), ii * 108u + v.b[i] * 3u) * v.w[i]; } } return F.vp * vec4f(w, 1); }
fn bump(n: vec3f, w: vec3f, h: f32, k: f32) -> vec3f { let x = dpdx(w); let y = dpdy(w); let a = cross(y, n); let b = cross(n, x); let d = dot(x, a); let g = sign(d) * (dpdx(h) * a + dpdy(h) * b); return normalize(abs(d) * n - k * g + 1e-12); }
fn hairOf(tone: f32, h: f32, old: bool) -> vec3f { if (old) { return mix(vec3f(.30, .29, .28), vec3f(.52, .51, .49), h); } let dark = vec3f(.014, .010, .008); return mix(dark, mix(vec3f(.085, .045, .020), vec3f(.36, .23, .10), h * h), (1. - smoothstep(.15, .45, tone)) * smoothstep(.30, .8, h)); }
@fragment fn fs(o: O) -> GB {
  let part = o.part.x; let b = fans[o.part.y * 2u + 1u]; let J = u32(b.w) * 32u; let l = o.l; let ey = figs[J + 26u]; let mo = figs[J + 27u]; let cut = figs[J + 28u]; let chest = figs[J + 2u].xyz; let woman = cut.z > .5; let topk = u32(cut.w + .5); let hr = figs[J + 29u]; let old = hr.z > .5;
  let h = o.h; var n = normalize(vec3f(o.n)); let fw = max(length(dpdx(l)), length(dpdy(l))); let near = smoothstep(.012, .003, fw); let ns = textureSampleLevel(tNoise, sRep, l.xz * 1.9 + l.y * .8 + h.x * 7., 0); let fine = textureSampleLevel(tNoise, sRep, l.xz * 7.3 + l.xy * 3.1 + h.y * 3., 0);
  let tone = clamp(hr.x + (h.x - .5) * .34, 0., 1.); let skin = mix(mix(vec3f(.49, .285, .20), vec3f(.33, .18, .11), saturate(tone * 2.)), vec3f(.095, .048, .030), saturate(tone * 2. - 1.)); let hair = hairOf(tone, h.z, old);
  var c = vec3f(.05); var ro = .8; var me = 0.; var kind = 0.; var y = 0.; var ao = o.ao; var bh = 0.; var bk = 0.; var glow = 0.; let c1 = cloth(h.z, h.w); let c2 = cloth(h.y, h.x);
  let front = o.rn.y > 0; let folds = ns.r * .7 + fine.g * .3;
  switch part {
    case 0u: {
      c = skin * (.88 + .24 * ns.g); ro = .50; let f = l.xz; let ax = abs(f.x); let face = front && l.z > mo.x - .06 && l.z < ey.y + .09;   // blood under the cheeks and the nose, hollows of the eyes, brows, lips, what a razor leaves
      if (snowy() && l.z < 1.1 && ax > .3) { c = c2 * .5; ro = .85; kind = 5.; y = .4; }
      if (face) {
        let red = exp(-dot((vec2f(ax, f.y) - vec2f(.040, ey.y - .034)) * vec2f(34., 38.), (vec2f(ax, f.y) - vec2f(.040, ey.y - .034)) * vec2f(34., 38.))) + .8 * exp(-(sq(f.x * 70.) + sq((f.y - ey.y + .036) * 60.))); c = mix(c, c * vec3f(1.16, .80, .74), .55 * saturate(red));
        let e = max(fw * .7, .0006); let ex = ax - ey.x; let es = vec2f(ex, f.y - ey.y - .001); c *= 1. - .42 * smoothstep(1.5, .75, length(es / vec2f(.017, .0125)));   // lids and lashes lie in shade
        let bz = ey.y + .0215 - 7. * sq(ex + .004) - .002 * step(ex, 0.); let bt = select(.0046, .0030, woman) * (1. - .5 * smoothstep(.0, .024, ex)); let hatch = .75 + .5 * fine.b; c = mix(c, mix(hair, skin * .45, .35), .62 * smoothstep(bt + e, bt * .3, abs(f.y - bz)) * smoothstep(.0265, .021, abs(ex + .001)) * hatch);
        let q = vec2f(f.x / mo.y, (f.y - mo.x) / (mo.z * 1.08)); let lip = smoothstep(1.06, .90, abs(q.x) + .0) * smoothstep(1.05, .8, abs(q.y) * (1. + .5 * q.x * q.x)); c = mix(c, select(mix(skin, vec3f(.34, .10, .085), .42), mix(skin * .8, vec3f(.40, .055, .055), .35 + .45 * h.y), woman), lip); ro = mix(ro, .36, lip); c *= 1. - .55 * lip * smoothstep(.16, .04, abs(q.y - .05)) ;
        if (!woman && h.y > .40) { let bd = smoothstep(ey.y - .035, ey.y - .062, f.y + .10 * max(0., .035 - ax) - .5 * max(0., ax - .045)) * (1. - lip) ; let full = step(.70, h.y); c = mix(c, hair, bd * mix(.22, .82, full) * (.75 + .5 * fine.r)); ro = mix(ro, .8, bd * full); }
      }
      c = mix(c, c * vec3f(1.12, .86, .80), .35 * smoothstep(.74, .70, l.z) * step(.3, ax)); bh = fine.b; bk = .00015; kind = 0.;
    }
    case 1u: { let a = atan2(l.x, -(l.y - ey.z + .09)); let st = textureSampleLevel(tNoise, sRep, vec2f(a * 5.5 + l.x * 9., l.z * 1.1 + a * .25), 0); let st2 = textureSampleLevel(tNoise, sRep, vec2f(a * 13. + l.x * 21., l.z * 1.9), 0); if (o.edge < .92 && o.edge * 1.25 < st2.r * .75 + fine.b * .45 - .12) { discard; } c = hair * (.55 + .65 * st.r + .35 * st2.g); bh = st.r * .7 + st2.g * .5; bk = .0042; ro = .46 + .12 * st.b; ao *= .72 + .4 * st.r; }
    case 2u, 6u: {
      c = c1; let v = l.z - chest.z; let u = l.x; let sl = part == 6u; let e = max(fw, .0008); kind = 5.; y = .55; let k = h.y * 8.;
      if (topk == 0u) {   // T-shirts: plain, hoops, a block over the chest, sleeves of another colour, a print
        if (k < 1.6) { c = mix(c, c2, smoothstep(e, -e, abs(fract(v * 9.) - .5) / 9. - .024)); } else if (k < 2.7) { c = mix(c, c2, smoothstep(-e, e, v - .02 + .03 * h.x)); } else if (k < 3.7) { if (sl) { c = c2; } } else if (k < 6.2 && front && !sl) {
          let q = vec2f(u, v - .045) / vec2f(.115, .060); let d = length(max(abs(q) - .55, vec2f(0))) - .45; let band = abs(fract(q.y * 1.6 + q.x * (h.x - .5) * 3. + h.w) - .5); let ink = select(c2, vec3f(.62), luma(c1) < .06); c = mix(c, ink, smoothstep(e * 12., -e * 12., d) * step(.17, band) * .9); }
        bh = folds; bk = .010; ro = .86; }
      else if (topk == 1u) {   // a shirt: checked, its buttons in a row
        let q = abs(fract(vec2f(select(u, l.y * 1.2, sl) * 13., v * 13.)) - .5); let a = smoothstep(.16 + e * 13., .16 - e * 13., q.x); let d = smoothstep(.16 + e * 13., .16 - e * 13., q.y); c = mix(c, c2, .42 * a + .42 * d); if (front && !sl) { c *= 1. - .45 * smoothstep(e, 0., abs(u - .016) - .0008) * near; let bt = length(vec2f(u, (fract(v * 11.) - .5) / 11.)) - .0052; c = mix(c, vec3f(.6), smoothstep(e, -e, bt) * near); } bh = folds; bk = .009; ro = .84; }
      else {   // jackets: smooth shells or quilted, a zip, panels of another colour
        let quilt = (snowy() && h.x > .35) || h.x > .72; if (k < 3.) { c = mix(c, c2, smoothstep(-e, e, v - .035)); } else if (k < 4.5) { c = mix(c, c2, smoothstep(e, -e, v + .13)); } if (sl && k > 6.) { c = c2; }
        if (quilt) { let q = abs(sin(v * 38. + .25 * ns.r)); bh = pow(q, .55) * .9 + folds * .3; bk = .013; ao *= mix(.70, 1., smoothstep(0., .4, q)); } else { bh = folds + .35 * ns.b; bk = .011; }
        if (front && !sl) { c = mix(c, vec3f(.02), smoothstep(e, -e, abs(u) - .0045) * .9); me = .5 * smoothstep(e, -e, abs(u) - .0022) * near; let pk = abs(v + .17 + .5 * (abs(u) - .09)) - .0022; c *= 1. - .55 * smoothstep(e, -e, pk) * step(.055, abs(u)) * step(abs(u), .125) * near; }
        ro = mix(.62, .48, h.w); y = .25; }
      let hm = smoothstep(.0035, .001, abs(l.z - cut.y - .018)); c *= 1. - .22 * hm * near * step(l.z, cut.y + .05); c *= .84 + .30 * ns.b; ao *= .80 + .30 * folds; }
    case 3u: {
      let j = h.x * 7.; let side = abs(l.x) - figs[J + 13u].x; var d = mix(vec3f(.030, .052, .105), vec3f(.105, .165, .26), h.y); if (j > 4.4) { d = mix(vec3f(.018, .019, .022), vec3f(.05, .05, .055), h.y); } if (j > 5.6) { d = mix(vec3f(.30, .235, .155), vec3f(.12, .125, .085), h.y); } let denim = j <= 4.4;
      if (denim) { let worn = smoothstep(.0, .06, l.y - figs[J + 13u].y + .02) * (smoothstep(.50, .62, l.z) * smoothstep(.88, .72, l.z) + .7 * smoothstep(.40, .46, l.z) * smoothstep(.56, .50, l.z)); d = mix(d, d * 1.75 + .02, worn * (.35 + .5 * ns.r)); d *= .82 + .36 * fine.r; }
      c = d; let seam = smoothstep(.0022, .0008, abs(l.y - figs[J + 13u].y - .005)) * step(.03, side) * near; c *= 1. - .35 * seam; kind = 5.; y = .35; bh = folds + .5 * smoothstep(.40, .10, l.z) * abs(sin(l.z * 62. + ns.g * 9.)); bk = .011; ro = .88; ao *= .82 + .28 * folds; c = mix(c, dustOf(o.w.xy), .30 * smoothstep(.22, .06, l.z) * (.5 + ns.r)); }
    case 4u: { let q = h.w * 4.; c = select(select(select(vec3f(.52, .51, .49), vec3f(.03), q > 1.2), c2 * .8, q > 2.4), vec3f(.13, .075, .04), q > 3.3); let lace = step(.5, fract(l.y * 58.)) * smoothstep(.022, .016, abs(abs(l.x) - figs[J + 17u].x - .012)) * step(.075, l.z) * near; c = mix(c, vec3f(.55), lace * .8); c = mix(c, dustOf(o.w.xy), .35 * smoothstep(.10, .02, l.z) + .25 * ns.r); ro = .66; bh = fine.r; bk = .001; }
    case 8u: { c = mix(vec3f(.46), vec3f(.05), step(.6, h.y)); c = mix(c, dustOf(o.w.xy), .55); ro = .85; }
    case 5u: { c = c2; let a = atan2(l.x, l.y - ey.z + .09); if (h.y > .5) { c = select(c, vec3f(.5), abs(a) > .75 && l.z > ey.y + .06); } let badge = front && length((l.xz - vec2f(0, ey.y + .083)) * vec2f(1., 1.25)) < .021; if (badge) { c = select(vec3f(.62), vec3f(.03), luma(c2) > .3); } bh = smoothstep(.02, .0, abs(fract(a * .955 + .5) - .5)) + fine.r * .3; bk = .0011; ro = .82; kind = 5.; y = .4; }
    case 10u: { c = c2; let v = l.z - ey.y; if (h.x > .5) { c = mix(c, c1, step(.5, fract(v * 14.))); } let r = atan2(l.x, l.y - ey.z + .09) * 34.; bh = abs(sin(r)) * .8 + fine.r * .5; bk = .0032; ro = .95; kind = 5.; y = 1.; ao *= .75 + .3 * abs(sin(r)); }
    case 7u: { let r = length(o.uv - vec2f(clamp(-o.uv.x, -.0, .0), 0.)); let iris = mix(vec3f(.045, .022, .010), mix(vec3f(.10, .17, .22), vec3f(.07, .10, .045), h.w), step(.72, h.z) * step(tone, .3)); c = mix(vec3f(.60, .56, .53), iris, smoothstep(.50, .42, r)); c = mix(c, vec3f(.004), smoothstep(.21, .16, r)); c *= .55 + .45 * smoothstep(.55, .0, o.uv.y); ro = .10; }
    case 9u: { c = select(vec3f(.012), vec3f(.02, .05, .07), h.y > .6); ro = .10; kind = 1.; y = 1.; me = .35; }
    case 11u: { c = vec3f(.012); ro = .16; if (dot(vec3f(o.rn), figs[J + 25u].xyz) > .6) { let snap = step(hash1(u32(b.x) * 31u + u32(F.time * 16.) * 7u), fans[arrayLength(&fans) - 11u].z * select(2., .3, F.day > .5)); c = vec3f(.30, .36, .42); kind = 3.; glow = .03 + .9 * snap; } }
    case 12u: { c = vec3f(.50, .36, .13); ro = .34; me = .95; }
    case 13u: { let q = o.uv; let k = u32(h.y * 4.); c = c2; if (k == 0u) { c = select(c1, select(c2, vec3f(.6), q.y < .66), q.y > .33); } else if (k == 1u) { c = select(c1, vec3f(.60), abs(q.y - q.x * .6 - .2) < .13); } else if (k == 2u) { c = select(vec3f(.60), vec3f(.018), (u32(q.x * 7.) + u32(q.y * 5.)) % 2u == 0u); } else { c = mix(c2, vec3f(.6), smoothstep(.02, -.02, length((q - .5) * vec2f(1.45, 1.)) - .27)); } n = select(-n, n, dot(n, F.eye - o.w) > 0.); ro = .8; kind = 5.; y = .5; ao = 1.; }
    default: { c = vec3f(.28, .19, .11); ro = .6; }
  }
  n = bump(n, o.w, bh, bk * near);
  let g = clamp(o.w.z - ground(o.w.xy), 0., 1.); return gb(c, kind, n, clamp(ro, .05, 1.), me, min(ao, 1.) * mix(.60, 1., smoothstep(0., .45, g)), y, glow, 0., velocity(o.p, o.prev));
}
