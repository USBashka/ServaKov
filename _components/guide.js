document.querySelectorAll('.manual article h2').forEach(heading=>{
  const link=document.createElement('a');
  link.href='#'+heading.id;
  link.textContent=heading.textContent;
  document.querySelector('.manual nav').append(link);
});
