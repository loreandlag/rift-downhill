#include common
#include tuft
// Which tufts of the cells in view grow at all and may be seen, which of their blades are, and how each of those stands: only they become triangles.
@group(1) @binding(0) var<storage, read> cells: array<vec4f>; @group(1) @binding(1) var<storage, read_write> live: array<Blade>; @group(1) @binding(2) var<storage, read_write> args: array<atomic<u32>, 12>;
override SIDE: u32 = 10u; override PER: u32 = 40u; override FIRST: u32 = 0u;   // tufts along a cell, blades of a tuft
override CAP0: u32 = 1u; override CAP1: u32 = 1u; override CAP2: u32 = 1u;   // how much the lists hold: near, a little further on, far
@group(1) @binding(3) var<uniform> at: vec4u;   // first cell and number of cells of each ring
fn packed2(a: f32, b: f32) -> u32 { return pack2x16float(vec2f(a, b)); }
@compute @workgroup_size(64) fn main(@builtin(num_workgroups) nw: vec3u, @builtin(workgroup_id) w: vec3u, @builtin(local_invocation_index) li: u32) {
  let NT = SIDE * SIDE; let i = (w.y * nw.x + w.x) * 64u + li; if (i >= at[FIRST + 1u] * NT) { return; } let far = FIRST > 0u; let ce = cells[at[FIRST] + i / NT]; let k = i % NT; let T = tuftAt(ce, k, SIDE);
  // the tuft as a whole: too far, too near for this ring, or out of the view with all its blades
  let lim = select(26., 78., far); let d0 = distance(T.mid, F.eye.xy); if (d0 > lim + .6 || (far && d0 < 18.6)) { return; }
  let m = 1 + vec2f(length(vec3f(F.vpn[0].x, F.vpn[1].x, F.vpn[2].x)), length(vec3f(F.vpn[0].y, F.vpn[1].y, F.vpn[2].y))); let c0 = F.vpn * vec4f(T.mid, ground(T.mid) + .35, 1); if (any(abs(c0.xy) - c0.w > m * 1.7) || c0.w < -1.7) { return; }
  let n = textureSampleLevel(tNoise, sRep, T.mid * .031, 0); let nw_ = textureSampleLevel(tNoise, sRep, T.mid * .0043, 0); let nb = textureSampleLevel(tNoise, sRep, T.mid * .0091, 0); let grow = hash1(T.id + 6u); let t1 = hash1(T.id + 3u); let t2 = hash1(T.id + 4u); let t3 = hash1(T.id + 5u); let tall = smoothstep(.42, .74, nb.r + n.r * .35);
  let lawn = select(0., smoothstep(62., 30., ring(T.mid)), F.land.x == 4); let wide = T.w * (1 + .75 * lawn);   // mown grass stands evenly, not in tufts
  for (var j = 0u; j < PER; j++) {
    let s = u32(ce.w) * 7919u + (k + j * NT) * 13u; if (hash1(s + 9u) < fract(ce.z) * 2) { continue; }
    let r = sqrt(hash1(s)); let ang = hash1(s + 1u) * 6.2832; let e = vec2f(cos(ang), sin(ang)); let q = T.mid + e * r * wide; let d = distance(q, F.eye.xy); let fade = smoothstep(lim, lim * .74, d) * select(1., smoothstep(19., 25., d), far); if (fade < .02 || max(abs(q.x), abs(q.y)) > 500) { continue; }
    let uv = q / WORLD + .5; let a = textureSampleLevel(tMaskA, sCl, uv, 0); if (a.b < .12) { continue; }
    // a meadow has clearings, a mown lawn hardly any
    let dens = (1 - a.a * .75) * (1 - smoothstep(.12, .45, a.r)) * smoothstep(.36, .74, a.b + ((n.g - .5) * .9 + (nw_.b - .5) * .5) * (1 - .7 * lawn)); if (grow > dens * 1.15 || hash1(s + 2u) > .55 + .75 * dens) { continue; }
    let z = ground(q); let c = F.vpn * vec4f(q, z + .35, 1); if (any(abs(c.xy) - c.w > m * 1.1) || c.w < -1.1) { continue; }
    let l = select(select(0u, 1u, d > 14.), 2u, far); let o = atomicAdd(&args[l * 4u + 1u], 1u); if (o >= array<u32, 3>(CAP0, CAP1, CAP2)[l]) { atomicSub(&args[l * 4u + 1u], 1u); continue; }
    let h1 = hash1(s + 4u); let h2 = hash1(s + 5u); let h4 = hash1(s + 3u); let b = textureSampleLevel(tMaskB, sCl, uv, 0); let tr = textureSampleLevel(tTread, sCl, uv, 0);
    // the height: of the meadow, of the tuft, of the blade; the rim of a tuft is lower than its middle; one blade in sixty is a stalk that has shot up
    let shot = select(0., 1., h2 > .984 && lawn < .5); let H = mix(mix(.27, .50, tall) * mix(.55, 1.45, t1 * t1 + .25 * t2) * (.50 + .62 * h4) * (1 - .38 * r * r) * (1 + .8 * shot), (.095 + .13 * h4) * mix(.6, 1.5, t1), lawn) * fade * (.62 + .48 * a.b) * (1 - .8 * saturate(tr.z * 1.4 - .1));
    // where it leans: out of the tuft, the way the whole tuft is combed, and a little as it likes; tyres have pressed some flat
    let ln = length(tr.xy); let fl = saturate(ln * 1.7 - .15 + (h4 - .5) * .4) * saturate(ln * 6); let az = (nb.g * 2 - 1) * 5. + (t2 - .5) * 2.6; let own = h1 * 6.2832; var f = normalize(e * r * .85 + vec2f(cos(az), sin(az)) * .62 + vec2f(cos(own), sin(own)) * .55 + 1e-4); if (fl > 0) { f = normalize(f * (1 - fl) * .8 + tr.xy + 1e-4); }
    let lean = mix((.18 + .46 * r * r + .42 * h2 * h2 + .22 * t3) * (1 - .7 * shot), .30 + .5 * h4, lawn); let wd = select(clamp(d * .00062, .0040, .0074), clamp(d * .00058, .0118, .021), far) * (.72 + .62 * h4) * (1 - .55 * shot);
    let gd = max(smoothstep(.34, .66, b.a * .6 + n.r * .55 - .10 + (t3 - .5) * .42 + (h4 - .5) * .34) * (1 - .72 * lawn), shot * .8); let gn = normalize(textureSampleLevel(tNrm, sCl, uv, 0).xyz); let foot = vec3f(q, z - .01); let v = gusts(foot); var push = vec3f(0); if (!far) { push = stir(foot); }
    live[array<u32, 3>(0u, CAP0, CAP0 + CAP1)[l] + o] = Blade(foot, pack2x16unorm(vec2f(t1, t2)), pack2x16snorm(f), packed2(H, lean), packed2(fl, wd), pack2x16snorm(gn.xy), pack2x16snorm(e * r), pack2x16unorm(vec2f(gd, b.g)), packed2(v.x, v.y), packed2(v.z, 0), push, pack2x16unorm(vec2f(h2, hash1(s + 7u))));
  }
}
