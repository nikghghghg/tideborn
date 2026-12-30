import * as T from 'three';
import { buildWorld, height, collide, obstacles, ARENA, CAMP } from './world.js';
import { enemyModel, KINDS, RAR, weapons, showWeapon, handMesh, avatar, label, arrowGeo, rockGeo, COL, } from './models.js';
import { Sim, need } from './sim.js';
import { Net } from './net.js';
import { sfx, initAudio } from './sfx.js';
const $ = s => document.querySelector(s), V = (x, y, z) => new T.Vector3(x, y, z), cl = (x, a, b) => Math.min(b, Math.max(a, x));
const num = (x, d = 0) => Number.isFinite(x) ? x : d;
const R = new T.WebGLRenderer({ canvas: $('#c'), antialias: true, powerPreference: 'high-performance' });
R.setPixelRatio(Math.min(devicePixelRatio, 1.75)); R.xr.enabled = true; R.xr.setReferenceSpaceType('local-floor'); R.xr.setFoveation(1);
const scene = new T.Scene(), cam = new T.PerspectiveCamera(72, 1, .06, 600), rig = new T.Group(); rig.add(cam); scene.add(rig);
const world = buildWorld(scene); scene.add(new T.Group());
const fit = () => { if (R.xr.isPresenting) return; R.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); }; addEventListener('resize', fit); fit();

// ---------- герой ----------
const WN = ['Меч', 'Лук', 'Посох'], SLOT = ['Меч', 'Лук', 'Посох', 'Броня'];
const me = { name: 'Герой', lvl: 1, xp: 0, hp: 100, mana: 100, pot: 3, w: 0, gear: [0, 1, 2, 3].map(() => ({ p: 0, r: 0 })), down: false, inv: 0, downT: 0, vy: 0, air: false };
try { const s = JSON.parse(localStorage.getItem('kamlord') || 'null'); if (s) { me.name = String(s.name || me.name).slice(0, 14); me.lvl = cl(num(s.lvl, 1) | 0, 1, 99); me.xp = num(s.xp); me.pot = cl(num(s.pot, 3), 0, 9); if (Array.isArray(s.gear)) s.gear.slice(0, 4).forEach((g, i) => me.gear[i] = { p: num(g.p), r: cl(num(g.r) | 0, 0, 4) }); } } catch (e) { }
const save = () => { try { localStorage.setItem('kamlord', JSON.stringify({ name: me.name, lvl: me.lvl, xp: me.xp, pot: me.pot, gear: me.gear })); } catch (e) { } };
const maxHp = () => 100 + 15 * (me.lvl - 1), xpNeed = () => 50 + 35 * me.lvl, dmgK = i => (1 + .12 * (me.lvl - 1)) * (1 + me.gear[i].p * .08), armor = () => Math.min(.5, me.gear[3].p * .03);
me.hp = maxHp();
let playing = false, gorilla = false, sprint = false, T0 = 0;
const enemies = new Map(), peers = new Map(), dead = new Set();
const head = V(0, 0, 0), headQ = new T.Quaternion(), hands = [0, 1].map(i => { const g = new T.Group(), aim = new T.Group(), h = handMesh(0xf0c09a); g.add(h); rig.add(g, aim); return { g, aim, h, wp: V(0, 0, 0), prev: V(0, 0, 0), lp: V(0, 0, 0), ll: V(0, 0, 0), anchor: null, ok: false, pad: null, b: {}, pb: {}, spd: 0 }; });
const [L, Rh] = hands, W = weapons(); L.g.add(W.shield); L.aim.add(W.bow); Rh.g.add(W.sword); Rh.aim.add(W.staff);
const flat = { yaw: 0, pitch: 0, sw: 0, keys: {}, mv: [0, 0], fire: false, alt: false, hold: 0 };
const buzz = (h, i = .5, ms = 40) => { const a = h.pad?.hapticActuators?.[0]; try { a?.pulse?.(i, ms); } catch (e) { } };

const sim = new Sim({ enemies, count: () => peers.size + 1, addEnemy, ev, players: () => { const a = [{ id: net.id, x: head.x, y: head.y, z: head.z, down: me.down }]; for (const [id, p] of peers) if (p.ok) a.push({ id, x: p.h.x, y: p.h.y, z: p.h.z, down: p.dn }); return a; } });
const net = new Net({
  join: id => { peers.set(id, mkPeer(id)); lobby(); }, leave: id => { const p = peers.get(id); if (p) { scene.remove(p.g, p.tag); toast(p.nm + ' вышел', 2.5); peers.delete(id); } lobby(); },
  host: h => { if (h) sim.adopt(); }, msg: onMsg
});
function mkPeer(id) {
  const g = avatar(peers.size + 1), tag = label(512, 128, .9); scene.add(g, tag); g.visible = tag.visible = false;
  return { id, g, tag, ok: false, nm: 'Друг', h: V(0, 0, 0), hq: new T.Quaternion(), l: V(0, 0, 0), lq: new T.Quaternion(), r: V(0, 0, 0), rq: new T.Quaternion(), hp: 1, mh: 1, lv: 1, w: 0, key: '', rev: 0 };
}
function addEnemy(o) { const g = enemyModel(o.k), e = Object.assign(o, { g, dx: o.x, dz: o.z, dy: o.yaw, fl: 0, ph: Math.random() * 6, stT: 0, hc: 0 }); scene.add(g); enemies.set(e.id, e); return e; }
function rmEnemy(e) { scene.remove(e.g); e.g.userData.m.dispose(); enemies.delete(e.id); }
function ev(m) { net.send(m); onEv(m); }

