// враги: 5 островов по 3 вида: обычный, рогатый, хранитель острова
const M = [1, 1.65, 2.5, 3.6, 4.9], D = [1, 1.3, 1.65, 2, 2.4]; export const KINDS = M.flatMap((m, i) => [{ hp: 48 * m, sp: 1.15 + i * .06, dmg: 13 * D[i], r: .17, h: 1.38, reach: .98, wind: .85 - i * .04, L: .72 }, { hp: 95 * m, sp: 1.0 + i * .05, dmg: 21 * D[i], r: .2, h: 1.55, reach: 1.07, wind: 1.05 - i * .04, L: .78 }, { hp: 420 * m, sp: 1.05 + i * .05, dmg: 30 * D[i], r: .3, h: 2.05, reach: 1.45, wind: 1.1, L: 1.0, boss: 1 }]);
export const turn = (a, b, m) => { let d = (b - a) % 6.28319; if (d > Math.PI) d -= 6.28319; if (d < -Math.PI) d += 6.28319; return a + Math.max(-m, Math.min(m, d)); };
export class Sim { // считает только ведущий игрок
  constructor(g) { this.g = g; this.t = 0; this.H = []; this.rs = []; }
  home(H, w) { this.H = H.map(h => [h[0], h[1], h[2] + w * 3]); this.rs = H.map(() => 0); }
  adopt() { this.rs = this.H.map(() => this.t); for (const e of this.g.enemies.values()) { e.tm ??= 0; e.cd ??= 1; e.frz ??= 0; } }
  update(dt) {
    this.t += dt; const g = this.g, pl = g.players().filter(p => !p.down); this.H.forEach((h, i) => { if (![...g.enemies.values()].some(e => e.z0 === i)) { if (this.rs[i] <= this.t) { const K = KINDS[h[2]], hp = Math.round(K.hp * (1 + .3 * (g.count() - 1))); Object.assign(g.addEnemy({ id: Math.random().toString(36).slice(2, 8) + i, k: h[2], x: h[0], z: h[1], yaw: 0, hp, mh: hp, st: 5, z0: i }), { tm: 1.6, cd: 1, frz: 0 }); this.rs[i] = 1e9; } } else this.rs[i] = this.t + (h[2] % 3 === 2 ? 60 : 18); });
    for (const e of g.enemies.values()) this.ai(e, dt, pl);
  }
  ai(e, dt, pl) { // 0 стоит 1 идёт 2 замах 3 удар 4 оглушён 5 встаёт
    const K = KINDS[e.k], h = this.H[e.z0] || [e.x, e.z]; e.tm -= dt; e.cd -= dt; if (e.frz > 0) { e.frz -= dt; e.st = 4; if (e.frz <= 0) e.st = 0; return; } if (e.st >= 3) { if (e.tm <= 0) e.st = 0; return; } let P = null, bd = 99; for (const p of pl) { const d = Math.hypot(p.x - e.x, p.z - e.z) * (e.hate === p.id ? .7 : 1); if (d < bd) { bd = d; P = p; } } const d = P ? Math.hypot(P.x - e.x, P.z - e.z) : 99, far = Math.hypot(e.x - h[0], e.z - h[1]);
    if (e.st === 2) { { const G = pl.find(p => p.id === e.tgt); if (G) e.yaw = turn(e.yaw, Math.atan2(G.x - e.x, G.z - e.z), dt * 3); } if (e.tm <= 0) { e.st = 3; e.tm = 1.05; } return; }
    const see = P && (d < (e.hate ? 13 : K.boss ? 7 : 5)) && far < 12, go = (x, z, s) => { const a = x - e.x, b = z - e.z, l = Math.hypot(a, b) || 1; e.yaw = turn(e.yaw, Math.atan2(a, b), dt * 6); e.x += a / l * s * dt; e.z += b / l * s * dt; };
    if (see) { e.st = 1; e.tgt = P.id; if (d > K.reach * .85) go(P.x, P.z, K.sp); else { e.yaw = turn(e.yaw, Math.atan2(P.x - e.x, P.z - e.z), dt * 6); e.st = 0; if (e.cd <= 0) { e.st = 2; e.tm = K.wind; e.cd = (K.boss ? 2.1 : 2.5) + Math.random() * 1.1; e.tgt = P.id; e.at = Math.random() * 3 | 0; } } } else { e.hate = null; e.tgt = ''; if (far > .6) { e.st = 1; go(h[0], h[1], K.sp); } else e.st = 0; if (e.hp < e.mh) e.hp = Math.min(e.mh, e.hp + dt * 6); }
    for (const o of this.g.enemies.values()) if (o !== e) { const a = e.x - o.x, b = e.z - o.z, l = Math.hypot(a, b); if (l < .7 && l > .01) { e.x += a / l * dt; e.z += b / l * dt; } } this.g.block(e, K.r);
  }
  hit(id, d, x, z, by, st = 0, frz = 0, kb = .16) { const e = this.g.enemies.get(id); if (!e || !(d > 0)) return; const K = KINDS[e.k]; d = Math.min(d, 2500); e.hp -= d; e.hate = by; const l = Math.hypot(x, z) || 1, w = Math.min(6, kb || .16) * (K.boss ? .3 : 1); for (let i = 0; i < 4; i++) { e.x += x / l * w / 4; e.z += z / l * w / 4; this.g.block(e, K.r); } if (frz) e.frz = Math.min(3, frz) * (K.boss ? .4 : 1); else if (st || (e.st < 2 && !K.boss) || (e.k % 3 === 0 && Math.random() < .5)) { e.st = 4; e.tm = Math.max(.35, Math.min(3, st) * (K.boss ? .4 : 1)); } if (e.hp <= 0) this.g.ev({ k: 'kill', id, t: e.k, x: e.x, z: e.z }); }
  stagger(id) { const e = this.g.enemies.get(id); if (e) { e.st = 4; e.tm = 1.5; e.cd = 1.8; e.rec = 1; } }
}
