let c, out, noiseB;
export function initAudio() {
  if (c) { c.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
  c = new A(); out = c.createGain(); out.gain.value = .5; out.connect(c.destination);
  noiseB = c.createBuffer(1, c.sampleRate, c.sampleRate); const d = noiseB.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; music();
}
function tone(f, f2, t, v, type = 'triangle', dl = 0) { const o = c.createOscillator(), g = c.createGain(), n = c.currentTime + dl; o.type = type; o.frequency.setValueAtTime(f, n); o.frequency.exponentialRampToValueAtTime(Math.max(20, f2), n + t); g.gain.setValueAtTime(.0001, n); g.gain.exponentialRampToValueAtTime(v, n + .008); g.gain.exponentialRampToValueAtTime(.0001, n + t); o.connect(g).connect(out); o.start(n); o.stop(n + t + .02); }
function noise(f, f2, t, v, q = 1, type = 'bandpass') { const s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(), n = c.currentTime; s.buffer = noiseB; s.loop = true; b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f, n); b.frequency.exponentialRampToValueAtTime(f2, n + t); g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.0001, n + t); s.connect(b).connect(g).connect(out); s.start(n, Math.random()); s.stop(n + t); }
const S = {
  beam: () => { noise(700, 420, .17, .28, .8); tone(74, 66, .17, .3, 'sawtooth'); },
  clink: () => { tone(2300, 1900, .09, .14, 'triangle'); noise(5200, 3000, .05, .2, 2); },
  tick: () => tone(900, 950, .025, .05), page: () => noise(2600, 900, .16, .22, .6), draw: () => tone(700, 1500, .5, .12, 'sine'), seal: () => { tone(110, 90, .35, .35, 'sawtooth'); tone(330, 350, .3, .12); }, bolt: () => { noise(5000, 400, .35, .7, .4); tone(1200, 90, .25, .3, 'sawtooth'); }, ice: () => [1800, 2400, 3100].forEach((f, i) => tone(f, f * .8, .2, .12, 'sine', i * .04)), wave: () => { noise(400, 1800, .4, .5, .6); tone(90, 160, .4, .4, 'sawtooth'); }, slap: () => { noise(420, 160, .07, .3, .8); tone(130, 70, .06, .25); }, grab: () => noise(900, 500, .05, .2),
  ring: () => { tone(1600, 2100, .5, .1, 'sine'); noise(3500, 6000, .3, .14, 3); }, swing: () => noise(700, 2400, .16, .25, 1.5), hit: () => { noise(1800, 300, .12, .5); tone(190, 70, .14, .4); }, block: () => { tone(900, 700, .25, .25, 'square'); tone(1370, 1200, .3, .15); noise(4000, 1500, .1, .3); },
  hurt: () => { tone(220, 80, .3, .45, 'sawtooth'); noise(500, 150, .2, .4); }, shot: () => { tone(300, 900, .1, .2); noise(2500, 900, .14, .25); }, fire: () => { noise(300, 1400, .4, .45, .7); tone(140, 320, .3, .2, 'sawtooth'); },
  boom: () => { noise(900, 60, .7, .9, .5, 'lowpass'); tone(110, 30, .6, .6); }, die: () => { tone(420, 60, .35, .3, 'square'); noise(1200, 200, .3, .3); }, heal: () => [523, 659, 784].forEach((f, i) => tone(f, f * 1.01, .4, .18, 'sine', i * .08)),
  loot: () => [660, 990].forEach((f, i) => tone(f, f, .18, .2, 'triangle', i * .07)), level: () => [392, 523, 659, 784, 1046].forEach((f, i) => tone(f, f, .45, .22, 'triangle', i * .1)), click: () => tone(500, 700, .06, .15), step: () => noise(260, 120, .07, .12, 1), no: () => tone(180, 140, .15, .2, 'square')
};
export const vol = { s: 1, m: 1 }; 
export const setVol = (s, m) => { vol.s = s; vol.m = m; };
export function sfx(n, dist = 0) { if (!c || c.state !== 'running') return; const k = 1 / (1 + dist * .12); out.gain.setTargetAtTime(.5 * vol.s / (1 + dist * .1), c.currentTime, .01); if (k < .2) return; S[n]?.(); }
const trk = []; let mood = 1;
export function setMood(k, dt = 0) { mood = k; if (!trk.length) return; trk.forEach((g, i) => { const w = i + 1 === mood ? 1 : 0; g.k += (w - g.k) * Math.min(1, dt * (w ? 1.6 : .7)); g.gain.value = g.k * .34 * vol.m; }); }
async function music() { for (const n of ['music1', 'music2']) try { const b = atob(document.getElementById(n).textContent.trim()), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); const u = await c.decodeAudioData(a.buffer), g = c.createGain(), s = c.createBufferSource(); s.buffer = u; s.loop = true; g.gain.value = 0; g.k = 0; s.connect(g).connect(c.destination); s.start(); trk.push(g); } catch (e) { } }

let eng = null; export function engine(k, type = 0) { // k 0..1 обороты, 0 тишина
  if (!c || c.state !== 'running') return; if (!eng) { if (k <= 0) return; const g = c.createGain(), l = c.createBiquadFilter(), a = c.createOscillator(), b = c.createOscillator(), n = c.createBufferSource(), ng = c.createGain(); g.gain.value = 0; l.type = 'lowpass'; a.type = 'sawtooth'; b.type = 'square'; n.buffer = noiseB; n.loop = true; ng.gain.value = .25; a.connect(l); b.connect(l); n.connect(ng).connect(l); l.connect(g).connect(c.destination); a.start(); b.start(); n.start(); eng = { g, l, a, b, ng }; }
  const t = c.currentTime, f = type ? 70 + 60 * k : 38 + 72 * k; eng.a.type = type ? 'sine' : 'sawtooth'; eng.a.frequency.setTargetAtTime(f, t, .08); eng.b.frequency.setTargetAtTime(f * (type ? 1.5 : .5), t, .08); eng.l.frequency.setTargetAtTime(180 + 700 * k, t, .08); eng.g.gain.setTargetAtTime(k > 0 ? (.035 + .07 * k) * vol.s : 0, t, .12); }