// ---------- сеть ----------
function onMsg(m, from) {
  const p = peers.get(from); if (!p) return;
  if (m.k === 'p') {
    const f = (v, q, a) => { if (Array.isArray(a) && a.length === 7 && a.every(Number.isFinite)) { v.set(a[0], a[1], a[2]); q.set(a[3], a[4], a[5], a[6]).normalize(); } };
    f(p.h, p.hq, m.h); f(p.l, p.lq, m.l); f(p.r, p.rq, m.r); if (!p.ok) { p.ok = true; const u = p.g.userData; u.head.position.copy(p.h); u.L.position.copy(p.l); u.R.position.copy(p.r); }
    p.w = cl(num(m.w) | 0, 0, 2); p.hp = num(m.hp); p.mh = Math.max(1, num(m.mh, 1)); p.lv = num(m.lv, 1) | 0; p.dn = !!m.dn; const nm = String(m.nm || 'Друг').slice(0, 14); if (nm !== p.nm) { p.nm = nm; lobby(); }
  } else if (m.k === 's' && !net.host && from === net.hostId && Array.isArray(m.e)) {
    const seen = new Set();
    for (const a of m.e.slice(0, 60)) { if (!Array.isArray(a) || !KINDS[a[1]] || !a.slice(2, 8).every(Number.isFinite) || dead.has(a[0])) continue; seen.add(a[0]); let e = enemies.get(a[0]); if (!e) e = addEnemy({ id: String(a[0]), k: a[1], x: a[2], z: a[3], yaw: a[4], hp: a[5], mh: a[6], st: a[7] }); e.x = a[2]; e.z = a[3]; e.yaw = a[4]; e.hp = a[5]; e.mh = a[6]; e.st = a[7]; }
    for (const e of [...enemies.values()]) if (!seen.has(e.id)) rmEnemy(e);
    if (m.qs) { sim.q.n = num(m.qs.n); sim.q.ph = cl(num(m.qs.ph) | 0, 0, 2); sim.q.rd = Math.max(1, num(m.qs.rd, 1) | 0); }
  } else if (m.k === 'hit') { if (net.host) sim.hit(String(m.id), num(m.d), num(m.x), num(m.z), from); }
  else if (m.k === 'stag') { if (net.host) sim.stagger(String(m.id)); }
  else onEv(m, p);
}
function onEv(m, p) {
  const d = m.x != null ? Math.hypot(num(m.x) - head.x, num(m.z) - head.z) : 0;
  if (m.k === 'kill') {
    if (dead.has(m.id)) return; dead.add(m.id); const e = enemies.get(m.id), K = KINDS[m.t]; if (!K) return; if (e) rmEnemy(e);
    burst(V(num(m.x), height(num(m.x), num(m.z)) + K.h * .5, num(m.z)), [0x4fc98b, 0x86a83e, 0xe6ddc8, 0x7c7389][m.t], m.t === 3 ? 70 : 16, m.t === 3 ? 7 : 3.4); sfx(m.t === 3 ? 'boom' : 'die', d);
    if (!playing) return; gainXp(Math.round(K.xp * (1 + .3 * (num(m.rd, 1) - 1)))); drop(m); if (m.t === 3) { toast('Каменный Лорд повержен!', 6); }
  } else if (m.k === 'atk') {
    if (m.to !== net.id || !playing) return; const e = enemies.get(m.id); if (!e || Math.hypot(e.x - head.x, e.z - head.z) > KINDS[e.k].reach + .8) return;
    if (blocks(e.x, e.z)) { blocked(); net.host ? sim.stagger(e.id) : net.send({ k: 'stag', id: e.id }, net.hostId); } else hurt(num(m.dmg));
  } else if (m.k === 'proj' && Array.isArray(m.a) && Array.isArray(m.b) && [...m.a, ...m.b].every(Number.isFinite)) {
    const a = V(...m.a), b = V(...m.b), v = b.clone().sub(a), sp = m.t === 'rock' ? 13 : 12, t = v.length() / sp; v.normalize().multiplyScalar(sp); const gr = m.t === 'rock' ? 5 : 1.5; v.y += gr * t / 2; shoot(m.t, a, v, gr, m.dmg, false); sfx('shot', a.distanceTo(head));
  } else if (m.k === 'warn') { ring(num(m.x), num(m.z), num(m.r), num(m.t, 1)); }
  else if (m.k === 'slam') {
    sfx('boom', d); burst(V(m.x, height(m.x, m.z) + .2, m.z), 0xa89ab5, 40, 6); if (!playing) return; if (d < 14) hands.forEach(h => buzz(h, .7, 150));
    const foot = height(head.x, head.z), up = gorilla ? head.y - foot > 1.5 : rig.position.y - foot > .35; if (d < m.r && !up) hurt(num(m.dmg));
  } else if (m.k === 'shot' && Array.isArray(m.a) && Array.isArray(m.v) && [...m.a, ...m.v].every(Number.isFinite)) shoot(m.t, V(...m.a), V(...m.v), m.t === 'arrow' ? 4 : 0, 0, false, true);
  else if (m.k === 'fx') { if (m.t === 'boom') { boomFx(V(num(m.x), num(m.y), num(m.z))); sfx('fire', d); } if (m.t === 'heal') { healFx(num(m.x), num(m.z)); if (playing && !me.down && d < 6) { heal(num(m.a)); } } }
  else if (m.k === 'rev') { if (m.to === net.id && me.down) revive(.5, p?.nm); }
}
function sendState() {
  const f = (v, q) => [v.x, v.y, v.z, q.x, q.y, q.z, q.w].map(a => Math.round(a * 1000) / 1000), q = new T.Quaternion(), a = f(head, headQ);
  const src = me.w === 1 ? L.aim : L.g, s2 = me.w === 2 ? Rh.aim : Rh.g;
  net.fast({ k: 'p', h: a, l: f(L.wp, src.getWorldQuaternion(q)), r: f(Rh.wp, s2.getWorldQuaternion(q)), w: me.w, hp: Math.round(me.hp), mh: maxHp(), lv: me.lvl, nm: me.name, dn: me.down ? 1 : 0 });
}
const r2 = x => Math.round(x * 100) / 100;
function sendSnap() { net.fast({ k: 's', e: [...enemies.values()].map(e => [e.id, e.k, r2(e.x), r2(e.z), r2(e.yaw), Math.ceil(e.hp), e.mh, e.st]), qs: sim.q }); }

