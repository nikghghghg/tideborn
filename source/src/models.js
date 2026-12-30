import * as T from 'three';
import { box, cyl, ball, merge, at } from './world.js';
const lam = () => new T.MeshLambertMaterial({ vertexColors: true, flatShading: true });
const eye = (c, ...p) => at(new T.IcosahedronGeometry(.06, 0), ...p);
const cache = {};
const G = (k, f) => cache[k] ??= f();
export const KINDS = [
  { n: 'Слизень', hp: 30, sp: 1.7, dmg: 8, r: .6, h: 1, reach: 1.5, xp: 10, bar: 1.25 },
  { n: 'Гоблин', hp: 55, sp: 2.7, dmg: 12, r: .45, h: 1.5, reach: 1.7, xp: 18, bar: 1.9 },
  { n: 'Скелет', hp: 45, sp: 2, dmg: 13, r: .4, h: 1.9, reach: 13, xp: 22, bar: 2.25 },
  { n: 'Каменный Лорд', hp: 750, sp: 1.6, dmg: 28, r: 1.5, h: 4.6, reach: 4.2, xp: 220, bar: 5.6 }];
export function enemyModel(k) {
  const g = new T.Group(), m = lam(), M = q => new T.Mesh(q, m);
  let body, aL, aR, eyes = [];
  if (k === 0) {
    body = M(G('s', () => merge([ball(.6, 1, 0x4fc98b, 0, .42, 0, 0, 0, 0, [1, .75, 1]), ball(.18, 0, 0xa6ffd0, .22, .78, .2), ball(.1, 0, 0xa6ffd0, -.2, .82, .1), box(.34, .06, .05, 0x1c4a3a, 0, .32, .56)])));
    eyes = [[-.18, .52, .5], [.18, .52, .5]];
  } else if (k === 1) {
    body = M(G('g', () => merge([box(.46, .55, .3, 0x7a4a2c, 0, .75, 0), ball(.27, 1, 0x86a83e, 0, 1.25, .04), cyl(0, .09, .42, 4, 0x86a83e, .38, 1.32, 0, 0, 0, -1.2), cyl(0, .09, .42, 4, 0x86a83e, -.38, 1.32, 0, 0, 0, 1.2), cyl(0, .06, .22, 4, 0x6f8f30, 0, 1.2, .36, 1.5), box(.15, .5, .18, 0x4a3324, .13, .25, 0), box(.15, .5, .18, 0x4a3324, -.13, .25, 0), box(.5, .08, .34, 0xd8a23a, 0, .52, 0)])));
    aR = M(G('gR', () => merge([box(.13, .5, .13, 0x86a83e, 0, -.2, 0), cyl(.12, .05, .75, 5, 0x5a3b2a, 0, -.45, .3, 1.35), ball(.05, 0, 0xd9d2de, .1, -.4, .55)]))); aR.position.set(.32, 1, 0);
    aL = M(G('gL', () => box(.13, .5, .13, 0x86a83e, 0, -.2, 0))); aL.position.set(-.32, 1, 0);
    eyes = [[-.1, 1.3, .27], [.1, 1.3, .27]];
  } else if (k === 2) {
    const B = 0xe6ddc8;
    body = M(G('k', () => merge([ball(.23, 1, B, 0, 1.68, 0), box(.22, .1, .18, B, 0, 1.47, .06), cyl(.04, .04, .7, 5, B, 0, 1.1, 0), box(.44, .06, .24, B, 0, 1.3, 0), box(.4, .06, .22, B, 0, 1.17, 0), box(.34, .06, .2, B, 0, 1.04, 0), box(.3, .12, .18, B, 0, .8, 0), cyl(.04, .04, .75, 5, B, .11, .38, 0), cyl(.04, .04, .75, 5, B, -.11, .38, 0), cyl(.12, .28, .3, 6, 0x5b3a78, 0, 1.9, -.02)])));
    aL = M(G('kL', () => merge([cyl(.035, .035, .6, 5, B, 0, 0, .3, 1.57), cyl(.025, .025, .55, 4, 0x6b4530, 0, .25, .52, .5), cyl(.025, .025, .55, 4, 0x6b4530, 0, -.25, .52, -.5)]))); aL.position.set(-.26, 1.28, 0);
    aR = M(G('kR', () => cyl(.035, .035, .6, 5, B, 0, -.28, 0))); aR.position.set(.26, 1.28, 0);
    eyes = [[-.09, 1.7, .2], [.09, 1.7, .2]];
  } else {
    const S = 0x7c7389;
    body = M(G('b', () => merge([ball(1.25, 1, S, 0, 2.7, 0, 0, 0, 0, [1.15, 1, .85]), ball(.62, 1, 0x91879e, 0, 4.05, .25), box(.7, .28, .3, 0x5f576c, 0, 4.3, .6), box(.75, 1.5, .8, 0x6a6177, .6, .75, 0), box(.75, 1.5, .8, 0x6a6177, -.6, .75, 0), ball(.55, 0, 0x5d8a45, .9, 3.6, -.2), ball(.45, 0, 0x5d8a45, -.9, 3.65, -.1), cyl(0, .3, 1.1, 5, 0x9c93a6, .5, 4.2, -.7, -.5), cyl(0, .3, 1.3, 5, 0x9c93a6, -.4, 4.2, -.7, -.5)])));
    const arm = () => merge([ball(.5, 0, 0x91879e), box(.6, 1.5, .6, S, 0, -.9, 0), ball(.68, 0, 0x91879e, 0, -1.95, .05)]);
    aL = M(G('bA', arm)); aR = M(G('bA', arm)); aL.position.set(-1.6, 3.2, 0); aR.position.set(1.6, 3.2, 0);
    eyes = [[-.24, 4.08, .82], [.24, 4.08, .82]];
    const core = new T.Mesh(new T.OctahedronGeometry(.42), new T.MeshBasicMaterial({ color: 0xff7a3a })); core.position.set(0, 2.8, .95); g.add(core); g.userData.core = core;
  }
  const eg = merge(eyes.map(p => eye(0, ...p, 0, 0, 0, k === 3 ? 2.2 : 1)));
  g.add(body, new T.Mesh(eg, G('em' + k, () => new T.MeshBasicMaterial({ color: [0x123528, 0xffe24a, 0x7af0ff, 0xffb23a][k] })))); if (aL) g.add(aL); if (aR) g.add(aR);
  const sh = new T.Mesh(G('sh', () => new T.CircleGeometry(1, 14).rotateX(-Math.PI / 2)), G('shm', () => new T.MeshBasicMaterial({ color: 0x120a1c, transparent: true, opacity: .35, depthWrite: false }))); sh.scale.setScalar(KINDS[k].r * 1.2); sh.position.y = .06; g.add(sh);
  const bar = new T.Group(), b1 = new T.Mesh(G('bg', () => new T.PlaneGeometry(1, .11)), G('bm1', () => new T.MeshBasicMaterial({ color: 0x1b1226, fog: false }))), b2 = new T.Mesh(G('bg2', () => new T.PlaneGeometry(.96, .07).translate(.48, 0, .005)), G('bm2', () => new T.MeshBasicMaterial({ color: 0xff5a4d, fog: false }))); b2.position.x = -.48;
  bar.add(b1, b2); bar.position.y = KINDS[k].bar; bar.visible = false; if (k === 3) bar.scale.setScalar(3); g.add(bar);
  Object.assign(g.userData, { m, body, aL, aR, bar, b2 }); return g;
}
export const RAR = [['Обычный', '#d9d2de'], ['Необычный', '#7ee08a'], ['Редкий', '#6fc3ff'], ['Эпический', '#d08bff'], ['Легендарный', '#ffc14d']];
export function weapons() {
  // меч: клинок вдоль -Z; лук и посох смотрят в -Z
  const sword = new T.Mesh(merge([cyl(.018, .018, .2, 6, 0x5a3b2a, 0, 0, .02, 1.57), ball(.03, 0, 0xd8a23a, 0, 0, .13), box(.2, .035, .04, 0xd8a23a, 0, 0, -.1), box(.052, .012, .78, 0xe8ecf6, 0, 0, -.51), cyl(0, .026, .12, 4, 0xe8ecf6, 0, 0, -.96, -1.57, 0, 0, [1, 1, .3])]), lam());
  const shield = new T.Mesh(merge([cyl(.27, .27, .035, 8, 0x3f6fae, 0, 0, 0, 0, 0, 1.57), cyl(.3, .3, .025, 8, 0xc9a24a, .012, 0, 0, 0, 0, 1.57), ball(.075, 0, 0xffd77a, -.03, 0, 0)]), lam()); shield.position.x = -.07;
  const bow = new T.Group(), limbs = new T.Mesh(merge([cyl(.018, .018, .2, 6, 0x5a3b2a), cyl(.01, .017, .42, 5, 0xa5652f, 0, .28, .06, .4), cyl(.017, .01, .42, 5, 0xa5652f, 0, -.28, .06, -.4), ball(.022, 0, 0xffd77a, 0, .48, .15), ball(.022, 0, 0xffd77a, 0, -.48, .15)]), lam());
  const sg = new T.BufferGeometry(); sg.setAttribute('position', new T.BufferAttribute(new Float32Array([0, .48, .15, 0, 0, .15, 0, -.48, .15]), 3));
  const string = new T.Line(sg, new T.LineBasicMaterial({ color: 0xffffff })); string.frustumCulled = false; const arrow = new T.Mesh(arrowGeo(), lam()); arrow.visible = false; bow.add(limbs, string, arrow);
  bow.userData = { pull(d) { sg.attributes.position.setZ(1, .15 + d); sg.attributes.position.needsUpdate = true; arrow.visible = d > .01; arrow.position.z = .15 + d - .38; } };
  const gem = new T.Mesh(new T.OctahedronGeometry(.055), new T.MeshBasicMaterial({ color: 0xff8a3a })); gem.position.z = -.62;
  const staff = new T.Group(); staff.add(new T.Mesh(merge([cyl(.016, .022, 1.15, 6, 0x4b3560, 0, 0, 0, 1.57), box(.02, .1, .1, 0xd8a23a, .045, 0, -.58), box(.02, .1, .1, 0xd8a23a, -.045, 0, -.58)]), lam()), gem); staff.userData.gem = gem;
  return { sword, shield, bow, staff };
}
export const arrowGeo = () => G('ar', () => merge([cyl(.008, .008, .7, 4, 0xd9b27a, 0, 0, 0, 1.57), cyl(0, .022, .08, 4, 0xe8ecf6, 0, 0, -.38, -1.57), box(.05, .004, .1, 0xff6a5a, 0, 0, .3), box(.004, .05, .1, 0xff6a5a, 0, 0, .3)]));
export const rockGeo = () => G('rk', () => ball(.45, 0, 0x7d7688));
export const handMesh = c => new T.Mesh(merge([box(.075, .06, .1, c), box(.08, .065, .07, 0x4a3324, 0, 0, .08), box(.022, .025, .05, c, .035, .02, -.03)]), lam());
export const COL = [0x4f9bff, 0xff7f50, 0x67d17a];
export function avatar(ci) {
  const c = COL[ci % 3], g = new T.Group(), head = new T.Group(), body = new T.Mesh(merge([cyl(.13, .23, .62, 7, c, 0, -.62, 0), cyl(.22, .27, .28, 7, 0x3a2f4a, 0, -1.02, 0), box(.4, .1, .22, 0xd8a23a, 0, -.36, 0)]), lam());
  head.add(new T.Mesh(merge([ball(.15, 1, 0xf0c09a, 0, -.02, .02), cyl(.12, .18, .16, 7, c, 0, .1, .03), box(.03, .1, .26, 0xffd77a, 0, .2, .04), box(.05, .035, .02, 0x231a2e, -.055, 0, -.13), box(.05, .035, .02, 0x231a2e, .055, 0, -.13)]), lam()));
  const L = new T.Group(), R = new T.Group(); L.add(handMesh(0xf0c09a)); R.add(handMesh(0xf0c09a)); g.add(head, body, L, R);
  const w = weapons(); L.add(w.shield, w.bow); R.add(w.sword, w.staff); g.userData = { head, body, L, R, w }; return g;
}
export function showWeapon(w, i) { w.sword.visible = w.shield.visible = i === 0; w.bow.visible = i === 1; w.staff.visible = i === 2; }
// текст на плоскости
export function label(W, H, wid, opt = {}) {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const x = cv.getContext('2d'), t = new T.CanvasTexture(cv); t.colorSpace = T.SRGBColorSpace;
  const m = new T.Mesh(new T.PlaneGeometry(wid, wid * H / W), new T.MeshBasicMaterial({ map: t, transparent: true, depthTest: !opt.top, depthWrite: false, fog: false, side: opt.both ? 2 : 0 })); if (opt.top) m.renderOrder = 10;
  m.userData.draw = f => { x.clearRect(0, 0, W, H); f(x, W, H); t.needsUpdate = true; }; return m;
}
