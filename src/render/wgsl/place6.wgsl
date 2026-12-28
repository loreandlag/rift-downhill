const DUST6 = vec3f(.430,.205,.098);
// the beds of the canyon, from their height alone, the same for the walls and for every rock that stands by itself. xyz: colour, w: the groove between two of them
fn bed6(w: vec3f, warp: f32) -> vec4f {
  let z = w.z + .024 * w.x + .008 * w.y + warp; let a = textureSampleLevel(tNoise, sRep, vec2f(z * .0067, .13), 0); let b = textureSampleLevel(tNoise, sRep, vec2f(z * .021, .47), 0); let d = textureSampleLevel(tNoise, sRep, vec2f(z * .087, .71), 0);
  var c = mix(vec3f(.330, .108, .046), vec3f(.500, .205, .084), smoothstep(.40, .60, a.r * .6 + b.g * .4)); c = mix(c, vec3f(.205, .066, .040), smoothstep(.55, .66, b.b * .7 + a.g * .3) * .85); c = mix(c, vec3f(.610, .420, .250), smoothstep(.575, .640, b.r * .65 + a.b * .35)); c *= .74 + .52 * d.g;
  return vec4f(c, saturate(smoothstep(.030, .004, abs(b.a - .5)) + .55 * smoothstep(.040, .006, abs(d.b - .5))));
}
// dark film that the desert leaves where water runs down a face
fn varnish6(w: vec3f) -> f32 { let x = dot(w.xy, vec2f(.71, .704)); let u = dot(w.xy, vec2f(-.704, .71)); return smoothstep(.50, .66, textureSampleLevel(tNoise, sRep, vec2f(x * .047 + u * .013, w.z * .0052), 0).r * .58 + textureSampleLevel(tNoise, sRep, vec2f(x * .19 + u * .05, w.z * .013 + .3), 0).g * .44); }
const MUD6 = vec3f(.231,.093,.038);
fn blade6(c: vec3f, v: vec3f) -> vec3f {
  return mix(vec3f(.17,.136,.065),vec3f(.47,.322,.134),v.y) * (.28 + 1.8*c.g + .24*v.z);
}
fn leaf6(k: i32, own: f32) -> vec4f {
  return select(vec4f(mix(vec3f(.52,.55,.34),vec3f(.80,.68,.42),own),.98),vec4f(.95,.62,.29,1), k==5);
}
