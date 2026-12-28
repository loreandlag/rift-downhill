// Green mountains: a trail of packed brown earth with roots and stones, meadows, spruce woods, grey rock where it is steep.
fn mix7(s: Spot, w: ptr<function, array<half, 9>>) {
  let road = smoothstep(.05, .5, s.b.b); let bare = 1 - s.a.b;
  (*w)[5] = 0;
  (*w)[0] = bare * (.62 + .45 * s.r) * (1 - .35 * s.a.g);
  (*w)[1] = bare * road * (s.b.r * 1.15 + (1 - s.r) * .22 * s.n0.g);
  (*w)[2] = bare * (.12 + .42 * s.a.g + .20 * (1 - s.r) * road) * (.55 + .9 * s.n1.b);
  (*w)[6] = bare * (.24 + .70 * smoothstep(.44, .66, s.n0.r * .55 + s.n1.g * .45) + .4 * s.a.g);
  (*w)[7] = max((*w)[7], bare * s.a.a * .55 * (1 - .6 * road));
}
fn tint7(i: i32, c: half3, s: Spot) -> half3 {
  if (i == 0) { return mix(half3(lumah(c)), c, .74) * half3(1.06, .96, .84); }
  if (i == 1) { return c * half3(.66, .70, .68); }
  if (i == 2) { return mix(half3(lumah(c)), c, .7) * half3(.98, .80, .62); }
  if (i == 6) { return mix(half3(lumah(c)), c, .8) * half3(.90, .78, .64); }
  if (i == 3) { return c * half3(1.02, .90, .62); }
  if (i == 4) { return c * half3(.96, .92, .70); }
  if (i == 7) { return c * half3(.74, .72, .68); }
  return c;
}
fn last7(s: Spot, f: ptr<function, Face>) {
  let edge = smoothstep(.62, .20, s.b.b) * smoothstep(.02, .18, s.b.b) * (1 - s.a.b);   // damp dark earth along the edge of the trail
  (*f).col *= 1 - .30 * edge;
  (*f).col *= mix(half3(1), half3(.92, .84, .76), s.b.b * smoothstep(.45, .7, s.n0.g));
}
fn turf7(d: half) -> half3 { return mix(half3(.074, .108, .030), half3(.172, .160, .062), d * .85); }
fn wood7(u: half) -> half3 { return half3(.017, .031, .015) * (.7 + .9 * u); }
// grey rock that breaks along its joints: paler where a piece fell off, dark and damp in the clefts, lichen in rings, moss on every ledge
var<private> joint7: half;
fn joints(w: vec3f) -> half2 { let x = dot(w.xy, vec2f(.71, .704)); let u = dot(w.xy, vec2f(-.704, .71)); let j = half(textureSampleLevel(tNoise, sRep, vec2f(x * .061 + w.z * .021, w.z * .047 - x * .012 + u * .031), 0).r); let i = half(textureSampleLevel(tNoise, sRep, vec2f(x * .17 - w.z * .05 + u * .07, w.z * .12 + x * .03), 0).b); return half2(saturate(smoothstep(.026, .003, abs(j - .5)) + .6 * smoothstep(.034, .005, abs(i - .5))), smoothstep(.44, .60, j * .6 + i * .4)); }
fn stone7(c: half3, w: vec3f, s: Spot) -> half3 {
  let q = joints(w); joint7 = q.x; let x = dot(w.xy, vec2f(.71, .704)); let u = dot(w.xy, vec2f(-.704, .71));
  let wet = smoothstep(.55, .70, half(textureSampleLevel(tNoise, sRep, vec2f(x * .061 + u * .02 + f32(s.n1.g) * .05, w.z * .0095), 0).r) * .7 + s.n1.r * .3); let l = clamp(lumah(c) * 4.74, .30, 1.9);
  var col = mix(half3(.150, .148, .146), half3(.262, .248, .226), q.y) * mix(half3(1), half3(1.10, 1.0, .88), s.n0.g) * mix(l, 1., .30); let ring7 = half(textureSampleLevel(tNoise, sRep, vec2f(x + u, w.z) * .37, 0).g); col = mix(col, half3(.265, .270, .170) * l, smoothstep(.60, .68, ring7) * .45 * smoothstep(.45, .6, s.n1.b)); col = mix(col, half3(.330, .190, .070) * l, smoothstep(.69, .74, ring7) * .5);
  let moss = smoothstep(.50, .76, s.N.z + (s.n1.g - .5) * .55 + (s.n2.b - .5) * .25) * (1 - s.out) * .85;
  return mix(col * (1 - .40 * wet) * (1 - .42 * joint7), half3(.052, .074, .022) * (.55 + .7 * l), moss);
}
// the high ridge: dark slate, ice that froze as it ran down
fn stone5(c: half3, w: vec3f, s: Spot) -> half4 {
  let q = joints(w); joint7 = q.x; let x = dot(w.xy, vec2f(.71, .704)); let u = dot(w.xy, vec2f(-.704, .71)); let l = clamp(lumah(c) * 4.74, .30, 1.9); let run = half(textureSampleLevel(tNoise, sRep, vec2f(x * .083 + u * .02, w.z * .0085 + .6), 0).g) * .62 + half(textureSampleLevel(tNoise, sRep, vec2f(x * .31, w.z * .021), 0).r) * .38;
  let ice = smoothstep(.555, .640, run) * smoothstep(.62, .35, s.N.z) * smoothstep(.40, .56, s.n0.r * .5 + s.n1.g * .5); let col = mix(half3(.098, .104, .116), half3(.205, .205, .210), q.y) * pow(l, half(1.15)) * (1 - .55 * joint7); return half4(mix(col, half3(.50, .66, .76) * (.80 + .22 * l), ice * .88), ice);
}
// Everything beyond the map: rock, scree, snow fields, glaciers on the high faces.
fn peaks(s: Spot, w: vec3f, col: ptr<function, half3>, ro: ptr<function, half>, ao: ptr<function, half>) {
  let n = s.N.z; let hi = half(w.z) + (s.n0.r - .5) * 190. + (s.n1.g - .5) * 60.; let sunny = half(dot(vec2f(s.N.xy), normalize(F.sun.xy)));
  let g1 = half(textureSampleLevel(tNoise, sRep, vec2f(w.z * .021 + w.x * .0011, w.y * .0013), 0).b); let g2 = half(textureSampleLevel(tNoise, sRep, w.xy * .0137, 0).a);
  let winter = PLACE == 5;
  if (!winter) {   // scree and bare slopes above the trees
    let bare = smoothstep(190., 330., hi) * s.out; let scree = mix(half3(.150, .140, .120), half3(.235, .220, .196), g2) * (.72 + .5 * g1);
    let green = smoothstep(.80, .93, n) * smoothstep(420., 280., hi); *col = mix(*col, mix(scree, half3(.092, .098, .042) * (.7 + .7 * g2), green), bare * smoothstep(.45, .6, n));
  }
  let line = hs(410. + 70. * sunny, -400., winter); let hold = smoothstep(.50 + .05 * sunny, .70, n + (g1 - .5) * .22 + (s.n1.b - .5) * .10);
  let snow = smoothstep(line, line + 130., hi) * hold * s.out;
  *col = mix(*col, half3(.80, .83, .88) * (.90 + .14 * g2), snow); *ro = mix(*ro, .62, snow); *ao = mix(*ao, 1., snow);
}
