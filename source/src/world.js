import * as T from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
export const ARENA = { x: 0, z: -88, r: 17 }, CAMP = { x: 0, z: 0, r: 10 }, MID = { x: 0, z: -44, r: 68 };
let seed = 7; export const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export function height(x, z) {
  let h = Math.sin(x * .09 + 1.3) * Math.cos(z * .075) * 1.5 + Math.sin(x * .21 + z * .16) * .55 + 1;
  const path = 1 - ss(3, 11, Math.abs(x - Math.sin(z * .07) * 5)); h = h * (1 - path * .75);
  h *= ss(9, 19, Math.hypot(x, z)); 
  const a = ss(15, 26, Math.hypot(x - ARENA.x, z - ARENA.z)); h = h * a + 1.6 * (1 - a);
  const d = Math.hypot(x - MID.x, z - MID.z); 
  if (d > 60) h += ss(60, 84, d) * (15 + 6 * Math.sin(x * .13 + 1) * Math.cos(z * .11) + 3 * Math.sin(x * .41) * Math.cos(z * .37));
  return h;
}
const col = new T.Color();
export function paint(g, c, jitter = 0) {
  g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv');
  const n = g.attributes.position.count, a = new Float32Array(n * 3); col.set(c);
  for (let i = 0; i < n; i += 3) { const j = 1 + (rnd() - .5) * jitter; for (let k = 0; k < 3; k++) a.set([col.r * j, col.g * j, col.b * j], (i + k) * 3); }
  g.setAttribute('color', new T.BufferAttribute(a, 3)); return g;
}
export const at = (g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1) => { g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz)), typeof s === 'number' ? new T.Vector3(s, s, s) : new T.Vector3(...s))); return g; };
export const box = (w, h, d, c, ...p) => at(paint(new T.BoxGeometry(w, h, d), c, .12), ...p);
export const cyl = (a, b, h, n, c, ...p) => at(paint(new T.CylinderGeometry(a, b, h, n), c, .12), ...p);
export const ball = (r, d, c, ...p) => at(paint(new T.IcosahedronGeometry(r, d), c, .12), ...p);
export const merge = a => { const g = mergeGeometries(a); g.computeVertexNormals(); return g; };
export const MAT = new T.MeshLambertMaterial({ vertexColors: true, flatShading: true });
export const obstacles = []; // {x,z,r,h}
function inst(scene, g, list) {
  // по частям, чтобы шлем не рисовал то, что за спиной
  const cells = new Map();
  for (const m of list) { const k = Math.floor(m.x / 45) + ',' + Math.floor(m.z / 45); (cells.get(k) || cells.set(k, []).get(k)).push(m); }
  const o = new T.Object3D();
  for (const l of cells.values()) {
    const im = new T.InstancedMesh(g, MAT, l.length);
    l.forEach((m, i) => { o.position.set(m.x, m.y ?? height(m.x, m.z), m.z); o.rotation.set(0, m.a, 0); o.scale.setScalar(m.s); o.updateMatrix(); im.setMatrixAt(i, o.matrix); });
    im.computeBoundingSphere(); scene.add(im);
  }
}
export function buildWorld(scene) {
  scene.fog = new T.Fog(0x7a5a86, 28, 135);
  scene.add(new T.HemisphereLight(0x9fa8ff, 0x4a3426, 1.5));
  const sun = new T.DirectionalLight(0xffb070, 2.6); sun.position.set(-40, 34, -60); scene.add(sun);
  // небо
  const sky = new T.Mesh(new T.SphereGeometry(400, 24, 16), new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 p;float h(vec3 q){return fract(sin(dot(q,vec3(12.9,78.2,37.7)))*43758.5);}
    void main(){vec3 d=normalize(p);float y=max(d.y,0.);vec3 c=mix(vec3(.98,.52,.36),vec3(.48,.30,.52),smoothstep(0.,.22,y));c=mix(c,vec3(.10,.10,.30),smoothstep(.15,.75,y));
    vec3 s=normalize(vec3(-40.,16.,-60.));float k=dot(d,s);c+=vec3(1.,.55,.25)*(pow(max(k,0.),24.)*.5);c=mix(c,vec3(1.,.93,.75),smoothstep(.9965,.9972,k));
    vec3 g=floor(d*170.);c+=step(.9975,h(g))*smoothstep(.3,.7,y)*.9;gl_FragColor=vec4(c,1.);}`
  })); sky.renderOrder = -1; sky.frustumCulled = false; scene.add(sky);
  // земля
  const N = 116, S = 200; let g = new T.PlaneGeometry(S, S, N, N); g.rotateX(-Math.PI / 2); g.translate(0, 0, MID.z);
  const P = g.attributes.position; for (let i = 0; i < P.count; i++) P.setY(i, height(P.getX(i), P.getZ(i)));
  g = g.toNonIndexed(); g.deleteAttribute('uv'); g.computeVertexNormals();
  const p = g.attributes.position, n = g.attributes.normal, c = new Float32Array(p.count * 3), a = new T.Color(), b = new T.Color();
  for (let i = 0; i < p.count; i += 3) {
    const x = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3, z = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3, y = p.getY(i);
    const path = Math.abs(x - Math.sin(z * .07) * 5) * ss(8, 14, Math.hypot(x, z)) + (rnd() - .5) * 1.3, ar = Math.hypot(x, z - ARENA.z);
    a.set(0x5d8a45); b.set(0x3f6b52); a.lerp(b, ss(-20, -70, z) + rnd() * .15);
    if (x < -14) a.lerp(b.set(0x58506a), ss(-14, -30, x) * .7);
    if (x > 14) a.lerp(b.set(0x9a8442), ss(14, 30, x) * .65);
    if (path < 1.9 && z > -76) a.set(0xa57f55);
    if (Math.hypot(x, z) < 6) a.set(0xa57f55);
    if (ar < 17) a.set(0x6b6474);
    if (n.getY(i) < .72 || y > 13) a.set(0x6f6076); if (y > 19) a.set(0xf3dfe0);
    a.multiplyScalar(.93 + rnd() * .14);
    for (let k = 0; k < 3; k++) c.set([a.r, a.g, a.b], (i + k) * 3);
  }
  g.setAttribute('color', new T.BufferAttribute(c, 3)); scene.add(new T.Mesh(g, MAT));
  // деревья, камни, трава
  const pine = merge([cyl(.14, .22, 1.4, 5, 0x5a3b2a, 0, .7, 0), cyl(0, 1.35, 2, 7, 0x2f6b4d, 0, 2, 0), cyl(0, 1.05, 1.7, 7, 0x3b7d54, 0, 3, 0, 0, .5), cyl(0, .7, 1.4, 7, 0x4b9160, 0, 4, 0, 0, 1)]);
  const oak = merge([cyl(.16, .26, 1.8, 6, 0x6b4530, 0, .9, 0), ball(1.15, 1, 0xc77a3a, 0, 2.7, 0), ball(.8, 1, 0xdb9440, .8, 2.3, .3), ball(.75, 1, 0xb5622f, -.7, 2.2, -.3)]);
  const dead = merge([cyl(.08, .24, 2.8, 5, 0x4b4152, 0, 1.4, 0), cyl(.03, .1, 1.5, 4, 0x4b4152, .45, 2.4, 0, 0, 0, -.8), cyl(.03, .09, 1.3, 4, 0x4b4152, -.4, 2, .1, .3, 0, .9), cyl(.02, .07, 1, 4, 0x4b4152, .1, 2.9, -.3, -.7)]);
  const rock = merge([ball(.7, 0, 0x7d7688, 0, .3, 0, 0, 0, 0, [1.2, .8, 1]), ball(.4, 0, 0x8e8696, .7, .15, .3)]);
  const tuft = merge([0, 1, 2, 3].map(i => cyl(0, .04, .4, 3, 0x8fb457, Math.sin(i * 1.7) * .1, .17, Math.cos(i * 1.7) * .1, Math.cos(i * 1.7) * .3, 0, -Math.sin(i * 1.7) * .3)));
  const L = { pine: [], oak: [], dead: [], rock: [], tuft: [] };
  const free = (x, z, m) => Math.hypot(x, z) > 11 + m && Math.hypot(x, z - ARENA.z) > 19 + m && Math.abs(x - Math.sin(z * .07) * 5) > 3 + m && obstacles.every(o => Math.hypot(o.x - x, o.z - z) > o.r + 1.4 + m);
  for (let i = 0; i < 900 && obstacles.length < 230; i++) {
    const an = rnd() * 6.283, r = Math.sqrt(rnd()) * 74, x = MID.x + Math.cos(an) * r, z = MID.z + Math.sin(an) * r; if (!free(x, z, 0)) continue;
    // поляны монстров
    if (r < 58 && [[26, -30], [-28, -34], [27, -62], [-26, -66]].some(q => Math.hypot(q[0] - x, q[1] - z) < 9) && rnd() < .85) continue;
    const s = .85 + rnd() * .7, k = rnd() < .2 ? 'rock' : x < -16 ? 'dead' : x > 16 ? 'oak' : 'pine';
    L[k].push({ x, z, a: rnd() * 6.28, s }); obstacles.push({ x, z, r: (k === 'rock' ? .85 : .3) * s, h: k === 'rock' ? 1 : 3 });
  }
  for (let i = 0; i < 1500; i++) { const an = rnd() * 6.283, r = Math.sqrt(rnd()) * 62, x = Math.cos(an) * r, z = MID.z + Math.sin(an) * r; if (free(x, z, -1.2)) L.tuft.push({ x, z, a: rnd() * 6, s: .7 + rnd() * .8 }); }
  inst(scene, pine, L.pine); inst(scene, oak, L.oak); inst(scene, dead, L.dead); inst(scene, rock, L.rock); inst(scene, tuft, L.tuft);
  // лагерь
  const camp = [];
  for (const [x, z, a] of [[-6, 2.5, .9], [6, 2.5, -.9], [0, 7.5, 3.14]]) {
    const q = [cyl(0, 1.9, 2.3, 6, 0xb5483c, 0, 1.15, 0), cyl(.06, .06, 2.7, 4, 0x5a3b2a, 0, 1.4, 0), box(.7, 1.2, .06, 0x3a1f24, 0, .6, 1.5, -.55), ball(.12, 0, 0xffce6b, 0, 2.75, 0)];
    camp.push(at(merge(q), x, 0, z, 0, a)); obstacles.push({ x, z, r: 1.8, h: 2.3 });
  }
  for (let i = 0; i < 8; i++) { const t = i / 8 * 6.283; camp.push(ball(.2, 0, 0x7d7688, Math.cos(t) * .7, .08, Math.sin(t) * .7)); }
  camp.push(cyl(.08, .1, 1, 5, 0x5a3b2a, 0, .18, 0, 1.4, .4), cyl(.08, .1, 1, 5, 0x6b4530, 0, .22, 0, 1.4, 1.9));
  for (const s of [-1, 1]) { camp.push(box(.35, 3.2, .35, 0x6b4530, s * 2.2, 1.6, -9.5), box(1.1, 1.5, .05, 0xb5483c, s * 2.2, 2.2, -9.28)); obstacles.push({ x: s * 2.2, z: -9.5, r: .3, h: 3 }); }
  camp.push(box(5.4, .35, .4, 0x5a3b2a, 0, 3.3, -9.5));
  // арена
  const ruin = [];
  for (let i = 0; i < 14; i++) {
    const t = i / 14 * 6.283 + .22, x = ARENA.x + Math.cos(t) * 16.5, z = ARENA.z + Math.sin(t) * 16.5; if (Math.sin(t) > .9) continue;
    const h = 2.2 + rnd() * 3.6; ruin.push(cyl(.55, .7, h, 7, 0x8d8499, x, 1.5 + h / 2, z, 0, t), box(1.7, .5, 1.7, 0x756c82, x, 1.7, z, 0, t)); if (h > 4) ruin.push(box(1.5, .4, 1.5, 0x9c93a6, x, 1.6 + h, z, 0, t));
    obstacles.push({ x, z, r: .95, h: 5 });
  }
  for (const s of [-1, 1]) { ruin.push(box(1.4, 6, 1.4, 0x756c82, s * 3.1, 4.5, -70.6), box(1.8, .5, 1.8, 0x9c93a6, s * 3.1, 7.6, -70.6)); obstacles.push({ x: s * 3.1, z: -70.6, r: 1, h: 6 }); }
  ruin.push(box(8.6, 1, 1.5, 0x8d8499, 0, 8.2, -70.6));
  scene.add(new T.Mesh(merge([...camp, ...ruin]), MAT));
  // костёр
  const fire = new T.Mesh(merge([cyl(0, .3, .9, 5, 0xff8a2b, 0, .6, 0), cyl(0, .17, .6, 5, 0xffe07a, 0, .5, .06)]), new T.MeshBasicMaterial({ vertexColors: true })); scene.add(fire);
  const fl = new T.PointLight(0xff8a3a, 14, 14, 1.8); fl.position.set(0, 1.2, 0); scene.add(fl);
  // магическая стена в арку
  const gate = new T.Mesh(new T.PlaneGeometry(5, 6.2), new T.MeshBasicMaterial({ color: 0x8be0ff, transparent: true, opacity: .45, side: 2, depthWrite: false })); gate.position.set(0, 4.6, -70.6); scene.add(gate);
  // светлячки
  const fp = new Float32Array(160 * 3); for (let i = 0; i < 160; i++) { const x = (rnd() - .5) * 90, z = MID.z + (rnd() - .5) * 100; fp.set([x, height(x, z) + .5 + rnd() * 2.2, z], i * 3); }
  const fg = new T.BufferGeometry(); fg.setAttribute('position', new T.BufferAttribute(fp, 3));
  const flies = new T.Points(fg, new T.PointsMaterial({ color: 0xffe58a, size: .07, transparent: true, opacity: .9 })); scene.add(flies);
  return { gate, tick(t) { fire.scale.set(1 + Math.sin(t * 13) * .1, 1 + Math.sin(t * 9) * .2, 1); fire.rotation.y = t * 2; fl.intensity = 13 + Math.sin(t * 11) * 2; flies.position.y = Math.sin(t * .7) * .3; flies.position.x = Math.sin(t * .3) * .6; if (gate.visible) gate.material.opacity = .4 + Math.sin(t * 2.4) * .12; } };
}
// не пускаем внутрь деревьев и за край долины
export function collide(p, r, gate) {
  for (const o of obstacles) { const dx = p.x - o.x, dz = p.z - o.z, d = Math.hypot(dx, dz), m = o.r + r; if (d < m && d > 1e-4) { p.x = o.x + dx / d * m; p.z = o.z + dz / d * m; } }
  const dx = p.x - MID.x, dz = p.z - MID.z, d = Math.hypot(dx, dz); if (d > MID.r - 2) { p.x = MID.x + dx / d * (MID.r - 2); p.z = MID.z + dz / d * (MID.r - 2); }
  if (gate) { const ax = p.x - ARENA.x, az = p.z - ARENA.z, q = Math.hypot(ax, az); if (q < 18.5 + r) { p.x = ARENA.x + ax / q * (18.5 + r); p.z = ARENA.z + az / q * (18.5 + r); } }
}
