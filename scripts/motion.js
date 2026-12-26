// Draws one motion scene. draw(t) depends only on t, so frames can be made in any order and always look the same.
// DATA (from motion.py): {W, H, style, stage: [x, y, w, h], title, items, edges, actions: [{do, t, d, ...}], length, images}
const NS = 'http://www.w3.org/2000/svg';
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, k) => a + (b - a) * k;
const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
const out = k => 1 - Math.pow(1 - clamp(k), 3);
const spring = k => { k = clamp(k); return k === 1 ? 1 : 1 - Math.exp(-6 * k) * Math.cos(9 * k); };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const rand = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

const ICON = { // 24 x 24, lines only
  task: 'M8 4h8v3H8zM8 5H5v16h14V5h-3M8 12h8M8 16h5', spark: 'M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z',
  tool: 'M14.5 6.5a4.5 4.5 0 0 0 5.6 5.6L11 21l-4-4 9.1-9.1zM14.5 6.5A4.5 4.5 0 0 1 18 3l-2 3 2 2 3-2', search: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5L21 21',
  db: 'M4 6c0-4 16-4 16 0s-16 4-16 0v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0', doc: 'M6 2h8l5 5v15H6zM14 2v5h5M9 12h7M9 16h7',
  person: 'M12 3a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM3 21c0-9 18-9 18 0', gear: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v4M12 18v4M2 12h4M18 12h4M5 5l2.8 2.8M16.2 16.2L19 19M19 5l-2.8 2.8M7.8 16.2L5 19',
  cloud: 'M7 19h10a4.5 4.5 0 0 0 .6-9A6 6 0 0 0 6 9.5 4.8 4.8 0 0 0 7 19z', check: 'M4 12.5l5.5 5.5L20 7', clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l4 2',
  mail: 'M3 5h18v14H3zM3 6l9 7 9-7', code: 'M8 6l-6 6 6 6M16 6l6 6-6 6M14 4l-4 16', globe: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c-6 6-6 12 0 18M12 3c6 6 6 12 0 18',
  chart: 'M4 3v18h17M8 17v-5M13 17V7M18 17v-8', lock: 'M5 11h14v10H5zM8 11V8a4 4 0 0 1 8 0v3', chat: 'M3 4h18v13H11l-5 4v-4H3z', phone: 'M7 2h10v20H7zM11 18.5h2',
  play: 'M7 4l13 8-13 8z', bolt: 'M13 2L4 14h7l-1 8 9-12h-7z', heart: 'M12 21C-4 11 6 0 12 7c6-7 16 4 0 14z', star: 'M12 2l3 7 7 .6-5.400 4.700L18.300 22 12 18l-6.300 4 1.700-7.700L2 9.600 9 9z',
  cube: 'M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10', eye: 'M2 12c5-9 15-9 20 0-5 9-15 9-20 0zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z', warn: 'M12 3l10 18H2zM12 10v5M12 17.500v1' };

let D, U, S, C, items, edges, svg;
const ctx = document.createElement('canvas').getContext('2d');
const fam = (mono) => mono ? '"Ubuntu Mono","DejaVu Sans Mono",monospace' : `"${D.style.font}",sans-serif`;
const width = (s, size, bold = 600, mono) => { ctx.font = `${bold} ${size}px ${fam(mono)}`; return ctx.measureText(s).width; };
function wrap(s, size, max, bold) {
  const rows = []; let cur = '';
  for (const w of String(s).split(/\s+/)) { const n = cur ? cur + ' ' + w : w; if (cur && width(n, size, bold) > max) { rows.push(cur); cur = w; } else cur = n; }
  return [...rows, cur];
}
const text = (s, x, y, size, fill, o = {}) => `<text x="${x}" y="${y}" font-size="${size}" font-weight="${o.bold ?? 600}" fill="${fill}" text-anchor="${o.anchor ?? 'middle'}" dominant-baseline="central" font-family='${fam(o.mono)}' opacity="${o.op ?? 1}" ${o.more ?? ''}>${esc(s)}</text>`;
const icon = (name, x, y, size, color, w = 1.6) => ICON[name] ? `<path d="${ICON[name]}" transform="translate(${x - size / 2} ${y - size / 2}) scale(${size / 24})" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>` : '';
const list = v => Array.isArray(v) ? v : [v];
const acts = (verb, id) => D.actions.filter(a => a.do === verb && (id === undefined || (a.target !== undefined && list(a.target).includes(id))));
const color = it => it.color ?? C.accent;
const mix = (a, b, k) => { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); const [x, y] = [p(a), p(b)]; return '#' + x.map((v, i) => Math.round(lerp(v, y[i], k)).toString(16).padStart(2, '0')).join(''); };
const place = at => [S[0] + at[0] * S[2], S[1] + at[1] * S[3]];

