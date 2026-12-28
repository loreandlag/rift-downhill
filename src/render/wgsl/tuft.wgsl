// Grass grows in tufts: every blade belongs to one, leans out of its middle and with its neighbours, and shares its height, its colour and how dry it is. Both rings of grass draw the same tufts, the far one with fewer, wider blades.
const TUFT = .4;
struct Tuft { mid: vec2f, id: u32, w: f32 }
fn tuftAt(ce: vec4f, k: u32, N: u32) -> Tuft { let c = vec2i(floor(ce.xy / TUFT + .5)) + vec2i(vec2u(k % N, k / N)); let id = (u32(c.x + 2048) * 4099u + u32(c.y + 2048)) * 7u + 5u; return Tuft((vec2f(c) + .5 + (vec2f(hash1(id), hash1(id + 1u)) - .5) * .92) * TUFT, id, TUFT * mix(.42, .86, hash1(id + 2u))); }
// a blade that stands in the view: all that is the same for its whole length, worked out once (grasscull) and not again at each of its corners (grass)
struct Blade { q: vec3f, tint: u32,   /* foot | two dice of the tuft */
  f: u32, shape: u32, lay: u32, n: u32,   /* where it leans | height, how far it leans | how flat it was pressed, half its width | ground */
  e: u32, dry: u32, sway: u32, sink: u32,   /* place in the tuft | dryness, shade of the place | wind now and in the last picture | how far that bends it down */
  push: vec3f, dice: u32 }   /* the air of the cars | two dice of its own */
