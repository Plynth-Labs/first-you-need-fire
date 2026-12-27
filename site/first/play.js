import { DAYS, START } from './days.js';
import { draw, credit } from './art.js';
import { paint } from './picture.js';
import { long, now, today, stamp, plus, dateOf, daysSince, late, played, keep as keepRound, strip, onward, home } from './when.js';
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const calm = matchMedia('(prefers-reduced-motion: reduce)'), wait = ms => new Promise(r => setTimeout(r, calm.matches ? 0 : ms));
const year = y => y < 0 ? -y + ' BC' : y < 1000 ? 'AD ' + y : String(y), line = $('#line'), roll = $('#roll'), say = t => { const s = $('#say'); s.textContent = t; s.style.setProperty('--n', Math.max(12, t.length)); };

/* What was played stays on this device: {date of the puzzle: {order, on: the date it was played}}. A half-played day is kept apart. */
const KEY = 'which-first', read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
const keep = (d, v) => { memory[d] = v; try { localStorage.setItem(KEY, JSON.stringify(memory)); } catch { /* private window: this visit only */ } };
const memory = read();
/* Which of the four weeks this is. */
const weeks = Math.floor(daysSince(START) / 7), first = (weeks % 4 + 4) % 4 * 7, puzzle = i => DAYS[first + i];
const HALF = 'which-first-half', half = v => { try { if (v === undefined) return JSON.parse(localStorage.getItem(HALF)) || {}; localStorage.setItem(HALF, JSON.stringify(v)); } catch { /* private window */ } return {}; };
const streak = () => { const kept = d => memory[stamp(d)]?.on === stamp(d); let d = now, n = 0; if (!kept(d)) d = plus(d, -1); while (kept(d)) { n++; d = plus(d, -1); } return n; };

let day, at, turn = 0, over = false, lifted = null, drag = null, dragged = false;

/* The fewest cards that have to move: all others already stand in the right order. */
function stay(order) {
  const v = order.map(id => day.cards.findIndex(c => c.id === id)); let best = [];
  for (let m = 0; m < 32; m++) { const s = v.filter((_, i) => m >> i & 1); if (s.length > best.length && s.every((x, i) => !i || s[i - 1] < x)) best = s; }
  return new Set(best.map(i => day.cards[i].id));
}
const rows = () => [...line.children], order = () => rows().map(r => r.dataset.id);

/* The others step aside; the card itself never leaves the page, so it keeps the finger and the focus. */
function step(row, to) {
  const all = rows(), from = all.indexOf(row); to = Math.max(0, Math.min(all.length - 1, to)); if (to === from) return false;
  const was = new Map(all.map(r => [r, r.getBoundingClientRect().top]));
  if (to > from) for (const r of all.slice(from + 1, to + 1)) line.insertBefore(r, row);
  else { let next = row.nextSibling; for (const r of all.slice(to, from).reverse()) { line.insertBefore(r, next); next = r; } }
  if (!calm.matches) for (const r of all) { if (drag && r === row) continue; const d = was.get(r) - r.getBoundingClientRect().top; if (d) r.animate([{ transform: `translateY(${d}px)` }, { transform: 'none' }], { duration: 230, easing: 'ease-out' }); }
  row.classList.add('set'); roll.classList.add('lit'); half({ date: dateOf(at), order: order() }); return true;
}
function lift(row) {
  still(); if (lifted) { lifted.classList.remove('up'); lifted.firstElementChild.nextElementSibling.setAttribute('aria-pressed', 'false'); }
  lifted = row; if (row) { row.classList.add('up'); row.querySelector('.card').setAttribute('aria-pressed', 'true'); }
}
const still = () => line.querySelectorAll('.peek,.peek2').forEach(r => r.classList.remove('peek', 'peek2'));
const place = row => { const i = rows().indexOf(row); row.classList.add('set'); $('#said').textContent = (`${row.querySelector('.nm').textContent}: ${i ? i === 4 ? 'the newest' : 'number ' + (i + 1) : 'the oldest'}`); };

