import { height, collide, ARENA, CAMP } from './world.js';
import { KINDS } from './models.js';
// Монстрами управляет ведущий игрок комнаты
const Z = [[26, -30, 1, 3], [-28, -34, 2, 3], [2, -30, 0, 3], [27, -62, 1, 3], [-26, -66, 2, 3], [-3, -56, 0, 3]];
export const need = n => 10 + 3 * n;
export class Sim {
  constructor(g) { this.g = g; this.q = { n: 0, ph: 0, rd: 1 }; this.nid = 1; this.rs = Z.map(() => []); this.t = 0; }
  spawn(k, x, z, zone = -1) {
    const n = this.g.count(), K = KINDS[k], hp = Math.round(K.hp * (1 + .45 * (this.q.rd - 1)) * (k === 3 ? .35 + .65 * n : 1 + .2 * (n - 1)));
    const e = this.g.addEnemy({ id: Math.random().toString(36).slice(2, 7) + this.nid++, k, x, z, yaw: Math.random() * 6, hp, mh: hp, st: 0 });
    Object.assign(e, { hx: x, hz: z, zone, tm: Math.random() * 2, cd: 1, tgt: null }); return e;
  }
  adopt() { for (const e of this.g.enemies.values()) { e.tm ??= 1; e.cd ??= 1; if (e.hx == null) { e.hx = e.x; e.hz = e.z; let b = 1e9; e.zone = -1; if (e.k < 3) Z.forEach((q, i) => { const d = Math.hypot(q[0] - e.x, q[1] - e.z); if (d < b && q[2] === e.k) { b = d; e.zone = i; e.hx = q[0]; e.hz = q[1]; } }); else { e.hx = ARENA.x; e.hz = ARENA.z; } } } }
  update(dt) {
    this.t += dt; const g = this.g, q = this.q, pl = g.players().filter(p => !p.down && Math.hypot(p.x, p.z) > CAMP.r + 1);
    const cnt = Z.map(() => 0); for (const e of g.enemies.values()) if (e.zone >= 0) cnt[e.zone]++;
    Z.forEach((z, i) => { const w = this.rs[i]; while (cnt[i] + w.length < z[3]) w.push(this.t + (this.t < 1 ? 0 : 16 + Math.random() * 8)); while (w.length && w[0] <= this.t) { w.shift(); const a = Math.random() * 6.28, r = 1 + Math.random() * 5; this.spawn(z[2], z[0] + Math.cos(a) * r, z[1] + Math.sin(a) * r, i); } });
    if (q.ph === 0 && q.n >= need(g.count())) { q.ph = 1; q.n = 0; }
    if (q.ph === 1 && ![...g.enemies.values()].some(e => e.k === 3)) this.spawn(3, ARENA.x, ARENA.z - 5);
    if (q.ph === 2 && (this.vt = (this.vt ?? 45) - dt) < 0) { this.vt = null; q.ph = 0; q.n = 0; q.rd++; }
    for (const e of g.enemies.values()) this.ai(e, dt, pl);
  }
  ai(e, dt, pl) {
    const K = KINDS[e.k], g = this.g; e.tm -= dt; e.cd -= dt;
    let T = null, bd = 1e9; for (const p of pl) { const d = Math.hypot(p.x - e.x, p.z - e.z) * (e.hate === p.id ? .6 : 1); if (d < bd) { bd = d; T = p; } }
    const real = T ? Math.hypot(T.x - e.x, T.z - e.z) : 1e9, home = Math.hypot(e.x - e.hx, e.z - e.hz);
    const see = e.k === 3 ? T && Math.hypot(T.x - ARENA.x, T.z - ARENA.z) < 18 : T && (real < (e.hate ? 26 : e.k === 2 ? 15 : 11)) && home < 26;
    const go = (x, z, sp) => { const dx = x - e.x, dz = z - e.z, d = Math.hypot(dx, dz); if (d < .1) return; e.yaw = turn(e.yaw, Math.atan2(dx, dz), dt * 7); e.x += dx / d * sp * dt; e.z += dz / d * sp * dt; };
    if (e.st === 2) { // замах
      if (T) e.yaw = turn(e.yaw, Math.atan2(T.x - e.x, T.z - e.z), dt * 3);
      if (e.tm <= 0) {
        e.st = 3; e.tm = e.k === 3 ? 1.1 : .55; const dmg = Math.round(K.dmg * (1 + .22 * (this.q.rd - 1)));
        if (e.at === 'slam') g.ev({ k: 'slam', x: e.x, z: e.z, r: 5.6, dmg }); 
        else if (T && (e.k === 2 || e.at === 'rock')) { const y = height(e.x, e.z) + (e.k === 3 ? 3.4 : 1.35); g.ev({ k: 'proj', t: e.k === 3 ? 'rock' : 'bone', id: e.id, a: [e.x + Math.sin(e.yaw) * .6, y, e.z + Math.cos(e.yaw) * .6], b: [T.x, T.y - .25, T.z], dmg: e.k === 3 ? Math.round(dmg * .8) : dmg }); }
        else if (T && e.at !== 'slam') g.ev({ k: 'atk', id: e.id, to: T.id, dmg });
      } return;
    }
    if (e.st >= 3) { if (e.tm <= 0) { e.st = see ? 1 : 0; } return; }
    if (see) {
      e.st = 1; const near = e.k === 2 ? 11 : K.reach * .85;
      if (e.k === 3) {
        if (e.hp < e.mh / 2 && !e.sum) { e.sum = 1; for (let i = 0; i < 1 + g.count(); i++) this.spawn(0, e.x + Math.cos(i * 2) * 5, e.z + Math.sin(i * 2) * 5); }
        if (e.cd <= 0) { if (real < 5) { e.at = 'slam'; e.st = 2; e.tm = 1.35; e.cd = 3.6; g.ev({ k: 'warn', x: e.x, z: e.z, r: 5.6, t: 1.35 }); return; } if (real > 6.5) { e.at = 'rock'; e.st = 2; e.tm = .9; e.cd = 3; return; } }
        if (real > 3.4) go(T.x, T.z, K.sp * (e.hp < e.mh / 2 ? 1.5 : 1));
      } else {
        if (e.k === 2 && real < 5) go(e.x * 2 - T.x, e.z * 2 - T.z, K.sp); else if (real > near) go(T.x, T.z, K.sp); else e.yaw = turn(e.yaw, Math.atan2(T.x - e.x, T.z - e.z), dt * 7);
        if (real < K.reach && e.cd <= 0) { e.st = 2; e.at = ''; e.tm = e.k === 2 ? .9 : .6; e.cd = e.k === 2 ? 2.8 : 1.7 + Math.random() * .6; }
      }
    } else {
      e.hate = null; e.st = 0; if (home > (e.k === 3 ? 2 : 7)) go(e.hx, e.hz, K.sp); else if (e.k < 3) { if (e.tm <= 0) { e.tm = 2 + Math.random() * 4; const a = Math.random() * 6.28; e.wx = e.hx + Math.cos(a) * 5; e.wz = e.hz + Math.sin(a) * 5; } if (e.wx != null && Math.hypot(e.wx - e.x, e.wz - e.z) > .5) go(e.wx, e.wz, K.sp * .35); }
      if (e.hp < e.mh && home < 8) e.hp = Math.min(e.mh, e.hp + e.mh * dt * .06);
    }
    for (const o of g.enemies.values()) if (o !== e) { const dx = e.x - o.x, dz = e.z - o.z, d = Math.hypot(dx, dz), m = K.r + KINDS[o.k].r; if (d < m && d > .01) { e.x += dx / d * (m - d) * .3; e.z += dz / d * (m - d) * .3; } }
    if (e.k < 3) { collide(e, K.r * .7, e.zone >= 0); const c = Math.hypot(e.x, e.z); if (c < 13) { e.x *= 13 / c; e.z *= 13 / c; } }
    else { const dx = e.x - ARENA.x, dz = e.z - ARENA.z, d = Math.hypot(dx, dz); if (d > 13) { e.x = ARENA.x + dx / d * 13; e.z = ARENA.z + dz / d * 13; } }
  }
  hit(id, dmg, kx, kz, by) {
    const e = this.g.enemies.get(id); if (!e || !(dmg > 0)) return; dmg = Math.min(dmg, 2000); e.hp -= dmg; e.hate = by;
    if (e.k < 3) { const l = Math.hypot(kx, kz) || 1, s = Math.min(.6, l); e.x += kx / l * s; e.z += kz / l * s; if (e.st !== 2 || Math.random() < .5) { e.st = 4; e.tm = .28; } }
    if (e.hp <= 0) { if (e.k === 3) { this.q.ph = 2; this.vt = 45; } else if (this.q.ph === 0) this.q.n++; this.g.ev({ k: 'kill', id, t: e.k, x: e.x, z: e.z, rd: this.q.rd }); }
  }
  stagger(id) { const e = this.g.enemies.get(id); if (e && e.k < 3) { e.st = 4; e.tm = 1.1; e.cd = 1.6; } }
}
export function turn(a, b, m) { let d = (b - a) % 6.28319; if (d > Math.PI) d -= 6.28319; if (d < -Math.PI) d += 6.28319; return a + Math.max(-m, Math.min(m, d)); }
