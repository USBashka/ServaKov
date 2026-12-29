(() => {
  const root = document.querySelector('.album');
  const get = selector => root.querySelector(selector);
  const labels = root.dataset;
  const heading = get('.original h1').textContent;
  // Keep the content in Markdown. The same list works without client-side JS.
  const photos = Array.from(root.querySelectorAll('.original li'), li => {
    const image = li.querySelector('img');
    return {
      image, id: image.src.split('/').pop().split('.')[0],
      name: li.querySelector('strong').textContent,
      location: li.querySelector('em').textContent,
      category: li.querySelector('code').textContent,
      description: li.lastChild.textContent.trim(),
    };
  });
  const featured = photos.slice(0, 3);
  const sequence = [...photos.slice(3), ...featured];
  const grid = get('.grid');
  const filters = get('.categories');
  const search = get('input');
  const dialog = get('dialog');
  const savings = 'prostor:favorites';
  let saved = new Set();
  try { saved = new Set(JSON.parse(localStorage.getItem(savings) || '[]')); } catch {}
  let category = labels.all;
  let visible = sequence;
  let slide = 0;
  let coverTarget = 0;
  let opened = null;
  let zoomTarget = null;
  let selection = [];
  let pending;
  const onlySaved = () => location.hash === '#favorites';

  function syncHearts() {
    root.querySelectorAll('.love').forEach(button => {
      button.setAttribute('aria-pressed', saved.has(button.dataset.id));
    });
    const badge = document.querySelector('.saved-link b');
    badge.textContent = saved.size;
    badge.hidden = !saved.size;
  }
  root.addEventListener('click', event => {
    const button = event.target.closest('.love');
    if (!button) return;
    const id = button.dataset.id;
    if (saved.has(id)) saved.delete(id);
    else saved.add(id);
    try { localStorage.setItem(savings, JSON.stringify([...saved])); } catch {}
    if (onlySaved()) filter();
    syncHearts();
  });

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const scenes = get('.scenes');
  const zoom = get('.zoom');
  function prepare(image) {
    image.decoding = 'async';
    return image.decode?.().catch(() => {});
  }
  // Keep the previous photo underneath until the new one covers it completely.
  function reveal(panel, image, direction) {
    const previous = panel.lastElementChild;
    if (previous === image) return;
    previous?.getAnimations?.().forEach(animation => animation.cancel());
    image.removeAttribute('aria-hidden');
    if (!previous || !direction || reduced.matches || !image.animate) {
      panel.replaceChildren(image);
      return;
    }
    previous.setAttribute('aria-hidden','true');
    panel.replaceChildren(previous, image);
    let start;
    if (panel === scenes) {
      start = {opacity:0, transform:'translateX(' + direction*3 + '%) scale(1.065)'};
    } else if ([previous, image].some(img => img.naturalHeight > img.naturalWidth)) {
      // Avoid sweeping the empty margins of a portrait across the entire viewer.
      start = {opacity:0, transform:'translateX(' + direction*10 + '%)'};
    } else {
      start = {opacity:1, transform:'translateX(' + direction*100 + '%)'};
    }
    const motion = image.animate([start, {opacity:1, transform:'none'}], {
      duration:300, easing:'cubic-bezier(.22,.7,.22,1)'
    });
    motion.onfinish = () => {
      if (panel.lastElementChild === image) previous.remove();
    };
  }
  featured.forEach((photo, i) => {
    photo.image.dataset.cover = i;
    photo.ready = prepare(photo.image);
  });
  async function showFeature(direction) {
    const index = (coverTarget + direction + featured.length) % featured.length;
    coverTarget = index;
    const photo = featured[index];
    if (direction) {
      await photo.ready;
      if (index !== coverTarget || index === slide) return;
    }
    slide = index;
    reveal(scenes, photo.image, direction);
    get('.feature h1').textContent = photo.name;
    get('.feature .location span').textContent = photo.location;
    get('.feature .love').dataset.id = photo.id;
    get('.meter span').textContent = String(slide + 1).padStart(2, '0');
    get('.meter i').style.setProperty('--progress', (slide + 1) * 100 / featured.length + '%');
    syncHearts();
  }
  get('.meter span:last-child').textContent = String(featured.length).padStart(2, '0');
  get('.feature .next').onclick = () => showFeature(1);
  get('.feature .prev').onclick = () => showFeature(-1);
  get('.view').onclick = () => openPhoto(featured[slide], photos);

  const iconIDs = ['mountains', 'waves', 'trees', 'sky', 'rocks'];
  const categories = [...new Set(sequence.map(photo => photo.category))];
  [labels.all, ...categories].forEach((label, index) => {
    const button = document.createElement('button');
    if (iconIDs[index - 1]) {
      const icon = get('.view svg').cloneNode(true);
      icon.querySelector('use').setAttribute('href', '#' + iconIDs[index - 1]);
      icon.setAttribute('aria-hidden', 'true');
      button.append(icon);
    }
    button.append(label);
    button.onclick = () => {
      category = label;
      filter();
    };
    filters.append(button);
  });
  for (const photo of sequence) {
    const card = get('template').content.firstElementChild.cloneNode(true);
    card.querySelector('img').src = photo.image.src;
    card.querySelector('strong').textContent = photo.name;
    card.querySelector('.caption span').textContent = photo.location;
    card.querySelector('.love').dataset.id = photo.id;
    card.querySelector('.show').onclick = () => openPhoto(photo, visible);
    photo.card = card;
    grid.append(card);
  }
  function filter() {
    const favorites = onlySaved();
    get('.feature').hidden = favorites;
    get('#gallery-title').textContent = favorites ? labels.saved : heading;
    for (const button of filters.children) {
      button.setAttribute('aria-pressed', button.textContent === category);
    }
    const query = search.value.trim().toLocaleLowerCase();
    visible = sequence.filter(photo => {
      const terms = [photo.name, photo.location, photo.category].join(' ').toLocaleLowerCase();
      const matches = (!favorites || saved.has(photo.id))
        && (category === labels.all || category === photo.category) && terms.includes(query);
      photo.card.hidden = !matches;
      return matches;
    });
    get('.count').textContent = visible.length;
    get('.empty').hidden = visible.length > 0;
    get('.empty p').textContent = favorites && !saved.size ? labels.noSaves : labels.empty;
  }
  function toggleSearch(open) {
    get('#search-field').hidden = !open;
    get('.find').setAttribute('aria-expanded', open);
    if (open) search.focus();
    else {
      search.value = '';
      filter();
    }
  }
  function reset() {
    category = labels.all;
    toggleSearch(false);
    if (onlySaved()) window.scrollTo(0, 0);
    if (location.hash === '#gallery') get('#gallery').scrollIntoView();
  }
  window.addEventListener('hashchange', reset);
  get('.empty button').onclick = () => {
    if (onlySaved()) location.hash = 'gallery';
    else reset();
  };
  get('.find').onclick = () => toggleSearch(get('#search-field').hidden);
  get('#search-field button').onclick = () => toggleSearch(false);
  search.oninput = filter;
  search.onkeydown = event => {
    if (event.key === 'Escape') {
      toggleSearch(false);
      get('.find').focus();
    }
  };

  function enlargement(photo) {
    if (!photo.zoom) {
      const image = new Image();
      image.alt = photo.image.alt;
      image.src = photo.image.src;
      photo.zoom = {image, ready:prepare(image)};
    }
    return photo.zoom;
  }
  function neighbor(delta) {
    const i = (selection.indexOf(zoomTarget) + delta + selection.length) % selection.length;
    return selection[i];
  }
  async function openPhoto(photo, options, direction = 0) {
    selection = options;
    zoomTarget = photo;
    const frame = enlargement(photo);
    if (direction) {
      await frame.ready;
      if (zoomTarget !== photo || !dialog.open || opened === photo) return;
    }
    if (selection.length > 1) {
      enlargement(neighbor(1));
      enlargement(neighbor(-1));
    }
    opened = photo;
    reveal(zoom, frame.image, direction);
    get('#photo-title').textContent = photo.name;
    get('.details .location span').textContent = photo.location;
    get('.description').textContent = photo.description;
    get('dialog .love').dataset.id = photo.id;
    get('dialog a').href = frame.image.src;
    get('.stage .prev').hidden = get('.stage .next').hidden = selection.length < 2;
    syncHearts();
    if (!dialog.open) dialog.showModal();
    const counter = get('.views');
    counter.hidden = true;
    if (document.documentElement.hasAttribute('data-static')) return;
    pending?.abort();
    pending = new AbortController();
    try {
      const res = await fetch('/api/views?id=' + encodeURIComponent(photo.id), {method:'POST', signal: pending.signal});
      if (!res.ok) return;
      const stats = await res.json();
      if (opened === photo && Number.isInteger(stats.views)) {
        get('.views span').textContent = stats.views;
        counter.hidden = false;
      }
    } catch { /* The static export also works without the counter. */ }
  }
  function step(delta) {
    if (selection.length < 2) return;
    openPhoto(neighbor(delta), selection, delta);
  }
  get('dialog .next').onclick = () => step(1);
  get('dialog .prev').onclick = () => step(-1);
  get('dialog .close').onclick = () => dialog.close();
  dialog.onclick = event => { if (event.target === dialog) dialog.close(); };
  dialog.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight') step(1);
    if (event.key === 'ArrowLeft') step(-1);
  });
  function swipe(target, move) {
    let x, y;
    target.addEventListener('touchstart', event => {
      x = event.touches[0].clientX;
      y = event.touches[0].clientY;
    }, {passive: true});
    target.addEventListener('touchend', event => {
      const dx = event.changedTouches[0].clientX - x;
      const dy = event.changedTouches[0].clientY - y;
      if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.6) move(dx < 0 ? 1 : -1);
    }, {passive: true});
  }
  swipe(get('.stage'), step);
  swipe(get('.feature'), showFeature);
  get('.original').hidden = true;
  get('.interactive').hidden = false;
  showFeature(0);
  reset();
})();
