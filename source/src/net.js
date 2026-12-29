import mqtt from 'mqtt';
// Комната на 3 игроков. Сообщения идут напрямую (WebRTC), а если напрямую нельзя, через брокер MQTT.
const DEF = ['wss://broker.emqx.io:8084/mqtt', 'wss://broker.hivemq.com:8884/mqtt'];
const ICE = [{ urls: 'stun:stun.l.google.com:19302' }, { urls: 'stun:stun.cloudflare.com:3478' }];
export const MAX = 3;
export class Net {
  constructor(on) {
    this.on = on; this.peers = new Map(); this.id = Math.random().toString(36).slice(2, 10);
    this.host = true; this.solo = true; this.seq = 1; this.clients = []; this.lastHello = 0; this.room = '';
    this.settled = true; this.hostId = this.id;
  }
  get online() { return this.clients.some(c => c.connected); }
  async join(room, wantNew) {
    this.solo = false; this.room = room; this.host = false; this.hostId = null; this.settled = false; this.full = false;
    const urls = window.__brokers || DEF, base = `tideborn-1/${room}/`;
    this.base = base;
    await new Promise((ok, bad) => {
      const t = setTimeout(() => bad(new Error('net')), 12000);
      for (const u of urls) {
        const c = mqtt.connect(u, { clientId: 'kl_' + this.id + Math.random().toString(36).slice(2, 5), keepalive: 20, reconnectPeriod: 2500, connectTimeout: 9000, clean: true });
        this.clients.push(c);
        c.on('error', () => {});
        c.on('connect', () => c.subscribe([base + 'all', base + this.id], { qos: 1 }, e => { if (!e) { clearTimeout(t); ok(); } }));
        c.on('message', (tp, b) => { try { this.recv(JSON.parse(b.toString()), null); } catch (e) { } });
      }
    }).catch(e => { this.close(); throw e; });
    this.hello();
    // слушаем, есть ли уже ведущий
    const t0 = performance.now();
    while (performance.now() - t0 < (wantNew ? 1500 : 5000)) {
      await new Promise(r => setTimeout(r, 100));
      if (this.full) { this.close(); throw new Error('full'); }
      if (this.hostId) break;
    }
    if (!this.hostId) {
      if (!wantNew && !this.peers.size) { this.close(); throw new Error('empty'); }
      this.elect();
    }
    this.settled = true;
  }
  close() {
    try { this.send({ k: 'bye' }); } catch (e) { }
    for (const p of this.peers.values()) p.pc?.close();
    const cs = this.clients; this.clients = [];
    setTimeout(() => cs.forEach(c => c.end(true)), 150);
    this.peers.clear(); this.solo = true; this.host = true; this.hostId = this.id; this.settled = true;
  }
  hello() { this.lastHello = performance.now(); this.pub('all', { k: 'hi', host: this.host ? 1 : 0, ids: [this.id, ...this.peers.keys()] }, 1); }
  elect() {
    const low = [this.id, ...this.peers.keys()].sort()[0];
    this.setHost(low);
  }
  setHost(id) {
    if (this.hostId === id) return;
    this.hostId = id; const was = this.host; this.host = id === this.id;
    if (this.host !== was) this.on.host?.(this.host);
    if (this.host) this.hello();
  }
  pub(to, m, qos = 0) {
    m.f = this.id; m.n ??= this.seq++;
    const s = JSON.stringify(m);
    for (const c of this.clients) if (c.connected) c.publish(this.base + to, s, { qos });
  }
  // надёжное событие
  send(m, to) {
    if (this.solo) return;
    m.f = this.id; m.n = this.seq++;
    const s = JSON.stringify(m); let relay = [];
    for (const [id, p] of this.peers) if (!to || to === id) { if (p.rel?.readyState === 'open') p.rel.send(s); else relay.push(id); }
    for (const id of relay) this.pub(id, m, 1);
  }
  // быстрые координаты, потеря не страшна
  fast(m) {
    if (this.solo || !this.peers.size) return;
    m.f = this.id; m.n = this.seq++; m.q = 1;
    const s = JSON.stringify(m);
    for (const [id, p] of this.peers) { if (p.fast?.readyState === 'open') { if (p.fast.bufferedAmount < 2e4) p.fast.send(s); } else this.pub(id, m, 0); }
  }
  recv(m) {
    if (!m || typeof m !== 'object' || m.f === this.id || typeof m.f !== 'string' || m.f.length > 12) return;
    let p = this.peers.get(m.f);
    if (m.k === 'full') { if (!this.settled) this.full = true; return; }
    if (m.k === 'bye') { if (p) this.drop(m.f); return; }
    if (!this.settled && m.k === 'hi' && m.host && Array.isArray(m.ids) && m.ids.length >= MAX && !m.ids.includes(this.id)) { this.full = true; return; }
    if (!p) {
      if (m.k !== 'hi') return;
      if (this.peers.size >= MAX - 1) { if (this.settled) this.pub(m.f, { k: 'full' }, 1); return; }
      p = { id: m.f, seen: 0, lastQ: 0, ids: new Set() }; this.peers.set(m.f, p);
      this.hello();
      if (this.id < m.f) setTimeout(() => this.offer(p), 400);
      this.on.join?.(m.f);
    }
    p.seen = performance.now();
    if (m.q) { if (m.n <= p.lastQ) return; p.lastQ = m.n; }
    else { if (p.ids.has(m.n)) return; p.ids.add(m.n); if (p.ids.size > 400) p.ids.delete(p.ids.values().next().value); }
    if (m.k === 'hi') {
      if (m.host) {
        if (!this.host || !this.settled) this.setHost(m.f);
        else if (m.f < this.id) this.setHost(m.f);
        else this.hello2();
      }
      return;
    }
    if (m.k === 'rtc') return void this.signal(p, m);
    this.on.msg?.(m, m.f);
  }
  hello2() { if (performance.now() - this.lastHello > 500) this.hello(); }
  drop(id) {
    const p = this.peers.get(id); if (!p) return;
    p.pc?.close(); this.peers.delete(id); this.on.leave?.(id);
    if (this.hostId === id) { this.hostId = null; if (this.settled) this.elect(); }
  }
  tick(now) {
    if (this.solo || !this.settled) { this.lastTick = now; return; }
    // шлем сняли и игра стояла: ведущий уже сменился
    if (this.lastTick && now - this.lastTick > 7000) {
      this.peers.forEach(p => p.seen = now);
      if (this.peers.size) { this.host = false; this.hostId = null; this.on.host?.(false); this.waitHost = now + 4000; this.pub('all', { k: 'hi', host: 0 }, 1); }
    }
    this.lastTick = now;
    if (this.hostId) this.waitHost = 0; else if (now > (this.waitHost || 0)) this.elect();
    if (now - this.lastHello > 2000) this.hello();
    for (const p of [...this.peers.values()]) if (now - p.seen > 7000) this.drop(p.id);
  }
  mk(p) {
    p.pc?.close();
    const pc = p.pc = new RTCPeerConnection({ iceServers: ICE }); p.rel = p.fast = null; p.cand = [];
    pc.onicecandidate = e => e.candidate && this.pub(p.id, { k: 'rtc', c: e.candidate.toJSON() }, 1);
    const hook = ch => { p[ch.label] = ch; ch.onmessage = e => { try { const m = JSON.parse(e.data); if (m.f === p.id) this.recv(m); } catch (x) { } }; };
    pc.ondatachannel = e => hook(e.channel);
    return { pc, hook };
  }
  async offer(p) {
    if (typeof RTCPeerConnection === 'undefined' || window.__noRTC) return;
    try {
      const { pc, hook } = this.mk(p);
      hook(pc.createDataChannel('rel')); hook(pc.createDataChannel('fast', { ordered: false, maxRetransmits: 0 }));
      await pc.setLocalDescription(await pc.createOffer());
      this.pub(p.id, { k: 'rtc', d: pc.localDescription.toJSON() }, 1);
    } catch (e) { }
  }
  async signal(p, m) {
    if (window.__noRTC) return;
    try {
      if (m.d) {
        if (m.d.type === 'offer') {
          const { pc } = this.mk(p); await pc.setRemoteDescription(m.d);
          await pc.setLocalDescription(await pc.createAnswer());
          this.pub(p.id, { k: 'rtc', d: pc.localDescription.toJSON() }, 1);
        } else await p.pc.setRemoteDescription(m.d);
        for (const c of p.cand.splice(0)) await p.pc.addIceCandidate(c);
      } else if (m.c) { if (p.pc?.remoteDescription) await p.pc.addIceCandidate(m.c); else p.cand?.push(m.c); }
    } catch (e) { }
  }
}
