/** What a phone gets: it has a third of the graphics power and closes a page that takes much more than half a gigabyte. */
const u = new URLSearchParams(location.search);
/** A finger is the main pointer here. `?phone` and `?pc` say otherwise, for trying things out. */
export const PHONE = u.has('phone') || !u.has('pc') && matchMedia('(pointer: coarse)').matches;
/** The last visit was closed by the phone itself, most likely for want of memory: this one makes do with less. main.ts keeps the note. */
export const FRAIL = PHONE && (() => { try { return u.has('frail') || !!localStorage.getItem('rift.alive'); } catch { return false; } })();
/** Side of a shadow picture, of the one of a lamp, of a jersey; what every tree of the distance is drawn at (of 256 x 512); blades of grass in view, near to far; every how many points of the ground its slope is kept. */
export const SHADOW = FRAIL ? 768 : PHONE ? 1024 : 2048, SPOT = PHONE ? 256 : 1024, JERSEY = FRAIL ? 512 : PHONE ? 768 : 2048, SIGNS = FRAIL ? 512 : PHONE ? 1024 : 2048, TREE = FRAIL ? 64 : PHONE ? 128 : 256, BLADES = PHONE ? [14000, 26000, 30000] : [90000, 180000, 230000], SLOPE = PHONE ? 2 : 1, /* squares along one side of a piece of ground; stones on a bare square */ GRID = PHONE ? 16 : 32, STONES = PHONE ? 60 : 110;
/** How much nearer things turn into their lighter shape. */ export const REACH = PHONE ? .6 : 1;