// ---------- бой ----------
function strike(e, d, kx, kz, pos, crit) {
  if (me.down) return; d = Math.round(d * (.9 + Math.random() * .2)); e.fl = .12; burst(pos, 0xfff0c0, 6, 2.4); dmgText(pos, d, crit); sfx('hit');
  if (net.host) sim.hit(e.id, d, kx, kz, net.id); else { e.hp -= d; net.send({ k: 'hit', id: e.id, d, x: r2(kx), z: r2(kz) }, net.hostId); }
}
function blocks(x, z) {
  if (me.w !== 0 || me.down) return false; const dx = x - head.x, dz = z - head.z, l = Math.hypot(dx, dz) || 1;
  if (!R.xr.isPresenting) { const f = fwd(); return flat.alt && (f.x * dx + f.z * dz) / l > .35; }
  const hx = L.wp.x - head.x, hz = L.wp.z - head.z, hl = Math.hypot(hx, hz); return L.wp.y > head.y - .7 && hl > .18 && (hx * dx + hz * dz) / hl / l > .45;
}
function blocked() { sfx('block'); buzz(L, 1, 90); toast('Блок!', .8); }
function hurt(d) {
  if (me.down || me.inv > 0 || d <= 0 || !playing || Math.hypot(head.x, head.z) < CAMP.r) return; me.hp -= d * (1 - armor()); me.inv = .5; vign = .75; sfx('hurt'); hands.forEach(h => buzz(h, .8, 100));
  if (me.hp <= 0) { me.hp = 0; me.down = true; me.downT = peers.size ? 25 : 5; toast(peers.size ? 'Ты упал! Друг может поднять тебя: пусть подойдёт вплотную' : 'Ты упал. Вернёшься в лагерь через 5 секунд', 4); }
}
function heal(a) { if (me.down) return; me.hp = Math.min(maxHp(), me.hp + a); }
function revive(k, by) { me.down = false; me.hp = maxHp() * k; me.inv = 2; sfx('heal'); toast(by ? by + ' поднял тебя!' : 'Ты снова в лагере', 2.5); }
function gainXp(x) { me.xp += x; let up = false; while (me.xp >= xpNeed()) { me.xp -= xpNeed(); me.lvl++; up = true; } if (up) { me.hp = maxHp(); me.mana = 100; sfx('level'); toast('Уровень ' + me.lvl + '! Здоровья и урона больше', 3.5); burst(head.clone().add(fwd().multiplyScalar(1.4)), 0xffd77a, 30, 3); } save(); }
const drops = [], dropG = new T.OctahedronGeometry(.13);
function drop(m) {
  const put = o => { const q = new T.Mesh(dropG, new T.MeshBasicMaterial({ color: o.pot ? 0xff5a6a : RAR[o.r][1] })); q.position.set(m.x + (Math.random() - .5) * 1.6, 0, m.z + (Math.random() - .5) * 1.6); q.position.y = height(q.position.x, q.position.z) + .5; scene.add(q); drops.push(Object.assign(o, { q, t: 90 })); };
  const gear = b => { const x = Math.random() + b, r = x > 1.35 ? 4 : x > .97 ? 3 : x > .85 ? 2 : x > .55 ? 1 : 0; put({ s: Math.random() * 4 | 0, r, p: 1 + (num(m.rd, 1) - 1) * 3 + r * 2 + (Math.random() * 2 | 0) }); };
  if (m.t === 3) { gear(.6); gear(.6); put({ pot: 1 }); return; } if (Math.random() < .2) put({ pot: 1 }); if (Math.random() < .24) gear(0);
}
function pick(o) {
  if (o.pot) { if (me.pot >= 9) return false; me.pot++; toast('Зелье +1', 1.4); }
  else { const g = me.gear[o.s], n = `${RAR[o.r][0]} предмет: ${SLOT[o.s].toLowerCase()} +${o.p}`; if (o.p > g.p) { me.gear[o.s] = { p: o.p, r: o.r }; toast(n + '. Надето!', 2.6, RAR[o.r][1]); tint(); } else { gainXp(6 + o.p * 2); toast(n + '. Слабее твоего, +опыт', 1.8, RAR[o.r][1]); } }
  sfx('loot'); buzz(Rh, .5, 60); save(); return true;
}
const shots = [], pGeo = { ball: new T.IcosahedronGeometry(.14, 1), bone: new T.OctahedronGeometry(.1) }, pMat = { ball: new T.MeshBasicMaterial({ color: 0xffa23a }), bone: new T.MeshBasicMaterial({ color: 0x9af4ff }), lit: new T.MeshLambertMaterial({ vertexColors: true }) };
function shoot(t, p, v, g, dmg, mine, ghost) { if (shots.length > 60) return; const q = new T.Mesh(t === 'arrow' ? arrowGeo() : t === 'rock' ? rockGeo() : pGeo[t] || pGeo.ball, t === 'arrow' || t === 'rock' ? pMat.lit : pMat[t] || pMat.ball); if (t === 'rock') q.scale.setScalar(1.3); q.position.copy(p); scene.add(q); shots.push({ t, q, v, g, dmg, mine, ghost, life: 4 }); }
function boomFx(p) { burst(p, 0xff9a3a, 26, 5); burst(p, 0xffe28a, 12, 3); }
function healFx(x, z) { const y = height(x, z); for (let i = 0; i < 18; i++) { const a = i / 18 * 6.28; parts.add(V(x + Math.cos(a) * 1.6, y + .2, z + Math.sin(a) * 1.6), V(0, 1.4 + Math.random(), 0), 0x8affb0, 1, 0); } sfx('heal', Math.hypot(x - head.x, z - head.z)); }
function fireArrow(pow) { const p = W.bow.getWorldPosition(V(0, 0, 0)), d = V(0, 0, -1).applyQuaternion(W.bow.getWorldQuaternion(new T.Quaternion())), v = d.multiplyScalar(14 + 24 * pow); shoot('arrow', p, v, 4, (9 + 25 * pow) * dmgK(1), true); net.send({ k: 'shot', t: 'arrow', a: p.toArray().map(r2), v: v.toArray().map(r2) }); sfx('shot'); buzz(L, .6, 50); buzz(Rh, .4, 30); }
let castCd = 0, healCd = 0;
function cast() { if (castCd > 0) return; if (me.mana < 16) { sfx('no'); toast('Мало маны', .9); castCd = .4; return; } castCd = .45; me.mana -= 16; const p = W.staff.userData.gem.getWorldPosition(V(0, 0, 0)), v = V(0, 0, -1).applyQuaternion(W.staff.getWorldQuaternion(new T.Quaternion())).multiplyScalar(17); shoot('ball', p, v, 0, 27 * dmgK(2), true); net.send({ k: 'shot', t: 'ball', a: p.toArray().map(r2), v: v.toArray().map(r2) }); sfx('fire'); buzz(Rh, .7, 70); }
function healCast() { if (healCd > 0) return; if (me.mana < 35) { sfx('no'); toast('Мало маны', .9); healCd = .5; return; } healCd = 1; me.mana -= 35; ev({ k: 'fx', t: 'heal', x: r2(head.x), z: r2(head.z), a: Math.round(35 * dmgK(2)) }); buzz(Rh, .5, 200); }
function potion() { if (me.down) return; if (!me.pot || me.hp >= maxHp()) { sfx('no'); toast(me.pot ? 'Здоровье и так полное' : 'Зелья кончились', 1); return; } me.pot--; heal(maxHp() * .5); sfx('heal'); toast('Выпил зелье. Осталось: ' + me.pot, 1.3); save(); }
function setW(i) { me.w = (i + 3) % 3; showWeapon(W, me.w); sfx('click'); buzz(Rh, .3, 30); if (playing) toast(['Меч и щит', 'Лук', 'Посох'][me.w], .9); drawT = 0; W.bow.userData.pull(0); }
function tint() { [[W.sword, 0], [W.bow.children[0], 1], [W.staff.children[0], 2]].forEach(([m, i]) => { m.material.emissive.set(me.gear[i].r ? RAR[me.gear[i].r][1] : 0).multiplyScalar(.22); }); }
showWeapon(W, 0); tint();

// ---------- эффекты ----------
const parts = (() => { const N = 420, g = new T.BoxGeometry(.06, .06, .06), im = new T.InstancedMesh(g, new T.MeshBasicMaterial(), N), P = [], o = new T.Object3D(), c = new T.Color(); im.frustumCulled = false; scene.add(im); let i = 0; o.scale.setScalar(0); o.updateMatrix(); for (let k = 0; k < N; k++) { P.push({ t: 0, p: V(0, 0, 0), v: V(0, 0, 0), g: 0 }); im.setMatrixAt(k, o.matrix); im.setColorAt(k, c); }
  return { add(p, v, col, t, gr) { const q = P[i]; q.p.copy(p); q.v.copy(v); q.t = q.m = t; q.g = gr; im.setColorAt(i, c.set(col)); im.instanceColor.needsUpdate = true; i = (i + 1) % N; }, tick(dt) { P.forEach((q, k) => { if (q.t <= 0) return; q.t -= dt; q.v.y -= q.g * dt; q.p.addScaledVector(q.v, dt); o.position.copy(q.p); o.rotation.set(q.t * 5, q.t * 3, 0); o.scale.setScalar(Math.max(0, q.t / q.m) * 1.4); o.updateMatrix(); im.setMatrixAt(k, o.matrix); }); im.instanceMatrix.needsUpdate = true; } }; })();
