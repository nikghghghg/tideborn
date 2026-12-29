export const KINDS = [{ hp: 45, sp: 1.35, dmg: 12, r: .3, h: 1.15, reach: 1.15, xp: 16, wind: .62 }, { hp: 110, sp: 1.15, dmg: 21, r: .38, h: 1.4, reach: 1.3, xp: 45, wind: .78 }];
const HOME = [[-1.6, -15.4, 0], [1.5, -16.6, 0], [-1.3, -18.4, 0], [.6, -19, 1], [.2, -13.2, 0]];
export const turn = (a, b, m) => { let d = (b - a) % 6.28319; if (d > Math.PI) d -= 6.28319; if (d < -Math.PI) d += 6.28319; return a + Math.max(-m, Math.min(m, d)); };
export class Sim { // считает только ведущий игрок
  constructor(g) { this.g = g; this.t = 0; this.rs = HOME.map(() => 0); }
  adopt() { this.rs = HOME.map(() => this.t); for (const e of this.g.enemies.values()) { e.tm ??= 0; e.cd ??= 1; e.frz ??= 0; } }
  update(dt) {
    this.t += dt; const g = this.g, pl = g.players().filter(p => !p.down); HOME.forEach((h, i) => { if (![...g.enemies.values()].some(e => e.z0 === i)) { if (this.rs[i] <= this.t) { const K = KINDS[h[2]], hp = Math.round(K.hp * (1 + .3 * (g.count() - 1))); Object.assign(g.addEnemy({ id: Math.random().toString(36).slice(2, 8) + i, k: h[2], x: h[0], z: h[1], yaw: 0, hp, mh: hp, st: 5, z0: i }), { tm: 1.6, cd: 1, frz: 0 }); this.rs[i] = 1e9; } } else this.rs[i] = this.t + 18; });
    for (const e of g.enemies.values()) this.ai(e, dt, pl);
  }
  ai(e, dt, pl) { // 0 стоит 1 идёт 2 замах 3 удар 4 оглушён 5 встаёт
    const K = KINDS[e.k], h = HOME[e.z0]; e.tm -= dt; e.cd -= dt; if (e.frz > 0) { e.frz -= dt; e.st = 4; if (e.frz <= 0) e.st = 0; return; } if (e.st >= 3) { if (e.tm <= 0) e.st = 0; return; } let P = null, bd = 99; for (const p of pl) { const d = Math.hypot(p.x - e.x, p.z - e.z) * (e.hate === p.id ? .7 : 1); if (d < bd) { bd = d; P = p; } } const d = P ? Math.hypot(P.x - e.x, P.z - e.z) : 99, far = Math.hypot(e.x - h[0], e.z - h[1]);
    if (e.st === 2) { if (P) e.yaw = turn(e.yaw, Math.atan2(P.x - e.x, P.z - e.z), dt * 2.5); if (e.tm <= 0) { e.st = 3; e.tm = .75; if (P) this.g.ev({ k: 'atk', id: e.id, to: P.id, dmg: K.dmg }); } return; }
    const see = P && (d < (e.hate ? 14 : 6.5)) && far < 11, go = (x, z, s) => { const a = x - e.x, b = z - e.z, l = Math.hypot(a, b) || 1; e.yaw = turn(e.yaw, Math.atan2(a, b), dt * 6); e.x += a / l * s * dt; e.z += b / l * s * dt; };
    if (see) { e.st = 1; if (d > K.reach * .85) go(P.x, P.z, K.sp); else { e.yaw = turn(e.yaw, Math.atan2(P.x - e.x, P.z - e.z), dt * 6); e.st = 0; if (e.cd <= 0) { e.st = 2; e.tm = K.wind; e.cd = 2.1 + Math.random() * .9; e.at = Math.random() * 3 | 0; } } } else { e.hate = null; if (far > .6) { e.st = 1; go(h[0], h[1], K.sp); } else e.st = 0; if (e.hp < e.mh) e.hp = Math.min(e.mh, e.hp + dt * 6); }
    for (const o of this.g.enemies.values()) if (o !== e) { const a = e.x - o.x, b = e.z - o.z, l = Math.hypot(a, b); if (l < .7 && l > .01) { e.x += a / l * dt; e.z += b / l * dt; } } this.g.block(e, K.r);
  }
  hit(id, d, x, z, by, st = 0, frz = 0) { const e = this.g.enemies.get(id); if (!e || !(d > 0)) return; d = Math.min(d, 900); e.hp -= d; e.hate = by; const l = Math.hypot(x, z) || 1; e.x += x / l * .16; e.z += z / l * .16; if (frz) e.frz = Math.min(3, frz); else if (st || e.st < 2 || (e.k === 0 && Math.random() < .5)) { e.st = 4; e.tm = Math.max(.35, Math.min(2, st)); } if (e.hp <= 0) this.g.ev({ k: 'kill', id, t: e.k, x: e.x, z: e.z }); }
  stagger(id) { const e = this.g.enemies.get(id); if (e) { e.st = 4; e.tm = 1.5; e.cd = 2; } }
}
