/** Keyboard and gamepad. */
import { clamp } from '../core/math.ts'; import type { Orders } from './bike.ts';
export class Controls {
  keys = new Set<string>(); hit = new Set<string>(); pad = false; /** A phone trembles in the hand. */ shake = matchMedia('(pointer: coarse)').matches; private last: boolean[] = []; used = false;
  constructor() {
    addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey) return; const field = (e.target as HTMLElement)?.matches?.('input,select'); if (/^(Arrow|Space|Tab)/.test(e.code) && !field) e.preventDefault(); if (!e.repeat) this.hit.add(e.code); this.keys.add(e.code); this.used = true; this.pad = false; });
    addEventListener('keyup', e => this.keys.delete(e.code)); addEventListener('blur', () => this.keys.clear());
  }
  take(...k: string[]) { let r = false; for (const c of k) if (this.hit.delete(c)) r = true; return r; }
  private get gp() { return navigator.getGamepads?.().find(q => q && q.mapping === 'standard'); }
  /** Buttons of the pad become keys, so that the menus know only keys. */
  poll() { const p = this.gp; if (!p) return; const B = p.buttons.map(b => b.pressed), x = p.axes[0], y = p.axes[1]; B[12] ||= y < -.6; B[13] ||= y > .6; B[14] ||= x < -.6; B[15] ||= x > .6; if (B.some(b => b) || Math.abs(x) > .2) { this.pad = true; this.used = true; } const map: Record<number, string> = { 0: 'Enter', 1: 'Escape', 9: 'Escape', 3: 'KeyC', 12: 'ArrowUp', 13: 'ArrowDown', 14: 'ArrowLeft', 15: 'ArrowRight' }; for (const i in map) if (B[+i] && !this.last[+i]) this.hit.add('pad:' + map[+i]); if (B[8] && !this.last[8]) this.hit.add('KeyR'); this.last = B; }
  read(o: Orders) {
    const K = (...c: string[]) => c.some(k => this.keys.has(k)); o.steer = (K('KeyD', 'ArrowRight') ? 1 : 0) - (K('KeyA', 'ArrowLeft') ? 1 : 0); const up = K('KeyW', 'ArrowUp'), dn = K('KeyS', 'ArrowDown'); o.pedal = up ? 1 : 0; o.brake = dn ? 1 : 0; o.lean = (up ? 1 : 0) - (dn ? 1 : 0); o.turbo = K('ShiftLeft', 'ShiftRight'); o.hop = K('Space'); o.blow = K('KeyQ') ? -1 : K('KeyE') ? 1 : 0; o.kick = K('KeyF', 'AltLeft');
    const p = this.gp; if (p && this.pad) { const x = Math.abs(p.axes[0]) < .1 ? 0 : p.axes[0], B = p.buttons; if (x) o.steer = Math.sign(x) * Math.pow(Math.abs(x), 1.35); else if (B[14].pressed || B[15].pressed) o.steer = B[15].pressed ? 1 : -1; o.pedal = Math.max(B[7].value, 0); o.brake = B[6].value; const y = Math.abs(p.axes[1]) < .3 ? 0 : -p.axes[1]; o.lean = y || (B[12].pressed ? 1 : B[13].pressed ? -1 : 0); o.hop = B[0].pressed; o.turbo = B[2].pressed || B[1].pressed; o.blow = B[4].pressed ? -1 : B[5].pressed ? 1 : 0; o.kick = B[3].pressed; }
  }
  rumble(a: number, ms: number) { if (!this.pad) { if (this.shake) navigator.vibrate?.(ms * clamp(a, .2, 1) * .5); return; } (this.gp as any)?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: clamp(a, 0, 1), weakMagnitude: clamp(a * .7, 0, 1) }).catch(() => { }); }
}
