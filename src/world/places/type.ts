/** What sets one of the later places apart, all in one file for each: src/world/places/<name>.ts. The shaders have ground<n>.wgsl (the ground) and place<n>.wgsl (colours), the pipeline pipeline/places/<name>.py and <name>_props.py. */
import type { V3 } from '../../core/math.ts';
export interface Place {
  /** Files public/assets/ground/<n>_c.webp and _n.webp behind the nine layers of the ground shader: 0 packed earth, 1 mud, 2 loose earth and stones, 3 grass, 4 dry grass, 5 asphalt, 6 grit, 7 forest floor, 8 rock. */
  ground: number[];
  /** Four more pictures for the scenery, files public/assets/object/<n>_c.webp and _n.webp: layers 14 to 17 of props.py. [] none. */
  object: number[];
  /** Mean colour of the ground, for the light it throws back. */
  albedo: V3;
  /** Haze against the ordinary, by midday, late afternoon and night. */
  haze: [number, number, number];
  /** Colour of the dust behind the wheels, of crumbs, of muddy water, of its spray. */
  dust: V3; crumb: V3; water: V3; fog: V3;
  /** Physics: share of the loose ground that is sand; share that is gravel; does asphalt hold a film of water. */
  sand: number; gravel: number; film: boolean;
  /** Trees on the far hills (x, y outside of the map, h height, n a slow noise of about -2 … 2): kind of plant (0 eucalyptus, 1 araucaria, 2 broadleaf, 3 jacaranda, 6 palm, 7 spruce under snow, 8 young one), or -1 for none. */
  far: (x: number, y: number, h: number, n: (x: number, y: number) => number) => number;
  /** How thick weeds and brushwood stand beside the road, 0 … 1: on bare ground, on grass. */
  wild: [number, number];
  /** Where the road runs under a roof and nothing grows: x and y of two corners. */
  indoors?: [number, number, number, number];
  /** Where the crew works in the career: x, y, turn. Level ground, nothing within 7 m of it. */
  pit: [number, number, number];
}
