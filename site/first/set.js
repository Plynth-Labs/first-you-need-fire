/* The short rounds of the day: Which is older? How far apart? Which was never built? The fourth, the order of five, is order.html. */
import { SETS, START, TOP } from './sets.js';
import { draw, credit } from './art.js';
import { long, NAMES, KINDS, today, dateOf, daysSince, late, played, keep, strip, week, onward, send, home } from './when.js';
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const calm = matchMedia('(prefers-reduced-motion: reduce)'), wait = ms => new Promise(r => setTimeout(r, calm.matches ? 0 : ms));
const year = y => y < 1000 ? 'AD ' + y : String(y), small = s => /^[A-Z][a-z]/.test(s) ? s[0].toLowerCase() + s.slice(1) : s, some = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const play = $('#play'), roll = $('#roll'), end = $('#end'); let day, at, kind, turn = 0;
const ask = t => { const h = $('#ask'); h.textContent = t; h.style.setProperty('--n', t.length); document.title = `${t} · %GAME%`; }, say = t => { $('#say').textContent = t; };
const buzz = () => { if (!calm.matches) navigator.vibrate?.(14); };

const face = (t, all) => draw(t.id) + `<span class="nm" ${all ? '' : long(t.name)}>${esc(t.name)}</span>`;
const from = t => `<p class="src">${t.src.length > 1 ? 'Sources' : 'Source'}: ${t.src.map(x => `<a href="${esc(x.url)}" rel="noreferrer">${esc(x.src)}</a>`).join(', ')}<br>Drawing: ${credit(t.id)}</p>`;
const postmark = t => `<span class="yr${year(t.y).length > 4 ? ' w' : ''}">${year(t.y)}</span>`;
const story = t => `<li><div class="card tell"><a class="nm" ${long(t.name)} href="../history/#i/${t.id}">${esc(t.name)}</a><b class="when">${year(t.y)}</b><p class="fact">${esc(t.fact)}</p>${from(t)}</div></li>`;

/* The end of a round: the one line to tell somebody, the way on, then the sources. */
function finish(line, more, fresh) {
  document.body.dataset.at = 'done'; strip($('#strip'), at, kind); week($('#days'), at); const go = onward(at);
  end.innerHTML = `${line ? `<div class="card line"><p>${esc(line)}</p></div>` : ''}<div class="ways"><a class="go on" href="${go.href}">${kind === 'day' || go.text === 'My day' ? '' : 'Next: '}${go.text}</a>${line ? '<button class="go" id="tell">Tell somebody</button>' : ''}</div>${more}`; end.hidden = false;
  $('#tell')?.addEventListener('click', e => send(`${line}\n%GAME% ${home()}`, e.currentTarget));
  if (fresh) end.focus({ preventScroll: true });
}

/* 1. Two stamps. One tap on the older one. Three times. */
function older() {
  const me = turn, was = played(at).older; let n = 0, marks = ''; ask('Which is older?');
  const dots = () => { say(''); $('#say').innerHTML = `<span class="sr">Pair ${Math.min(n + 1, 3)} of 3. </span><span aria-hidden="true">${[0, 1, 2].map(i => marks[i] || (i === n ? '▣' : '▢')).join(' ')}</span>`; };
  const over = fresh => { play.innerHTML = ''; ask(`${[...marks].filter(x => x === '■').length} of 3`); $('#say').textContent = marks.split('').join(' '); finish(day.tell, `<ul class="tells">${day.older.map(p => [...p].sort((a, b) => a.y - b.y).map(story).join('')).join('')}</ul>`, fresh); };
  if (was) { marks = was; return over(false); }
  const deal = () => {
    const p = day.older[n], first = p[0].y < p[1].y ? 0 : 1; dots();
    play.innerHTML = `<div class="pair" ${long(...p.map(t => t.name))}>${p.map((t, i) => `<div class="slot"><button class="card tall" data-i="${i}">${face(t, true)}</button>${postmark(t)}</div>`).join('')}</div><p class="gap" aria-live="polite"></p><div class="ways"><button class="go on" id="more" hidden>Next</button></div>`;
    const slots = [...play.querySelectorAll('.slot')];
    slots.forEach((s, i) => s.firstElementChild.addEventListener('click', async () => {
      if (play.dataset.shut) return; play.dataset.shut = 1; const ok = i === first; marks += ok ? '■' : '□'; slots.forEach(x => { x.firstElementChild.setAttribute('aria-disabled', 'true'); }); s.classList.add('mine');
      slots[first].classList.add('stamped', 'aged', ok ? 'right' : 'miss'); buzz(); await wait(480); if (me !== turn) return; slots[1 - first].classList.add('stamped'); buzz(); await wait(320); if (me !== turn) return;
      play.querySelector('.gap').textContent = `${ok ? 'Yes.' : 'No.'} ${some(Math.abs(p[0].y - p[1].y), 'year')} between them.`; n++; dots(); const b = $('#more'); b.hidden = false; b.textContent = n < 3 ? 'Next' : 'Done'; b.focus({ preventScroll: true });
      if (n === 3) keep(at, 'older', marks);
      b.addEventListener('click', () => { delete play.dataset.shut; if (n < 3) { deal(); play.querySelector('.card').focus({ preventScroll: true }); } else { over(true); scrollTo(0, 0); } });
    }));
  };
  deal();
}

