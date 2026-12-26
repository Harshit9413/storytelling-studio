// A cartoon person drawn from one stored "look" (cast in the settings file), so the same person comes back in every scene.
// Units: 400 high, feet at (0, 0), up is minus. Used by motion.js; everything depends only on the numbers given.
const FACES = { // brow height, brow angle (+ is angry), eyes open, look x, mouth curve, mouth open, mouth width
  neutral: [0, 0, 1, 0, .25, 0, 1], happy: [3, -.1, .95, 0, 1, .12, 1.15], laugh: [6, -.15, .12, 0, 1, .85, 1.25], angry: [-5, .5, .8, 0, -.7, .1, 1], furious: [-7, .7, 1.1, 0, -.9, .75, 1.25],
  surprised: [13, -.1, 1.35, 0, 0, .8, .6], confused: [4, .22, .9, .5, -.3, 0, .7], smug: [2, .12, .55, .5, .7, 0, .85], sad: [5, -.45, .75, 0, -.8, 0, .85], worried: [8, -.4, 1.15, -.3, -.4, .15, .9], sleep: [3, -.1, 0, 0, .2, .12, .5] };
const POSES = { // upper arm and forearm, left then right; degrees from hanging down, + is outward; then lean
  idle: [14, 6, 14, 6, 0], point: [14, 6, 84, 92, 3], crossed: [8, -106, 16, -84, -1], shrug: [34, 128, 34, 128, 0], hips: [52, -48, 52, -48, 0], wave: [14, 6, 128, 172, 2],
  phone: [14, 6, 120, -160, 2], think: [24, -98, 88, -112, 2], cheer: [118, 165, 118, 165, 0], facepalm: [14, 6, 148, -125, 5], present: [14, 6, 62, 112, 2], stop: [70, 176, 14, 6, -3] };
const HAIR = ['short', 'side-part', 'curly', 'spiky', 'long', 'bun', 'ponytail', 'bald', 'turban', 'cap', 'scarf'], BEARD = ['none', 'stubble', 'moustache', 'goatee', 'beard'],
  GLASSES = ['none', 'round', 'square', 'sun'], OUTFIT = ['tshirt', 'shirt', 'suit', 'hoodie', 'kurta', 'dress'], ART = ['cartoon', 'comic', 'anime', 'soft'];

