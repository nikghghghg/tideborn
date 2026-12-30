// сборка: маленькая страница + game-<хеш>.js + упаковки d/<имя>-<хеш>.bin (кэшируются браузером, при обновлении качаются только изменившиеся)
import { build } from 'esbuild'; import fs from 'fs'; import zlib from 'zlib'; import { createHash } from 'crypto';
const f = n => fs.readFileSync('out/' + n), H = b => createHash('sha256').update(b).digest('hex').slice(0, 10), O = 'dist2/';
const r = await build({ entryPoints: ['v2/game.js'], bundle: true, minify: !process.env.DEV, format: 'esm', write: false, target: 'es2022', alias: { mqtt: './node_modules/mqtt/dist/mqtt.esm.js' }, legalComments: 'none' });
fs.rmSync(O + 'd', { recursive: true, force: true }); for (const x of ['d', 'isl', 'snd']) fs.mkdirSync(O + x, { recursive: true });
const PP = ['m0', 'f0', 'm1', 'f1', 'knight', 'mage', 'warden', 'sailor', 'smith', 'ench', 'vil', 'sk0', 'sk1', 'lizard', 'treant', 'gob', 'yeti', 'imp', 'golem', 'wolf', 'mino', 'wraith', 'h0', 'h1', 'a0', 'a1', 'a2', 'u0', 'u1', 'u2'];
const packs = {
  pic: [['atlas', 'atlas.png'], ['detail', 'detail.png'], ['ground', 'ground.webp'], ['leafc', 'leafc.webp'], ['fxB', 'fx.png'], ['farJ', 'far.json'], ['dynJ', 'dyn.json'], ['dynB', 'dyn.bin']],
  isle: [['islandJ', 'island.json'], ['islandB', 'island.bin']], home: [['lobbyJ', 'lobby.json'], ['lobbyB', 'lobby.bin'], ['leavesJ', 'leaves.json'], ['leavesB', 'leaves.bin']],
  ppl: PP.flatMap(n => [['p' + n + 'J', 'p_' + n + '.json'], ['p' + n + 'B', 'p_' + n + '.bin']]), snd: [['music1', 'music1.mp3'], ['music2', 'music2.mp3'], ['sfxB', 'sfx.mp3'], ['sfxJ', 'sfx.json']] };
const list = []; let sum = 0; // формат: длина заголовка, JSON {имя:[начало,длина,сжато]}, данные
const put = (n, b, e) => { const u = 'd/' + n + '-' + H(b) + e; fs.writeFileSync(O + u, b); sum += b.length; return [u, b.length]; };
for (const [n, L] of Object.entries(packs)) { const h = {}, P = []; let o = 0; for (const [id, file] of L) { let b = f(file), z = 0; if (/json$/.test(file)) { b = zlib.gzipSync(b, { level: 9 }); z = 1; } h[id] = [o, b.length, z]; o += b.length; P.push(b); } const J = Buffer.from(JSON.stringify(h)), l = Buffer.alloc(4); l.writeUInt32LE(J.length); list.push(put(n, Buffer.concat([l, J, ...P]), '.bin')); }
const code = put('game', zlib.gzipSync(Buffer.from(r.outputFiles[0].text), { level: 9 }), '.bin'); list.push(code);
const p = fs.readFileSync('v2/page.html', 'utf8'), i = p.indexOf('<canvas'), boot = `<script type="module">${fs.readFileSync('v2/boot.js', 'utf8').replace('/*LIST*/[]', JSON.stringify(list))}</script>`;
fs.writeFileSync(O + 'index.html', `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<style>[hidden]{display:none!important}</style>\n${p.slice(0, i).replace(/<meta name="claude:[^>]*>\n/g, '')}</head><body>${p.slice(i)}${boot}</body></html>`);
for (const n of ['jungle', 'snow', 'volcano', 'capital', 'haunt', 'dun1', 'dun2', 'dun3', 'dun4', 'dun5']) { for (const e of ['.json', '.bin', 'L.json', 'L.bin']) if (fs.existsSync('out/i_' + n + e)) fs.copyFileSync('out/i_' + n + e, O + 'isl/i_' + n + e); }
for (const n of ['jungle', 'snow', 'volcano', 'capital', 'haunt', 'boss', 'dun']) fs.copyFileSync('out/m_' + n + '.mp3', O + 'snd/m_' + n + '.mp3');
fs.rmSync(O + 'tideborn.html', { force: true }); console.log((sum / 1e6).toFixed(1), 'МБ', list.map(x => x[0].split('/')[1].split('-')[0] + ' ' + (x[1] / 1e6).toFixed(1)).join(', '));
