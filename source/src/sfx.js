// звук: одна дорожка с нарезкой (tools/sfx.py), направление на источник, эхо, фон островов и музыка (tools/music*.py)
import { raw, js, later, has } from './data.js';
let c, bus, wet, mix, noiseB, buf = null, M = {}, live = 0, last = {}, P = null, fr = 0, HX = [0, 0, 0];
export const vol = { s: 1, m: 1 }; export const setVol = (s, m) => { vol.s = s; vol.m = m; if (c) bus.gain.setTargetAtTime(.95 * s, c.currentTime, .05); };
export function initAudio() {
  if (c) { c.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
  c = new A(); mix = c.createDynamicsCompressor(); mix.threshold.value = -9; mix.ratio.value = 7; mix.attack.value = .003; mix.release.value = .18; mix.connect(c.destination);
  bus = c.createGain(); bus.gain.value = .95 * vol.s; bus.connect(mix); wet = c.createGain(); wet.gain.value = .1; const cv = c.createConvolver(), n = c.sampleRate * 1.5 | 0, ir = c.createBuffer(2, n, c.sampleRate);
  for (let k = 0; k < 2; k++) { const d = ir.getChannelData(k); let l = 0; for (let i = 0; i < n; i++) { const t = i / c.sampleRate; l += ((Math.random() * 2 - 1) - l) * (.55 - .3 * Math.min(1, t)); d[i] = t < .012 ? 0 : l * Math.exp(-t * 4.2); } } cv.buffer = ir; wet.connect(cv).connect(bus);
  noiseB = c.createBuffer(1, c.sampleRate, c.sampleRate); const d = noiseB.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  if (has('sfxB')) { M = js('sfxJ'); c.decodeAudioData(raw('sfxB')).then(b => buf = b).catch(() => { }); } track('isle'); track('fight');
}
export const at = (x, z, y) => { P = [x, y ?? HX[1], z]; };
export function ears(p, f, room = .1) { // раз в кадр: где голова и куда смотрит
  P = null; fr++; HX = [p.x, p.y, p.z]; if (!c) return; const L = c.listener, t = c.currentTime; wet.gain.setTargetAtTime(room, t, .4);
  if (L.positionX) { const s = (a, v) => a.setTargetAtTime(v, t, .02); s(L.positionX, p.x); s(L.positionY, p.y); s(L.positionZ, p.z); s(L.forwardX, f.x); s(L.forwardY, f.y); s(L.forwardZ, f.z); L.upY.value = 1; } else { L.setPosition(p.x, p.y, p.z); L.setOrientation(f.x, f.y, f.z, 0, 1, 0); }
}
// n имя, dist метры до места (нет: свой звук), rate высота, g громкость
export function sfx(n, dist, rate = 1, g = 1) {
  if (!c || c.state !== 'running' || !buf) return; const v = M[n]; if (!v) return; const t = c.currentTime; if (t - (last[n] || 0) < .028 || live > 26) return; last[n] = t;
  const D = dist || 0, k = g / (1 + D * .13); if (k < .09) return; const q = v[Math.random() * v.length | 0], s = c.createBufferSource(), a = c.createGain(); s.buffer = buf; s.playbackRate.value = rate * (.95 + Math.random() * .10); a.gain.value = k; let o = s;
  if (D > 7) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 9000 / (1 + (D - 7) * .12); o = o.connect(f); } o = o.connect(a);
  if (dist !== undefined && P && Math.hypot(P[0] - HX[0], P[2] - HX[2]) > .6) { const p = c.createPanner(); p.panningModel = live < 9 ? 'HRTF' : 'equalpower'; p.rolloffFactor = 0; if (p.positionX) { p.positionX.value = P[0]; p.positionY.value = P[1]; p.positionZ.value = P[2]; } else p.setPosition(...P); o = o.connect(p); }
  o.connect(bus); const w = c.createGain(); w.gain.value = Math.min(1, .6 + D * .05); o.connect(w).connect(wet); live++; s.onended = () => { live--; o.disconnect(); }; s.start(t, q[0], q[1]);
}
// фон: петли из той же дорожки
const lp = {}; export function ambient(want) { if (!c || !buf || c.state !== 'running') return; const t = c.currentTime; for (const n in want) if (want[n] > .01 && !lp[n] && M['~' + n]) { const [a, l] = M['~' + n][0], s = c.createBufferSource(), g = c.createGain(); s.buffer = buf; s.loop = true; s.loopStart = a; s.loopEnd = a + l; g.gain.value = 0; s.connect(g).connect(bus); s.start(t, a + Math.random() * l); lp[n] = { s, g }; }
  for (const n in lp) { const w = want[n] || 0; lp[n].g.gain.setTargetAtTime(w, t, .5); if (w > .01) lp[n].z = t; else if (t - (lp[n].z || t) > 5) { lp[n].s.stop(); lp[n].g.disconnect(); delete lp[n]; } } }
