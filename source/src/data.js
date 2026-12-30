// данные игры: упаковки с моделями, картинками и звуком. Их читает загрузчик страницы и кладёт в window.TB
const TB = window.TB || {};
export const raw = id => TB[id].slice().buffer, js = id => JSON.parse(new TextDecoder().decode(TB[id])), has = id => !!TB[id];
export const url = (id, type) => URL.createObjectURL(new Blob([TB[id]], { type }));
export const SRC = ['', 'https://nikghghghg.github.io/tideborn/', 'https://raw.githubusercontent.com/nikghghghg/tideborn/main/', 'https://cdn.jsdelivr.net/gh/nikghghghg/tideborn@main/'];
export async function later(u, ms = 60000) { let er; for (let k = 0; k < SRC.length * 2; k++) { const ac = new AbortController(), tm = setTimeout(() => ac.abort(), ms); try { const r = await fetch(SRC[k % SRC.length] + u, { signal: ac.signal }); if (!r.ok) throw Error('HTTP ' + r.status); return await r.arrayBuffer(); } catch (e) { er = e; await new Promise(s => setTimeout(s, 250 * k)); } finally { clearTimeout(tm); } } throw er; }
