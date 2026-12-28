// How high the snow lies along the twigs of the leaf picture, worked out once, with its slope
@group(0) @binding(0) var aC: texture_2d<f32>; @group(0) @binding(1) var tNoise: texture_2d<f32>; @group(0) @binding(2) var sRep: sampler;
struct O { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> O { let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); return O(vec4f(p.x * 2 - 1, 1 - p.y * 2, 0, 1), p); }
// each source is read many times around the point: the squares of its own points would show as a weave in the slopes of the snow
fn high(uv: vec2f) -> f32 { let d = vec2f(textureDimensions(aC)); var h = 0.; var s = 0.; let bent = uv + (textureSampleLevel(tNoise, sRep, uv * 3.3, 3).rg - .5) * .03; let q = bent * vec2f(7.1, 5.3); let q2 = mat2x2f(.36, -.93, .93, .36) * bent * vec2f(17., 12.) + .37;
  for (var j = -2; j <= 2; j++) { for (var i = -2; i <= 2; i++) { let k = vec2f(f32(i), f32(j)) / 2.; let w = (1.2 - k.x * k.x) * (1.2 - k.y * k.y); let n = textureSampleLevel(tNoise, sRep, q + k * 5. / 256., 1.5); let f = textureSampleLevel(tNoise, sRep, q2 + k * 5. / 256., 1.5).g - .5;
    h += w * (textureSampleLevel(aC, sRep, uv + k * 22. / d, 4.).a * .50 + textureSampleLevel(aC, sRep, uv + k * 8. / d, 2.6).a * .36 + (n.r - .5) * 1.02 + (n.g - .5) * .35 + f * .25); s += w; } }
  return h / s; }
@fragment fn fs(o: O) -> @location(0) vec4f { let e = vec2f(3) / vec2f(textureDimensions(aC)); return vec4f(high(o.uv), vec2f(high(o.uv + vec2f(e.x, 0)) - high(o.uv - vec2f(e.x, 0)), high(o.uv + vec2f(0, e.y)) - high(o.uv - vec2f(0, e.y))) / (2 * e) / 1024., 1); }   // the slope in 1024ths of the picture
