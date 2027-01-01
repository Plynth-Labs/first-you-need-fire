/* Added to the tree by tools/pages/build.py: the way to the page that says the same in words, and the maker and license beside every picture,
   as those licenses ask. PAGES is written into the page by the build. */
(() => {
  const LAW = { 'CC BY 4.0': 'by/4.0', 'CC BY 3.0': 'by/3.0', 'CC BY 2.0': 'by/2.0', 'CC BY-SA 3.0': 'by-sa/3.0', 'CC BY-SA 4.0': 'by-sa/4.0', 'CC BY-SA 2.0': 'by-sa/2.0', 'CC BY-SA 2.0 fr': 'by-sa/2.0/fr', 'CC BY 2.5': 'by/2.5', 'CC BY-SA 2.5': 'by-sa/2.5',
    'CC BY 1.0': 'by/1.0', 'CC BY-SA 1.0': 'by-sa/1.0', 'CC BY-SA 2.0 de': 'by-sa/2.0/de', 'CC BY-SA 3.0 de': 'by-sa/3.0/de', 'CC BY-SA 3.0 fr': 'by-sa/3.0/fr', 'CC BY-SA 3.0 us': 'by-sa/3.0/us', 'CC BY 3.0 de': 'by/3.0/de', 'CC BY-SA 2.0 uk': 'by-sa/2.0/uk', 'CC BY-SA 2.0 kr': 'by-sa/2.0/kr', 'CC BY-SA 2.0 fr': 'by-sa/2.0/fr' };
  const who = p => p.c.replace(/, (public domain|CC [^,]+|free with this credit|BSD|Copyrighted free use), (?:Wikimedia Commons|Flickr)$/i, ''), plain = p => ({ Attribution: 'free to use with this credit', 'Copyrighted free use': 'free to use, says the owner', BSD: 'BSD license', own: 'free to use' })[p.lic] || p.lic;
  // every picture that the page knows by now: more of them come with each field that is opened
  let known = 0, files; const FILES = () => { const k = Object.keys(got).length + 1; if (k !== known) { known = k; files = new Map(A.flatMap(n => [n.pic, n.draw, ...(n.egs || [])]).filter(Boolean).map(p => [file(p), p])); } return files; };
  const make = (tag, o) => Object.assign(document.createElement(tag), o);
  const a = (href, text) => make('a', { href, textContent: text, ...(/^https?:/.test(href) && { target: '_blank', rel: 'noopener' }) });      // our own page of credits opens in this tab, so that Back leads here again
  const law = p => p.lic === 'CC0' ? a('https://creativecommons.org/publicdomain/zero/1.0/', 'CC0') : p.lic === 'BSD' ? a('https://opensource.org/license/bsd-3-clause', plain(p)) : LAW[p.lic] ? a(`https://creativecommons.org/licenses/${LAW[p.lic]}/`, p.lic) : document.createTextNode(plain(p));
  // The way to say that something is wrong: a form on GitHub with the thing's name in it. REPO is empty until there is such a place. build.py has the same address in wrong().
  const wrong = () => {
    const [k, id] = decodeURIComponent(location.hash.slice(1)).split(/[/@]/), n = k === 'i' && REPO && N.get(id), step = document.querySelector('#m .inv .step');
    if (!n || !step || document.querySelector('#m .wrong')) return;
    const p = make('p', { className: 'wrong' }), q = encodeURIComponent;
    p.append(a(`${REPO}/issues/new?template=wrong.yml&title=${q('Wrong: ' + n.name)}&thing=${q(`${n.name} (${n.id})`)}`, 'Something wrong?'), ' Tell us on GitHub.'); step.before(p);
  };
  // a thing that we found an earlier one of, in an old newspaper: the line, and the way to the story. EARLIER is empty until there is one
  const earlier = () => {
    const [k, id] = decodeURIComponent(location.hash.slice(1)).split(/[/@]/), e = k === 'i' && EARLIER[id], what = document.querySelector('#m .inv .what');
    if (!e || !what || document.querySelector('#m .earlier')) return;
    const p = make('p', { className: 'earlier' }); p.append(e[0] + ' ', a(`${e[2]}/`, e[1]), '.'); what.after(p);
  };
  // a drawing says so in its caption; an old one names the patent or the book it is from, one of ours the page whose words it was drawn from
  const credit = (p, links, name = p.lic === 'own' ? '' : p.alt.startsWith('Drawing: ') ? 'From: ' : 'Picture: ') => {
    const el = make('small', { className: 'credit' });
    el.append(name, links ? a(p.u, who(p)) : who(p), ...(p.s ? [' after ', links ? a(p.s[1], p.s[0]) : p.s[0]] : []), ', ', links ? law(p) : plain(p)); if (/^CC BY/.test(p.lic)) el.append(', made smaller'); el.append('.'); return el;
  };
  const story = () => { const [k, id, stop] = decodeURIComponent(location.hash.slice(1)).split(/[/@]/), slug = PAGES[k]?.[id]; return slug && (k !== 't' || stop === 'end') ? slug : ''; };
  function dress() {
    if (typeof D === 'undefined' || !D) return;
    document.querySelectorAll('#m img:not([data-credit])').forEach(i => {
      const p = FILES().get(i.getAttribute('src')); if (!p) return; i.dataset.credit = '1';
      if (i.closest('.tip, .pick')) return;                                  // the small picture at a dot of the chart: its maker stands on the page it leads to, and on the page of credits
      const card = i.closest('a'), fig = i.closest('figure');
      if (card && card.matches('.tour')) {                                 // a trip's card is too low for words: its credit stands under the trips, or under the card at a trip's end
        const box = card.closest('.tomore, .tripbox'), l = box.querySelector('.credits') || box.appendChild(make('p', { className: 'credits' }));
        l.append(credit(p, true, card.querySelector('b').textContent + ', picture: '));
      } else if (card) (card.querySelector('div') || card).append(credit(p, false));
      else if (fig) { const c = fig.querySelector('figcaption'); if (c) { c.textContent = p.alt + '. '; c.append(credit(p, true, i.closest('.stopcard') ? '' : undefined)); } }
      else { const f = make('figure', { className: 'credited' }); i.replaceWith(f); f.append(i, credit(p, true)); }
    });
    const t = document.querySelector('.turn figcaption:not([data-credit])');      // the model: ours, and free to use with our name
    if (t) { t.dataset.credit = '1'; const c = make('small', { className: 'credit' }); c.append(a('credits/#models', 'First You Need Fire'), ', ', a('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0'), ': free to use with this credit.'); t.append(' ', c); }
    earlier(); wrong(); const s = story(); page.hidden = !s; page.classList.toggle('end', s && /^t\//.test(document.body.dataset.at || '')); if (s && page.getAttribute('href') !== `${s}/`) page.setAttribute('href', `${s}/`);
  }
  const page = make('a', { id: 'aspage', textContent: 'Read this as a page', hidden: true }); document.querySelector('nav').after(page);
  const css = document.createElement('style');
  css.textContent = `.credit{display:block;margin-top:6px;font-size:13.5px;line-height:1.45;color:var(--soft)}figcaption .credit{display:inline;margin:0}.credited{margin:0;min-width:0}
.credits{margin-top:16px}.earlier{margin-top:16px;font:600 18px/1.45 var(--sans)}.wrong{margin-top:44px;font-size:16px;color:var(--soft)}.wrong a{display:inline-flex;align-items:center;min-height:44px;font-weight:600}.stopcard .credit{font-size:13px;line-height:1.3}`;
  document.head.append(css);
  new MutationObserver(dress).observe(document.querySelector('#m'), { childList: true, subtree: true });
  new MutationObserver(dress).observe(document.body, { attributes: true, attributeFilter: ['data-at'] }); dress();
})();