// Size of an item, from what is written in it.
function measure(it) {
  const k = (it.size ?? 1) * U, wide = D.W >= D.H;
  if (it.kind === 'node') {
    it.fs = Math.max(28 * U, 43 * k); it.subfs = Math.max(24 * U, 31 * k); it.ic = it.icon ? 84 * k : 0;
    const max = (it.shape === 'circle' ? 230 : wide ? 400 : 360) * k;
    it.labels = [it.label, ...acts('change', it.id).map(a => a.label)].map(l => wrap(l, it.fs, max, 700));
    it.subs = it.sub ? wrap(it.sub, it.subfs, max, 500) : [];
    const rows = Math.max(...it.labels.map(l => l.length)), tw = Math.max(...it.labels.flat().map(l => width(l, it.fs, 700)), ...it.subs.map(l => width(l, it.subfs, 500)), it.ic);
    it.w = tw + 76 * k; it.h = rows * it.fs * 1.2 + it.subs.length * it.subfs * 1.3 + (it.ic ? it.ic + 14 * k : 0) + 56 * k;
    if (it.shape === 'circle') it.w = it.h = Math.max(it.w, it.h) * 1.08;
    if (it.shape === 'pill') it.w += 30 * k;
    if (it.shape === 'iso') { it.cube = 150 * k; it.w = Math.max(tw, it.cube * 1.75) + 10 * k; it.h = it.cube * 1.9 + rows * it.fs * 1.2 + it.subs.length * it.subfs * 1.3 + 12 * k; }
  } else if (it.kind === 'text') {
    it.fs = 76 * k; it.rows = wrap(it.text, it.fs, (it.width ?? .86) * S[2], 800); it.w = Math.max(...it.rows.map(r => width(r, it.fs, 800))); it.h = it.rows.length * it.fs * 1.2;
  } else if (it.kind === 'number') {
    it.fs = 170 * k; it.w = Math.max(width((it.prefix ?? '') + fmt(it.to, it) + (it.suffix ?? ''), it.fs, 800), it.label ? width(it.label, 36 * k, 600) : 0); it.h = it.fs * 1.05 + (it.label ? 60 * k : 0);
  } else if (it.kind === 'bars' || it.kind === 'line') { it.w = (it.width ?? .6) * S[2]; it.h = (it.height ?? .6) * S[3]; }
  else if (it.kind === 'timeline') { it.w = (it.width ?? (wide ? .88 : .8)) * S[2]; it.h = wide ? 290 * k : it.rows.length * 150 * k; }
  else if (it.kind === 'list' || it.kind === 'panel') {
    it.fs = (it.kind === 'panel' ? 32 : 40) * k; const m = it.kind === 'panel';
    it.w = Math.max(...it.rows.map(r => width(r, it.fs, m ? 500 : 600, m)), it.label ? width(it.label, 28 * k, 700) : 0) + (m ? 80 : 90) * k; it.h = it.rows.length * it.fs * 1.75 + (m ? 100 : 20) * k;
  } else if (it.kind === 'image') { const im = D.images[it.id]; it.w = it.full ? D.W : (it.width ?? .5) * S[2]; it.h = it.full ? D.H : it.w * im.h / im.w; }
  else if (it.kind === 'character') { const p = D.cast[it.cast]; it.look = { ...p.look, outfit: { ...p.look.outfit, ...it.outfit } }; it.art = it.art ?? p.art ?? 'cartoon'; it.h = 560 * k; it.w = it.h * .5; it.tall = it.h; if (it.lie) { it.w = it.tall; it.h = it.tall * .42; } it.full = false; }
  else if (it.kind === 'backdrop') { it.full = true; it.w = D.W; it.h = D.H; }
  else if (it.kind === 'burst') { it.fs = 92 * k; it.w = width(it.text, it.fs, 900) + 190 * k; it.h = 270 * k; }
  else if (it.kind === 'particles') { it.w = (it.width ?? .5) * S[2]; it.h = (it.height ?? .6) * S[3]; }
}
const fmt = (v, it) => Number(v).toLocaleString('en-US', { minimumFractionDigits: it.decimals ?? 0, maximumFractionDigits: it.decimals ?? 0, useGrouping: it.group ?? true });

// State of an item at time t
function state(it, t) {
  const show = acts('show', it.id), hide = acts('hide', it.id);
  let p = 0, pop = 0;
  if (!show.length) p = pop = 1; // no "show": there from the first picture
  for (const a of show) if (t >= a.t) { p = ease((t - a.t) / a.d); pop = spring((t - a.t) / (a.d * 1.6)); }
  for (const a of hide) if (t >= a.t && !show.some(s => s.t > a.t && s.t <= t)) p = 1 - ease((t - a.t) / a.d);
  let at = place(it.at ?? [.5, .5]), dim = 0, glow = 0, think = 0, li = 0, lk = 1, step = 0, badge = null;
  for (const a of acts('move', it.id)) if (t >= a.t) { const q = place(a.at), k = ease((t - a.t) / a.d); at = [lerp(at[0], q[0], k), lerp(at[1], q[1], k)]; }
  for (const a of D.actions) {
    if (t < a.t) break;
    const mine = a.target !== undefined && list(a.target).includes(it.id), k = ease((t - a.t) / a.d);
    if (a.do === 'dim' && mine) dim = lerp(dim, 1, k);
    if ((a.do === 'undim' && mine) || a.do === 'wide') dim = lerp(dim, 0, k);
    if (a.do === 'focus') dim = lerp(dim, mine || a.keep ? 0 : 1, k);
    if (a.do === 'pulse' && mine) glow = Math.max(glow, Math.sin(Math.PI * clamp((t - a.t) / a.d)));
    if (a.do === 'send' && a.to === it.id) glow = Math.max(glow, Math.sin(Math.PI * clamp((t - a.t - a.d * .85) / .7)));
    if (a.do === 'think' && mine && t < a.t + a.d) think = Math.min(1, (t - a.t) * 4, (a.t + a.d - t) * 4);
    if (a.do === 'change' && mine) { li++; lk = k; }
    if (a.do === 'step' && mine) step = step + k;
    if (a.do === 'mark' && mine) badge = { ok: a.ok, k: spring((t - a.t) / .8) };
  }
  if (!acts('step', it.id).length) step = Infinity;
  return { p, pop, x: at[0], y: at[1], dim, glow, think, li, lk, step, badge };
}

