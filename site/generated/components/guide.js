document.querySelectorAll('.manual article h2').forEach(heading=>{
  const link=document.createElement('a');
  link.href='#'+heading.id;
  link.textContent=heading.textContent;
  document.querySelector('.manual nav').append(link);
});

// A link may have been opened in another language before the initial redirect.
if (location.hash) {
  const sections = [
    ['установка','installation','instalación'],
    ['страницы-и-шаблоны','pages-and-templates','páginas-y-plantillas'],
    ['компоненты-и-переводы','components-and-translations','componentes-y-traducciones'],
    ['серверные-обработчики','server-handlers','código-del-servidor'],
    ['кеш-и-публикация','caching-and-deployment','caché-y-publicación']
  ];
  const index = sections.findIndex(group => group.some(id => '#' + encodeURIComponent(id) === location.hash));
  const heading = document.querySelectorAll('.manual article h2')[index];
  if (heading && location.hash !== '#' + encodeURIComponent(heading.id)) {
    location.replace('#' + heading.id);
  }
}
