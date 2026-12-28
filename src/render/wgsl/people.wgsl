#include common
// How everybody along the trail stands and moves in this picture and in the last one: 18 bones for each of them (pipeline/people.py), worked out once and not for every corner of their body. crowd.wgsl shows it.
// fans: two for each: place, turn | number, size, how lively, which of the eight figures. At the end twelve more for all of them: mood, how far heads follow, place of the one they follow | rhythm to clap to (per second), how many clap along, flashes of cameras, - | and five times what just happened: place, when, reach | how many get up, how many throw their arms up, applause (below 0: hands to the head), how long
@group(1) @binding(0) var<storage, read> fans: array<vec4f>;
@group(1) @binding(1) var<storage, read> figs: array<vec4f>;   // 32 for each figure: 18 joints at rest, hinges of arms and legs (left, right), ways of the left and the right hand (fingers, palm), face, cut of the clothes
@group(1) @binding(2) var<storage, read_write> bones: array<vec4f>;   // 108 for each: 18 times three rows now, the same in the last picture
struct Mind { arm: f32, clap: f32, head: f32 }   // arms up, clapping, hands to the head
struct Hand { p: vec3f, e: vec3f, f: vec3f, n: vec3f }   // where it is, seen from between the shoulders, where the elbow points, the fingers, the palm
fn feel(at: vec2f, s: f32, h1: f32, h2: f32, t: f32, T: u32) -> Mind {
  let m = fans[T].x; let r = fans[T + 1u]; var o = Mind(smoothstep(.55, 1., m) * smoothstep(.62, .95, sin(t * (.5 + .4 * h1) + s * 61.)) * .9, step(h2, r.y), 0.);
  for (var i = T + 2u; i < T + 12u; i += 2u) { let a = fans[i]; let b = fans[i + 1u]; let q = t - a.z; if (q < 0. || q > b.w * 1.6 + 1.6) { continue; }
    let d = distance(at, a.xy); let near = 1. / (1. + sq(d / abs(a.w))); let late = .06 + .34 * h1 * h1 + d / 210.; let e = smoothstep(0., .28, q - late) * smoothstep(b.w * (.7 + .8 * h2) + .8, b.w * (.7 + .8 * h2), q - late); if (e <= 0.) { continue; }
    o.arm = max(o.arm, e * smoothstep(h2 - .15, h2 + .15, b.y * near * 1.15)); o.clap = max(o.clap, e * step(h1, b.z * near)); o.head = max(o.head, e * smoothstep(h2 - .1, h2 + .1, -b.z * near)); }
  o.arm *= 1. - o.head; o.clap *= 1. - step(.1, max(o.arm, o.head)); return o;
}
fn rotX(a: f32) -> mat3x3f { let c = cos(a); let s = sin(a); return mat3x3f(1, 0, 0, 0, c, s, 0, -s, c); }
fn rotY(a: f32) -> mat3x3f { let c = cos(a); let s = sin(a); return mat3x3f(c, 0, -s, 0, 1, 0, s, 0, c); }
fn rotZ(a: f32) -> mat3x3f { let c = cos(a); let s = sin(a); return mat3x3f(c, s, 0, -s, c, 0, 0, 0, 1); }
fn axes(d: vec3f, h: vec3f) -> mat3x3f { let x = normalize(h - d * dot(h, d) + vec3f(1e-6, 0, 0)); return mat3x3f(x, d, cross(x, d)); }
fn mixH(a: Hand, b: Hand, k: f32) -> Hand { return Hand(mix(a.p, b.p, k), mix(a.e, b.e, k), mix(a.f, b.f, k), mix(a.n, b.n, k)); }
/// What the hands do while nothing happens. x: -1 the left one, 1 the right one
fn habit(k: u32, x: f32, t: f32, ph: f32) -> Hand {
  let r = x > 0.; let q = .012 * sin(t * .9 + ph + x);
  switch k {
    case 0u: { return Hand(vec3f(x * .235, .055 + q, -.525), vec3f(x * .35, -1, .1), vec3f(-x * .05, .12, -1), vec3f(-x, -.15, 0)); }   // hanging
    case 1u: { if (r) { return Hand(vec3f(-.115, .205, -.245), vec3f(.7, .25, -.8), vec3f(-1, -.10, .22), vec3f(-.1, -1, .1)); } return Hand(vec3f(.085, .185, -.215), vec3f(-.7, .25, -.8), vec3f(1, .05, .25), vec3f(0, -1, 0)); }   // folded
    case 2u: { return Hand(vec3f(x * .185, .015 + q, -.42), vec3f(x, -.55, 0), vec3f(-x * .55, .55, -.35), vec3f(-x, -.2, 0)); }   // on the hips
    case 3u: { if (r) { return Hand(vec3f(.185, .02, -.42), vec3f(1, -.55, 0), vec3f(-.55, .55, -.35), vec3f(-1, -.2, 0)); } return Hand(vec3f(-.235, .05 + q, -.525), vec3f(-.35, -1, .1), vec3f(.05, .12, -1), vec3f(1, -.15, 0)); }
    case 4u: { return Hand(vec3f(x * .030, .175 + .012 * x, -.445 + q), vec3f(x, -.5, -.1), vec3f(-x * .75, .15, -.6), vec3f(-x * .3, -1, 0)); }   // one in the other
    case 5u: { return Hand(vec3f(x * .185, .070, -.462), vec3f(x * .8, -.8, 0), vec3f(-x * .12, .10, -1), vec3f(-x, -.1, 0)); }   // in the pockets
    case 6u: { if (r) { return Hand(vec3f(.045, .150, .055), vec3f(.5, .3, -1), vec3f(-.35, -.10, .9), vec3f(-.1, -1, .1)); } return Hand(vec3f(.07, .185, -.235), vec3f(-.7, .25, -.8), vec3f(1, .05, .2), vec3f(0, -1, 0)); }   // chin in the hand
    default: { return Hand(vec3f(x * .20, -.085, -.44 + q), vec3f(x, -.6, 0), vec3f(-x * .7, -.15, -.6), vec3f(-x * .2, 1, 0)); }   // behind the back
  }
}
struct Body { r: array<mat3x3f, 18>, p: array<vec3f, 18> }
fn stand(fg: u32, n: u32, live: f32, m: Mind, yaw: f32, far: f32, beat: f32, t: f32) -> Body {
  var B: Body; let s = hash1(n); let h1 = hash1(n + 7919u); let h2 = hash1(n + 104729u); let h3 = hash1(n + 1299709u); let h4 = hash1(n + 15485863u); let h5 = hash1(n + 32452843u); let ph = s * 43.7; let J = fg * 32u; let slow = smoothstep(-.35, .35, sin(t * (.10 + .10 * h1) + ph)) * 2. - 1.;
  let wild = live * (.4 + 1.2 * fans[arrayLength(&fans) - 12u].x); let jumps = m.arm * step(.45, fract(s * 13.7)); let hb = sin(t * (5.4 + 1.4 * h3) + ph); let air = jumps * max(hb, 0.) * (.12 + .10 * h1); let squat = jumps * max(-hb, 0.) * .075 + .002 + .006 * (1. - abs(slow)) + wild * .012 * (1. + sin(t * (3.1 + 2. * h2) + ph));
  // the trunk
  B.r[0] = rotZ(.12 * yaw) * rotY(.055 * slow); B.p[0] = figs[J].xyz + vec3f(.030 * slow + .008 * sin(t * .7 + ph), .004 * sin(t * .5 + ph * 2.), air - squat);
  B.r[1] = B.r[0] * rotZ(.10 * yaw) * rotY(-.060 * slow) * rotX(-(.03 + .05 * h1 + .05 * m.clap - .07 * m.arm + .05 * m.head)); B.p[1] = B.p[0] + B.r[0] * (figs[J + 1u].xyz - figs[J].xyz);
  B.r[2] = B.r[1] * rotZ(.22 * yaw) * rotY(-.035 * slow + .05 * m.arm * hb) * rotX(-.05 + .012 * sin(t * (1.3 + .4 * h2) + ph) - .06 * m.arm); B.p[2] = B.p[1] + B.r[1] * (figs[J + 2u].xyz - figs[J + 1u].xyz);
  B.r[3] = B.r[2] * rotZ(.56 * yaw + .05 * sin(t * .43 + ph * 3.) * (1. - .6 * m.clap)) * rotY(.04 * sin(t * .31 + ph)) * rotX(.02 + .07 * h2 - .10 * m.arm + .24 * m.head - .02 * sin(t * .8 + ph)); B.p[3] = B.p[2] + B.r[2] * (figs[J + 3u].xyz - figs[J + 2u].xyz);
  let mid = B.p[2] + B.r[2] * ((figs[J + 6u].xyz + figs[J + 7u].xyz) * .5 - figs[J + 2u].xyz); let one = h4 < .34;
  let item = select(select(select(0u, 3u, h5 < .20), 2u, h5 < .15), 1u, h5 < .09); let k0 = u32(h4 * 7.99);
  for (var i = 0u; i < 2u; i++) { let x = f32(i) * 2. - 1.; let c = 4u + i; let u = 6u + i; let l = 8u + i; let w = 10u + i; var H = habit(k0, x, t, ph);
    if (item == 1u) { let a = Hand(vec3f(x * .035 + .02, .345 - .012 * f32(1u - i), .085 + .006 * sin(t * 1.1 + ph)), vec3f(x * .7, .1, -1), vec3f(-x * .25, .25, 1), vec3f(-x * .5, -1, .25)); if (i == 1u || h1 > .4) { H = a; } }   // films it
    if (item == 2u && i == 1u) { let sh = .25 + .75 * max(m.clap, smoothstep(70., 30., far)); H = Hand(vec3f(.23, .30, .02 + .10 * sh + .045 * sh * sin(t * 21. + ph)), vec3f(1, -.3, -.8), vec3f(0, 1, .35 * sin(t * 21. + ph + .8) * sh), vec3f(-1, 0, 0)); }   // rings a bell
    if (item == 3u && i == 1u) { let sw = sin(t * (2.1 + h1) + ph); H = Hand(vec3f(.26 + .10 * sw, .24, .18), vec3f(1, .1, -.7), vec3f(0, 1, 0), vec3f(-1, .1, .38 * sw)); }   // waves a flag
    let free = !(i == 1u && item > 0u) && !(item == 1u && h1 > .4);
    if (free) {
      let open = abs(sin(t * 3.14159 * beat + ph * step(4.5, beat))); let over = step(.72, h3) * .42; let cl = Hand(vec3f(x * (.022 + .10 * open), .30 - over * .3, -.11 + over), vec3f(x, -.2, -.7), vec3f(-x * .12, .8, .62), vec3f(-x, .05, 0)); H = mixH(H, cl, m.clap);
      if (h5 > .90) { H = mixH(H, Hand(vec3f(x * .062, .205, .125), vec3f(x, .2, -.8), vec3f(-x * .05, .45, .9), vec3f(-x, -.1, 0)), m.clap); }   // calls through the hands
      if (i == 1u && h2 < .16) { let a = clamp(yaw, -.9, .9) * .62; H = mixH(H, Hand(vec3f(.10 - sin(a) * .5, cos(a) * .52, .03), vec3f(.6, -.2, -1), vec3f(-sin(a), cos(a), .02), vec3f(-.5, 0, -.8)), smoothstep(48., 24., far) * (1. - m.clap)); }   // points at who comes
      if (!one || i == select(1u, 0u, h4 < .15)) { H = mixH(H, Hand(vec3f(x * (.23 + .05 * sin(t * (3.1 + h2) + ph)), .07 + .05 * hb, .475 + .055 * sin(t * (6.5 + 3. * h1) + ph + x)), vec3f(x, .15, -.15), vec3f(x * .10, .10, 1), vec3f(-x * .3, 1, 0)), m.arm); }
      H = mixH(H, Hand(vec3f(x * .108, .045, .262), vec3f(x, .25, .05), vec3f(-x * .42, -.35, .8), vec3f(-x * .9, -.35, -.2)), m.head);
    }
    let lift = .30 * smoothstep(-.15, .50, H.p.z) + .05 * m.head; let R2 = B.r[2]; B.r[c] = R2 * rotY(-x * lift) * rotZ(x * .25 * smoothstep(.12, .36, H.p.y)); B.p[c] = B.p[2] + R2 * (figs[J + c].xyz - figs[J + 2u].xyz);
    let S = B.p[c] + B.r[c] * (figs[J + u].xyz - figs[J + c].xyz); let a0 = figs[J + l].xyz - figs[J + u].xyz; let b0 = figs[J + w].xyz - figs[J + l].xyz; let a = length(a0); let b = length(b0); let size = (a + b) / .52; let W = mid + R2 * (H.p * size); var d = W - S; let dl = clamp(length(d), .34 * (a + b), .992 * (a + b)); d = normalize(d); let pole = R2 * H.e; let e = normalize(pole - d * dot(pole, d)); let ca = (a * a + dl * dl - b * b) / (2. * a * dl); let E = S + d * a * ca + e * a * sqrt(max(0., 1. - ca * ca)); let G = S + d * dl;
    let du = normalize(E - S); let df = normalize(G - E); let hi = cross(du, d); let hb0 = figs[J + 18u + i].xyz; B.r[u] = axes(du, normalize(hi + 1e-5)) * transpose(axes(a0 / a, hb0)); B.p[u] = S; B.r[l] = axes(df, normalize(hi + 1e-5)) * transpose(axes(b0 / b, hb0)); B.p[l] = E;
    let fd = normalize(df * .35 + normalize(R2 * H.f) * .75); B.r[w] = axes(fd, normalize(R2 * H.n)) * transpose(axes(figs[J + 22u + i * 2u].xyz, figs[J + 23u + i * 2u].xyz)); B.p[w] = G;
    // the legs
    let th = 12u + i; let kn = 14u + i; let ft = 16u + i; let P = B.p[0] + B.r[0] * (figs[J + th].xyz - figs[J].xyz); let l0 = figs[J + kn].xyz - figs[J + th].xyz; let l1 = figs[J + ft].xyz - figs[J + kn].xyz; let la = length(l0); let lb = length(l1); let f0 = figs[J + ft].xyz; let ease = max(0., slow * -x); let out = .06 + .10 * h1 + .16 * ease * h3; let Fz = vec3f(f0.x * (.60 + .20 * h2) + x * .02 * ease, f0.y + ease * .07 * (h3 - .2), f0.z + air * (1. + .25 * x * (h2 - .5)));
    var g = Fz - P; let gl = clamp(length(g), .5 * (la + lb), .9985 * (la + lb)); g = normalize(g); let kp = normalize(vec3f(x * out * .9, 1., 0.)); let q = normalize(kp - g * dot(kp, g)); let cb = (la * la + gl * gl - lb * lb) / (2. * la * gl); let K = P + g * la * cb + q * la * sqrt(max(0., 1. - cb * cb)); let A = P + g * gl; let d0 = normalize(K - P); let d1 = normalize(A - K); let ax = normalize(cross(q, g)) * -1.; let hl = figs[J + 20u + i].xyz; let sg = select(-1., 1., dot(ax, B.r[0] * hl) > 0.); B.r[th] = axes(d0, ax * sg) * transpose(axes(l0 / la, hl)); B.p[th] = P; B.r[kn] = axes(d1, ax * sg) * transpose(axes(l1 / lb, hl)); B.p[kn] = K; B.r[ft] = rotZ(-x * (out - .08)) * rotX(-smoothstep(0., .06, air) * .45); B.p[ft] = A;
  }
  return B;
}
@compute @workgroup_size(16) fn main(@builtin(global_invocation_id) id: vec3u) {
  let ii = id.x; let T = arrayLength(&fans) - 12u; if (ii * 2u >= T) { return; } let a = fans[ii * 2u]; let b = fans[ii * 2u + 1u]; if (distance(a.xy, F.eye.xy) > 340.) { return; }
  let n = u32(b.x); let s = hash1(n); let h1 = hash1(n + 7919u); let h2 = hash1(n + 104729u); let h3 = hash1(n + 1299709u); let fg = u32(b.w); let J = fg * 32u;
  let look = fans[T]; let to = look.zw - a.xy; var yaw = atan2(-to.x, to.y) - a.w; yaw = clamp(yaw - 6.283185 * round(yaw / 6.283185), -1.45, 1.45) * look.y * smoothstep(170., 110., length(to)) * step(h3, .93); let beat = select(4.6 + 1.3 * h3, fans[T + 1u].x, h2 < fans[T + 1u].y);
  let Z = rotZ(a.w); for (var k = 0u; k < 2u; k++) { let t = F.time - F.dt * f32(k); var B = stand(fg, n, b.z, feel(a.xy, s, h1, h2, t, T), yaw, length(to), beat, t);
    for (var i = 0u; i < 18u; i++) { let R = Z * B.r[i]; let p = a.xyz + Z * ((B.p[i] - B.r[i] * figs[J + i].xyz) * b.y); let o = ii * 108u + k * 54u + i * 3u; bones[o] = vec4f(vec3f(R[0].x, R[1].x, R[2].x) * b.y, p.x); bones[o + 1u] = vec4f(vec3f(R[0].y, R[1].y, R[2].y) * b.y, p.y); bones[o + 2u] = vec4f(vec3f(R[0].z, R[1].z, R[2].z) * b.y, p.z); } }
}