function burst(p, c, n, s) { for (let i = 0; i < n; i++) parts.add(p, V(Math.random() - .5, Math.random() * .8, Math.random() - .5).multiplyScalar(s * 1.6), c, .4 + Math.random() * .5, 7); }
const rings = []; function ring(x, z, r, t) { const g = new T.RingGeometry(r - .25, r, 40).rotateX(-Math.PI / 2), m = new T.Mesh(g, new T.MeshBasicMaterial({ color: 0xff4a3a, transparent: true, opacity: .9, side: 2, depthWrite: false })), f = new T.Mesh(new T.CircleGeometry(r, 40).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ color: 0xff4a3a, transparent: true, opacity: .3, depthWrite: false })); const o = new T.Group(); o.add(m, f); o.position.set(x, height(x, z) + .12, z); scene.add(o); rings.push({ o, f, t, m: t }); }
const dt_ = Array.from({ length: 10 }, () => { const m = label(192, 96, .5, { top: true }); m.visible = false; scene.add(m); return { m, t: 0 }; }); let di = 0;
function dmgText(p, d, crit) { const o = dt_[di = (di + 1) % 10]; o.t = .8; o.m.visible = true; o.m.position.copy(p).add(V((Math.random() - .5) * .3, .25, 0)); o.m.scale.setScalar(cl(p.distanceTo(head) * .28, .7, 4)); o.m.userData.draw((x, w, h) => { x.font = `800 ${crit ? 70 : 54}px system-ui`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineWidth = 9; x.strokeStyle = '#1b1226'; x.strokeText(d, w / 2, h / 2); x.fillStyle = crit ? '#ffc14d' : '#fff'; x.fillText(d, w / 2, h / 2); }); }
let vign = 0; const vg = new T.Mesh(new T.PlaneGeometry(4, 4), new T.MeshBasicMaterial({ color: 0xc01828, transparent: true, opacity: 0, depthTest: false, depthWrite: false, fog: false })); vg.position.z = -.4; vg.renderOrder = 9; cam.add(vg);

// ---------- тексты в мире ----------
const wrap = (x, s, w) => { const o = []; let l = ''; for (const a of s.split(' ')) { if (x.measureText(l + a).width > w && l) { o.push(l.trim()); l = ''; } l += a + ' '; } o.push(l.trim()); return o; };
const tl = label(1024, 220, 1.15, { top: true }); tl.visible = false; scene.add(tl); let toastT = 0, tq = [];
function toast(s, t = 2, c = '#fff') { if (toastT > .5 && t > 2) { if (tq.length < 4) tq.push([s, t, c]); return; } toastT = t; tl.visible = true; tl.userData.draw((x, w, h) => { x.font = '700 46px system-ui'; x.textAlign = 'center'; x.textBaseline = 'middle'; const ls = wrap(x, s, w - 90).slice(0, 3), H = ls.length * 58 + 34; x.fillStyle = 'rgba(27,18,38,.82)'; x.beginPath(); x.roundRect(20, (h - H) / 2, w - 40, H, 26); x.fill(); x.fillStyle = c; ls.forEach((l, i) => x.fillText(l, w / 2, h / 2 + (i - (ls.length - 1) / 2) * 58 + 3)); }); const e = $('#toast'); e.textContent = s; e.style.color = c; e.hidden = false; }
const panel = label(512, 400, .2, { both: true }); panel.position.set(0, .075, .075); panel.rotation.set(-1.05, 0, 0); L.g.add(panel); let pKey = '';
const quest = () => { const q = sim.q; return q.ph === 0 ? `Победите монстров: ${Math.min(q.n, need(peers.size + 1))} из ${need(peers.size + 1)}` : q.ph === 1 ? 'Врата открыты! Идите на север и убейте Каменного Лорда' : 'Победа! Скоро монстры вернутся сильнее'; };
function drawPanel() {
  const k = [me.hp | 0, me.mana | 0, me.lvl, me.xp, me.pot, me.w, sim.q.ph, sim.q.n, sim.q.rd, peers.size, gorilla].join(); if (k === pKey) return; pKey = k;
  panel.userData.draw((x, w, h) => {
    x.fillStyle = 'rgba(27,18,38,.9)'; x.beginPath(); x.roundRect(0, 0, w, h, 30); x.fill(); x.textBaseline = 'middle'; x.textAlign = 'left'; x.fillStyle = '#fff'; x.font = '800 38px system-ui'; x.fillText(`${me.name}, ур. ${me.lvl}`, 26, 38);
    const bar = (y, v, m, c, t) => { x.fillStyle = '#40304f'; x.beginPath(); x.roundRect(26, y, w - 52, 42, 12); x.fill(); x.fillStyle = c; x.beginPath(); x.roundRect(26, y, Math.max(12, (w - 52) * cl(v / m, 0, 1)), 42, 12); x.fill(); x.fillStyle = '#fff'; x.font = '700 28px system-ui'; x.fillText(t, 40, y + 23); };
    bar(70, me.hp, maxHp(), '#d9404a', `Здоровье ${me.hp | 0} / ${maxHp()}`); bar(120, me.mana, 100, '#3f78d8', `Мана ${me.mana | 0}`); bar(170, me.xp, xpNeed(), '#b98324', `Опыт ${me.xp} / ${xpNeed()}`);
    x.font = '700 30px system-ui'; x.fillText(`${WN[me.w]} +${me.gear[me.w].p}   Броня +${me.gear[3].p}   Зелья ${me.pot}`, 26, 243); x.fillStyle = '#ffd77a'; x.font = '700 29px system-ui'; wrap(x, (sim.q.rd > 1 ? `Круг ${sim.q.rd}. ` : '') + quest(), w - 50).slice(0, 3).forEach((l, i) => x.fillText(l, 26, 290 + i * 36));
  });
  $('#hp i').style.width = cl(me.hp / maxHp(), 0, 1) * 100 + '%'; $('#mp i').style.width = me.mana + '%'; $('#xp i').style.width = me.xp / xpNeed() * 100 + '%'; $('#st').textContent = `Ур. ${me.lvl}. ${WN[me.w]} +${me.gear[me.w].p}. Зелья: ${me.pot}`; $('#q').textContent = quest();
}
const sign = label(1024, 860, 2.3, { both: true }); sign.position.set(-3.1, 1.75, -3); sign.rotation.y = .62; scene.add(sign);
sign.userData.draw((x, w, h) => { x.fillStyle = '#5a3b2a'; x.fillRect(0, 0, w, h); x.fillStyle = '#f2dfb8'; x.fillRect(22, 22, w - 44, h - 44); x.fillStyle = '#3a2418'; x.font = '800 60px Georgia,serif'; x.fillText('Управление', 60, 100); x.font = '600 37px system-ui';
  ['Левый стик: идти. Нажать на него: бег', 'Правый стик: поворот', 'A: прыжок    B: сменить оружие', 'X: выпить зелье    Y: ходьба руками', 'Меч: маши рукой. Щит в левой руке', 'держи перед собой, чтобы блокировать', 'Лук: правую руку к луку, зажми курок,', 'оттяни назад и отпусти', 'Посох: курок бьёт огнём, боковая', 'кнопка лечит тебя и друзей рядом', 'Друг упал? Подойди вплотную на 3 секунды'].forEach((s, i) => x.fillText(s, 60, 180 + i * 60)); });

