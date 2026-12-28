/** The places from number 6 on. Number 5 is the snow. */
import type { Place } from './type.ts'; import canyon from './canyon.ts'; import serra from './serra.ts';
export const FIRST = 6, PLACES: Place[] = [canyon, serra]; export const placeOf = (land: number): Place | undefined => PLACES[land - FIRST];
