// Load before the header so the first paint uses the visitor's color scheme.
(() => {
  const root = document.documentElement;
  const read = key => {
    try { return localStorage.getItem('servakov.' + key); } catch { return null; }
  };
  function save(key, value) {
    try {
      if (value) localStorage.setItem('servakov.' + key, value);
      else localStorage.removeItem('servakov.' + key);
      return true;
    } catch { return false; }
  }
  const system = matchMedia('(prefers-color-scheme: dark)');
  let theme = read('theme');
  function applyTheme() {
    const dark = theme === 'dark' || (theme !== 'light' && system.matches);
    root.dataset.theme = dark ? 'dark' : 'light';
    const button = document.getElementById('theme');
    if (!button) return;
    button.setAttribute('aria-pressed', String(dark));
    const icon = button.querySelector('use');
    icon.setAttribute('href', icon.getAttribute('href').split('#')[0] + (dark ? '#sun' : '#moon'));
    document.getElementById('system-theme').hidden = !theme;
  }
  applyTheme();
  system.addEventListener('change', applyTheme);

  // The generator supplies real alternate URLs, including nested Pages deployments.
  const routes = new Map(Array.from(document.querySelectorAll('link[rel=alternate][hreflang]'),
    link => [link.hreflang, link.href]));
  const language = read('language');
  const current = new URL(location.href);
  function browserLanguage() {
    for (const locale of navigator.languages || [navigator.language]) {
      const base = locale.toLowerCase().split('-')[0];
      const match = base === 'es' ? 'es-AR' : base;
      if (routes.has(match)) return match;
    }
    return 'ru';
  }
  function destination(lang) {
    const url = new URL(routes.get(lang));
    url.search = current.search;
    url.searchParams.delete('svk-lang');
    url.hash = location.hash;
    return url;
  }
  // An explicit translated URL wins over a remembered preference.
  if (root.lang === 'ru' && current.searchParams.get('svk-lang') !== 'ru') {
    const target = routes.has(language) ? language : browserLanguage();
    if (target !== 'ru') {
      location.replace(destination(target));
      return;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const opener = document.querySelector('.language > button');
    const choices = document.getElementById('lang-list');
    const auto = document.getElementById('auto-lang');
    function open(show) {
      choices.hidden = !show;
      opener.setAttribute('aria-expanded', String(show));
    }
    opener.onclick = () => open(choices.hidden);
    document.addEventListener('click', event => {
      if (!opener.contains(event.target)) open(false);
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !choices.hidden) {
        open(false);
        opener.focus();
      }
    });
    function updateLinks() {
      for (const link of choices.querySelectorAll('a')) {
        const lang = link.hreflang || browserLanguage();
        link.href = destination(lang);
        if (link.hreflang === root.lang) link.setAttribute('aria-current', 'page');
        link.onclick = () => {
          const url = destination(lang);
          if (!save('language', link.hreflang) && lang === 'ru') {
            // Prevent immediate redirection back when storage is disabled.
            url.searchParams.set('svk-lang', 'ru');
          }
          link.href = url;
          auto.classList.toggle('active', link === auto);
        };
      }
    }
    updateLinks();
    auto.classList.toggle('active', !language && root.lang === browserLanguage());
    window.addEventListener('hashchange', updateLinks);
    window.addEventListener('languagechange', updateLinks);
    document.getElementById('theme').onclick = () => {
      theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      save('theme', theme);
      applyTheme();
    };
    document.getElementById('system-theme').onclick = () => {
      theme = null;
      save('theme', null);
      applyTheme();
      opener.focus();
    };
    applyTheme();
  });
})();