function drawItem(it, s, t) {
  const c = color(it), { x, y } = s, k = (it.size ?? 1) * U, l = x - it.w / 2, top = y - it.h / 2;
  const face = mix(C.bg, '#ffffff', .07 + s.glow * .1), edge = mix(c, '#ffffff', s.glow * .5), sw = (2.5 + s.glow * 3) * U;
  let g = '';
  if (it.kind === 'node') {
    let ty = top + 28 * k;
    if (it.shape === 'iso') {
      const a = it.cube, h = a * .5, cx = x, cy = top + a * .55, up = Math.sin(t * 1.3 + it.n) * 4 * U;
      const P = (...p) => p.map(([u, v]) => `${cx + u},${cy + v + up}`).join(' ');
      g += `<ellipse cx="${cx}" cy="${cy + a * 1.12}" rx="${a * .8}" ry="${a * .28}" fill="#000" opacity=".25"/>`;
      g += `<polygon points="${P([0, -h], [a * .87, 0], [0, h], [-a * .87, 0])}" fill="${mix(c, '#ffffff', .25 + s.glow * .3)}"/><polygon points="${P([-a * .87, 0], [0, h], [0, h + a * .75], [-a * .87, a * .75])}" fill="${mix(c, C.dark, .25)}"/><polygon points="${P([a * .87, 0], [0, h], [0, h + a * .75], [a * .87, a * .75])}" fill="${mix(c, C.dark, .5)}"/>`;
      if (it.icon) g += `<g transform="translate(${cx} ${cy + up}) scale(1 .58) rotate(45)">${icon(it.icon, 0, 0, a * .72, C.dark, 2)}</g>`;
      ty = top + a * 1.9 + 8 * k;
    } else {
      const r = it.shape === 'pill' ? it.h / 2 : it.shape === 'circle' ? it.w / 2 : 22 * k;
      if (s.glow) g += `<rect x="${l - 12 * U * s.glow}" y="${top - 12 * U * s.glow}" width="${it.w + 24 * U * s.glow}" height="${it.h + 24 * U * s.glow}" rx="${r + 12 * U}" fill="${c}" opacity="${.22 * s.glow}"/>`;
      g += `<rect x="${l}" y="${top + 8 * U}" width="${it.w}" height="${it.h}" rx="${r}" fill="#000" opacity=".22"/><rect x="${l}" y="${top}" width="${it.w}" height="${it.h}" rx="${r}" fill="${face}" stroke="${edge}" stroke-width="${sw}"/>`;
      const inner = it.labels[Math.min(s.li, it.labels.length - 1)].length * it.fs * 1.2 + it.subs.length * it.subfs * 1.3 + (it.ic ? it.ic + 14 * k : 0);
      ty = y - inner / 2;
      if (it.ic) { g += icon(it.icon, x, ty + it.ic / 2, it.ic, edge, 1.7); ty += it.ic + 14 * k; }
    }
    const rows = it.labels[s.li] ?? [];
    if (s.li && s.lk < 1) it.labels[s.li - 1].forEach((r, i) => g += text(r, x, ty + (i + .6) * it.fs * 1.2 - 14 * U * s.lk, it.fs, C.text, { bold: 700, op: 1 - s.lk }));
    rows.forEach((r, i) => g += text(r, x, ty + (i + .6) * it.fs * 1.2 + (s.li ? 14 * U * (1 - s.lk) : 0), it.fs, C.text, { bold: 700, op: s.li ? s.lk : 1 }));
    ty += rows.length * it.fs * 1.2;
    it.subs.forEach((r, i) => g += text(r, x, ty + (i + .6) * it.subfs * 1.3, it.subfs, C.muted, { bold: 500 }));
  } else if (it.kind === 'text') { // words come one after the other
    const a = acts('show', it.id)[0]?.t ?? .1, words = it.rows.join(' ').split(' ').length, gap = Math.min(.12, 1.2 / words); let n = 0;
    it.rows.forEach((r, i) => {
      let wx = it.align === 'left' ? l : x - width(r, it.fs, 800) / 2;
      for (const w of r.split(' ')) {
        const q = out((t - a - n++ * gap) / .5), hot = (it.accent ?? []).includes(w.replace(/[^\p{L}\p{N}-]/gu, ''));
        g += text(w, wx, top + (i + .55) * it.fs * 1.2 + (1 - q) * it.fs * .35, it.fs, hot ? c : C.text, { bold: 800, anchor: 'start', op: q }); wx += width(w + ' ', it.fs, 800);
      }
    });
  } else if (it.kind === 'number') {
    const a = acts('count', it.id), from = it.from ?? 0; let v = a.length ? from : it.to;
    for (const q of a) if (t >= q.t) v = lerp(from, it.to, out((t - q.t) / q.d));
    g += text((it.prefix ?? '') + fmt(v, it) + (it.suffix ?? ''), x, top + it.fs * .52, it.fs, c, { bold: 800, more: 'style="font-variant-numeric:tabular-nums"' });
    if (it.label) g += text(it.label, x, top + it.h - 24 * k, 36 * k, C.muted);
  } else if (it.kind === 'bars' || it.kind === 'line') {
    const a = acts('grow', it.id), fs = Math.max(26 * U, 30 * k), base = top + it.h - fs * 1.7, room = it.h - fs * 3.6, max = Math.max(...it.data.map(d => d[1])), n = it.data.length;
    const grow = i => a.length ? out((t - a[0].t - i * .12) / a[0].d) : 1;
    const val = v => (it.prefix ?? '') + fmt(v, it) + (it.suffix ?? '');
    g += `<path d="M${l} ${base}H${l + it.w}" stroke="${C.muted}" stroke-width="${2 * U}" opacity=".6"/>`;
    if (it.kind === 'bars') it.data.forEach(([name, v], i) => {
      const cw = it.w / n, bw = Math.min(cw * .6, 190 * k), q = grow(i), h = room * v / max * q, cx = l + cw * (i + .5), hot = it.highlight === undefined || it.highlight === i;
      g += `<path d="M${cx - bw / 2} ${base}v${-Math.max(0, h - 8 * U)}q0 ${-8 * U} ${8 * U} ${-8 * U}h${bw - 16 * U}q${8 * U} 0 ${8 * U} ${8 * U}v${Math.max(0, h - 8 * U)}z" fill="${hot ? c : mix(C.bg, C.muted, .45)}" opacity="${q > .02 ? 1 : 0}"/>` + text(val(v * q), cx, base - h - fs * .8, fs * 1.1, C.text, { bold: 700, op: clamp(q * 3) }) + text(name, cx, base + fs, fs, C.muted);
    }); else {
      const q = a.length ? ease((t - a[0].t) / a[0].d) : 1, X = i => l + it.w * (.04 + .92 * i / (n - 1)), Y = v => base - room * v / max, last = q * (n - 1), i0 = Math.min(n - 2, Math.floor(last)), f = last - i0;
      const hx = lerp(X(i0), X(i0 + 1), f), hy = lerp(Y(it.data[i0][1]), Y(it.data[i0 + 1][1]), f), pts = it.data.slice(0, i0 + 1).map((d, i) => `${X(i)} ${Y(d[1])}`).concat(`${hx} ${hy}`);
      g += `<path d="M${X(0)} ${base}L${pts.join('L')}L${hx} ${base}z" fill="${c}" opacity=".14"/><path d="M${pts.join('L')}" fill="none" stroke="${c}" stroke-width="${6 * U}" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${hx}" cy="${hy}" r="${11 * U}" fill="${c}"/>`;
      g += text(val(lerp(it.data[i0][1], it.data[i0 + 1][1], f)), clamp(hx, l + 60 * k, l + it.w - 60 * k), hy - fs * 1.3, fs * 1.2, C.text, { bold: 700 }); it.data.forEach((d, i) => { if (n < 9 || i % 2 === 0) g += text(d[0], X(i), base + fs, fs, C.muted); });
    }
  } else if (it.kind === 'timeline') {
    const n = it.rows.length, wide = D.W >= D.H, fs = Math.max(28 * U, 40 * k), pos = i => wide ? [l + it.w * (i + .5) / n, y] : [l + 30 * k, top + (i + .5) * it.h / n], [ax, ay] = pos(0), [bx, by] = pos(n - 1), q = clamp((Math.min(s.step, n) - 1) / Math.max(1, n - 1));
    g += `<path d="M${ax} ${ay}L${bx} ${by}" stroke="${C.muted}" opacity=".35" stroke-width="${4 * U}"/><path d="M${ax} ${ay}L${lerp(ax, bx, q)} ${lerp(ay, by, q)}" stroke="${c}" stroke-width="${6 * U}"/>`;
    it.rows.forEach(([a, b], i) => { const [px, py] = pos(i), o = clamp(s.step - i), now = Math.ceil(Math.min(s.step, n)) - 1 === i;
      g += `<circle cx="${px}" cy="${py}" r="${(10 + 8 * o + (now ? 4 : 0)) * U}" fill="${o > .5 ? c : C.bg}" stroke="${c}" stroke-width="${3 * U}"/>`;
      if (wide) { g += text(a, px, py - 74 * k, fs * 1.25, c, { bold: 800, op: o }); wrap(b, fs * .9, it.w / n * .92, 600).forEach((r, j) => g += text(r, px, py + 70 * k + j * fs * 1.15, fs * .9, C.text, { op: o })); }
      else g += text(a, px + 50 * k, py - fs * .6, fs * 1.15, c, { bold: 800, op: o, anchor: 'start' }) + text(b, px + 50 * k, py + fs * .7, fs * .95, C.text, { op: o, anchor: 'start' }); });
  } else if (it.kind === 'list') {
    it.rows.forEach((r, i) => { const o = clamp(s.step - i), ry = top + 10 * k + (i + .5) * it.fs * 1.75, b = 20 * k;
      g += `<circle cx="${l + b}" cy="${ry}" r="${b * (.7 + .3 * o)}" fill="${o > .5 ? c : 'none'}" stroke="${c}" stroke-width="${3 * U}"/>` + (o > .5 ? icon('check', l + b, ry, b * 1.3, C.dark, 3.5) : '') + text(r, l + 62 * k, ry, it.fs, C.text, { anchor: 'start', op: .35 + .65 * o }); });
  } else if (it.kind === 'panel') { // a sketch of a screen or code; for the real product use a recording
    g += `<rect x="${l}" y="${top}" width="${it.w}" height="${it.h}" rx="${16 * k}" fill="${mix(C.dark, '#000000', .35)}" stroke="${mix(C.bg, C.muted, .4)}" stroke-width="${2 * U}"/>`;
    [0, 1, 2].forEach(i => g += `<circle cx="${l + (28 + 24 * i) * k}" cy="${top + 30 * k}" r="${7 * k}" fill="${mix(C.bg, C.muted, .5)}"/>`);
    if (it.label) g += text(it.label, x + 30 * k, top + 30 * k, 26 * k, C.muted, { bold: 700 });
    const a = acts('step', it.id);
    it.rows.forEach((r, i) => { const b = a[i]?.t ?? (a.length ? Infinity : 0), n = Math.floor(clamp((t - b) * 45 / r.length) * r.length); if (n) g += text(r.slice(0, n) + (n < r.length ? '▌' : ''), l + 40 * k, top + 74 * k + (i + .5) * it.fs * 1.75, it.fs, i === 0 ? c : C.text, { bold: 500, mono: 1, anchor: 'start', more: 'xml:space="preserve"' }); });
  } else if (it.kind === 'image') { // slow camera over the picture
    const m = it.move ?? 'in', q = t / D.length, z = m === 'in' ? 1 + .12 * q : m === 'out' ? 1.12 - .12 * q : 1.12, ox = (m === 'left' ? .5 - q : m === 'right' ? q - .5 : 0) * it.w * .1, X = it.full ? D.W / 2 : x, Y = it.full ? D.H / 2 : y, L = X - it.w / 2, T = Y - it.h / 2;
    g += `<clipPath id="k-${it.id}"><rect x="${L}" y="${T}" width="${it.w}" height="${it.h}" rx="${it.full ? 0 : 18 * U}"/></clipPath><g clip-path="url(#k-${it.id})"><image href="${D.images[it.id].src}" x="${L}" y="${T}" width="${it.w}" height="${it.h}" preserveAspectRatio="xMidYMid slice" transform="translate(${X + ox} ${Y}) scale(${z}) translate(${-X} ${-Y})"/>${it.shade ? `<rect x="${L}" y="${T}" width="${it.w}" height="${it.h}" fill="${C.dark}" opacity="${it.shade}"/>` : ''}</g>`;
  } else if (it.kind === 'character') {
    const between = (verb, table, first) => { let v = table[first], name = first; for (const a of acts(verb, it.id)) if (t >= a.t) { const n = table[a.as], q = ease((t - a.t) / a.d); v = v.map((o, i) => lerp(o, n[i], q)); name = a.as; } return [v, name]; };
    const [f, fname] = between('feel', FACES, it.face ?? 'neutral'), [ps, poseName] = between('pose', POSES, it.pose ?? 'idle'), pose = [...ps];
    if (poseName === 'wave') pose[3] += Math.sin(t * 9) * 16;
    let talk = 0; for (const m of D.mouth[it.cast] ?? []) { const i = (t - m.start) * 30; if (i >= 0 && i < m.open.length - 1) talk = lerp(m.open[Math.floor(i)], m.open[Math.ceil(i)], i % 1); }
    let walk = 0, dir = 0; for (const a of acts('move', it.id)) if (t > a.t && t < a.t + a.d) { walk = Math.min(1, (t - a.t) * 6, (a.t + a.d - t) * 6); dir = place(a.at)[0] < x ? -1 : 1; }
    let heat = 0; for (const a of acts('feel', it.id)) if (t >= a.t) heat = lerp(heat, a.as === 'furious' ? 1 : a.as === 'angry' ? .3 : 0, ease((t - a.t) / a.d)); if (!acts('feel', it.id).some(a => t >= a.t) && it.face === 'furious') heat = 1;
    const turn = acts('pose', it.id).filter(a => t >= a.t && a.flip !== undefined).pop(), flip = (walk ? dir : (turn ? turn.flip : it.flip) ? -1 : 1), z = it.tall / 420, held = acts('hold', it.id).filter(a => t >= a.t).pop();
    g += `<g transform="${it.lie ? `translate(${x + it.w * .48 * flip} ${y + it.h * .1}) scale(${z * flip} ${z}) rotate(-90)` : `translate(${x} ${top + it.h * .985}) scale(${z * flip} ${z})`}">${person('c-' + it.id, it.look, it.art, { face: f, pose, poseName, talk, t, walk, lie: it.lie, asleep: fname === 'sleep', prop: held ? held.as : it.prop, heat, n: it.n })}</g>`;
    if (it.name) { const nf = 30 * U, nw = width(it.name, nf, 700) + 34 * U; g += `<rect x="${x - nw / 2}" y="${top + it.h - nf * .4}" width="${nw}" height="${nf * 1.6}" rx="${8 * U}" fill="${C.accent}"/>` + text(it.name, x, top + it.h + nf * .4, nf, C.dark, { bold: 700 }); }
  } else if (it.kind === 'backdrop') {
    g += backdrop(it.place, D.W, D.H, it.color ?? C.bg, C.accent, t);
  } else if (it.kind === 'burst') { // comic "BOOM"
    const n = 14, pts = [...Array(n * 2)].map((_, i) => { const a = i / n * Math.PI, q = i % 2 ? .74 : 1 + .1 * rand(i + it.n); return `${x + Math.cos(a) * it.w / 2 * q},${y + Math.sin(a) * it.h / 2 * q}`; }).join(' ');
    g += `<g transform="rotate(${-5 + Math.sin(t * 40) * 3 * clamp(1 - (t - (acts('show', it.id)[0]?.t ?? 0)) * 1.5)} ${x} ${y})"><polygon points="${pts}" fill="${it.color ?? '#ffd21f'}" stroke="#111" stroke-width="${7 * U}" stroke-linejoin="round"/>${text(it.text, x, y, it.fs, it.ink ?? '#d4142a', { bold: 900, more: `stroke="#111" stroke-width="${3 * U}" paint-order="stroke"` })}</g>`;
  } else if (it.kind === 'particles') { // disorder <-> order
    const n = it.count ?? 90, cols = Math.ceil(Math.sqrt(n * it.w / it.h)), rows = Math.ceil(n / cols); let q = acts('scatter', it.id).length && !acts('gather', it.id).length ? 1 : 0;
    for (const a of D.actions) if (t >= a.t && a.target !== undefined && list(a.target).includes(it.id)) { if (a.do === 'gather') q = lerp(q, 1, ease((t - a.t) / a.d)); if (a.do === 'scatter') q = lerp(q, 0, ease((t - a.t) / a.d)); }
    for (let i = 0; i < n; i++) { const w = .6 + rand(i + 9), fx = l + it.w * rand(i + 1) + Math.sin(t * w + i) * 26 * U, fy = top + it.h * rand(i + 500) + Math.cos(t * w * .8 + i * 2) * 26 * U, gx = l + it.w * ((i % cols) + .5) / cols, gy = top + it.h * (Math.floor(i / cols) + .5) / rows;
      g += `<circle cx="${lerp(fx, gx, q)}" cy="${lerp(fy, gy, q)}" r="${(4 + 4 * rand(i + 77)) * k * lerp(1, 1.15, q)}" fill="${i % 4 ? c : C.text}" opacity="${lerp(.35 + .5 * rand(i + 40), .95, q)}"/>`; }
  }
  if (s.think) for (let i = 0; i < 8; i++) { const a = t * 3.2 + i * Math.PI / 4, rx = it.w / 2 + 26 * U, ry = it.h / 2 + 26 * U; g += `<circle cx="${x + Math.cos(a) * rx}" cy="${y + Math.sin(a) * ry}" r="${(4 + i * .8) * U}" fill="${c}" opacity="${s.think * (.2 + i * .1)}"/>`; }
  if (s.badge) { const r = 26 * U * s.badge.k; g += `<circle cx="${l + it.w}" cy="${top}" r="${r}" fill="${s.badge.ok ? '#2fbf71' : '#e5484d'}"/>` + (s.badge.ok ? icon('check', l + it.w, top, r * 1.2, '#fff', 3.500) : `<path d="M${l + it.w - r * .35} ${top - r * .35}l${r * .7} ${r * .7}m0 ${-r * .7}l${-r * .7} ${r * .7}" stroke="#fff" stroke-width="${4 * U}" stroke-linecap="round"/>`); }
  const z = it.kind === 'node' || it.kind === 'character' ? .6 + .4 * s.pop : it.kind === 'burst' ? .1 + .9 * s.pop : 1;
  return `<g opacity="${s.p * (1 - .72 * s.dim)}" transform="translate(${x} ${y}) scale(${z}) translate(${-x} ${-y})">${g}</g>`;
}

