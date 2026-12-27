/* What both pages share: the date, the four rounds of a day, and what was played. All of it stays on this device. */
export const now = new Date(), today = (now.getDay() + 6) % 7, NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
export const stamp = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const plus = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n), dateOf = i => stamp(plus(now, i - today));
/* Days are counted by the calendar, so a clock change moves nothing. */
const count = d => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5;
export const daysSince = start => count(now) - today - Date.parse(start) / 864e5;          // from START to the Monday of this week
/* --w: how wide the longest word of a name is, in its own letter size (the widths of Besley 700, rounded up). Its letters get smaller before a word is cut or passes the edge of its stamp */
const wide = w => [...w].reduce((s, c) => s + (/[MW]/.test(c) ? 1.24 : /[mw]/.test(c) ? 1.01 : /[A-Z]/.test(c) ? .95 : /[bdghknpquy]/.test(c) ? .72 : /[fijlt.,':]/.test(c) ? .43 : .64), 0);
export const long = (...L) => `style="--w:${Math.max(...L.flatMap(t => t.split(/[\s-]+/).map(wide))).toFixed(1)}"`;
export const late = () => stamp(new Date()) !== stamp(now);

const KEY = 'which-first-set', all = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } })();
export const played = i => all[dateOf(i)] || {};
export function keep(i, kind, v) { (all[dateOf(i)] ||= {})[kind] = v; try { localStorage.setItem(KEY, JSON.stringify(all)); } catch { /* private window: this visit only */ } }

export const KINDS = { older: 'Older', order: 'Order', apart: 'Apart', never: 'Never' };
export const link = (kind, i) => kind === 'order' ? `order.html#${i}` : `index.html#${kind}-${i}`;
/* Where to go now: the first round of the day that is not played, or the day's result. */
export const onward = i => { const k = Object.keys(KINDS).find(k => !played(i)[k]); return k ? { href: link(k, i), text: KINDS[k] } : { href: `index.html#day-${i}`, text: 'My day' }; };
export function strip(el, i, at) {
  el.innerHTML = Object.entries(KINDS).map(([k, t]) => `<a href="${link(k, i)}"${k === at ? ' aria-current="page"' : ''}${played(i)[k] ? ' class="played"' : ''}><span class="mini">${t}</span>${played(i)[k] ? '<span class="sr">, played</span>' : ''}</a>`).join('');
}
export const week = (el, at) => { el.innerHTML = NAMES.map((n, i) => `<button aria-pressed="${i === at}" aria-label="${n}${i === today ? ', today' : i > today ? ', not open yet' : ''}${Object.keys(played(i)).length > 3 ? ', played' : ''}" class="${Object.keys(played(i)).length > 3 ? 'done' : ''}"${i > today ? ' disabled' : ''}>${n[0]}</button>`).join(''); };
/* The phone's own share sheet, or a copy. */
export async function send(text, b) {
  if (navigator.share) { try { await navigator.share({ text }); } catch { /* closed again */ } return; }
  let ok = true;
  try { await navigator.clipboard.writeText(text); } catch { const a = document.createElement('textarea'); a.value = text; a.style.cssText = 'position:fixed;top:0;opacity:0'; document.body.append(a); a.select(); ok = document.execCommand('copy'); a.remove(); b.focus(); }
  const was = b.textContent; b.textContent = ok ? 'Copied' : 'Not copied'; setTimeout(() => { b.textContent = was; }, 1600);
}
export const home = () => location.origin + location.pathname.replace(/(index|order)(\.html)?$/, '');