/* 2. Pull the younger stamp down until the years between the two are right. The first years take more of the way than the last. */
function apart() {
  const me = turn, was = played(at).apart, [a, b] = day.apart, gap = b.y - a.y; let v = was ? was.v : 0, drag = null, shut = false, full = 1; ask('How far apart?'); say(' ');
  play.innerHTML = `<div class="pull"><div class="slot"><div class="card wide">${face(a)}</div>${postmark(a)}</div><div class="rule"><output><b>0</b> years</output></div><div class="slot low peek3" role="slider" tabindex="0" aria-label="${esc(b.name)}: years after ${esc(a.name)}" aria-valuemin="0" aria-valuemax="${TOP}"><div class="card wide">${face(b)}</div>${postmark(b)}</div></div>`;
  const box = $('.pull'), low = $('.low'), rule = $('.rule'), num = rule.querySelector('output'), tall = low.offsetHeight, way = () => full, spot = y => Math.sqrt(y / TOP) * way();
  const show = (y, text) => { box.style.setProperty('--y', spot(y) + 'px'); low.setAttribute('aria-valuenow', y); low.setAttribute('aria-valuetext', some(y, 'year')); num.innerHTML = `<b>${text ?? y}</b> ${y === 1 ? 'year' : 'years'}`; box.classList.toggle('open', y > 0); };
  const set = y => { v = Math.max(0, Math.min(TOP, Math.round(y))); low.classList.remove('peek3'); show(v); if (v) roll.classList.add('lit'); };
  low.addEventListener('pointerdown', e => { if (shut || !e.isPrimary || e.button) return; drag = { id: e.pointerId, y: e.clientY - spot(v) }; low.setPointerCapture(e.pointerId); low.classList.add('held'); low.classList.remove('peek3'); });
  low.addEventListener('pointermove', e => { if (drag?.id === e.pointerId && !shut) set(TOP * (Math.max(0, Math.min(way(), e.clientY - drag.y)) / way()) ** 2); });
  for (const t of ['pointerup', 'pointercancel']) low.addEventListener(t, e => { if (drag?.id === e.pointerId) { drag = null; low.classList.remove('held'); } });
  low.addEventListener('keydown', e => { const d = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1, PageUp: -10, PageDown: 10 }[e.key]; if (shut || !d) return; e.preventDefault(); set(v + d); });
  const over = async fresh => {
    shut = true; roll.hidden = true; low.classList.remove('peek3', 'held'); low.removeAttribute('tabindex'); low.setAttribute('aria-disabled', 'true'); const off = Math.abs(v - gap);
    if (fresh) { keep(at, 'apart', { v, off }); box.style.setProperty('--mine', spot(v) + 'px'); buzz(); }
    box.classList.add('glide'); show(gap); box.style.height = `${spot(gap) + tall * 2 + 10}px`; box.querySelectorAll('.slot').forEach((s, i) => s.classList.add('stamped', ...(i ? [] : ['aged']), ...(off <= 5 ? ['right'] : []))); if (fresh) await wait(900); if (me !== turn) return;
    ask(some(gap, 'year')); say(off ? `You said ${v}. ${some(off, 'year')} off.` : 'You said it to the year.');
    finish(`${a.name}: ${year(a.y)}. ${b.name}: ${year(b.y)}. ${some(gap, 'year')} between them.`, `<ul class="tells">${story(a)}${story(b)}</ul>`, fresh);
  };
  /* the whole round stands on one screen: the way of the pull is what the title and the postmark leave free */
  const size = () => { box.style.height = ''; if (!was) { const rest = roll.getBoundingClientRect().bottom - box.offsetHeight + scrollY; box.style.height = Math.max(tall * 2 + 84, Math.min(560, Math.floor(innerHeight - rest - 6))) + 'px'; } full = box.clientHeight - tall * 2; show(v); };
  roll.hidden = !!was; size(); if (was) return void over(false);
  document.fonts?.ready.then(() => { if (me === turn && !shut && !drag) size(); }); roll.classList.remove('lit'); roll.onclick = () => { if (!shut && v) over(true); };
}

