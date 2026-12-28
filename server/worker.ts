/** Rooms for races online. One object for each room, one for the list of all of them. The page itself is served as plain files. */
import { DurableObject } from 'cloudflare:workers'; import { CODE, LEVELN, MAPS, SEATS, SNAP, tidy, type Card, type Play, type Result, type RoomState, type ToPlayer, type ToRoom } from '../src/net/words.ts';
interface Env { ROOM: DurableObjectNamespace<Room>; LOBBY: DurableObjectNamespace<Lobby>; ASSETS: Fetcher }
const LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', fresh = () => Array.from(crypto.getRandomValues(new Uint8Array(5)), v => LETTERS[v & 31]).join(''), own = (r: Request) => { const o = r.headers.get('Origin'); if (!o) return true; try { return new URL(o).host === new URL(r.url).host || /^(localhost|127\.0\.0\.1)(:|$)/.test(new URL(o).host); } catch { return false; } };
export default {
  async fetch(r: Request, env: Env): Promise<Response> {
    const u = new URL(r.url), p = u.pathname; if (!p.startsWith('/api/')) return env.ASSETS.fetch(r); if (r.headers.get('Upgrade')?.toLowerCase() !== 'websocket') return new Response('This address speaks WebSocket.', { status: 426 }); if (!own(r)) return new Response('Not from here.', { status: 403 });
    if (p === '/api/lobby') return env.LOBBY.get(env.LOBBY.idFromName('all')).fetch(r);
    if (p === '/api/new') { if (!await env.LOBBY.get(env.LOBBY.idFromName('all')).room()) return refuse('busy'); for (let i = 0; i < 6; i++) { const code = fresh(), room = env.ROOM.get(env.ROOM.idFromName(code)); if (await room.take(code)) return room.fetch(r); } return refuse('busy'); }
    const m = p.match(/^\/api\/room\/([A-Z0-9]+)$/i), code = m?.[1].toUpperCase() ?? ''; if (!CODE.test(code)) return refuse('none'); return env.ROOM.get(env.ROOM.idFromName(code)).fetch(r);
  },
} satisfies ExportedHandler<Env>;
/** A page cannot read why a socket was refused: so it is opened, told, and closed. */
function refuse(why: Extract<ToPlayer, { k: 'no' }>['why']) { const [a, b] = Object.values(new WebSocketPair()); b.accept(); b.send(JSON.stringify({ k: 'no', why })); b.close(4000, why); return new Response(null, { status: 101, webSocket: a }); }

