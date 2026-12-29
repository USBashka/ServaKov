(async () => {
  const $ = sel => document.querySelector('#example ' + sel);
  const base = new URL('../', document.currentScript.src).pathname;
  const photoPath = node => base + node.getAttribute('src').slice(1);
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  const editor = $('.editor'), pre = $('pre'), result = $('.output'), live = $('.live');
  const initial = pre.textContent.trimEnd();
  const field = el('textarea'), numbers = el('div','gutter');
  field.value = initial;
  field.wrap = 'off';
  field.spellcheck = false;
  field.maxLength = 10000;
  field.setAttribute('aria-label','Редактор index.html.md');
  pre.setAttribute('aria-hidden','true');
  numbers.setAttribute('aria-hidden','true');
  editor.append(numbers,field);
  const tabs = [...document.querySelectorAll('#example .tabs button')];
  let view = 'preview', page, module, timer;

  function syncScroll() {
    pre.scrollTop = numbers.scrollTop = field.scrollTop;
    pre.scrollLeft = field.scrollLeft;
  }
  function highlight() {
    const lines = field.value.split('\n');
    numbers.textContent = lines.map((_,i)=>i+1).join('\n');
    const fragment = document.createDocumentFragment();
    let yaml = lines[0] === '---';
    lines.forEach((line,i)=>{
      if (line === '---') {
        if (i) yaml = false;
        fragment.append(el('span','tag',line));
      } else if (yaml && line.includes(':')) {
        const pos = line.indexOf(':')+1;
        fragment.append(el('span','key',line.slice(0,pos)),el('span','value',line.slice(pos)));
      } else if (line.trimStart().startsWith('<!--') || (!yaml && /^ {0,3}\/\/(?:\s|$)/.test(line))) {
        fragment.append(el('span','comment',line));
      } else if (!yaml && /^#{1,6}\s/.test(line)) {
        fragment.append(el('span','key',line));
      } else {
        for (const part of line.split(/(\{\/?[\w-]+\}|\*\*.*?\*\*|!?\[.*?\]|\([^)]*\))/g)) {
          const cls = part.startsWith('{')?'tag':part.startsWith('**')?'strong':
            part.startsWith('(')?'value':part.includes('[')?'key':'';
          fragment.append(el('span',cls,part));
        }
      }
      fragment.append('\n');
    });
    pre.replaceChildren(fragment);
    syncScroll();
  }
  function slider(images) {
    const slides = el('div','slides'), strip = el('div','strip'), count = el('span');
    const prev = el('button','prev'), next = el('button','next');
    // Keep the decoded elements. Copy only whitelisted sources and plain alt text.
    const frames = images.map(node => {
      const img = el('img');
      img.alt = node.alt;
      img.draggable = false;
      img.decoding = 'async';
      img.src = photoPath(node);
      return img;
    });
    const ready = frames.map(img => img.decode?.().catch(() => {}));
    let active = 0, target = 0, request = 0, motion;
    function select(index) {
      frames[active].setAttribute('aria-hidden','true');
      frames[index].removeAttribute('aria-hidden');
      active = index;
      count.textContent = (index+1)+' / '+frames.length;
    }
    async function move(direction) {
      const id = ++request;
      target = (target + direction + frames.length) % frames.length;
      await ready[target];
      if (id !== request || !slides.isConnected || target === active) return;
      const from = frames[active], to = frames[target];
      select(target);
      if (!strip.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) {
        motion?.cancel();
        motion = null;
        strip.replaceChildren(to);
        return;
      }
      if (motion && strip.contains(to)) {
        // A quick change of direction should retrace the same partial slide.
        motion.reverse();
        return;
      }
      motion?.cancel();
      const positions = ['translateX(0)', 'translateX(-100%)'];
      if (direction > 0) strip.replaceChildren(from, to);
      else {
        strip.replaceChildren(to, from);
        positions.reverse();
      }
      const animation = strip.animate({transform:positions}, {
        duration:320, easing:'cubic-bezier(.22,.7,.22,1)', fill:'both'
      });
      motion = animation;
      animation.onfinish = () => {
        if (motion !== animation) return;
        strip.replaceChildren(frames[active]);
        animation.cancel();
        motion = null;
      };
    }
    select(0);
    strip.append(frames[0]);
    slides.append(strip);
    if (frames.length === 1) return slides;
    count.setAttribute('aria-live','polite');
    prev.setAttribute('aria-label','Предыдущий снимок');
    next.setAttribute('aria-label','Следующий снимок');
    prev.innerHTML = next.innerHTML = '<svg><use href="'+base+'icons.svg#chevron"/></svg>';
    prev.onclick = () => move(-1);
    next.onclick = () => move(1);
    slides.onkeydown = event => {
      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
      event.preventDefault();
      move(event.key === 'ArrowLeft' ? -1 : 1);
    };
    let start;
    strip.onpointerdown = event => {
      if (!event.isPrimary || event.button !== 0) return;
      start = event;
      strip.setPointerCapture(event.pointerId);
    };
    strip.onpointercancel = () => { start = null; };
    strip.onpointerup = event => {
      if (event.pointerId !== start?.pointerId) return;
      const dx = event.clientX - start.clientX, dy = event.clientY - start.clientY;
      start = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)*1.5) move(dx < 0 ? 1 : -1);
    };
    slides.append(prev,next,count);
    return slides;
  }

  // The CLI supports trusted HTML. This browser example accepts arbitrary input.
  // Read inert nodes and rebuild only text, known tags and bundled photographs.
  const allowed = new Set('h1 h2 h3 h4 h5 h6 p br hr mark strong em del ul ol li pre code blockquote aside table thead tbody tr th td sup'.split(' '));
  const localPhoto = node => ['/lake.webp','/valley.webp','/pass.webp'].includes(node.getAttribute('src'));
  function safe(node) {
    if (node.nodeType === Node.TEXT_NODE) return document.createTextNode(node.data);
    if (node.nodeType !== Node.ELEMENT_NODE) return '';
    if (node.localName==='img') {
      if (!localPhoto(node)) return node.alt || '';
      const image = el('img');
      image.src = photoPath(node);
      image.alt = node.alt;
      return image;
    }
    if (node.localName === 'div' && node.className === 'gallery') {
      const images = [...node.querySelectorAll('img')].filter(localPhoto);
      if (images.length) return slider(images);
    }
    if (!allowed.has(node.localName)) return node.textContent;
    const rendered = el(node.localName);
    for (const child of node.childNodes) rendered.append(safe(child));
    return rendered;
  }
  function output() {
    tabs.forEach(b => b.setAttribute('aria-pressed',String(b.dataset.view===view)));
    if (!page) return;
    result.replaceChildren();
    live.classList.toggle('error',Boolean(page.error));
    live.textContent = page.error ? 'Ошибка' : 'Live';
    if (page.error) {
      result.append(el('p','',page.error));
    } else if (view === 'preview') {
      const template = el('template');
      template.innerHTML = page.body;
      for (const node of template.content.childNodes) result.append(safe(node));
    } else {
      result.append(el('pre','',page[view]));
    }
  }
  function render() {
    if (!module) return;
    try { page = JSON.parse(module.render(field.value)); }
    catch { page = {error:'Не удалось разобрать пример. Проверьте вложенность блоков.'}; }
    output();
  }
  tabs.forEach(b => b.onclick = () => { view = b.dataset.view; output(); });
  field.onscroll = syncScroll;
  field.oninput = () => { highlight(); clearTimeout(timer); timer = setTimeout(render,80); };
  $('#reset').onclick = () => {
    field.value = initial;
    field.scrollTop = field.scrollLeft = 0;
    view='preview';
    highlight();
    render();
  };
  highlight();
  try {
    const {instantiate} = await import(base+'playground/app.js');
    module = await instantiate();
    render();
  } catch {
    page = {error:'Для редактора нужен WebAssembly. Откройте пример через локальный сервер ServaKov.'};
    output();
  }
})();
