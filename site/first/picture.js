/* The picture that goes into a message, 1080 by 1080: two of the day's stamps with a question, and how it went. */
import { file } from './art.js';
const PAPER = '#ffffff', BLACK = '#111111', S = 1080, FONT = 'Besley, Georgia, serif';
const tone = n => getComputedStyle(document.body).getPropertyValue(n).trim();      // the day's own colors, from the page
const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

function stamp(x, left, top, w, h, r, step, paper, ground) {
  x.fillStyle = paper; x.fillRect(left, top, w, h); x.fillStyle = ground;
  const nx = Math.round(w / step), ny = Math.round(h / step), hole = (a, b) => { x.beginPath(); x.arc(a, b, r, 0, 7); x.fill(); };
  for (let i = 0; i <= nx; i++) { hole(left + w * i / nx, top); hole(left + w * i / nx, top + h); }
  for (let i = 1; i < ny; i++) { hole(left, top + h * i / ny); hole(left + w, top + h * i / ny); }
}
function lines(x, text, width) {
  const out = []; let l = '';
  for (const w of text.split(' ')) { const t = l ? l + ' ' + w : w; if (l && x.measureText(t).width > width) { out.push(l); l = w; } else l = t; }
  return [...out, l];
}
/* Letters as large as they can be in this many lines. */
function fit(x, text, width, most, from, least) { let s = from, l; do { x.font = `800 ${s}px ${FONT}`; l = lines(x, text, width); if (l.length <= most && l.every(t => x.measureText(t).width <= width)) break; s -= 2; } while (s > least); return [l, s]; }

export async function paint(day, marks, ink) {
  await document.fonts?.load?.('700 60px Besley', 'W?1').catch(() => 0);
  const c = document.createElement('canvas'); c.width = c.height = S; const x = c.getContext('2d'); x.fillStyle = PAPER; x.fillRect(0, 0, S, S); const mat = tone('--mat'); x.textBaseline = 'alphabetic';
  x.fillStyle = mat; x.fillRect(0, 186, S, 532);
  x.fillStyle = BLACK; x.font = `800 112px ${FONT}`; x.fillText('%GAME%', 62, 152, S - 124);
  /* two stamps, in the order in which the day deals them, so that they say nothing about the answer */
  const two = day.start.filter(id => id === day.opens || id === day.start.find(i => i !== day.opens)).map(id => day.cards.find(k => k.id === id)), w = 472, h = 502;
  for (const [i, k] of two.entries()) {
    const im = await load(file(k.id)), left = i ? S / 2 + 14 : S / 2 - w - 14, top = 200; x.save(); x.translate(left + w / 2, top + h / 2); x.rotate(i ? .028 : -.022); x.translate(-w / 2, -h / 2);
    stamp(x, 0, 0, w, h, 10, 32, PAPER, mat); x.strokeStyle = ink; x.lineWidth = 4; x.strokeRect(29, 29, w - 58, h - 58); x.lineWidth = 1.8; x.strokeRect(37, 37, w - 74, h - 74);
    const [l, s] = fit(x, k.name, w - 116, 3, 58, 34), room = h - 116 - l.length * s * 1.04 - 14, z = Math.min((w - 116) / im.width, room / im.height), iw = im.width * z, ih = im.height * z;
    const t = document.createElement('canvas'); t.width = Math.ceil(iw); t.height = Math.ceil(ih); const y = t.getContext('2d'); y.drawImage(im, 0, 0, iw, ih); y.globalCompositeOperation = 'source-in'; y.fillStyle = ink; y.fillRect(0, 0, t.width, t.height);
    x.drawImage(t, (w - iw) / 2, 56 + (room - ih) / 2); x.fillStyle = ink; x.textAlign = 'center'; l.forEach((v, n) => x.fillText(v, w / 2, h - 62 - (l.length - 1 - n) * s * 1.04)); x.textAlign = 'left'; x.restore();
  }
  /* how it went: a stamp with a postmark for each that stood right, an empty place for each that moved */
  const n = marks.filter(Boolean).length, sw = 112, sh = 146, top = 872, left = S - 62 - 5 * sw;
  marks.forEach((ok, i) => {
    const a = left + i * sw; stamp(x, a, top, sw, sh, 6, 18.6, ok ? tone('--fire') : '#d0d0d0', PAPER); x.strokeStyle = PAPER; x.lineWidth = 2.4; x.strokeRect(a + 15, top + 15, sw - 30, sh - 30);
    if (!ok) return; x.strokeStyle = tone('--on'); x.lineWidth = 5;
    for (const d of [50, 74, 98]) { x.beginPath(); x.moveTo(a - 1, top + d); for (let q = 0; q < 4; q++) x.quadraticCurveTo(a + q * 28.5 + 14.25, top + d + (q % 2 ? 18 : -18), a + (q + 1) * 28.5, top + d); x.stroke(); }
  });
  x.fillStyle = BLACK; const [l] = fit(x, day.title, S - 124, 1, 72, 40); x.fillText(l[0], 62, 806);
  x.font = `800 118px ${FONT}`; x.fillText(`${n} of 5`, 58, top + 112);
  return c;
}
