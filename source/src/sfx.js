let c, out, noiseB;
export function initAudio() {
  if (c) { c.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
  c = new A(); out = c.createGain(); out.gain.value = .5; out.connect(c.destination);
  noiseB = c.createBuffer(1, c.sampleRate, c.sampleRate); const d = noiseB.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; music();
}
function tone(f, f2, t, v, type = 'triangle', dl = 0) { const o = c.createOscillator(), g = c.createGain(), n = c.currentTime + dl; o.type = type; o.frequency.setValueAtTime(f, n); o.frequency.exponentialRampToValueAtTime(Math.max(20, f2), n + t); g.gain.setValueAtTime(.0001, n); g.gain.exponentialRampToValueAtTime(v, n + .008); g.gain.exponentialRampToValueAtTime(.0001, n + t); o.connect(g).connect(out); o.start(n); o.stop(n + t + .02); }
function noise(f, f2, t, v, q = 1, type = 'bandpass') { const s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(), n = c.currentTime; s.buffer = noiseB; s.loop = true; b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f, n); b.frequency.exponentialRampToValueAtTime(f2, n + t); g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.0001, n + t); s.connect(b).connect(g).connect(out); s.start(n, Math.random()); s.stop(n + t); }
const S = {
  clink: () => { tone(2300, 1900, .09, .14, 'triangle'); noise(5200, 3000, .05, .2, 2); },
  tick: () => tone(900, 950, .025, .05), page: () => noise(2600, 900, .16, .22, .6), draw: () => tone(700, 1500, .5, .12, 'sine'), seal: () => { tone(110, 90, .35, .35, 'sawtooth'); tone(330, 350, .3, .12); }, bolt: () => { noise(5000, 400, .35, .7, .4); tone(1200, 90, .25, .3, 'sawtooth'); }, ice: () => [1800, 2400, 3100].forEach((f, i) => tone(f, f * .8, .2, .12, 'sine', i * .04)), wave: () => { noise(400, 1800, .4, .5, .6); tone(90, 160, .4, .4, 'sawtooth'); }, slap: () => { noise(420, 160, .07, .3, .8); tone(130, 70, .06, .25); }, grab: () => noise(900, 500, .05, .2),
  ring: () => { tone(1600, 2100, .5, .1, 'sine'); noise(3500, 6000, .3, .14, 3); }, swing: () => noise(700, 2400, .16, .25, 1.5), hit: () => { noise(1800, 300, .12, .5); tone(190, 70, .14, .4); }, block: () => { tone(900, 700, .25, .25, 'square'); tone(1370, 1200, .3, .15); noise(4000, 1500, .1, .3); },
  hurt: () => { tone(220, 80, .3, .45, 'sawtooth'); noise(500, 150, .2, .4); }, shot: () => { tone(300, 900, .1, .2); noise(2500, 900, .14, .25); }, fire: () => { noise(300, 1400, .4, .45, .7); tone(140, 320, .3, .2, 'sawtooth'); },
  boom: () => { noise(900, 60, .7, .9, .5, 'lowpass'); tone(110, 30, .6, .6); }, die: () => { tone(420, 60, .35, .3, 'square'); noise(1200, 200, .3, .3); }, heal: () => [523, 659, 784].forEach((f, i) => tone(f, f * 1.01, .4, .18, 'sine', i * .08)),
  loot: () => [660, 990].forEach((f, i) => tone(f, f, .18, .2, 'triangle', i * .07)), level: () => [392, 523, 659, 784, 1046].forEach((f, i) => tone(f, f, .45, .22, 'triangle', i * .1)), click: () => tone(500, 700, .06, .15), step: () => noise(260, 120, .07, .12, 1), no: () => tone(180, 140, .15, .2, 'square')
};
export const vol = { s: 1, m: 1 }; let mg;
export const setVol = (s, m) => { vol.s = s; vol.m = m; if (mg) mg.gain.value = .05 * m; };
export function sfx(n, dist = 0) { if (!c || c.state !== 'running') return; const k = 1 / (1 + dist * .12); out.gain.setTargetAtTime(.5 * vol.s / (1 + dist * .1), c.currentTime, .01); if (k < .2) return; S[n]?.(); }
function music() {
  const g = c.createGain(); g.gain.value = .05 * vol.m; mg = g; g.connect(c.destination); const ch = [[146.8, 220, 293.7], [116.5, 174.6, 293.7], [130.8, 196, 329.6], [110, 164.8, 261.6]]; let i = 0;
  const bar = () => { if (c.state === 'running') { const n = c.currentTime; for (const f of ch[i++ % 4]) { const o = c.createOscillator(), e = c.createGain(); o.type = 'triangle'; o.frequency.value = f; e.gain.setValueAtTime(.0001, n); e.gain.linearRampToValueAtTime(.5, n + 2.5); e.gain.linearRampToValueAtTime(.0001, n + 7.5); o.connect(e).connect(g); o.start(n); o.stop(n + 7.6); }
    for (let k = 0; k < 3; k++) { const f = ch[(i - 1) % 4][k] * 4, t = n + 1 + k * 1.5 + Math.random() * .4, o = c.createOscillator(), e = c.createGain(); o.type = 'sine'; o.frequency.value = f; e.gain.setValueAtTime(.0001, t); e.gain.exponentialRampToValueAtTime(.35, t + .02); e.gain.exponentialRampToValueAtTime(.0001, t + 1.6); o.connect(e).connect(g); o.start(t); o.stop(t + 1.7); } } setTimeout(bar, 6000); }; bar();
}
