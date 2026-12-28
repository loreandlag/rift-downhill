/** What the renderer is told in every picture. */
import type { M4, V3 } from '../core/math.ts';
/** Most riders in one picture; bones of a rider with the bike: see BONE in rig.ts. */
export const RIDERS = 8, BONES = 40;
/** A rider on the bike. `bones`, `last`: three rows of four numbers for each bone, from the resting mesh to the world, now and one picture ago. */
export interface RiderView { bones: Float32Array; last: Float32Array; at: V3; paint: number[]; trim: number[]; cloth: number[]; metal: number[]; /** Layer of the painted clothes. */ kit: number; dirt: number; seed: number; /** Turbo: light round the wheels. */ glow: number; hidden?: boolean }
export interface Camera { eye: V3; fwd: V3; up: V3; fov: number; focus?: number; blur?: number; cut?: boolean }
export type Time = 'tarde' | 'dia' | 'noite';
/** A lamp: round by itself; with `dir` and `cone` (cosine of its edge and of its full middle) a spot; `beam` = pattern of a pair of headlamps. `id` marks the ones that may throw shadows. */
export interface Light { at: V3; reach: number; color: V3; dir?: V3; cone?: [number, number]; beam?: boolean; id?: string }
export interface Scene { cam: Camera; riders: RiderView[]; lights: Light[]; time: number; dt: number; flash: [number, number, number, number]; hurt: number; motion: number; /** Dark edges behind the instruments: width and height of the screen in rem, on or off. */ shade: [number, number, number] }
export type { M4 };
