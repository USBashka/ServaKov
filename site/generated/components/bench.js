(async () => {
  const panel = document.querySelector('#plot');
  const stacks = {ServaKov:'ServaKov 0.3', NoCache:'Без кеша', '0.2.0':'ServaKov 0.2',FastAPI:'FastAPI', Axum:'Rust · Axum'};
  const titles = {html:'HTML',md:'Markdown',read:'Чтение API',write:'Запись API'};
  const average = arr => arr.sort((a,b)=>a-b)[Math.floor(arr.length/2)];
  const value = (n,decimals=0)=>n.toLocaleString('ru-RU',{minimumFractionDigits:decimals,maximumFractionDigits:decimals});
  let data;
  try {
    const response = await fetch(new URL('../results.json', document.currentScript.src));
    data = await response.json();
  } catch {
    panel.textContent = 'Не удалось загрузить результаты измерений.';
    return;
  }
  panel.innerHTML = '<div class="bar-tools"><div role="group" aria-label="Нагрузка"><button data-mode="c16">16 соединений</button><button data-mode="c1">1 соединение</button></div><div role="group" aria-label="Показатель"><button data-key="rps">Запросы/с</button><button data-key="p50_us">Медиана</button><button data-key="p95_us">p95</button></div></div><p></p><div class="charts"></div>';
  let mode='c16', key='rps';
  const buttons = panel.querySelectorAll('button');
  function show() {
    const rate = key==='rps';
    for (const button of buttons) {
      button.setAttribute('aria-pressed',String(button.dataset.mode===mode || button.dataset.key===key));
    }
    panel.querySelector('p').textContent = (rate?'Больше запросов в секунду — лучше.':'Время ответа в миллисекундах. Меньше — лучше.')+' У каждого графика свой масштаб.';
    const plots = panel.querySelector('.charts');
    plots.replaceChildren();
    for (const [id,label] of Object.entries(titles)) {
      const series = [];
      for (const [name,text] of Object.entries(stacks)) {
        const readings = data.trials.filter(t=>t.stack===name && t.results[id]).map(t=>t.results[id][mode][key]);
        if (readings.length) series.push([text,average(readings)]);
      }
      const max = Math.max(...series.map(s=>s[1]));
      const chart = document.createElement('section');
      const title = document.createElement('h3');
      title.textContent=label;
      chart.append(title);
      for (const [name,n] of series) {
        const row = document.createElement('div');
        row.innerHTML='<span></span><i><em></em></i><b></b>';
        row.firstChild.textContent = name;
        row.querySelector('em').style.width = (100*n/max)+'%';
        row.lastChild.textContent = rate?value(n):value(n/1000,3);
        chart.append(row);
      }
      plots.append(chart);
    }
  }
  buttons.forEach(button => button.onclick = () => {
    key = button.dataset.key || key;
    mode = button.dataset.mode || mode;
    show();
  });
  show();
})();