function person(id, look, art, s) { // s: {face, pose: numbers, talk 0..1, t, walk 0..1, flip, prop, heat, n}
  const { t } = s, line = art === 'comic' ? '#111111' : mix(look.outfit?.color ?? '#334155', '#000000', .72), lw = art === 'comic' ? 5.5 : art === 'soft' ? 0 : 3.2;
  const skin = look.skin ?? '#c68b5f', dark = mix(skin, '#5a2a1a', .28), hc = look.hair?.color ?? '#1f1a17', hs = look.hair?.style ?? 'short', oc = look.outfit?.color ?? '#3b82f6', ac = look.outfit?.accent ?? '#ffffff', kind = look.outfit?.kind ?? 'tshirt', legs = look.outfit?.legs ?? '#27303f';
  const wide = { slim: .86, medium: 1, broad: 1.18 }[look.build ?? 'medium'], fw = { round: 1.04, oval: .94, square: 1 }[look.face ?? 'oval'], breathe = Math.sin(t * 2 + s.n) * 1.5;
  const [bh, ba, eo, lx, mc, mo, mw] = s.face, [l1, l2, r1, r2, lean] = s.pose, P = (d, fill, w = lw, more = '') => `<path d="${d}" fill="${fill}" stroke="${line}" stroke-width="${lw ? w : 0}" stroke-linejoin="round" stroke-linecap="round" ${more}/>`;
  const fillOf = (c, name) => art === 'soft' ? `url(#${id}-${name})` : c, grad = (name, c) => art === 'soft' ? `<radialGradient id="${id}-${name}" cx="35%" cy="28%" r="85%"><stop offset="0" stop-color="${mix(c, '#ffffff', .32)}"/><stop offset=".55" stop-color="${c}"/><stop offset="1" stop-color="${mix(c, '#000000', .42)}"/></radialGradient>` : '';
  let g = `<defs>${grad('skin', skin)}${grad('cloth', oc)}${grad('hair', hc)}${grad('legs', legs)}<pattern id="${id}-ht" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><circle cx="3" cy="3" r="2.1" fill="#000" opacity=".28"/></pattern></defs>${s.lie ? '' : `<ellipse cx="0" cy="2" rx="${70 * wide}" ry="10" fill="#000" opacity=".28"/>`}`;
  // legs
  const sw = Math.sin(t * 11) * s.walk;
  if (kind !== 'dress') for (const d of [-1, 1]) { const fx = d * 24 * wide + d * sw * 26, fy = -Math.max(0, d * Math.cos(t * 11)) * 12 * s.walk; g += `<path d="M${d * 20 * wide} -128L${fx} ${fy - 14}" stroke="${line}" stroke-width="${32 + lw * 2}" stroke-linecap="round"/><path d="M${d * 20 * wide} -128L${fx} ${fy - 14}" stroke="${legs}" stroke-width="32" stroke-linecap="round"/>` + P(`M${fx - 17} ${fy}q0 -18 17 -18q${20} 0 ${22} 18z`, '#1c1c22'); }
  else for (const d of [-1, 1]) g += `<path d="M${d * 18} -90L${d * 20 + d * sw * 16} -12" stroke="${skin}" stroke-width="20" stroke-linecap="round"/>` + P(`M${d * 20 + d * sw * 16 - 15} 0q0 -15 15 -15q18 0 19 15z`, oc);
  g += `<g transform="rotate(${lean} 0 -120) translate(0 ${breathe * .6 - Math.abs(sw) * 5})">`;
  const w = 50 * wide, sh = -236, arm = (side, a, b) => {
    const R = Math.PI / 180, sx = side * (w - 5), sy = sh + 16, ex = sx + side * Math.sin(a * R) * 54, ey = sy + Math.cos(a * R) * 54, F = b < -20 ? 66 : 52, hx = ex + side * Math.sin(b * R) * F, hy = ey + Math.cos(b * R) * F, short = kind === 'tshirt' || kind === 'dress';
    let q = `<path d="M${sx} ${sy}L${ex} ${ey}L${hx} ${hy}" fill="none" stroke="${line}" stroke-width="${27 + lw * 2}" stroke-linejoin="round" stroke-linecap="round"/><path d="M${ex} ${ey}L${hx} ${hy}" stroke="${short ? skin : oc}" stroke-width="27" stroke-linecap="round"/><path d="M${sx} ${sy}L${ex} ${ey}" stroke="${oc}" stroke-width="27" stroke-linecap="round"/>`;
    q += `<circle cx="${hx}" cy="${hy}" r="17" fill="${skin}" stroke="${line}" stroke-width="${lw}"/>`;
    if (s.poseName === 'point' && side > 0) q += P(`M${hx + 8} ${hy - 7}h26q7 0 7 6q0 6 -7 6h-26z`, skin);
    if ((s.poseName === 'phone' || s.prop === 'phone') && side > 0) q += `<rect x="${hx - 9}" y="${hy - 26}" width="16" height="40" rx="4" fill="#15151b" stroke="${line}" stroke-width="2"/>`;
    if (s.prop === 'coffee' && side < 0) q += P(`M${hx - 13} ${hy - 24}h26l-4 34h-18z`, '#ffffff') + `<rect x="${hx - 14}" y="${hy - 28}" width="28" height="7" rx="3" fill="#6b3e1f"/>`;
    if (s.prop === 'chai' && side < 0) q += P(`M${hx - 11} ${hy - 26}h22l-4 32h-14z`, '#c98544') + `<path d="M${hx - 10} ${hy - 18}h20" stroke="#f6e3c5" stroke-width="3"/>` + [0, 1].map(i => `<path d="M${hx - 5 + i * 10} ${hy - 34 - (t * 14 + i * 9) % 18}q5 -6 0 -12" fill="none" stroke="#fff" stroke-width="3" opacity="${.7 - ((t * 14 + i * 9) % 18) / 26}"/>`).join('');
    if (s.prop === 'briefcase' && side < 0) q += P(`M${hx - 34} ${hy + 14}h68v46h-68zM${hx - 12} ${hy + 14}v-10h24v10`, '#7a4a21');
    return q;
  };
  const inFront = b => b < -20; // forearm across the body
  if (['long', 'ponytail', 'scarf'].includes(hs)) g += hs === 'long' ? P(`M${-74 * fw} -330Q${-88 * fw} -230 ${-62} -196H62Q${88 * fw} -230 ${74 * fw} -330z`, fillOf(hc, 'hair')) : hs === 'ponytail' ? P(`M40 -368Q120 -350 ${96 + Math.sin(t * 2) * 5} -240Q78 -262 62 -330z`, fillOf(hc, 'hair')) : P(`M${-80 * fw} -330Q-92 -225 -58 -205H58Q92 -225 ${80 * fw} -330z`, hc);
  if (!inFront(l2)) g += arm(-1, l1, l2); if (!inFront(r2)) g += arm(1, r1, r2);
  // body
  const hem = kind === 'kurta' ? -70 : kind === 'dress' ? -62 : -116, flare = kind === 'dress' ? 78 : kind === 'kurta' ? w + 8 : w - 4;
  const torso = `M${-w} ${sh + 22}Q${-w + 4} ${sh} ${-w + 26} ${sh - 4}H${w - 26}Q${w - 4} ${sh} ${w} ${sh + 22}L${flare} ${hem}Q0 ${hem + 10} ${-flare} ${hem}z`;
  g += `<rect x="-15" y="${sh - 22}" width="30" height="30" fill="${dark}"/>` + P(torso, fillOf(oc, 'cloth'));
  if (art === 'comic') g += `<path d="M8 ${sh}H${w - 26}Q${w - 4} ${sh} ${w} ${sh + 22}L${flare} ${hem}H20z" fill="url(#${id}-ht)"/>`;
  if (kind === 'suit') g += P(`M-20 ${sh - 4}L0 ${sh + 62}L20 ${sh - 4}z`, '#ffffff', 2) + P(`M-6 ${sh + 2}h12l-3 12l7 36l-10 12l-10 -12l7 -36z`, ac, 1.5) + `<path d="M0 ${sh + 62}V${hem}" stroke="${line}" stroke-width="3"/>` + P(`M-20 ${sh - 4}L-36 ${sh + 26}L0 ${sh + 62}zM20 ${sh - 4}L36 ${sh + 26}L0 ${sh + 62}z`, mix(oc, '#ffffff', .1), 2.5);
  if (kind === 'shirt') g += P(`M-24 ${sh - 6}L0 ${sh + 18}L-14 ${sh + 28}zM24 ${sh - 6}L0 ${sh + 18}L14 ${sh + 28}z`, ac, 2.5) + `<path d="M0 ${sh + 20}V${hem + 4}" stroke="${line}" stroke-width="2.5"/>` + [40, 68, 96].map(y => `<circle cx="0" cy="${sh + y}" r="3.2" fill="${ac}" stroke="${line}" stroke-width="1.5"/>`).join('');
  if (kind === 'hoodie') g += P(`M-32 ${sh - 2}Q0 ${sh + 34} 32 ${sh - 2}Q0 ${sh + 16} -32 ${sh - 2}z`, mix(oc, '#000000', .2), 2.5) + `<path d="M-9 ${sh + 14}v30M9 ${sh + 14}v26" stroke="${ac}" stroke-width="3.5" stroke-linecap="round"/>` + `<path d="M-28 ${hem - 6}l8 -34h40l8 34" fill="none" stroke="${line}" stroke-width="2.5"/>`;
  if (kind === 'kurta') g += `<path d="M-14 ${sh - 4}Q0 ${sh + 10} 14 ${sh - 4}M0 ${sh + 4}V${sh + 66}" fill="none" stroke="${ac}" stroke-width="5" stroke-linecap="round"/>`;
  if (kind === 'tshirt') g += `<path d="M-21 ${sh - 4}Q0 ${sh + 16} 21 ${sh - 4}" fill="none" stroke="${ac}" stroke-width="5"/>`;
  if (kind === 'dress') g += `<path d="M${-w + 5} -168Q0 -158 ${w - 5} -168" fill="none" stroke="${ac}" stroke-width="7"/>`;
  // head
  const hy = -318, nod = Math.sin(t * 5.2) * 2.6 * s.talk + Math.sin(t * 1.3 + s.n) * 1.2, shake = s.heat * Math.sin(t * 46) * 1.8;
  g += `<g transform="translate(${shake} 0) rotate(${nod} 0 -262)">`;
  if (hs === 'bun') g += `<circle cx="0" cy="${hy - 84}" r="27" fill="${fillOf(hc, 'hair')}" stroke="${line}" stroke-width="${lw}"/>`;
  if (hs === 'curly') g += [...Array(11)].map((_, i) => { const a = Math.PI * (1.08 - i * .116); return `<circle cx="${Math.cos(a) * 68 * fw}" cy="${hy - 14 - Math.sin(a) * 58}" r="25" fill="${hc}" stroke="${line}" stroke-width="${lw}"/>`; }).join('');
  const rx = 66 * fw, face = look.face === 'square' ? `M${-rx} ${hy - 30}Q${-rx} ${hy - 72} 0 ${hy - 72}Q${rx} ${hy - 72} ${rx} ${hy - 30}V${hy + 26}Q${rx - 4} ${hy + 66} 0 ${hy + 68}Q${-rx + 4} ${hy + 66} ${-rx} ${hy + 26}z` : `M0 ${hy - 72}C${rx * 1.3} ${hy - 72} ${rx * 1.18} ${hy + 68} 0 ${hy + 70}C${-rx * 1.18} ${hy + 68} ${-rx * 1.3} ${hy - 72} 0 ${hy - 72}z`;
  const hot = s.heat ? mix(skin, '#e02020', .38 * s.heat) : skin;
  for (const d of [-1, 1]) g += `<ellipse cx="${d * rx}" cy="${hy + 6}" rx="11" ry="16" fill="${hot}" stroke="${line}" stroke-width="${lw}"/>`;
  g += P(face, s.heat ? hot : fillOf(skin, 'skin'));
  if (art === 'comic') g += `<path d="M12 ${hy - 70}C${rx * 1.3} ${hy - 72} ${rx * 1.18} ${hy + 68} 0 ${hy + 70}Q${rx * .8} ${hy + 10} 12 ${hy - 70}z" fill="url(#${id}-ht)"/>`;
  // beard under the mouth
  const bd = look.beard ?? 'none', bc = look.hair?.style === 'bald' || look.beardColor ? look.beardColor ?? hc : hc;
  if (bd === 'beard') g += P(`M${-rx + 2} ${hy + 2}Q${-rx * .72} ${hy + 22} ${-rx * .5} ${hy + 20}Q0 ${hy + 8} ${rx * .5} ${hy + 20}Q${rx * .72} ${hy + 22} ${rx - 2} ${hy + 2}Q${rx} ${hy + 76} 0 ${hy + 84}Q${-rx} ${hy + 76} ${-rx + 2} ${hy + 2}z`, bc);
  if (bd === 'stubble') g += `<path d="M${-rx + 5} ${hy + 14}Q0 ${hy + 22} ${rx - 5} ${hy + 14}Q${rx - 8} ${hy + 66} 0 ${hy + 68}Q${-rx + 8} ${hy + 66} ${-rx + 5} ${hy + 14}z" fill="${bc}" opacity=".15"/>`;
  if (bd === 'goatee') g += P(`M-17 ${hy + 52}Q0 ${hy + 46} 17 ${hy + 52}Q14 ${hy + 82} 0 ${hy + 84}Q-14 ${hy + 82} -17 ${hy + 52}z`, bc, 2);
  // eyes and brows
  const blink = (t + s.n * .7) % 3.4 < .13 ? .08 : 1, big = art === 'anime' ? 1.45 : 1, ey = hy - 4, open = Math.max(.07, eo * blink);
  for (const d of [-1, 1]) {
    const ex = d * 25 * fw, h = 15 * open * big;
    g += open < .2 ? `<path d="M${ex - 13} ${ey + 2}Q${ex} ${ey - 8} ${ex + 13} ${ey + 2}" fill="none" stroke="${line}" stroke-width="4.5" stroke-linecap="round"/>` : `<clipPath id="${id}-e${d}"><ellipse cx="${ex}" cy="${ey}" rx="${13 * Math.min(1.2, big)}" ry="${h}"/></clipPath><ellipse cx="${ex}" cy="${ey}" rx="${13 * Math.min(1.2, big)}" ry="${h}" fill="#fff" stroke="${line}" stroke-width="2.4"/><g clip-path="url(#${id}-e${d})"><circle cx="${ex + lx * 6 + Math.sin(t * .7 + s.n) * 1.2}" cy="${ey + 1}" r="${7.5 * big}" fill="${look.eyes ?? '#3b2417'}"/><circle cx="${ex + lx * 6 - 2.5}" cy="${ey - 3 * big}" r="${2.6 * big}" fill="#fff"/></g>`;
    const by = ey - 24 * (big > 1 ? 1.2 : 1) - bh, tilt = ba * 14; g += `<path d="M${ex + d * 15} ${by - tilt}L${ex - d * 13} ${by + tilt}" stroke="${hs === 'bald' ? bc : mix(hc, '#000000', .2)}" stroke-width="${look.brows === 'thick' ? 9 : 6}" stroke-linecap="round"/>`;
  }
  g += `<path d="M-4 ${hy + 10}Q${art === 'anime' ? 2 : 9} ${hy + 24} -6 ${hy + 24}" fill="none" stroke="${dark}" stroke-width="4" stroke-linecap="round"/>`;
  // mouth: the face gives the shape, the voice opens it
  const m = Math.min(1, Math.max(mo * (s.talk ? .35 : 1), s.talk)), W = 20 * mw * (1 - .18 * s.talk), my = hy + 41, cv = mc * 9, H = 25 * m;
  if (m < .07) g += `<path d="M${-W} ${my - cv * .5}Q0 ${my + cv} ${W} ${my - cv * .5}" fill="none" stroke="${bd === 'beard' ? '#e08a7d' : line === '#111111' ? line : '#5b1f1b'}" stroke-width="4.5" stroke-linecap="round"/>`;
  else g += `<clipPath id="${id}-m"><path d="M${-W} ${my - cv * .5}Q0 ${my - H * .35 + cv * .3} ${W} ${my - cv * .5}Q${W * .8} ${my + H} 0 ${my + H}Q${-W * .8} ${my + H} ${-W} ${my - cv * .5}z"/></clipPath><path d="M${-W} ${my - cv * .5}Q0 ${my - H * .35 + cv * .3} ${W} ${my - cv * .5}Q${W * .8} ${my + H} 0 ${my + H}Q${-W * .8} ${my + H} ${-W} ${my - cv * .5}z" fill="#5b1420" stroke="${bd === 'beard' ? '#e08a7d' : line}" stroke-width="3"/><g clip-path="url(#${id}-m)"><rect x="${-W}" y="${my - 14}" width="${2 * W}" height="${10 + H * .2}" fill="#fff"/><ellipse cx="0" cy="${my + H}" rx="${W * .7}" ry="${H * .4}" fill="#e5687a"/></g>`;
  if (bd === 'moustache' || bd === 'beard') g += P(`M0 ${hy + 27}Q-16 ${hy + 20} -31 ${hy + 35}Q-13 ${hy + 39} 0 ${hy + 34}Q13 ${hy + 39} 31 ${hy + 35}Q16 ${hy + 20} 0 ${hy + 27}z`, bc, 2);
  // hair in front
  const H1 = { short: `M${-rx - 3} ${hy - 8}Q${-rx - 10} ${hy - 86} 0 ${hy - 88}Q${rx + 10} ${hy - 86} ${rx + 3} ${hy - 8}Q${rx - 6} ${hy - 44} ${rx * .6} ${hy - 48}Q0 ${hy - 40} ${-rx * .62} ${hy - 48}Q${-rx + 6} ${hy - 42} ${-rx - 3} ${hy - 8}z`,
    'side-part': `M${-rx - 3} ${hy - 4}Q${-rx - 14} ${hy - 90} -6 ${hy - 92}Q${rx + 16} ${hy - 92} ${rx + 3} ${hy - 6}Q${rx} ${hy - 34} ${rx * .7} ${hy - 46}Q-6 ${hy - 38} ${-rx * .42} ${hy - 66}Q${-rx * .6} ${hy - 40} ${-rx - 3} ${hy - 4}z`,
    spiky: `M${-rx - 3} ${hy - 10}L${-rx - 16} ${hy - 52}L${-rx + 8} ${hy - 58}L${-rx + 4} ${hy - 94}L-22 ${hy - 78}L-4 ${hy - 112}L18 ${hy - 80}L${rx - 8} ${hy - 98}L${rx - 8} ${hy - 60}L${rx + 16} ${hy - 50}L${rx + 3} ${hy - 10}Q${rx - 8} ${hy - 46} ${rx * .4} ${hy - 48}L10 ${hy - 36}L-8 ${hy - 50}L-26 ${hy - 36}Q${-rx + 8} ${hy - 44} ${-rx - 3} ${hy - 10}z`,
    curly: `M${-rx} ${hy - 26}Q${-rx} ${hy - 78} 0 ${hy - 78}Q${rx} ${hy - 78} ${rx} ${hy - 26}Q${rx * .7} ${hy - 52} ${rx * .36} ${hy - 44}Q0 ${hy - 58} ${-rx * .36} ${hy - 44}Q${-rx * .7} ${hy - 52} ${-rx} ${hy - 26}z` };
  H1.long = H1.bun = H1.ponytail = `M${-rx - 6} ${hy + 14}Q${-rx - 16} ${hy - 88} 0 ${hy - 90}Q${rx + 16} ${hy - 88} ${rx + 6} ${hy + 14}Q${rx - 2} ${hy - 36} 8 ${hy - 62}Q${-rx + 4} ${hy - 38} ${-rx - 6} ${hy + 14}z`;
  if (H1[hs]) g += P(H1[hs], fillOf(hc, 'hair'));
  if (hs === 'turban') g += P(`M${-rx - 8} ${hy - 22}Q${-rx - 20} ${hy - 108} 0 ${hy - 110}Q${rx + 20} ${hy - 108} ${rx + 8} ${hy - 22}Q0 ${hy - 66} ${-rx - 8} ${hy - 22}z`, hc) + `<path d="M${-rx - 6} ${hy - 48}Q0 ${hy - 88} ${rx * .7} ${hy - 96}M${rx + 6} ${hy - 48}Q0 ${hy - 88} ${-rx * .7} ${hy - 96}" fill="none" stroke="${mix(hc, '#000000', .3)}" stroke-width="3.5"/>`;
  if (hs === 'cap') g += P(`M${-rx - 4} ${hy - 30}Q${-rx - 4} ${hy - 92} 0 ${hy - 92}Q${rx + 4} ${hy - 92} ${rx + 4} ${hy - 30}z`, hc) + P(`M-10 ${hy - 40}Q${rx} ${hy - 48} ${rx + 42} ${hy - 26}Q${rx} ${hy - 26} -10 ${hy - 30}z`, mix(hc, '#000000', .2));
  if (hs === 'scarf') g += `<path d="M${-rx - 10} ${hy + 40}Q${-rx - 24} ${hy - 92} 0 ${hy - 94}Q${rx + 24} ${hy - 92} ${rx + 10} ${hy + 40}Q${rx} ${hy + 84} 0 ${hy + 88}Q${-rx} ${hy + 84} ${-rx - 10} ${hy + 40}zM${-rx + 8} ${hy}Q${-rx + 10} ${hy + 60} 0 ${hy + 66}Q${rx - 10} ${hy + 60} ${rx - 8} ${hy}Q${rx - 6} ${hy - 54} 0 ${hy - 56}Q${-rx + 6} ${hy - 54} ${-rx + 8} ${hy}z" fill="${hc}" fill-rule="evenodd" stroke="${line}" stroke-width="${lw}"/>`;
  const gl = look.glasses ?? 'none';
  if (gl !== 'none') { for (const d of [-1, 1]) g += gl === 'round' ? `<circle cx="${d * 26 * fw}" cy="${ey}" r="22" fill="#ffffff" fill-opacity=".14" stroke="#1a1a1a" stroke-width="4.500"/>` : `<rect x="${d * 26 * fw - 22}" y="${ey - 16}" width="44" height="33" rx="${gl === 'sun' ? 12 : 6}" fill="${gl === 'sun' ? '#16161c' : '#ffffff'}" fill-opacity="${gl === 'sun' ? .94 : .14}" stroke="#1a1a1a" stroke-width="4.500"/>`; g += `<path d="M-5 ${ey - 2}Q0 ${ey - 7} 5 ${ey - 2}" fill="none" stroke="#1a1a1a" stroke-width="4.500"/>`; }
  if (s.asleep) g += [0, 1, 2].map(i => { const q = (t * .45 + i / 3) % 1; return `<text x="${60 + q * 46}" y="${hy - 60 - q * 70}" font-size="${22 + q * 22}" font-weight="800" fill="#fff" stroke="#111" stroke-width="1.5" opacity="${Math.sin(q * Math.PI)}">z</text>`; }).join('');
  if (s.prop === 'crown') g += P(`M-44 ${hy - 78}L-52 ${hy - 128}L-24 ${hy - 102}L0 ${hy - 138}L24 ${hy - 102}L52 ${hy - 128}L44 ${hy - 78}z`, '#f5c518');
  if (s.heat > .1) for (const d of [-1, 1]) for (let i = 0; i < 3; i++) { const q = (t * 1.6 + i / 3) % 1; g += `<circle cx="${d * (rx + 14 + q * 40)}" cy="${hy - 20 - q * 34}" r="${(6 + q * 13)}" fill="#ffffff" opacity="${(1 - q) * .75 * s.heat}"/>`; }
  g += '</g>';
  if (inFront(l2)) g += arm(-1, l1, l2); if (inFront(r2)) g += arm(1, r1, r2);
  return g + '</g>';
}

