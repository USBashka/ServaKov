(() => {
  const menu = document.querySelector('.menu-button');
  const links = document.querySelector('#links');
  function toggle(open) {
    menu.setAttribute('aria-expanded', String(open));
    links.classList.toggle('open', open);
  }
  document.addEventListener('click', event => {
    toggle(menu.contains(event.target) && menu.getAttribute('aria-expanded') === 'false');
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') toggle(false);
  });
  function mark() {
    document.querySelectorAll('#links a, .saved-link').forEach(a => {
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