// Edge from border to border, as a curve: [start, control, end]
function route(a, sa, b, sb, bend) {
  const mx = (sa.x + sb.x) / 2, my = (sa.y + sb.y) / 2, dx = sb.x - sa.x, dy = sb.y - sa.y, q = [mx - dy * bend, my + dx * bend];
  const cut = (it, s) => { const vx = q[0] - s.x, vy = q[1] - s.y, gap = 12 * U, m = Math.min((it.w / 2 + gap) / Math.max(1e-6, Math.abs(vx)), (it.h / 2 + gap) / Math.max(1e-6, Math.abs(vy))), r = it.shape === 'circle' ? (it.w / 2 + gap) / Math.hypot(vx, vy) : m; return [s.x + vx * r, s.y + vy * r]; };
  return [cut(a, sa), q, cut(b, sb)];
}
const on = ([a, q, b], k) => [0, 1].map(i => (1 - k) ** 2 * a[i] + 2 * k * (1 - k) * q[i] + k * k * b[i]);
const bendOf = e => e.bend ?? (edges.some(o => o.from === e.to && o.to === e.from) ? .16 : 0);

function drawEdge(e, st, t) {
  const a = items[e.from], b = items[e.to], sa = st[e.from], sb = st[e.to], c = e.color ?? mix(C.bg, C.muted, .75), con = D.actions.filter(x => x.do === 'connect' && x.from === e.from && x.to === e.to);
  const q = con.length ? Math.max(...con.map(x => ease((t - x.t) / x.d))) : 1, vis = Math.min(sa.p, sb.p) * (1 - .72 * Math.max(sa.dim, sb.dim));
  if (q <= 0 || vis <= 0) return '';
  const r = route(a, sa, b, sb, bendOf(e)), n = 30, pts = []; for (let i = 0; i <= n; i++) pts.push(on(r, i / n * q));
  const [ex, ey] = pts[n], [px, py] = pts[n - 1], an = Math.atan2(ey - py, ex - px), h = 17 * U, m = on(r, .5);
  let g = `<path d="M${pts.map(p => p.join(' ')).join('L')}" fill="none" stroke="${c}" stroke-width="${4 * U}" ${e.dashed ? `stroke-dasharray="${12 * U} ${10 * U}"` : ''} stroke-linecap="round"/><path d="M${ex} ${ey}L${ex - h * Math.cos(an - .5)} ${ey - h * Math.sin(an - .5)}M${ex} ${ey}L${ex - h * Math.cos(an + .5)} ${ey - h * Math.sin(an + .5)}" stroke="${c}" stroke-width="${4 * U}" stroke-linecap="round"/>`;
  if (e.label && q > .6) { const f = 27 * U, w = width(e.label, f) + 22 * U; g += `<g opacity="${(q - .6) / .4}"><rect x="${m[0] - w / 2}" y="${m[1] - f * .75}" width="${w}" height="${f * 1.5}" rx="${f * .4}" fill="${C.bg}"/>${text(e.label, m[0], m[1], f, C.muted)}</g>`; }
  return `<g opacity="${vis}">${g}</g>`;
}
function drawSend(x, st, t) {
  const k = (t - x.t) / x.d; if (k < 0 || k > 1.05) return '';
  const e = edges.find(e => e.from === x.from && e.to === x.to), r = route(items[x.from], st[x.from], items[x.to], st[x.to], e ? bendOf(e) : 0), [px, py] = on(r, ease(k)), c = x.color ?? C.accent, op = clamp(Math.min(k * 8, (1.05 - k) * 10)); let g = '';
  for (let i = 1; i < 7; i++) { const [a, b] = on(r, ease(k - i * .035)); g += `<circle cx="${a}" cy="${b}" r="${(13 - i * 1.6) * U}" fill="${c}" opacity="${.35 - i * .05}"/>`; }
  if (x.label) { const f = 29 * U, w = width(x.label, f, 700) + 40 * U; g += `<rect x="${px - w / 2}" y="${py - f}" width="${w}" height="${f * 2}" rx="${f}" fill="${c}"/>` + text(x.label, px, py, f, C.dark, { bold: 700 }); } else g += `<circle cx="${px}" cy="${py}" r="${15 * U}" fill="${c}"/>`;
  return `<g opacity="${op}">${g}</g>`;
}