// ---------- ввод ----------
let snapped = false, drawT = 0, drawing = false;
function readXR(frame) {
  const ref = R.xr.getReferenceSpace(); if (!frame || !ref) return; hands.forEach(h => { h.pb = h.b; h.b = {}; h.ax = [0, 0]; h.ok = false; });
  for (const s of frame.session.inputSources) {
    const h = s.handedness === 'left' ? L : s.handedness === 'right' ? Rh : null; if (!h || !s.gripSpace) continue; const a = frame.getPose(s.gripSpace, ref), b = frame.getPose(s.targetRaySpace, ref); if (!a) continue; h.ok = true;
    const p = a.transform.position, q = a.transform.orientation; h.g.position.set(p.x, p.y, p.z); h.g.quaternion.set(q.x, q.y, q.z, q.w); h.aim.position.copy(h.g.position); if (b) { const o = b.transform.orientation; h.aim.quaternion.set(o.x, o.y, o.z, o.w); }
    const g = s.gamepad; h.pad = g; if (g) { const v = i => g.buttons[i]?.value > .55 || !!g.buttons[i]?.pressed; h.b = { t: v(0), g: v(1), s: v(3), a: v(4), b: v(5) }; h.ax = [num(g.axes[2] ?? g.axes[0]), num(g.axes[3] ?? g.axes[1])]; }
  }
}
const press = (h, k) => h.b[k] && !h.pb[k];
const fwd = () => { const f = V(0, 0, -1).applyQuaternion(headQ); f.y = 0; return f.lengthSq() < 1e-5 ? V(0, 0, -1) : f.normalize(); };
function shift(x, z) { rig.position.x += x; rig.position.z += z; }
function rotRig(a) { const p = head.clone(); rig.rotation.y += a; rig.updateMatrixWorld(true); cam.getWorldPosition(head); shift(p.x - head.x, p.z - head.z); }
const gv = V(0, 0, 0);
function poses() { rig.updateMatrixWorld(true); if (R.xr.isPresenting) { head.setFromMatrixPosition(xm.multiplyMatrices(rig.matrixWorld, cam.matrix)); headQ.setFromRotationMatrix(xm); } else { cam.getWorldPosition(head); cam.getWorldQuaternion(headQ); } hands.forEach(h => h.g.getWorldPosition(h.wp)); }
const xm = new T.Matrix4();
function move(dt, ax, ay, jump) {
  if (Math.abs(ax) < .15) ax = 0; if (Math.abs(ay) < .15) ay = 0; const xr = R.xr.isPresenting, f = fwd(), r = V(-f.z, 0, f.x), sp = me.down ? 0 : (sprint ? 5.6 : 3.7) * (drawing ? .6 : 1);
  if (!ax && !ay) sprint = false; const l = Math.max(1, Math.hypot(ax, ay)); shift((r.x * ax - f.x * ay) / l * sp * dt, (r.z * ax - f.z * ay) / l * sp * dt); if ((ax || ay) && !me.air && sp && (stepT -= dt * sp) < 0) { stepT = 2.1; sfx('step'); }
  poses();
  if (xr && gorilla && !me.down) {
    // ходьба руками: рука упёрлась в опору, тело двигается в обратную сторону
    const mv = V(0, 0, 0); let n = 0;
    for (const h of hands) {
      if (!h.ok) { h.anchor = null; continue; } const gy = height(h.wp.x, h.wp.z); let hit = h.wp.y < gy + .04; const c = h.wp.clone(); if (hit) c.y = gy + .04; else for (const o of obstacles) { const dx = h.wp.x - o.x, dz = h.wp.z - o.z, d = Math.hypot(dx, dz); if (d < o.r + .05 && h.wp.y < height(o.x, o.z) + o.h + 1) { hit = true; const k = (o.r + .05) / (d || 1); c.x = o.x + dx * k; c.z = o.z + dz * k; break; } }
      if (hit) { if (!h.anchor) { h.anchor = c; buzz(h, .35, 25); sfx('step'); } const d = h.anchor.clone().sub(h.wp); if (d.length() > .7) { h.anchor = c; d.subVectors(c, h.wp); } mv.add(d); n++; } else h.anchor = null;
    }
    if (n) { mv.divideScalar(n); rig.position.add(mv); gv.lerp(mv.divideScalar(Math.max(dt, .005)), .35); gv.clampLength(0, 7.5); me.gr = 1; } else { if (me.gr) { gv.multiplyScalar(1.15); me.gr = 0; } gv.y -= 9.8 * dt; rig.position.addScaledVector(gv, dt); }
    poses(); const fl = height(head.x, head.z) + .62; if (head.y < fl) { rig.position.y += fl - head.y; if (gv.y < 0) gv.y = 0; if (!n) { gv.x *= 1 - Math.min(1, dt * 7); gv.z *= 1 - Math.min(1, dt * 7); } } me.air = head.y > fl + .3;
  } else {
    gv.set(0, 0, 0); const gy = height(head.x, head.z); if (jump && !me.air && !me.down) { me.vy = 4.6; me.air = true; }
    if (me.air || rig.position.y > gy + .5) { me.air = true; me.vy -= 11 * dt; rig.position.y += me.vy * dt; if (rig.position.y <= gy && me.vy < 0) { rig.position.y = gy; me.air = false; me.vy = 0; } } else rig.position.y += (gy - rig.position.y) * Math.min(1, dt * 14);
  }
  poses(); const c = { x: head.x, z: head.z }; collide(c, .28, sim.q.ph !== 1 && sim.q.ph !== 2); if (c.x !== head.x || c.z !== head.z) { shift(c.x - head.x, c.z - head.z); poses(); }
}
let stepT = 0;
const bowQ = new T.Quaternion(), bm = new T.Matrix4();
function weaponXR(dt) {
  if (me.w === 0) { // взмах меча
    const a = V(0, 0, -.12).applyMatrix4(W.sword.matrixWorld), b = V(0, 0, -1).applyMatrix4(W.sword.matrixWorld), loc = b.clone(); rig.worldToLocal(loc); const sp = Rh.tip ? loc.distanceTo(Rh.tip) / Math.max(dt, .004) : 0; Rh.tip = loc; Rh.spd = Rh.spd * .5 + Math.min(sp, 14) * .5; if (Rh.spd > 4.5 && !Rh.sw) { Rh.sw = 1; sfx('swing'); } if (Rh.spd < 2) Rh.sw = 0;
    if (Rh.spd > 2.1) for (const e of [...enemies.values()]) { if (e.hc > 0) continue; const K = KINDS[e.k], y = height(e.dx, e.dz); for (let i = 0; i <= 5; i++) { const p = a.clone().lerp(b, i / 5); if (p.y > y - .1 && p.y < y + K.h + .15 && Math.hypot(p.x - e.dx, p.z - e.dz) < K.r + .1) { e.hc = .38; const c = Rh.spd > 7.5; buzz(Rh, 1, 70); strike(e, 15 * dmgK(0) * cl(Rh.spd / 5, .7, 1.7), e.dx - head.x, e.dz - head.z, p, c); break; } } }
  } else if (me.w === 1) {
    const d = Rh.wp.distanceTo(L.wp); if (press(Rh, 't') && d < .42) { drawing = true; buzz(Rh, .4, 30); }
    if (drawing) { const pull = cl(d - .12, 0, .55), dir = L.wp.clone().sub(Rh.wp); if (d > .1) { const up = V(0, 1, 0).applyQuaternion(L.aim.getWorldQuaternion(bowQ)); bm.lookAt(L.wp, L.wp.clone().add(dir), up); bowQ.setFromRotationMatrix(bm); const pq = L.aim.getWorldQuaternion(new T.Quaternion()).invert(); W.bow.quaternion.copy(pq.multiply(bowQ)); } W.bow.userData.pull(pull); const s = Math.floor(pull * 12); if (s !== drawT) { drawT = s; buzz(Rh, .15 + pull, 15); }
      if (!Rh.b.t) { drawing = false; W.bow.updateWorldMatrix(true, true); if (pull > .08) fireArrow(pull / .55); W.bow.userData.pull(0); drawT = 0; } } else W.bow.quaternion.slerp(new T.Quaternion(), Math.min(1, dt * 12));
  } else { if (press(Rh, 't')) cast(); if (press(Rh, 'g')) healCast(); }
  if (me.w !== 1) drawing = false;
}
function weaponFlat(dt) {
  // мышь, клавиатура или телефон
  const k = flat; k.sw = Math.max(0, k.sw - dt * 3.2); const s = Math.sin(k.sw * Math.PI);
  L.g.position.set(-.36, 1.2 + (k.alt && me.w === 0 ? .22 : 0), -.62).sub(cam.position).applyQuaternion(cam.quaternion).add(cam.position); Rh.g.position.set(.27 - s * .35, 1.33 + s * .12, -.5 - s * .2).sub(cam.position).applyQuaternion(cam.quaternion).add(cam.position);
  const q = cam.quaternion; L.g.quaternion.copy(q).multiply(new T.Quaternion().setFromEuler(new T.Euler(0, k.alt ? -1.3 : -.5, 0))); L.aim.position.copy(L.g.position); L.aim.quaternion.copy(q); Rh.g.quaternion.copy(q).multiply(new T.Quaternion().setFromEuler(new T.Euler(.85 - s * 1.5, .15 + s * .9, 0))); Rh.aim.position.copy(Rh.g.position); Rh.aim.quaternion.copy(q).multiply(new T.Quaternion().setFromEuler(new T.Euler(.12, .05, 0)));
  if (me.down) return;
  if (me.w === 0) { if (k.fire && k.sw <= 0 && !k.alt) { k.sw = 1; k.hitDone = false; sfx('swing'); } if (k.sw > 0 && k.sw < .65 && !k.hitDone) { k.hitDone = true; const f = fwd(); let n = 0; for (const e of [...enemies.values()]) { const dx = e.dx - head.x, dz = e.dz - head.z, d = Math.hypot(dx, dz); if (d < 2.1 + KINDS[e.k].r && (dx * f.x + dz * f.z) / (d || 1) > .55 && n++ < 3) strike(e, 19 * dmgK(0), dx, dz, V(e.dx - dx / d * .3, height(e.dx, e.dz) + Math.min(1.3, KINDS[e.k].h * .7), e.dz - dz / d * .3)); } } }
  else if (me.w === 1) { if (k.fire) { drawing = true; k.hold = Math.min(1, k.hold + dt * 1.4); W.bow.userData.pull(k.hold * .5); } else if (drawing) { drawing = false; rig.updateMatrixWorld(true); W.bow.lookAt(cam.getWorldPosition(V(0, 0, 0)).add(V(0, 0, -30).applyQuaternion(headQ))); W.bow.rotateY(Math.PI); W.bow.updateWorldMatrix(true, true); if (k.hold > .15) fireArrow(k.hold); W.bow.quaternion.identity(); k.hold = 0; W.bow.userData.pull(0); } }
  else { if (k.fire) cast(); if (k.alt) healCast(); }
}
// ---------- кадр ----------
let last = 0, tS = 0, tE = 0, tP = 0, lastPh = 0, lastRd = 1;
function frame(ms, fr) {
  const now = performance.now(), dt = Math.min(.05, (now - last) / 1000 || .016); last = now; T0 += dt; const xr = R.xr.isPresenting; net.tick(now);
  if (!playing) { const a = T0 * .05; rig.position.set(0, 0, 0); rig.rotation.set(0, 0, 0); cam.position.set(Math.sin(a) * 4 + 1, 2.6, 10.5); cam.rotation.set(-.05, Math.sin(a) * .12, 0); cam.updateMatrixWorld(); poses(); if (sim.q.ph === 0) Object.assign(head, { x: 0, z: 0 }); }
  else {
    if (xr) readXR(fr); else { cam.position.set(0, 1.62, 0); cam.rotation.set(flat.pitch, 0, 0, 'YXZ'); rig.rotation.y = flat.yaw; }
    poses(); let ax, ay, j; castCd -= dt; healCd -= dt; me.inv -= dt;
    if (xr) { [ax, ay] = L.ax || [0, 0]; const rx = Rh.ax?.[0] || 0; if (Math.abs(rx) > .65) { if (!snapped) { snapped = true; rotRig(-Math.sign(rx) * Math.PI / 6); } } else if (Math.abs(rx) < .3) snapped = false; j = press(Rh, 'a'); if (press(L, 's')) sprint = !sprint; if (press(Rh, 'b')) setW(me.w + 1); if (press(L, 'a')) potion(); if (press(L, 'b')) setGor(!gorilla); }
    else { const k = flat.keys; ax = (k.KeyD ? 1 : 0) - (k.KeyA ? 1 : 0) + flat.mv[0]; ay = (k.KeyS ? 1 : 0) - (k.KeyW ? 1 : 0) + flat.mv[1]; j = k.Space; sprint = !!k.ShiftLeft || flat.run; }
    move(dt, ax, ay, j); if (!xr) weaponFlat(dt); rig.updateMatrixWorld(true); poses(); if (xr && !me.down) weaponXR(dt);
    me.mana = Math.min(100, me.mana + dt * 7); const safe = Math.hypot(head.x, head.z) < CAMP.r; if (safe) heal(dt * 12);
    if (me.down) { me.downT -= dt; if (me.downT <= 0) { shift(1.5 - head.x, 4 - head.z); revive(1); } }
    for (const p of peers.values()) { if (p.ok && p.dn && !me.down && Math.hypot(p.h.x - head.x, p.h.z - head.z) < 1.7) { p.rev += dt; if ((p.rev * 4 | 0) !== ((p.rev - dt) * 4 | 0)) hands.forEach(h => buzz(h, .2, 20)); if (p.rev > 3) { p.rev = 0; net.send({ k: 'rev', to: p.id }); toast('Ты поднял друга: ' + p.nm, 2); } } else p.rev = 0; }
    for (let i = drops.length; i--;) { const o = drops[i]; o.t -= dt; o.q.rotation.y += dt * 2.5; const d = Math.hypot(o.q.position.x - head.x, o.q.position.z - head.z); if (o.t < 0 || (d < 1.5 && !me.down && pick(o))) { scene.remove(o.q); o.q.material.dispose(); drops.splice(i, 1); } }
  }
  if (net.host && net.settled) sim.update(dt);
  if (sim.q.ph !== lastPh || sim.q.rd !== lastRd) { if (playing) { if (sim.q.ph === 1) { toast('Врата открыты! Каменный Лорд ждёт на севере', 5, '#ffd77a'); sfx('boom'); } if (sim.q.ph === 0) toast(`Круг ${sim.q.rd}. Монстры стали сильнее, добыча лучше`, 5, '#ffd77a'); } lastPh = sim.q.ph; lastRd = sim.q.rd; }
  world.gate.visible = sim.q.ph === 0; world.tick(T0);
  // монстры
  for (const e of enemies.values()) {
    const u = e.g.userData, k = Math.min(1, dt * 10), ox = e.dx, oz = e.dz; e.dx += (e.x - e.dx) * k; e.dz += (e.z - e.dz) * k; let a = (e.yaw - e.dy) % 6.28319; if (a > Math.PI) a -= 6.28319; if (a < -Math.PI) a += 6.28319; e.dy += a * k; const sp = Math.hypot(e.dx - ox, e.dz - oz) / Math.max(dt, .001); e.ph += dt * (2 + sp * 3.2); e.hc -= dt; e.fl -= dt; e.g.position.set(e.dx, height(e.dx, e.dz), e.dz); e.g.rotation.y = e.dy;
    if (e.ps !== e.st) { e.ps = e.st; e.stT = 0; } e.stT += dt; const w = e.st === 2 ? Math.min(1, e.stT / (e.k === 3 ? 1.1 : .45)) : 0, hit = e.st === 3 ? Math.max(0, 1 - e.stT * 3) : 0;
    if (e.k === 0) { const s = Math.sin(e.ph * 2) * .1 + w * -.3 + hit * .3; u.body.scale.set(1 - s * .5, 1 + s, 1 - s * .5); u.body.position.y = Math.max(0, Math.sin(e.ph * 2)) * .14 * Math.min(1, sp); u.body.position.z = hit * .5; e.g.children[1].position.set(0, u.body.position.y + s * .5, u.body.position.z); } else { const s = Math.sin(e.ph * 1.6) * Math.min(.7, sp * .4); if (e.k === 2) { u.aL.rotation.x = 0; u.aR.rotation.x = -.4 - w * 1.1; } else { u.aR.rotation.x = s - w * 2.7 + (hit ? -1.1 : 0); u.aL.rotation.x = -s - (e.k === 3 ? w * 2.7 - (hit ? -1 : 0) : 0); } u.body.rotation.z = Math.sin(e.ph * 1.6) * .05; u.body.rotation.x = e.st === 4 ? -.28 : hit * .25; } if (u.core) { u.core.rotation.y = T0 * 2; u.core.scale.setScalar(1 + w * .8); }
    u.m.emissive.setHex(e.fl > 0 ? 0xffffff : w ? 0xff3010 : 0); if (e.fl <= 0 && w) u.m.emissive.multiplyScalar(w * .45); u.bar.visible = e.hp < e.mh; if (u.bar.visible) { u.b2.scale.x = cl(e.hp / e.mh, .001, 1); u.bar.rotation.y = Math.atan2(head.x - e.dx, head.z - e.dz) - e.dy; }
  }
  // друзья
  for (const p of peers.values()) { p.g.visible = p.tag.visible = p.ok; if (!p.ok) continue; const u = p.g.userData, k = Math.min(1, dt * 14); u.head.position.lerp(p.h, k); u.head.quaternion.slerp(p.hq, k); u.L.position.lerp(p.l, k); u.L.quaternion.slerp(p.lq, k); u.R.position.lerp(p.r, k); u.R.quaternion.slerp(p.rq, k); const f = V(0, 0, -1).applyQuaternion(u.head.quaternion); u.body.position.copy(u.head.position); u.body.rotation.y = Math.atan2(-f.x, -f.z); if (p.dn) u.body.rotation.x = -1.2; else u.body.rotation.x = 0; showWeapon(u.w, p.w);
    p.tag.position.copy(u.head.position).y += .5; p.tag.lookAt(head); const K = [p.nm, p.hp, p.mh, p.lv, p.dn, p.rev * 5 | 0].join(); if (K !== p.key) { p.key = K; p.tag.userData.draw((x, w) => { x.textAlign = 'center'; x.font = '800 46px system-ui'; x.lineWidth = 9; x.strokeStyle = '#1b1226'; const s = p.dn ? `${p.nm}: помоги! ${p.rev ? Math.round(p.rev / 3 * 100) + '%' : ''}` : `${p.nm}, ур. ${p.lv}`; x.strokeText(s, w / 2, 52, w - 20); x.fillStyle = p.dn ? '#ff8a7a' : '#fff'; x.fillText(s, w / 2, 52, w - 20); x.fillStyle = '#1b1226'; x.fillRect(96, 78, 320, 24); x.fillStyle = '#6fe08a'; x.fillRect(100, 82, 312 * cl(p.hp / p.mh, 0, 1), 16); }); } }
  // снаряды
  for (let i = shots.length; i--;) { const s = shots[i], q = s.q.position, a = q.clone(); s.life -= dt; s.v.y -= s.g * dt; q.addScaledVector(s.v, dt); if (s.t === 'arrow') s.q.lookAt(a.clone().sub(s.v)); else { s.q.rotation.x += dt * 6; if (s.t === 'ball') parts.add(q, V(0, .3, 0), 0xffa23a, .3, 0); } let end = s.life < 0 || q.y < height(q.x, q.z) || obstacles.some(o => q.y < height(o.x, o.z) + o.h && Math.hypot(o.x - q.x, o.z - q.z) < o.r);
    if (s.mine) { const seg = Math.max(1, Math.ceil(a.distanceTo(q) / .25)); out: for (let j = 1; j <= seg; j++) { const p = a.clone().lerp(q, j / seg); for (const e of enemies.values()) { const K = KINDS[e.k], y = height(e.dx, e.dz); if (Math.hypot(p.x - e.dx, p.z - e.dz) < K.r + .14 && p.y > y && p.y < y + K.h + .15) { q.copy(p); end = true; if (s.t === 'arrow') { const hs = p.y > y + K.h * .78; strike(e, s.dmg * (hs ? 1.6 : 1), s.v.x, s.v.z, p, hs); } break out; } } } if (end && s.t === 'ball') { boomFx(q); sfx('boom', q.distanceTo(head)); net.send({ k: 'fx', t: 'boom', x: r2(q.x), y: r2(q.y), z: r2(q.z) }); for (const e of [...enemies.values()]) { const d = Math.hypot(e.dx - q.x, e.dz - q.z); if (d < 2.2 + KINDS[e.k].r) strike(e, s.dmg * (d < 1 + KINDS[e.k].r ? 1 : .6), e.dx - q.x, e.dz - q.z, V(e.dx, height(e.dx, e.dz) + KINDS[e.k].h * .7, e.dz)); } } }
    else if (!s.ghost && playing) { const c = V(head.x, cl(q.y, rig.position.y, head.y + .1), head.z), rr = s.t === 'rock' ? .85 : .33; if (q.distanceTo(c) < rr + (blocks(q.x, q.z) ? .35 : 0)) { end = true; if (blocks(q.x, q.z)) blocked(); else hurt(num(s.dmg)); } }
    if (end) { if (s.t !== 'ball') burst(q, s.t === 'rock' ? 0x9c93a6 : 0xd9b27a, s.t === 'rock' ? 16 : 4, 2.5); scene.remove(s.q); shots.splice(i, 1); } }
  for (let i = rings.length; i--;) { const r = rings[i]; r.t -= dt; r.f.scale.setScalar(Math.max(.01, 1 - r.t / r.m)); if (r.t <= 0) { scene.remove(r.o); r.o.children.forEach(c => { c.geometry.dispose(); c.material.dispose(); }); rings.splice(i, 1); } }
  parts.tick(dt); for (const o of dt_) if (o.t > 0) { o.t -= dt; o.m.position.y += dt * .9; o.m.material.opacity = cl(o.t * 3, 0, 1); o.m.quaternion.copy(headQ); if (o.t <= 0) o.m.visible = false; }
  if (toastT > 0) { toastT -= dt; if (toastT <= 0) { tl.visible = false; $('#toast').hidden = true; if (tq.length) toast(...tq.shift()); } } if (!xr) tl.visible = false; else if (toastT > 0) { tl.visible = true; const f = fwd(), p = head.clone().addScaledVector(f, 1.5); p.y -= .22; if (tl.position.distanceTo(p) > 2.5) tl.position.copy(p); else tl.position.lerp(p, Math.min(1, dt * 5)); tl.lookAt(head); }
  vign = Math.max(0, vign - dt * 1.6); vg.material.opacity = Math.max(vign * .5, me.down ? .45 : me.hp < maxHp() * .25 ? .1 + Math.sin(T0 * 5) * .05 : 0); vg.visible = playing && vg.material.opacity > .01; panel.visible = playing && xr && !drawing; hands.forEach(h => h.g.visible = h.aim.visible = playing && (!xr || h.ok));
  if ((tP -= dt) < 0) { tP = .2; if (playing) drawPanel(); }
  if (playing && (tS -= dt) < 0) { tS = net.peers.size ? 1 / 14 : .5; sendState(); } if (net.host && !net.solo && (tE -= dt) < 0) { tE = .1; sendSnap(); }
  R.render(scene, cam);
}
R.setAnimationLoop(frame);

