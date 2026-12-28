/** What the game and the rooms say to each other. Shared by the page and by the server. */
export const SEATS = 8, MAPS = 3, LEVELN = 3;
export interface Card { code: string; name: string; course: number; level: number; n: number; racing: boolean }
export interface Player { slot: number; name: string; /** Has the mountain loaded. */ here: boolean; /** Gone or looking elsewhere: a bot rides for them. */ away: boolean }
export interface RoomState { k: 'room'; code: string; you: number; /** Who decides in the room; whose computer rides the bots. */ lead: number; host: number; open: boolean; course: number; level: number; phase: 'wait' | 'load' | 'race'; players: Player[]; last?: Result[] }
export interface Result { slot: number; name: string; bot: boolean; /** 0: not home when it ended. */ t: number; /** How far they came (m). */ s: number; score: number; kos: number }
/** One state of one bike, whole numbers: see Bike.snap. */
export type Snap = number[];
export const SNAP = 21;
export type ToRoom = { k: 'set'; course?: number; level?: number; open?: boolean } | { k: 'start' } | { k: 'here'; course: number } | { k: 'ping'; c: number } | { k: 'away'; on: boolean } | { k: 'bye' } | Play;
/** What happens in a race; the room checks it and passes it on. Slots, not places in a list. */
export type Play = { k: 's'; t: number; b: Snap[] } | { k: 'hit'; f: number; to: number; w: number; p: number; kick: number } | { k: 'crash'; b: number; by: number; v: number; why: string; at: number[] } | { k: 'gate'; b: number; g: number; at?: number; gap?: number } | { k: 'pick'; b: number; i: number } | { k: 'roll'; at: number; t: number } | { k: 'done'; b: number; t: number; score: number; kos: number };
export type ToPlayer = RoomState | { k: 'pong'; c: number; now: number } | { k: 'load'; seed: number; grid: number[]; course: number; level: number; people: number[]; names: string[] } | { k: 'go'; at: number } | { k: 'end'; list: Result[]; at: number } | { k: 'no'; why: 'none' | 'full' | 'started' | 'twice' | 'busy' } | Play;
export type FromLobby = { k: 'rooms'; list: Card[]; online: number };
/** Names: letters of any language, figures and a few signs; nothing that a page could read as code. */
export const tidy = (s: unknown) => String(s ?? '').normalize('NFC').replace(/[^\p{L}\p{N} ._-]/gu, '').replace(/\s+/g, ' ').trim().slice(0, 14).toUpperCase() || 'RIDER';
export const CODE = /^[A-HJ-NP-Z2-9]{5}$/;