// Speech bubble beside the head, kept inside the stage
function drawSay(a, st, t) {
  const k = Math.min(spring((t - a.t) / .5), (a.t + a.d - t) * 6); if (k <= 0 || t < a.t || !a.label) return '';
  const it = items[list(a.target)[0]], s = st[it.id], f = 36 * U, rows = wrap(a.label, f, 380 * U, 700), w = Math.max(...rows.map(r => width(r, f, 700))) + 56 * U, h = rows.length * f * 1.25 + 40 * U, side = s.x < D.W / 2 ? 1 : -1, hx = s.x + side * it.h * .16, hy = s.y - it.h * .3;
  const x = clamp(hx + side * (w / 2 + 40 * U), S[0] + w / 2, S[0] + S[2] - w / 2), y = clamp(hy - h * .75, S[1] + h / 2, S[1] + S[3] - h / 2);
  return `<g transform="translate(${hx} ${hy}) scale(${clamp(k)}) translate(${-hx} ${-hy})"><path d="M${x - side * w * .3} ${y + h * .3}L${hx} ${hy}L${x - side * w * .12} ${y + h * .4}z" fill="#fff" stroke="#111" stroke-width="${5 * U}" stroke-linejoin="round"/><rect x="${x - w / 2}" y="${y - h / 2}" width="${w}" height="${h}" rx="${26 * U}" fill="#fff" stroke="#111" stroke-width="${5 * U}"/><path d="M${x - side * w * .29} ${y + h * .28}L${hx - side * 6 * U} ${hy - 6 * U}L${x - side * w * .13} ${y + h * .36}z" fill="#fff"/>${rows.map((r, i) => text(r, x, y + (i - (rows.length - 1) / 2) * f * 1.25, f, '#111', { bold: 700 })).join('')}</g>`;
}

