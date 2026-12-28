import type { Place } from './type.ts';
export default {
  ground: [0, 1, 2, 3, 4, 6, 6, 9, 8], object: [30, 22, 23, 24], albedo: [.30, .144, .072], haze: [.89, .94, 1],
  dust: [.52, .264, .115], crumb: [.27, .106, .043], water: [.24, .14, .09], fog: [.42, .29, .20], sand: .34, gravel: .46, film: false,
  far: () => -1, wild: [.022, .09], pit: [-120, -248, 0]
} satisfies Place as Place;
