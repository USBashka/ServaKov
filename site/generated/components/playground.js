(async () => {
  const $ = sel => document.querySelector('#example ' + sel);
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
    const slides = el('div','slides'), image = el('img'), count = el('span');
    const prev = el('button','prev'), next = el('button','next');
    let index = 0;
    function show(i) {
      index = (i + images.length) % images.length;
      image.src = images[index].getAttribute('src');
      image.alt = images[index].alt;
      count.textContent = (index+1)+' / '+images.length;
    }
    prev.setAttribute('aria-label','Предыдущий снимок');
    next.setAttribute('aria-label','Следующий снимок');
    prev.innerHTML = next.innerHTML = '<svg><use href="/icons.svg#chevron"/></svg>';
    prev.onclick = () => show(index-1);
    next.onclick = () => show(index+1);
    slides.append(image);
    if (images.length>1) slides.append(prev,next,count);
    show(0);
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
      image.src = node.getAttribute('src');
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
    const {instantiate} = await import('/playground/app.js');
    module = await instantiate();
    render();
  } catch {
    page = {error:'Для редактора нужен WebAssembly. Откройте пример через локальный сервер ServaKov.'};
    output();
  }
})();