function camera(st, t) {
  let v = [D.W / 2, D.H / 2, 1];
  for (const a of D.actions) {
    if (t < a.t) break;
    if (a.do !== 'focus' && a.do !== 'wide') continue;
    let g = [D.W / 2, D.H / 2, 1];
    if (a.do === 'focus') {
      const b = list(a.target).map(i => { const r = box(items[i], st[i]); return items[i].kind === 'character' ? [r[0], r[1], r[2], r[1] + items[i].h * .62] : r; }), // a person: face and hands
         x0 = Math.min(...b.map(r => r[0])), y0 = Math.min(...b.map(r => r[1])), x1 = Math.max(...b.map(r => r[2])), y1 = Math.max(...b.map(r => r[3]));
      const z = clamp(Math.min(S[2] * .72 / (x1 - x0), S[3] * .72 / (y1 - y0)), 1, a.zoom ?? 1.5); // the stage, not the frame: captions stay free
      g = [(x0 + x1) / 2, (y0 + y1) / 2 + (D.H / 2 - S[1] - S[3] / 2) / z, z];
    }
    const k = ease((t - a.t) / a.d); v = v.map((o, i) => lerp(o, g[i], k));
  }
  for (const a of acts('shake')) if (t >= a.t && t < a.t + a.d) { const q = (1 - (t - a.t) / a.d) * 16 * U; v[0] += Math.sin(t * 71) * q; v[1] += Math.cos(t * 83) * q; v[2] = Math.max(v[2], 1.03); }
  return v;
}
const box = (it, s) => [s.x - it.w / 2, s.y - it.h / 2, s.x + it.w / 2, s.y + it.h / 2];