interface Seat { id: string; slot: number; name: string; here: number; away: boolean; /** When the connection broke; 0 = there. */ gone: number }
type Load = Extract<ToPlayer, { k: 'load' }>;
interface Book { code: string; /** Who chose the settings and starts. */ lead: number; /** Whose computer rides the bots. */ host: number; load?: Load; open: boolean; course: number; level: number; phase: 'wait' | 'load' | 'race'; seats: Seat[]; last?: Result[]; /** Next moment something has to happen by itself. */ due: number; start: number }
const LOAD = 60000, AFTER = 40000, LONGEST = 420000, HOLD = 25000, BEAT = 60000, SILENT = 150000;
export class Room extends DurableObject<Env> {
  b?: Book; /** Only while a race runs. */ private seen: Record<number, { t: number; x: number; y: number; z: number; s: number; hit: number; down: boolean }> = {}; private gates = new Map<number, { n: number; t: number }>(); private done = new Map<number, Result>(); private rolled = new Map<number, number>(); private passed = new Set<string>(); private rate = new WeakMap<WebSocket, { t: number; n: number }>();
  constructor(c: DurableObjectState, e: Env) { super(c, e); c.setWebSocketAutoResponse(new WebSocketRequestResponsePair('p', 'o')); void c.blockConcurrencyWhile(async () => { this.b = await c.storage.get<Book>('b'); if (this.b?.phase === 'race') { /* the object was moved in the middle of a race: what it knew of it is gone */ this.b.phase = 'wait'; this.b.start = 0; this.b.load = undefined; } }); }
  /** Someone wants to open a room of this name. */
  async take(code: string) { if (this.b?.seats.length) return false; this.b = { code, lead: 0, host: 0, open: false, course: 0, level: 1, phase: 'wait', seats: [], due: 0, start: 0 }; return true; }
  async fetch(r: Request) {
    const u = new URL(r.url), b = this.b, id = (u.searchParams.get('id') ?? '').slice(0, 40), making = u.pathname === '/api/new'; if (!b || !making && !b.seats.length) return refuse('none'); if (!/^[\w-]{8,40}$/.test(id)) return refuse('none');
    let s = b.seats.find(q => q.id === id); if (!s) { if (b.phase !== 'wait') return refuse('started'); if (b.seats.length >= SEATS) return refuse('full'); let slot = 0; while (b.seats.some(q => q.slot === slot)) slot++; s = { id, slot, name: tidy(u.searchParams.get('name')), here: -1, away: false, gone: 0 }; const same = b.seats.filter(q => q.name.replace(/ \d$/, '') === s!.name).length; if (same) s.name = s.name.slice(0, 12) + ' ' + (same + 1); b.seats.push(s); if (making) { b.lead = b.host = slot; b.open = u.searchParams.get('open') === '1'; b.course = whole(u.searchParams.get('course'), MAPS); b.level = whole(u.searchParams.get('level'), LEVELN); } }
    for (const w of this.ctx.getWebSockets(id)) { try { w.send(JSON.stringify({ k: 'no', why: 'twice' })); w.close(4001, 'twice'); } catch { } }
    s.gone = 0; /* in a race a bot rides on until the page says it is ready */ s.away = b.phase === 'race'; s.here = -1; const [a, z] = Object.values(new WebSocketPair()); this.ctx.acceptWebSocket(z, [id]); z.serializeAttachment({ id }); await this.changed(); if (b.load && b.phase !== 'wait') { const back: ToPlayer[] = [b.load]; if (b.phase === 'race') { back.push({ k: 'go', at: b.start }); for (const [at, t] of this.rolled) back.push({ k: 'roll', at, t }); for (const d of this.done.values()) back.push({ k: 'done', b: d.slot, t: d.t, score: d.score, kos: d.kos }); } for (const m of back) z.send(JSON.stringify(m)); } return new Response(null, { status: 101, webSocket: a });
  }
  private who(w: WebSocket) { const id = (w.deserializeAttachment() as { id: string } | null)?.id; return this.b?.seats.find(q => q.id === id); }
  private tell(m: ToPlayer, but?: WebSocket) { const s = JSON.stringify(m); for (const w of this.ctx.getWebSockets()) if (w !== but && w.readyState === 1) try { w.send(s); } catch { } }
  private present(slot: number) { const s = this.b!.seats.find(q => q.slot === slot); return !!s && !s.gone && !s.away; }
  /** Who rides this bike: its player, or whoever leads the room if nobody sits on it. */
  private rides(slot: number) { return this.present(slot) ? slot : this.b!.host; }
  /** Somebody came or went or chose something: everybody hears it, the list too. */
  private async changed() {
    const b = this.b!; if (!b.seats.some(q => q.slot === b.lead)) { const n = b.seats.find(q => !q.gone) ?? b.seats[0]; if (n) b.lead = n.slot; } if (!this.present(b.host)) { const n = b.seats.filter(q => this.present(q.slot)).sort((p, q) => p.slot - q.slot)[0] ?? b.seats.find(q => !q.gone); if (n) b.host = n.slot; }
    const players = b.seats.map(q => ({ slot: q.slot, name: q.name, here: q.here === b.course, away: q.away || !!q.gone })).sort((p, q) => p.slot - q.slot); for (const w of this.ctx.getWebSockets()) { const s = this.who(w); if (s && w.readyState === 1) try { w.send(JSON.stringify({ k: 'room', code: b.code, you: s.slot, lead: b.lead, host: b.host, open: b.open, course: b.course, level: b.level, phase: b.phase, players, last: b.last } satisfies RoomState)); } catch { } }
    if (!b.seats.length) { await this.ctx.storage.deleteAll(); await this.ctx.storage.deleteAlarm(); const code = b.code; this.b = undefined; await this.list(code); return; } await this.keep(); await this.list(b.code);
  }
  private async keep() { const b = this.b; if (!b) return; await this.ctx.storage.put('b', b); const now = Date.now(), next = Math.min(now + BEAT, b.due || Infinity, ...b.seats.filter(q => q.gone).map(q => q.gone + HOLD)); await this.ctx.storage.setAlarm(Math.max(now + 50, next)); }
  private list(code: string) { const b = this.b, n = b?.seats.filter(q => !q.gone).length ?? 0, h = b?.seats.find(q => q.slot === b.lead); return this.env.LOBBY.get(this.env.LOBBY.idFromName('all')).note(code, b && n ? { code, name: `${h?.name ?? 'RIDER'}`, course: b.course, level: b.level, n: b.seats.length, racing: b.phase !== 'wait', open: b.open } : undefined); }
  async alarm() {
    const b = this.b; if (!b) return; const now = Date.now(); for (const w of this.ctx.getWebSockets()) { const s = this.who(w), t = this.ctx.getWebSocketAutoResponseTimestamp(w)?.getTime(); if (s && t && now - t > SILENT) { try { w.close(4002, 'silent'); } catch { } if (!s.gone) s.gone = now; } }
    b.seats = b.seats.filter(q => !q.gone || b.phase !== 'wait' && now - q.gone < LONGEST || now - q.gone < HOLD); if (b.due && now >= b.due - 30) { b.due = 0; if (b.phase === 'load') this.launch(); else if (b.phase === 'race') this.finish(); } await this.changed();
  }
  async webSocketClose(w: WebSocket, code: number) { await this.lost(w, code); } async webSocketError(w: WebSocket) { await this.lost(w, 1006); }
  private async lost(w: WebSocket, code: number) { const s = this.who(w); try { w.close(code === 1006 || code === 1005 ? 1000 : code); } catch { } if (!s || !this.b || this.ctx.getWebSockets(s.id).some(q => q !== w && q.readyState === 1)) return; s.gone = Date.now(); if (this.b.phase === 'load') this.ready(); await this.changed(); }
  async webSocketMessage(w: WebSocket, raw: string | ArrayBuffer) {
    const b = this.b, s = this.who(w); if (!b || !s || typeof raw !== 'string' || raw.length > 4000) return; const now = Date.now(), q = this.rate.get(w); if (!q || now - q.t > 1000) this.rate.set(w, { t: now, n: 1 }); else if (++q.n > 140) { w.close(4003, 'too much'); return; }
    let m: ToRoom; try { m = JSON.parse(raw); } catch { return; } if (!m || typeof m !== 'object') return; const lead = s.slot === b.lead;
    switch (m.k) {
      case 'ping': w.send(JSON.stringify({ k: 'pong', c: +m.c || 0, now })); return;
      case 'set': if (!lead || b.phase !== 'wait') return; if (m.course !== undefined) b.course = whole(m.course, MAPS); if (m.level !== undefined) b.level = whole(m.level, LEVELN); if (m.open !== undefined) b.open = !!m.open; return this.changed();
      case 'here': if (s.here === m.course) return; s.here = whole(m.course, MAPS); if (b.phase === 'load') this.ready(); return this.changed();
      case 'away': if (s.away === !!m.on) return; s.away = !!m.on; (this.seen[s.slot] ??= { t: now, x: 0, y: 0, z: 0, s: 0, hit: 0, down: false }).t = now; if (b.phase === 'load') this.ready(); return this.changed();
      case 'bye': b.seats = b.seats.filter(e => e !== s); try { w.close(1000, 'bye'); } catch { } if (b.phase === 'load') this.ready(); if (b.phase === 'race') this.over(); return this.changed();
      case 'start': if (!lead || b.phase !== 'wait') return; b.phase = 'load'; b.last = undefined; for (const o of b.seats) { o.here = -1; o.away = false; } b.due = now + LOAD; this.wipe(); { const grid = [...Array(SEATS).keys()]; for (let i = SEATS - 1; i > 0; i--) { const j = crypto.getRandomValues(new Uint32Array(1))[0] % (i + 1); [grid[i], grid[j]] = [grid[j], grid[i]]; } /* people start in front of the bots */ grid.sort((p, e) => +b.seats.some(o => o.slot === e) - +b.seats.some(o => o.slot === p)); const names: string[] = Array(SEATS).fill(''); for (const o of b.seats) names[o.slot] = o.name; b.load = { k: 'load', seed: 1 + crypto.getRandomValues(new Uint32Array(1))[0] % 1e6, grid, course: b.course, level: b.level, people: b.seats.map(o => o.slot), names }; this.tell(b.load); } await this.changed(); this.ready(); return;
      default: if (b.phase === 'race' && now >= b.start) this.play(w, s, m, now);
    }
  }
  private wipe() { this.seen = {}; this.gates.clear(); this.done.clear(); this.rolled.clear(); this.passed.clear(); }
  /** All who are there have the mountain: off they go. */
  private ready() { const b = this.b!; if (b.phase === 'load' && b.seats.every(q => q.gone || q.away || q.here === b.course)) this.launch(); }
  private launch() { const b = this.b!, now = Date.now(); b.phase = 'race'; b.start = now + 900; b.due = now + LONGEST; for (const q of b.seats) this.seen[q.slot] = { t: now + 5000, x: 0, y: 0, z: 0, s: 0, hit: 0, down: false }; /* who has no mountain yet is replaced until it is there */ for (const q of b.seats) if (q.here !== b.course) q.away = true; this.tell({ k: 'go', at: b.start }); void this.changed(); }
  /** What a rider says happened: only about bikes that are theirs, only what can be true. */
  private play(w: WebSocket, s: Seat, m: Play, now: number) {
    const mine = (i: unknown) => Number.isInteger(i) && (i as number) >= 0 && (i as number) < SEATS && this.rides(i as number) === s.slot, T = (now - this.b!.start) / 1000 - 3.6;
    switch (m.k) {
      case 's': { if (!Array.isArray(m.b) || m.b.length > SEATS || !fin(m.t)) return; const list = m.b.filter(a => Array.isArray(a) && a.length === SNAP && a.every(fin) && mine(a[0])); for (const a of list) { const q = this.seen[a[0]] ??= { t: 0, x: 0, y: 0, z: 0, s: 0, hit: 0, down: false }; q.t = now; q.x = a[1] / 100; q.y = a[2] / 100; q.z = a[3] / 100; q.s = a[12] / 10; q.down = !!(a[11] & 2); } if (list.length) this.tell({ k: 's', t: m.t, b: list }, w); /* silent for three seconds: a bot takes over */ for (const q of this.b!.seats) if (!q.away && !q.gone && now - (this.seen[q.slot]?.t ?? now) > 3000) { q.away = true; void this.changed(); } return; }
      case 'hit': { if (!mine(m.f) || !Number.isInteger(m.to) || m.to === m.f || !fin(m.w) || !fin(m.p)) return; const a = this.seen[m.f], b = this.seen[m.to]; if (!a || !b || !a.s || !b.s || a.down || b.down || now - a.hit < 560 || Math.hypot(a.x - b.x, a.y - b.y) > 7 || Math.abs(a.z - b.z) > 3 || this.done.has(m.to)) return; a.hit = now; this.tell({ k: 'hit', f: m.f, to: m.to, w: Math.max(0, Math.min(1.6, m.w)), p: Math.max(-6, Math.min(6, m.p)), kick: m.kick ? 1 : 0 }); return; }
      case 'crash': if (!mine(m.b) || !Array.isArray(m.at) || m.at.length !== 6 || !m.at.every(fin) || !fin(m.v)) return; (this.seen[m.b] ??= { t: now, x: 0, y: 0, z: 0, s: 0, hit: 0, down: false }).down = true; this.tell({ k: 'crash', b: m.b, by: Number.isInteger(m.by) && m.by >= 0 && m.by < SEATS ? m.by : -1, v: m.v, why: String(m.why ?? '').slice(0, 8), at: m.at }, w); return;
      case 'gate': { if (!mine(m.b) || !Number.isInteger(m.g) || m.g < 0 || m.g > 9 || this.passed.has(m.b + ':' + m.g)) return; this.passed.add(m.b + ':' + m.g); const g = this.gates.get(m.g) ?? { n: 0, t: now }; g.n++; this.gates.set(m.g, g); this.tell({ k: 'gate', b: m.b, g: m.g, at: g.n, gap: (now - g.t) / 1000 }); return; }
      case 'pick': if (mine(m.b) && Number.isInteger(m.i)) this.tell({ k: 'pick', b: m.b, i: m.i }, w); return;
      case 'roll': if (!Number.isInteger(m.at) || m.at < 0 || m.at > 9 || this.rolled.has(m.at)) return; this.rolled.set(m.at, T); this.tell({ k: 'roll', at: m.at, t: T }); return;
      case 'done': { if (!mine(m.b) || this.done.has(m.b) || !fin(m.t) || T < 60) return; /* the clock of the room has the last word */ const t = Math.max(T - 1.5, Math.min(T + .5, m.t)); this.done.set(m.b, { slot: m.b, name: '', bot: false, t, s: 0, score: whole(m.score, 1e7), kos: whole(m.kos, 1000) }); this.tell({ k: 'done', b: m.b, t, score: whole(m.score, 1e7), kos: whole(m.kos, 1000) }); this.over(); return; }
    }
  }
  /** All people home: the end. The first of them gives the others some time. */
  private over() { const b = this.b!, people = b.seats.filter(q => !q.gone); if (people.length && people.every(q => this.done.has(q.slot))) { b.due = Date.now() + 2500; void this.keep(); } else if (people.some(q => this.done.has(q.slot)) && b.due > Date.now() + AFTER) { b.due = Date.now() + AFTER; void this.keep(); } }
  private finish() { const b = this.b!; const list: Result[] = [...Array(SEATS).keys()].map(i => { const d = this.done.get(i), name = b.load?.names[i] ?? ''; return { slot: i, name, bot: !name, t: d?.t ?? 0, s: this.seen[i]?.s ?? 0, score: d?.score ?? 0, kos: d?.kos ?? 0 }; }).sort((p, q) => (p.t || 1e9) - (q.t || 1e9) || q.s - p.s), at = (Date.now() - b.start) / 1000 - 3.6; b.phase = 'wait'; b.load = undefined; b.start = 0; b.due = 0; b.last = list; this.tell({ k: 'end', list, at }); for (const q of b.seats) if (!q.gone) q.away = false; this.wipe(); }
}
const fin = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v), whole = (v: unknown, n: number) => Math.max(0, Math.min(n - 1, Math.floor(+(v as number)) || 0));