// Simple places. They say where we are and stay behind the people.
function backdrop(name, W, H, base, accent, t) {
  const u = Math.min(W, H) / 1080, floor = H * .74, wall = base, r = (x, y, w, h, f, rx = 0, o = 1) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${f}" opacity="${o}"/>`, D1 = mix(base, '#000000', .28), L1 = mix(base, '#ffffff', .16), L2 = mix(base, '#ffffff', .32);
  let g = r(0, 0, W, floor, wall) + r(0, floor, W, H - floor, D1) + r(0, floor, W, 8 * u, mix(base, '#000000', .42));
  const win = (x, y, w, h) => r(x, y, w, h, mix(base, '#bfe3ff', .6), 8 * u) + r(x + w / 2 - 4 * u, y, 8 * u, h, L2) + r(x, y + h / 2 - 4 * u, w, 8 * u, L2);
  const table = (x, w, y) => r(x, y, w, 24 * u, '#8a5a33', 8 * u) + r(x + w * .46, y + 24 * u, w * .08, H - y, '#6d4526');
  if (name === 'office') g += win(W * .07, H * .12, W * .2, H * .26) + win(W * .73, H * .12, W * .2, H * .26) + r(W * .4, H * .13, W * .2, H * .2, '#ffffff', 8 * u, .9) + `<path d="M${W * .42} ${H * .29}L${W * .47} ${H * .24}L${W * .52} ${H * .26}L${W * .58} ${H * .16}" fill="none" stroke="${accent}" stroke-width="${7 * u}"/>` + r(W * .02, floor - 150 * u, 90 * u, 150 * u, '#2f7d4f', 40 * u) + r(W * .02 + 15 * u, floor - 40 * u, 60 * u, 44 * u, '#8a5a33', 6 * u);
  if (name === 'restaurant') { for (let i = 0; i < 4; i++) { const x = W * (.14 + .24 * i); g += r(x - 2 * u, 0, 4 * u, H * .12, D1) + `<path d="M${x - 50 * u} ${H * .16}Q${x} ${H * .07} ${x + 50 * u} ${H * .16}z" fill="${accent}"/><circle cx="${x}" cy="${H * .17}" r="${90 * u}" fill="#ffe7a8" opacity="${.13 + .02 * Math.sin(t * 2 + i)}"/>`; } g += r(W * .08, H * .27, W * .26, H * .18, '#1f2d2a', 8 * u) + [0, 1, 2].map(i => r(W * .1, H * (.3 + .045 * i), W * (.2 - .04 * i), 9 * u, L2, 4 * u, .8)).join('') + r(W * .66, H * .27, W * .26, 12 * u, '#6d4526') + [0, 1, 2, 3, 4].map(i => r(W * (.68 + .045 * i), H * .27 - 62 * u, 24 * u, 62 * u, ['#7f1d1d', '#14532d', '#92400e', '#1e3a8a', '#581c87'][i], 8 * u)).join(''); }
  if (name === 'street') { g = r(0, 0, W, floor, mix('#8fd0ff', base, .25)); for (let i = 0; i < 7; i++) { const w = W / 6.2, h = H * (.3 + .22 * rand(i + 3)), x = i * w - W * .03; g += r(x, floor - h, w * .94, h, mix(base, '#ffffff', .1 + .22 * rand(i + 9))); for (let a = 0; a < 3; a++) for (let b = 0; b < Math.floor(h / (90 * u)); b++) g += r(x + w * (.14 + .27 * a), floor - h + (24 + 84 * b) * u, w * .16, 42 * u, rand(i * 9 + a + b * 4) > .45 ? '#ffe9a8' : D1, 3 * u, .9); } g += r(0, floor, W, H - floor, '#3a3f47') + r(0, floor, W, 26 * u, '#a7adb5'); for (let i = 0; i < 8; i++) g += r(W * (.03 + i * .13), floor + (H - floor) * .55, W * .07, 12 * u, '#f3f4f6', 4 * u, .8); }
  if (name === 'room') g += win(W * .08, H * .12, W * .22, H * .28) + r(W * .62, floor - 190 * u, 420 * u, 120 * u, accent, 40 * u, .9) + r(W * .62 - 30 * u, floor - 120 * u, 480 * u, 110 * u, mix(accent, '#000000', .2), 34 * u) + r(W * .45, H * .16, 190 * u, 140 * u, '#ffffff', 6 * u, .9) + `<path d="M${W * .45 + 16 * u} ${H * .16 + 118 * u}l${50 * u} ${-60 * u}l${40 * u} ${34 * u}l${36 * u} ${-46 * u}l${32 * u} ${72 * u}z" fill="${accent}"/>`;
  if (name === 'bedroom') g += r(W * .1, H * .1, W * .26, H * .24, '#1b2550', 8 * u) + `<circle cx="${W * .29}" cy="${H * .16}" r="${34 * u}" fill="#fff6d0"/>` + r(W * .1 + W * .13 - 4 * u, H * .1, 8 * u, H * .24, L2) + r(W * .05, floor - 250 * u, W * .9, 210 * u, '#7a4a2a', 26 * u) + r(W * .03, floor - 120 * u, W * .94, 150 * u, '#f2efe9', 30 * u) + r(W * .06, floor - 165 * u, W * .24, 80 * u, '#ffffff', 34 * u) + r(W * .03, floor + 20 * u, W * .94, 46 * u, '#5d371f', 10 * u);
  if (name === 'stage') { g = r(0, 0, W, H, mix(base, '#000000', .55)) + r(0, floor, W, H - floor, '#5b3a22'); for (const d of [0, 1]) for (let i = 0; i < 5; i++) { const w = W * .035, x = d ? W - (i + 1) * w : i * w; g += r(x, 0, w * .96, floor, i % 2 ? '#9f1d2b' : '#c02637', 14 * u); } g += `<path d="M${W * .5 - 60 * u} 0L${W * .24} ${floor + 60 * u}H${W * .76}L${W * .5 + 60 * u} 0z" fill="#fff3c4" opacity="${.17 + .015 * Math.sin(t * 3)}"/><ellipse cx="${W / 2}" cy="${floor + 60 * u}" rx="${W * .26}" ry="${46 * u}" fill="#fff3c4" opacity=".25"/>`; }
  if (name === 'rays') { g = r(0, 0, W, H, base); for (let i = 0; i < 18; i++) { const a = i / 18 * 2 * Math.PI + t * .16, b = a + Math.PI / 18, R = W + H; g += `<path d="M${W / 2} ${H * .45}L${W / 2 + Math.cos(a) * R} ${H * .45 + Math.sin(a) * R}L${W / 2 + Math.cos(b) * R} ${H * .45 + Math.sin(b) * R}z" fill="${L1}"/>`; } }
  return g;
}