function draw(t) {
  const st = Object.fromEntries(D.items.map(i => [i.id, state(i, t)])), [cx, cy, z] = camera(st, t), back = D.items.filter(i => i.full), front = D.items.filter(i => !i.full);
  let g = `<defs><radialGradient id="bg" cx="50%" cy="42%" r="75%"><stop offset="0" stop-color="${mix(C.bg, '#ffffff', .05)}"/><stop offset="1" stop-color="${C.dark}"/></radialGradient><pattern id="dots" width="${54 * U}" height="${54 * U}" patternUnits="userSpaceOnUse" patternTransform="translate(${(t * 5 - cx * .15) * U} ${(t * 3 - cy * .15) * U})"><circle cx="3" cy="3" r="${1.6 * U}" fill="${C.muted}" opacity=".16"/></pattern></defs><rect width="${D.W}" height="${D.H}" fill="url(#bg)"/><rect width="${D.W}" height="${D.H}" fill="url(#dots)"/>`;
  const bz = 1 + (z - 1) * .7, far = (c, size) => clamp(lerp(size / 2, c, .7), size / 2 / bz, size - size / 2 / bz); // slower than the front, and always fills the frame
  g += `<g transform="translate(${D.W / 2} ${D.H / 2}) scale(${bz}) translate(${-far(cx, D.W)} ${-far(cy, D.H)})">${back.map(i => drawItem(i, { ...st[i.id], dim: st[i.id].dim * .35 }, t)).join('')}</g>`;
  g += `<g transform="translate(${D.W / 2} ${D.H / 2}) scale(${z}) translate(${-cx} ${-cy})">` + edges.map(e => drawEdge(e, st, t)).join('') + front.map(i => drawItem(i, st[i.id], t)).join('') + D.actions.filter(a => a.do === 'send').map(a => drawSend(a, st, t)).join('') + acts('say').map(a => drawSay(a, st, t)).join('') + '</g>';
  if (D.title) { const f = 40 * U, p = ease((t - .1) / .5) * clamp(2.2 - z * 1.2 + .2); g += `<g opacity="${p}"><rect x="${S[0]}" y="${D.titleY - f * .55}" width="${8 * U}" height="${f * 1.1}" fill="${C.accent}"/>${text(D.title, S[0] + 26 * U, D.titleY, f, C.text, { anchor: 'start', bold: 700 })}</g>`; }
  svg.innerHTML = g;
}

