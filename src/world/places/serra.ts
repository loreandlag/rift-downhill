import type { Place } from './type.ts';
export default {
  ground: [0, 1, 2, 3, 4, 6, 6, 7, 8], object: [30, 22, 23, 24], albedo: [.115, .125, .070], haze: [.95, 1.0, 1],
  dust: [.30, .225, .150], crumb: [.110, .072, .042], water: [.13, .095, .062], fog: [.32, .25, .17], sand: 0, gravel: .3, film: false,
  far: (x, y, h, n) => h < 230 && n(x * 1.5, y + 400) > -.35 ? 7 : -1, wild: [.10, .75], pit: [0, 0, 0]
} satisfies Place as Place;