line.addEventListener('click', e => {
  const row = e.target.closest('#line > li'); if (over || !row) return; if (dragged) { dragged = false; return; }
  if (lifted === row) lift(null);
  else if (lifted) { const r = lifted; step(r, rows().indexOf(row)); lift(null); place(r); r.querySelector('.card').focus({ preventScroll: true }); }
  else lift(row);
});
line.addEventListener('keydown', e => {
  const d = { ArrowUp: -1, ArrowDown: 1 }[e.key], row = e.target.closest('#line > li'); if (over || !row) return;
  if (e.key === 'Escape') return lift(null); if (!d) return; e.preventDefault();
  if (lifted === row) { if (step(row, rows().indexOf(row) + d)) place(row); } else rows()[rows().indexOf(row) + d]?.querySelector('.card').focus();
});
line.addEventListener('pointerdown', e => {
  dragged = false; const card = e.target.closest('.card'); if (over || !card || !e.isPrimary || e.button) return; still();
  const row = card.parentElement; drag = { row, id: e.pointerId, y: e.clientY, grab: e.clientY + scrollY - row.offsetTop, moved: false }; card.setPointerCapture(e.pointerId);
});
line.addEventListener('pointermove', e => {
  if (!drag || e.pointerId !== drag.id) return; const { row } = drag;
  if (!drag.moved) { if (Math.abs(e.clientY - drag.y) < 7) return; drag.moved = true; lift(row); row.classList.add('drag'); }
  const top = e.clientY + scrollY - drag.grab, all = rows(), i = all.indexOf(row), mid = top + row.offsetHeight / 2;
  let to = i; while (to < 4 && mid > all[to + 1].offsetTop) to++; if (to === i) while (to > 0 && mid < all[to - 1].offsetTop + all[to - 1].offsetHeight) to--;
  step(row, to); row.style.transform = `translateY(${top - row.offsetTop}px)`;
});
const drop = e => {
  if (!drag || e.pointerId !== drag.id) return; const { row, moved } = drag; drag = null; if (!moved) return;
  dragged = e.type === 'pointerup'; const from = row.style.transform; row.style.transform = ''; row.classList.remove('drag'); lift(null); place(row);
  if (!calm.matches) row.animate([{ transform: from }, { transform: 'none' }], { duration: 160, easing: 'ease-out' });
};
line.addEventListener('pointerup', drop); line.addEventListener('pointercancel', drop);

const source = n => `<small>Source: <a href="${esc(n.url)}" rel="noreferrer">${esc(n.src)}, ${esc(n.title)}</a><br>“${esc(n.quote)}”</small>`;
function tell(row, moved) {
  const c = day.cards.find(x => x.id === row.dataset.id), el = document.createElement('div'), open = c.id === day.opens; el.className = 'card';
  el.innerHTML = `${draw(c.id)}<a class="nm" ${long(c.name)} href="../history/#i/${c.id}">${esc(c.name)}</a><p class="fact">${esc(c.fact)}</p><p class="src">${c.src.length > 1 ? 'Sources' : 'Source'}: ${c.src.map(x => `<a href="${esc(x.url)}" rel="noreferrer">${esc(x.src)}</a>`).join(', ')}<br>Drawing: ${credit(c.id)}</p>${moved ? '<p class="moved">This one moved.</p>' : ''}`;
  row.querySelector('.card').replaceWith(el); row.classList.add('told');
  if (open) { row.classList.add('open'); el.insertAdjacentHTML('beforeend', `<div class="waits"><h2>It had to wait for…</h2><p>${esc(day.lead)}</p><ul>${day.needs.map(n => `<li><h3>${esc(n.name)}<span>${esc(n.when)}</span></h3><p>${esc(n.why)}</p>${source(n)}</li>`).join('')}</ul><a class="go" href="../history/#i/${c.id}">See it in the tree</a></div>`); }
}
const marks = mine => { const ok = stay(mine); return day.cards.map(c => ok.has(c.id)); }, squares = mine => marks(mine).map(x => x ? '■' : '□').join('');
const words = n => n === 5 ? 'All five in order.' : n === 4 ? 'So close. One card moves.' : `${['', '', 'Three cards move', 'Two cards move'][n] || 'Four cards move'}. Look where they go.`;

