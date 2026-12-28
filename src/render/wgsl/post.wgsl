#include common
@group(1) @binding(0) var tA: texture_2d<f32>; @group(1) @binding(1) var tB: texture_2d<f32>; @group(1) @binding(2) var tC: texture_2d<f32>; @group(1) @binding(3) var gD: texture_depth_2d; @group(1) @binding(4) var<uniform> U: array<vec4f, 4>;
struct O { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> O { let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return O(vec4f(p.x * 2 - 1, 1 - p.y * 2, 0, 1), p); }
fn A(uv: vec2f) -> vec3f { return textureSampleLevel(tA, sCl, uv, 0).rgb; }
// motion blur along the way each point went (tA picture, tB velocity); near things keep in front of far ones
fn vel(uv: vec2f) -> vec2f { return textureLoad(tB, vec2i(clamp(uv, vec2f(0), vec2f(.9999)) * F.res.xy), 0).rg; }
@fragment fn fsMotion(o: O) -> @location(0) vec4f {
  let j = ign(o.p.xy); let c = A(o.uv); var v = vel(o.uv); let own = v; var L = length(v * F.res.xy); var d = vec2f(cos(j * 1.0472), sin(j * 1.0472)) * (6 + 16 * j); for (var i = 0; i < 6; i++) { let q = vel(o.uv + d * F.res.zw); d = vec2f(d.x * .5 - d.y * .8660254, d.x * .8660254 + d.y * .5); let l = length(q * F.res.xy); if (l > L) { L = l; v = q; } } let k = U[0].x; v *= k; L *= k; if (L < .6) { return vec4f(c, 1); } v *= min(1., 60 / L); let z0 = textureLoad(gD, vec2i(o.uv * F.res.xy), 0); let ol = length(own * F.res.xy) * k;
  let n = clamp(i32(L * .9) + 3, 4, 11);   // a short blur needs no more looks than it has points
  var s = vec4f(c, 1); for (var i = 0; i < n; i++) { let t = (f32(i) + j) / f32(n) - .5; let u = o.uv + v * t; if (any(u < vec2f(0)) || any(u > vec2f(1))) { continue; } let P = vec2i(u * F.res.xy); let z = textureLoad(gD, P, 0); let ql = length(textureLoad(tB, P, 0).rg * F.res.xy) * k; let reach = abs(t) * L; let front = saturate((z - z0) / (z0 * .05 + 1e-6) + .5); let w = mix(smoothstep(reach - 2, reach + 2, ol + 1), smoothstep(reach - 2, reach + 2, ql + 1), front); if (w > 0) { s += vec4f(A(u), 1) * w; } } return vec4f(s.rgb / s.a, 1);
}
// depth of field: round blur, for the garage and photographs
@fragment fn fsLens(o: O) -> @location(0) vec4f { let z = F.near / max(textureLoad(gD, vec2i(o.uv * F.res.xy), 0), 1e-6); let coc = min(abs(z - U[0].y) / z * U[0].z, 15.); let j = ign(o.p.xy) * 6.28; var s = vec4f(0); let asp = vec2f(F.res.y / F.res.x, 1) / 1080; for (var i = 0; i < 44; i++) { let r = sqrt((f32(i) + fract(j * 3.7)) / 44); let a = f32(i) * 2.39996 + j; let u = o.uv + vec2f(cos(a), sin(a)) * r * 15 * asp; let zz = F.near / max(textureLoad(gD, vec2i(clamp(u, vec2f(0), vec2f(.9999)) * F.res.xy), 0), 1e-6); let cc = min(abs(zz - U[0].y) / zz * U[0].z, 15.); let e = select(min(cc, max(coc, cc * .3)), cc, zz < z); let w = smoothstep(r * 15 - 1.5, r * 15 + .5, e); let c = A(u); s += vec4f(c * (1 + luma(c) * .15), 1 + luma(c) * .15) * w; } let c = A(o.uv); s += vec4f(c, 1) * .6; return vec4f(s.rgb / s.a, 1); }
@fragment fn fsDown(o: O) -> @location(0) vec4f { let t = 1 / vec2f(textureDimensions(tA)); var c = A(o.uv) * 4; c += A(o.uv + t * vec2f(1, 1)) + A(o.uv + t * vec2f(-1, 1)) + A(o.uv + t * vec2f(1, -1)) + A(o.uv - t); c /= 8; if (U[0].x > .5) { c = min(c, vec3f(60)); c *= 1 / (1 + luma(c) * .015); } return vec4f(c, 1); }
const RING = array<vec2f, 8>(vec2f(1, 0), vec2f(.70711, .70711), vec2f(0, 1), vec2f(-.70711, .70711), vec2f(-1, 0), vec2f(-.70711, -.70711), vec2f(0, -1), vec2f(.70711, -.70711));
@fragment fn fsUp(o: O) -> @location(0) vec4f { let t = 1.3 / vec2f(textureDimensions(tA)); var c = vec3f(0); for (var i = 0; i < 8; i++) { c += A(o.uv + RING[i] * t); } return vec4f((c + A(o.uv) * 2) / 10 * U[0].x, 1); }
@fragment fn fsMeter(o: O) -> @location(0) vec4f { var s = 0.; var k = 0.; for (var y = 0; y < 9; y++) { for (var x = 0; x < 16; x++) { let u = (vec2f(f32(x), f32(y)) + .5) / vec2f(16, 9); let w = exp(-dot((u - vec2f(.5, .58)) * vec2f(1.7, 1.9), (u - vec2f(.5, .58)) * vec2f(1.7, 1.9)) * 2.); s += log2(clamp(luma(A(u)), .01, 12.)) * w; k += w; } } let t = exp2(s / k); let p = textureLoad(tB, vec2i(0), 0).r; let e = select(p + (t - p) * (1 - exp(-F.dt * select(1.1, 2.4, t > p))), t, F.frame < 8 || p <= 0); return vec4f(e, 0, 0, 1); }
// U[3]: local contrast, colour, contrast, darker corners
// From light to screen: a power that sets the contrast, bent over at the top so that the sky keeps its colour; U[0].yz put middle grey back
// in its place (see `film` in the renderer). Very bright colours give some of their light to the others, as film does, and turn pale instead of flat.
fn film(x0: vec3f) -> vec3f { let l = luma(x0); let k = .02 + .24 * smoothstep(1.2, 9., max(x0.r, max(x0.g, x0.b))); let x = pow(mix(x0, vec3f(l), k), vec3f(U[3].z)); return pow(saturate(x / (pow(x, vec3f(.965)) * U[0].y + U[0].z)), vec3f(1 / 2.2)); }
@fragment fn fsFinal(o: O) -> @location(0) vec4f {
  let sz = vec2f(textureDimensions(tA)); let t = 1 / sz; let q = o.uv - .5; let r2 = dot(q, q); let ca = q * r2 * .0042; var c = vec3f(A(o.uv - ca).r, A(o.uv).g, A(o.uv + ca).b);
  let nb = (A(o.uv + vec2f(t.x, 0)) + A(o.uv - vec2f(t.x, 0)) + A(o.uv + vec2f(0, t.y)) + A(o.uv - vec2f(0, t.y))) * .25; let lc = luma(c); let ln = luma(nb); c *= clamp(1 + (lc - ln) / (max(lc, ln) + .02) * U[0].w, .72, 1.4);
  let bl = textureSampleLevel(tB, sCl, o.uv, 0).rgb; c *= clamp(pow((luma(c) + .03) / (luma(bl) / 2.84 + .03), U[3].x), .80, 1.25); c = mix(c, bl / 2.84, .055); let m = textureLoad(tC, vec2i(0), 0).r; let ex = U[0].x * .160 / pow(max(m, .03), .82); c *= ex; c *= 1 - r2 * U[3].w;
  c = film(c); let l = luma(c); c = max(mix(vec3f(l), c, U[3].y), vec3f(0)); let warm = saturate((c.r - c.b) * 4. + .35); c = mix(c, c * vec3f(1.025, 1.0, .965), smoothstep(.35, .95, l) * warm); c = mix(c, c * vec3f(.945, .99, 1.055), smoothstep(.42, .04, l)); let flash = U[1]; c = mix(c, flash.rgb, flash.a);
  let g = (hash2(o.p.xy * .37 + fract(F.time * 7.13) * 91.7) - .5); c += g * .030 * (1 - l * .7); let hurt = U[2].x; c = mix(c, c * vec3f(1., .45, .35), hurt * smoothstep(.12, .5, r2));
  // behind the instruments: only the four corners, where the words stand; in rem
  if (U[2].w > 0) { let W = U[2].yz; let d = min(o.uv, 1 - o.uv) * W; let k = saturate(1 - d.x / 26) * saturate(1 - d.y / 17); c *= 1 - .20 * smoothstep(0., 1., k); }
  return vec4f(clamp(c, vec3f(0), vec3f(1)), 1);
}
