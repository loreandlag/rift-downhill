const DUST7 = vec3f(.235, .172, .112);
const MUD7 = vec3f(.088, .058, .036);
fn blade7(c: vec3f, v: vec3f) -> vec3f { return mix(c * vec3f(.72, .98, .60), vec3f(.205, .178, .070) * (.35 + .95 * v.z), .22 + .30 * v.x); }
fn leaf7(k: i32, own: f32) -> vec4f {
  if (k == 7 || k == 8) { return vec4f(mix(vec3f(.82, 1.10, .66), vec3f(1.05, 1.18, .62), own), .55); }
  if (k == 5) { return vec4f(.74, .86, .42, .5); }
  return vec4f(mix(vec3f(.62, .86, .36), vec3f(.92, .86, .34), own * own), .55);
}
