/* Shared helpers: DOM, API, formatting, vault drawing, sound engine */
const $ = (s, e = document) => e.querySelector(s);
const $$ = (s, e = document) => [...e.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const pad = n => String(n).padStart(2, '0');
const fmt = s => { s = Math.max(0, Math.floor(s)); const h = s / 3600 | 0, m = (s / 60 | 0) % 60; return (h ? h + ':' + pad(m) : pad(m)) + ':' + pad(s % 60); };
async function api(path, body) {
  try {
    const r = await fetch(path, body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {});
    return await r.json();
  } catch (e) { return {ok: false, msg: 'Cannot reach the server. Check the Wi-Fi.', offline: true}; }
}
async function loadTheme() {
  const p = await api('/api/public');
  if (p.accent) document.documentElement.style.setProperty('--ac', p.accent);
  if (p.gold) document.documentElement.style.setProperty('--gold', p.gold);
  return p;
}
function toast(msg, ms = 5000) {
  let t = $('#toast'); if (!t) { t = document.createElement('div'); t.id = 'toast'; t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = msg; t.hidden = false; clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, ms);
}
const CRACKS = [[8, 'M26 34 L44 52 L40 68 L58 86'], [22, 'M94 32 L78 52 L86 68 L72 92'], [40, 'M20 74 L42 64 L60 76 L84 62'],
                [58, 'M60 24 L55 44 L66 62 L56 98'], [76, 'M32 94 L50 78 M96 84 L76 72'], [90, 'M16 52 L36 58 M100 56 L84 50']];
function vaultSVG(o) {
  const dmg = o.dmg || 0, leds = o.leds || [];
  const spokes = [0, 60, 120, 180, 240, 300].map(a => `<line x1="60" y1="66" x2="60" y2="46" stroke="var(--ac)" stroke-width="5" stroke-linecap="round" transform="rotate(${a} 60 66)"/>`).join('');
  return `<svg viewBox="0 0 120 120" class="vault${o.open ? ' open' : ''}" aria-hidden="true"><defs><linearGradient id="vg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--v1)"/><stop offset="1" stop-color="var(--v2)"/></linearGradient></defs>
<rect x="4" y="4" width="112" height="112" rx="14" fill="url(#vg)" stroke="var(--ac)" stroke-width="2"/>
${[[13, 13], [107, 13], [13, 107], [107, 107]].map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="var(--bd)"/>`).join('')}
${leds.map((on, i) => `<circle cx="${60 + (i - (leds.length - 1) / 2) * 13}" cy="15" r="4.2" class="led${on ? ' on' : ''}"/>`).join('')}
${o.open ? '<text x="60" y="80" font-size="40" text-anchor="middle">&#128176;</text>' : ''}
<g class="door"><circle cx="60" cy="66" r="36" fill="var(--v2)" stroke="var(--ac)" stroke-width="4"/><circle cx="60" cy="66" r="29" fill="none" stroke="var(--bd)" stroke-width="2"/>
<g class="wheel">${spokes}<circle cx="60" cy="66" r="8" fill="var(--ac)"/></g>
<g fill="none" stroke="var(--bad)" stroke-width="2.6" stroke-linecap="round">${CRACKS.map(c => `<path d="${c[1]}" opacity="${dmg >= c[0] ? 1 : 0}"/>`).join('')}</g></g></svg>`;
}
/* ---------- sound: synthesized by default; drop files in sounds/ to override (hit.mp3, lock.mp3, crack.mp3, meme.mp3 ...) ---------- */
const Sound = {
  ctx: null, on: false, custom: {},
  async init() {
    if (!this.ctx) this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (this.ctx.state === 'suspended') await this.ctx.resume();
    this.on = true; const r = await api('/api/sounds'); this.custom = r.sounds || {};
  },
  tone(f, d, type, v, t0, slide) {
    if (!this.on) return;
    const c = this.ctx, o = c.createOscillator(), g = c.createGain(), t = c.currentTime + (t0 || 0);
    o.type = type || 'square'; o.frequency.setValueAtTime(f, t); if (slide) o.frequency.exponentialRampToValueAtTime(slide, t + d);
    g.gain.setValueAtTime(v || .07, t); g.gain.exponentialRampToValueAtTime(.0001, t + d);
    o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + d + .02);
  },
  seq(freqs, d, type, v, gap, t0) { freqs.forEach((f, i) => this.tone(f, d, type, v, (t0 || 0) + i * gap)); },
  play(name) {
    if (!this.on) return;
    const list = this.custom[name];
    if (list && list.length) { const a = new Audio(list[Math.random() * list.length | 0]); a.play().catch(() => {}); return; }
    const S = this.synth[name]; if (S) S.call(this);
  },
  synth: {
    piece() { this.tone(170, .18, 'sawtooth', .13, 0, 50); this.seq([523, 659], .1, 'square', .05, .08, .1); },
    lock() { this.seq([392, 523, 659, 784, 1046], .2, 'triangle', .1, .1); },
    first() { this.seq([523, 659, 784, 1046, 1318], .16, 'square', .08, .08); this.tone(90, .6, 'sine', .3, 0, 35); },
    crack() { this.tone(90, .9, 'sine', .4, 0, 30); this.seq([523, 659, 784, 1046, 784, 1046, 1318, 1568], .25, 'square', .08, .14, .3); },
    siren() { for (let i = 0; i < 8; i++) this.tone(i % 2 ? 600 : 900, .2, 'square', .07, i * .22); },
    police() { this.synth.siren.call(this); },
    meme() { this.tone(300, .25, 'sawtooth', .09, 0, 200); this.tone(220, .5, 'sawtooth', .09, .25, 110); },
    hint() { this.seq([880, 1175], .12, 'sine', .1, .1); },
    help() { this.seq([660, 520, 660, 520], .15, 'square', .06, .17); },
    start() { this.seq([392, 392, 392, 523], .3, 'square', .08, .35); },
    end() { this.tone(110, 1.2, 'sine', .4, 0, 55); this.seq([392, 330, 262], .3, 'triangle', .1, .3, .2); },
    tick() { this.tone(1000, .05, 'square', .05); },
    x2() { this.seq([523, 784, 1046], .12, 'sawtooth', .07, .08); },
    blind() { this.tone(200, .7, 'sawtooth', .1, 0, 60); },
  }
};