// музыка: своя дорожка у каждого острова, отдельно бой и босс
const trk = {}; function track(n) { if (trk[n] || !c) return trk[n]; const T = trk[n] = { k: 0, g: null }; const go = async () => { try { const a = n === 'isle' ? raw('music1') : n === 'fight' ? raw('music2') : await later('snd/m_' + n + '.mp3'), b = await c.decodeAudioData(a); if (trk[n] !== T) return; const g = T.g = c.createGain(), s = T.s = c.createBufferSource(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g).connect(mix); s.start(); } catch (e) { setTimeout(() => { if (trk[n] === T) delete trk[n]; }, 20000); } }; go(); return T; }
let isle = 'isle'; export function setMood(k, dt = 0, home = 'isle', boss = 0) { // k 1 покой, 2 бой, 3 босс
  if (!c) return; isle = home; track(isle); if (boss || k === 3) track('boss'); const w = k === 3 && trk.boss?.g ? 'boss' : k > 1 ? 'fight' : trk[isle]?.g ? isle : 'isle';
  for (const n in trk) { const T = trk[n]; if (!T.g) continue; const on = n === w ? 1 : 0; T.k += (on - T.k) * Math.min(1, dt * (on ? 1.5 : .7)); T.g.gain.value = T.k * .30 * vol.m; if (!on && T.k < .004 && n !== 'isle' && n !== 'fight' && n !== isle && !(n === 'boss' && (boss || k === 3))) { T.s.stop(); T.g.disconnect(); delete trk[n]; } } }
export const dbg = () => ({ st: c?.state, buf: !!buf, live, trk: Object.fromEntries(Object.entries(trk).map(([n, t]) => [n, t.g ? +t.k.toFixed(2) : -1])), lp: Object.fromEntries(Object.entries(lp).map(([n, l]) => [n, +l.g.gain.value.toFixed(2)])) });

let eng = null; export function engine(k, type = 0) { // k 0..1 обороты, 0 тишина
  if (!c || c.state !== 'running') return; if (!eng) { if (k <= 0) return; const g = c.createGain(), l = c.createBiquadFilter(), a = c.createOscillator(), b = c.createOscillator(), n = c.createBufferSource(), ng = c.createGain(); g.gain.value = 0; l.type = 'lowpass'; a.type = 'sawtooth'; b.type = 'square'; n.buffer = noiseB; n.loop = true; ng.gain.value = .25; a.connect(l); b.connect(l); n.connect(ng).connect(l); l.connect(g).connect(mix); a.start(); b.start(); n.start(); eng = { g, l, a, b, ng }; }
  const t = c.currentTime, f = type ? 70 + 60 * k : 38 + 72 * k; eng.a.type = type ? 'sine' : 'sawtooth'; eng.a.frequency.setTargetAtTime(f, t, .08); eng.b.frequency.setTargetAtTime(f * (type ? 1.5 : .5), t, .08); eng.l.frequency.setTargetAtTime(180 + 700 * k, t, .08); eng.g.gain.setTargetAtTime(k > 0 ? (.035 + .07 * k) * vol.s : 0, t, .12); }
