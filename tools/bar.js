(() => {      /* the bar holds what fits. Names leave it in this order, never "Find" or the name of the site; the first and the last four stand in the foot too */
  const bar = document.querySelector('.top'), box = bar.firstElementChild, end = box.lastElementChild;
  const out = ['what-a-light-bulb-needs', '#fields', '#time', 'found/', '#missed', 'game/', 'stories/'].map(h => box.querySelector(`a[href$="${h}"]`)).filter(Boolean);
  const fit = () => { bar.classList.add('fit'); out.forEach(a => { a.hidden = false }); const edge = bar.getBoundingClientRect().right - parseFloat(getComputedStyle(box).paddingRight) + .5; for (const a of out) { if (end.getBoundingClientRect().right <= edge) break; a.hidden = true } };
  fit(); const see = new ResizeObserver(fit); see.observe(bar); see.observe(end); document.fonts.ready.then(fit);      /* "Find" grows when a person makes the letters larger */
})()
