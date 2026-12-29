(() => {
  const $ = sel => document.querySelector(sel);
  const icons = new URL('../icons.svg', document.currentScript.src).pathname;
  const theme = $('#theme'), menu = $('#menu'), nav = $('#nav'), toast = $('#toast');
  const apply = dark => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    theme.setAttribute('aria-pressed',String(dark));
    theme.querySelector('use').setAttribute('href',icons+'#'+(dark?'sun':'moon'));
  };
  try { apply(localStorage.getItem('servakov.theme') === 'dark'); } catch { apply(false); }
  theme.onclick = () => {
    apply(document.documentElement.dataset.theme !== 'dark');
    try { localStorage.setItem('servakov.theme',document.documentElement.dataset.theme); } catch {}
  };
  function toggle(open) {
    menu.setAttribute('aria-expanded',String(open));
    nav.classList.toggle('open',open);
  }
  menu.onclick = () => toggle(!nav.classList.contains('open'));
  document.addEventListener('keydown',e => {
    if (e.key === 'Escape' && nav.classList.contains('open')) { toggle(false); menu.focus(); }
  });
  document.addEventListener('click',e => { if (!menu.contains(e.target)) toggle(false); });
  nav.querySelectorAll('a').forEach(link => {
    if (link.pathname === location.pathname && !link.hash) link.setAttribute('aria-current','page');
  });
  document.querySelectorAll('article pre,.start pre').forEach(pre => {
    const button = document.createElement('button');
    button.className = 'icon';
    button.setAttribute('aria-label','Копировать код');
    button.dataset.copy = pre.innerText.trim();
    button.innerHTML = '<svg><use href="'+icons+'#copy"/></svg>';
    pre.append(button);
  });
  let timer;
  document.addEventListener('click',async e=>{
    const button = e.target.closest('[data-copy],#copy');
    if (!button) return;
    const value = button.dataset.copy ?? $('.editor textarea')?.value;
    if (!value) return;
    let ok = false;
    try { await navigator.clipboard.writeText(value); ok = true; }
    catch {
      const field = document.createElement('textarea');
      field.value = value;
      field.style.position = 'fixed';
      field.style.opacity = '0';
      document.body.append(field);
      field.select();
      ok = document.execCommand('copy');
      field.remove();
      button.focus();
    }
    const use = button.querySelector('use');
    if (ok) {
      use.setAttribute('href',icons+'#check');
      setTimeout(()=>use.setAttribute('href',icons+'#copy'),1600);
    }
    clearTimeout(timer);
    toast.textContent = ok ? 'Скопировано' : 'Выделите текст и скопируйте вручную';
    toast.classList.add('show');
    timer = setTimeout(()=>toast.classList.remove('show'),2000);
  });
})();