// Mistakes a viewer would see: things on top of each other, outside the picture, or a line through a third thing.
function check() {
  const bad = new Set(), times = [...new Set([D.length - .4, ...D.actions.map(a => a.t + a.d + .05)])].filter(t => t < D.length);
  for (const t of times) {
    const on2 = D.items.filter(i => !i.full && i.kind !== 'particles' && !i.over).map(i => [i, state(i, t)]).filter(([, s]) => s.p > .5);
    on2.forEach(([a, s], n) => {
      const r = box(a, s), slack = 6 * U;
      const away = s.x < 0 || s.x > D.W || s.y < 0 || s.y > D.H; // waiting outside on purpose
      if (!away && (r[0] < S[0] - slack || r[1] < S[1] - slack || r[2] > S[0] + S[2] + slack || r[3] > S[1] + S[3] + slack)) bad.add(`"${a.id}" goes ${Math.round(Math.max(S[0] - r[0], S[1] - r[1], r[2] - S[0] - S[2], r[3] - S[1] - S[3]))} px out of the stage: move it or make it smaller`);
      for (const [b, sb] of on2.slice(n + 1)) { const q = box(b, sb), w = Math.min(r[2], q[2]) - Math.max(r[0], q[0]), h = Math.min(r[3], q[3]) - Math.max(r[1], q[1]); if (w > 4 && h > 4) bad.add(`"${a.id}" and "${b.id}" overlap (${Math.round(w)} x ${Math.round(h)} px)`); }
    });
    const st = Object.fromEntries(D.items.map(i => [i.id, state(i, t)]));
    for (const e of edges) if (st[e.from].p > .5 && st[e.to].p > .5) for (const [o, s] of on2) if (o.id !== e.from && o.id !== e.to) { const r = box(o, s), c = route(items[e.from], st[e.from], items[e.to], st[e.to], bendOf(e)); for (let k = .05; k < 1; k += .05) { const [x, y] = on(c, k); if (x > r[0] && x < r[2] && y > r[1] && y < r[3]) { bad.add(`the line ${e.from} to ${e.to} runs through "${o.id}": move it or set "bend"`); break; } } }
  }
  return [...bad];
}

window.setup = async data => {
  D = data; U = Math.min(D.W, D.H) / 1080; S = D.stage; C = D.style; edges = D.edges ?? [];
  D.items.forEach((i, n) => { i.kind ??= 'node'; i.n = n; }); items = Object.fromEntries(D.items.map(i => [i.id, i]));
  await document.fonts.ready; D.items.forEach(measure);
  svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', D.W); svg.setAttribute('height', D.H); svg.style.display = 'block'; document.body.append(svg);
  await Promise.all(Object.values(D.images).map(m => { const i = new Image(); i.src = m.src; return i.decode(); }));
  return check();
};
window.seek = draw;