// ---------- вход ----------
const setGor = v => { gorilla = v; gv.set(0, 0, 0); hands.forEach(h => h.anchor = null); rig.position.y = height(head.x, head.z); toast(v ? 'Ходьба руками: отталкивайся от земли и деревьев' : 'Обычная ходьба стиком', 2); };
function lobby() { const n = 1 + peers.size; $('#who').textContent = n === 1 ? 'Пока ты один. Продиктуй друзьям код или скинь ссылку.' : `В комнате ${n} из 3: ты, ` + [...peers.values()].map(p => p.nm).join(', '); }
const msg = (s) => { $('#msg').textContent = s || ''; };
function begin() { if (!playing) { playing = true; rig.position.set((Math.random() - .5) * 3, 0, 4.2); rig.rotation.set(0, 0, 0); flat.yaw = 0; me.air = false; drawPanel(); setTimeout(() => toast('Собирай друзей и иди на север, через ворота', 4), 700); } document.body.classList.add('play'); }
const saveName = () => { me.name = $('#name').value.trim().slice(0, 14) || 'Герой'; save(); };
async function vr() {
  saveName(); initAudio(); try { const s = await navigator.xr.requestSession('immersive-vr', { requiredFeatures: ['local-floor'] }); await R.xr.setSession(s); try { const f = s.supportedFrameRates; if (f?.includes?.(90) || [...(f || [])].includes(90)) s.updateTargetFrameRate(90).catch(() => { }); } catch (e) { } begin(); cam.position.set(0, 0, 0); s.addEventListener('end', () => { document.body.classList.remove('play'); playing = false; fit(); }); } catch (e) { msg('Не получилось войти в VR: ' + (e.message || e)); }
}
const code = () => Array.from({ length: 4 }, () => 'ABCDEHKMPTX'[Math.random() * 11 | 0]).join('');
async function room(c, isNew) {
  saveName(); initAudio(); msg('Подключаюсь...'); $('#new').disabled = $('#join').disabled = true;
  try { for (const e of [...enemies.values()]) rmEnemy(e); dead.clear(); sim.rs.forEach(a => a.length = 0); sim.t = 0; await net.join(c, isNew); msg(''); $('#code').textContent = c; $('#room').hidden = false; $('#pre').hidden = true; try { history.replaceState(null, '', '#' + c); } catch (e) { } lobby(); }
  catch (e) { msg({ full: 'В комнате уже трое.', empty: 'Комнаты с таким кодом нет. Проверь код, и пусть друг не закрывает игру.', net: 'Нет связи с сервером. Проверь интернет. В окне предпросмотра Claude сеть не работает, играть вместе можно только на сайте.' }[e.message] || 'Не получилось подключиться.'); }
  $('#new').disabled = $('#join').disabled = false;
}
$('#name').value = me.name === 'Герой' ? '' : me.name; if (/^#[A-Z]{4}$/.test(location.hash)) $('#cin').value = location.hash.slice(1);
$('#new').onclick = () => room(code(), true); $('#pre').onsubmit = e => { e.preventDefault(); const c = $('#cin').value.trim().toUpperCase().replace(/[АВСЕНКМРТХ]/g, x => 'ABCEHKMPTX'['АВСЕНКМРТХ'.indexOf(x)]); if (c.length !== 4) return msg('Код комнаты: 4 буквы.'); room(c, false); };
$('#leave').onclick = () => { net.close(); peers.forEach(p => scene.remove(p.g, p.tag)); peers.clear(); $('#room').hidden = true; $('#pre').hidden = false; }; $('#vr').onclick = vr;
document.querySelectorAll('[name=mv]').forEach(r => r.onchange = () => { gorilla = r.value === 'g'; });
const touch = matchMedia('(pointer:coarse)').matches && !/OculusBrowser/.test(navigator.userAgent);
$('#flat').onclick = () => { saveName(); initAudio(); begin(); if (touch) document.body.classList.add('touch'); else $('#c').requestPointerLock?.()?.catch?.(() => { }); };
(navigator.xr?.isSessionSupported?.('immersive-vr') ?? Promise.resolve(false)).then(ok => { $('#vr').disabled = !ok; $('#novr').hidden = ok; }).catch(() => { $('#vr').disabled = true; });
addEventListener('keydown', e => { if (!playing || R.xr.isPresenting) return; flat.keys[e.code] = true; if (e.code === 'Space') e.preventDefault(); if (e.code === 'KeyE') potion(); if (/^Digit[123]$/.test(e.code)) setW(+e.code[5] - 1); }); addEventListener('keyup', e => flat.keys[e.code] = false); addEventListener('blur', () => { flat.keys = {}; flat.fire = flat.alt = false; });
$('#c').onmousedown = e => { if (!playing || touch) return; if (document.pointerLockElement !== $('#c')) $('#c').requestPointerLock?.()?.catch?.(() => { }); if (e.button === 0) flat.fire = true; else flat.alt = true; }; addEventListener('mouseup', e => { if (e.button === 0) flat.fire = false; else flat.alt = false; }); addEventListener('contextmenu', e => e.preventDefault());
const look = (x, y, s) => { flat.yaw -= x * s; flat.pitch = cl(flat.pitch - y * s, -1.4, 1.4); }; addEventListener('mousemove', e => { if (playing && !touch && (document.pointerLockElement || e.buttons)) look(e.movementX, e.movementY, .0023); });
const tc = {}; $('#c').addEventListener('touchstart', e => { if (!playing) return; e.preventDefault(); for (const t of e.changedTouches) tc[t.identifier] = { l: t.clientX < innerWidth * .42, x: t.clientX, y: t.clientY, sx: t.clientX, sy: t.clientY }; }, { passive: false }); $('#c').addEventListener('touchmove', e => { if (!playing) return; e.preventDefault(); for (const t of e.changedTouches) { const o = tc[t.identifier]; if (!o) continue; if (o.l) { const x = cl((t.clientX - o.sx) / 55, -1, 1), y = cl((t.clientY - o.sy) / 55, -1, 1); flat.mv = [x, y]; } else look(t.clientX - o.x, t.clientY - o.y, .006); o.x = t.clientX; o.y = t.clientY; } }, { passive: false }); const te = e => { for (const t of e.changedTouches) { if (tc[t.identifier]?.l) flat.mv = [0, 0]; delete tc[t.identifier]; } }; $('#c').addEventListener('touchend', te); $('#c').addEventListener('touchcancel', te);
const hold = (id, k) => { const b = $(id); b.onpointerdown = e => { e.preventDefault(); flat[k] = true; }; b.onpointerup = b.onpointercancel = b.onpointerleave = () => flat[k] = false; }; hold('#tf', 'fire'); hold('#ta', 'alt'); $('#tw').onclick = () => setW(me.w + 1); $('#tp').onclick = potion; $('#tj').onclick = () => { flat.keys.Space = true; setTimeout(() => flat.keys.Space = false, 80); };
addEventListener('pagehide', () => { save(); net.send({ k: 'bye' }); });
window.__g = { me, enemies, peers, sim, net, rig, head, hands, scene, R, flat, setW, setGor, get gorilla() { return gorilla; }, get playing() { return playing; }, shots, drops };