/** The list of rooms, and how many people are about. */
export class Lobby extends DurableObject<Env> {
  private rooms = new Map<string, Card & { open: boolean; t: number }>(); constructor(c: DurableObjectState, e: Env) { super(c, e); c.setWebSocketAutoResponse(new WebSocketRequestResponsePair('p', 'o')); void c.blockConcurrencyWhile(async () => { this.rooms = await c.storage.get<Map<string, Card & { open: boolean; t: number }>>('r') ?? this.rooms; }); }
  async room() { this.sweep(); return this.rooms.size < 300; }
  async note(code: string, c?: Card & { open: boolean }) { if (c) this.rooms.set(code, { ...c, t: Date.now() }); else if (!this.rooms.delete(code)) return; this.sweep(); await this.ctx.storage.put('r', this.rooms); this.tell(); }
  private sweep() { const now = Date.now(); for (const [k, r] of this.rooms) if (now - r.t > 200000) this.rooms.delete(k); }
  private get news() { let n = this.ctx.getWebSockets().filter(w => w.readyState === 1).length; for (const r of this.rooms.values()) n += r.n; return JSON.stringify({ k: 'rooms', list: [...this.rooms.values()].filter(r => r.open).sort((a, b) => +a.racing - +b.racing || +(a.n >= SEATS) - +(b.n >= SEATS) || b.n - a.n).slice(0, 60).map(({ code, name, course, level, n, racing }) => ({ code, name, course, level, n, racing })), online: n }); }
  private tell() { const s = this.news; for (const w of this.ctx.getWebSockets()) if (w.readyState === 1) try { w.send(s); } catch { } }
  async fetch() { if (this.ctx.getWebSockets().length > 2000) return refuse('busy'); const [a, z] = Object.values(new WebSocketPair()); this.ctx.acceptWebSocket(z); this.sweep(); this.tell(); return new Response(null, { status: 101, webSocket: a }); }
  async webSocketMessage() { } async webSocketClose(w: WebSocket) { try { w.close(1000); } catch { } this.tell(); } async webSocketError() { this.tell(); }
}