async function unroll(mine, fresh) {
  const me = turn, ok = stay(mine), slow = ms => fresh ? wait(ms) : 0; over = true; lift(null); still(); say(' '); roll.hidden = true; roll.classList.remove('lit');
  if (fresh) { keep(dateOf(at), { order: mine, on: stamp(now) }); half({}); week(); }
  for (const r of rows()) {                                              // the years, from the top down
    await slow(420); if (me !== turn) return; const c = day.cards.find(x => x.id === r.dataset.id); const y = r.querySelector('.yr'); y.textContent = year(c.y); y.classList.toggle('w', y.textContent.length > 4); if (fresh && !calm.matches) navigator.vibrate?.(14); if (fresh) r.classList.add('rolling'); if (ok.has(c.id)) r.classList.add('right');
  }
  line.classList.add('known'); rows().forEach(r => r.querySelector('.card').disabled = true);
  await slow(1100); if (me !== turn) return;
  const was = new Map(rows().map(r => [r, r.getBoundingClientRect().top])), all = rows();
  day.cards.forEach(c => line.append(all.find(r => r.dataset.id === c.id)));                     // each to its true place
  if (fresh && !calm.matches) for (const r of all) { const d = was.get(r) - r.getBoundingClientRect().top; if (d) r.animate([{ transform: `translateY(${d}px)` }, { transform: 'none' }], { duration: 600, easing: 'ease-in-out' }); }
  say(words(ok.size)); keepRound(at, 'order', squares(mine)); strip($('#strip'), at, 'order'); const go = onward(at); $('#onward').href = go.href; $('#onward').textContent = go.text === 'My day' ? go.text : `Next: ${go.text}`; await slow(1000); if (me !== turn) return;
  rows().forEach(r => tell(r, !ok.has(r.dataset.id)));
  $('#picture').alt = `${ok.size} of 5 cards stood in the right order`; $('#picture').removeAttribute('src'); $('#send').hidden = true; file = null;
  const n = streak(); $('#streak').textContent = n > 1 ? `${n} days in a row` : ''; $('#copy').textContent = 'Copy'; $('#end').hidden = false; document.body.dataset.at = 'done'; result(mine, me);
  if (fresh) { $('#end').focus({ preventScroll: true }); scrollTo({ top: 0, behavior: calm.matches ? 'auto' : 'smooth' }); }
}
/* The picture for a message. It asks the question again and never gives a year or a place in the order away. */
let file = null;
async function result(mine, me) {
  try {
    const c = await paint(day, marks(mine), getComputedStyle(document.body).getPropertyValue('--ink')); if (me !== turn) return;
    $('#picture').src = c.toDataURL('image/png'); const b = await new Promise(r => c.toBlob(r, 'image/png')); if (me !== turn || !b) return;
    const f = new File([b], 'what-came-first.png', { type: 'image/png' }); if (navigator.canShare?.({ files: [f] })) { file = f; $('#send').hidden = false; }
  } catch { if (me === turn) $('#picture').hidden = true; }
}
const message = () => `%GAME% ${day.title}\n${squares(memory[dateOf(at)].order)}\n${home()}`;
$('#send').addEventListener('click', async () => { try { await navigator.share({ files: [file], text: message() }); } catch { /* closed again */ } });
roll.addEventListener('click', () => { if (!over) unroll(order(), true); });
$('#copy').addEventListener('click', async e => {
  const t = message(), b = e.currentTarget; let ok = true;
  try { await navigator.clipboard.writeText(t); } catch { const a = document.createElement('textarea'); a.value = t; a.style.cssText = 'position:fixed;top:0;opacity:0'; document.body.append(a); a.select(); ok = document.execCommand('copy'); a.remove(); b.focus(); }
  b.textContent = ok ? 'Copied' : 'Not copied';
});

function week() {
  $('#days').innerHTML = NAMES.map((n, i) => `<button aria-pressed="${i === at}" aria-label="${n}${i === today ? ', today' : i > today ? ', not open yet' : ''}${memory[dateOf(i)] ? ', played' : ''}" class="${memory[dateOf(i)] ? 'done' : ''}"${i > today ? ' disabled' : ''}>${n[0]}</button>`).join('');
}
function show(i) {
  turn++; at = i; day = puzzle(i); over = false; lifted = drag = null; document.body.className = 'a' + i; document.body.dataset.at = 'play'; $('#end').hidden = true; roll.hidden = false; roll.classList.remove('lit');
  $('#title').textContent = day.title; $('#title').style.setProperty('--n', day.title.length); $('#picture').hidden = false; document.title = `${day.title} · %GAME%`; say('Oldest on top'); $('#said').textContent = ''; line.className = '';
  line.innerHTML = day.start.map(id => { const c = day.cards.find(x => x.id === id); return `<li data-id="${id}"${c.name.length > 27 ? ' class="long"' : ''}><span class="yr"></span><button class="card" aria-pressed="false" aria-describedby="how">${draw(id)}<span class="nm" ${long(c.name)}>${esc(c.name)}</span></button></li>`; }).join('');
  week(); strip($('#strip'), i, 'order'); const p = memory[dateOf(i)];
  if (p && Array.isArray(p.order) && [...p.order].sort().join() === [...day.start].sort().join()) { p.order.forEach(id => line.append(rows().find(r => r.dataset.id === id))); unroll(p.order, false); }
  else {
    const h = half();                                                    // a day that was left in the middle
    if (h.date === dateOf(i) && Array.isArray(h.order) && [...h.order].sort().join() === [...day.start].sort().join()) { h.order.forEach(id => line.append(rows().find(r => r.dataset.id === id))); roll.classList.add('lit'); }
    else { rows()[0].classList.add('peek'); rows()[1].classList.add('peek2'); }
  }
}
$('#days').addEventListener('click', e => { const i = [...$('#days').children].indexOf(e.target.closest('button')); if (i >= 0) { show(i); scrollTo(0, 0); $('#days').children[i].focus({ preventScroll: true }); } });
/* After midnight a new day waits. A game that is on the table is left alone until it is played, or until the page is opened again. */
const again = () => { history.replaceState(null, '', location.pathname); location.reload(); };
document.addEventListener('visibilitychange', () => { if (!document.hidden && late()) again(); });
setInterval(() => { if (late() && over && !document.hidden) { $('#next').hidden = false; } }, 5000);
$('#next').addEventListener('click', again);
const asked = () => { const m = /^#([0-6])$/.exec(location.hash); return m && +m[1] <= today ? +m[1] : today; };
addEventListener('hashchange', () => show(asked()));
show(asked());
