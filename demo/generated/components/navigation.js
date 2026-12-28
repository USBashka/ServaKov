(() => {
  const language = document.querySelector('.language button');
  const menu = document.querySelector('.menu-button');
  const choices = document.querySelector('#lang-list');
  const links = document.querySelector('#links');
  function toggle(target) {
    language.setAttribute('aria-expanded', target === language);
    choices.hidden = target !== language;
    menu.setAttribute('aria-expanded', target === menu);
    links.classList.toggle('open', target === menu);
  }
  document.addEventListener('click', event => {
    const opener = event.target.closest('.menu-button, .language button');
    toggle(opener?.getAttribute('aria-expanded') === 'false' ? opener : null);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') toggle(null);
  });
  function mark() {
    document.querySelectorAll('#links a, .saved-link, .language a').forEach(a => {
      if (a.hreflang) a.hash = location.hash;
      if (a.pathname === location.pathname && a.hash === location.hash) {
        a.setAttribute('aria-current', 'page');
      } else {
        a.removeAttribute('aria-current');
      }
    });
  }
  window.addEventListener('hashchange', mark);
  mark();
  try {
    const count = JSON.parse(localStorage.getItem('prostor:favorites') || '[]').length;
    const badge = document.querySelector('.saved-link b');
    badge.textContent = count;
    badge.hidden = !count;
  } catch {}
})();