/* 3. Three stamps. Two are real, one could have been built then and nobody we know of did. One tap. */
function never() {
  const was = played(at).never; ask('Which was never built?'); say('Two of these are real.');
  play.innerHTML = `<ul class="three">${day.never.map(t => `<li class="slot"><button class="card text">${face(t)}<span class="place">${esc(t.where)}, ${esc(small(t.when))}</span><span class="fact">${esc(t.what)}</span></button></li>`).join('')}</ul>`;
  const slots = [...play.querySelectorAll('.slot')], fake = day.never.findIndex(t => t.never);
  const over = (i, fresh) => {
    const ok = i === fake; if (fresh) { keep(at, 'never', { i, ok }); buzz(); } ask(ok ? 'You found it' : 'That one is real');
    say('Nobody we know of built the one with the red mark.');
    slots.forEach((s, k) => {
      const t = day.never[k], c = document.createElement('div'); c.className = 'card text told'; s.classList.add('stamped', t.never ? 'fake' : 'real'); if (k === i) s.classList.add('mine');
      c.innerHTML = `<a class="nm" ${long(t.name)} href="../history/#${t.never ? 'missed' : 'i'}/${t.id}">${esc(t.name)}</a><span class="place">${esc(t.where)}, ${esc(small(t.when))}</span><b class="mark">${t.never ? 'Never built' : 'Real'}</b>${draw(t.id)}<p class="fact">${esc(t.what)}</p>`
        + (t.never ? `<h2>What was missing</h2><p class="fact">${esc(t.miss)}</p><p class="fact">The real one came later: ${esc(t.real.where)}, ${esc(small(t.real.when))}.</p>` : `<p class="fact">${esc(t.story)}</p>`) + from(t);
      s.firstElementChild.replaceWith(c);
    });
    const t = day.never.find(t => !t.never); finish(`This is real: ${t.name} (${t.where}, ${small(t.when)}). ${t.what}`, '', fresh); if (fresh) scrollTo({ top: 0, behavior: calm.matches ? 'auto' : 'smooth' });
  };
  if (was) return over(was.i, false);
  const me = turn, box = $('.three'), fit = () => { for (let k = 100; k >= 80; k -= 2) { box.style.setProperty('--k', k / 100); if (box.getBoundingClientRect().bottom + scrollY <= innerHeight - 4) break; } };
  fit(); document.fonts?.ready.then(() => { if (me === turn && document.body.dataset.at !== 'done') fit(); });
  slots.forEach((s, i) => s.firstElementChild.addEventListener('click', () => { if (document.body.dataset.at !== 'done') over(i, true); }));
}

/* All four on one stamp, to compare with somebody. It gives no answer away. */
const lines = p => [['Older', p.older], ['Order', p.order], ['Apart', p.apart && (p.apart.off ? `${some(p.apart.off, 'year')} off` : 'to the year')], ['Never', p.never && (p.never.ok ? '■' : '□')]];
function whole() {
  const p = played(at), l = lines(p); ask(NAMES[at]); say(' '); play.innerHTML = `<div class="card sum"><dl>${l.map(([k, v]) => `<dt>${k}</dt><dd>${v || '–'}</dd>`).join('')}</dl></div>`;
  finish('', '', false); const g = end.querySelector('.go'); if (!l.some(x => !x[1])) g.outerHTML = '<button class="go on" id="send">Send</button>';
  $('#send')?.addEventListener('click', e => send(`%GAME% ${dateOf(at)}\n${l.map(x => x.join(' ')).join('\n')}\n${home()}`, e.currentTarget));
}

function open() {
  const m = /^#(older|apart|never|day)-([0-6])$/.exec(location.hash); let k = m?.[1], i = m ? +m[2] : today; if (i > today) { i = today; k = null; }
  turn++; at = i; const no = daysSince(START) + i; day = SETS[(no % SETS.length + SETS.length) % SETS.length];
  kind = k || ['older', 'apart', 'never'].find(x => !played(i)[x]) || 'day'; document.body.className = `a${i}`; document.body.dataset.kind = kind; document.body.dataset.at = 'play'; delete play.dataset.shut; end.hidden = true; end.innerHTML = ''; roll.hidden = true;
  strip($('#strip'), i, kind); week($('#days'), i);
  ({ older, apart, never, day: whole })[kind](); scrollTo(0, 0);
}
$('#days').addEventListener('click', e => { const i = [...$('#days').children].indexOf(e.target.closest('button')); if (i >= 0) { const h = `#${kind}-${i}`; if (location.hash === h) open(); else location.hash = h; } });
addEventListener('hashchange', open);
document.addEventListener('visibilitychange', () => { if (!document.hidden && late() && document.body.dataset.at === 'done') { history.replaceState(null, '', location.pathname); location.reload(); } });
open();
