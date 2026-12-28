# Компоненты и обработчики

## Один компонент в нескольких местах

Пусть автор хочет раскрывающиеся примечания с одинаковым оформлением. Документ `pages/index.html.md` может выглядеть так.

```markdown
---
title: В поход
more: Что взять с собой
---
# В поход

{packing}
- Вода
- Карта
- Аптечка
{/packing}
```

Для этого блока создайте `generated/components/packing.html`.

```html
<details class="packing">
  <summary>{{meta.more}}</summary>
  {{content}}
</details>
```

Стили в `generated/components/packing.css` будут загружаться на страницах, где есть этот блок.

```css
.packing { border: 1px solid #cbdbd7; border-radius: 12px; padding: 1em }
.packing summary { cursor: pointer; font-weight: 700 }
```

Можно добавить `generated/components/packing.js` для запоминания состояния. Скрипт загружается с `defer` один раз, даже если на странице несколько одинаковых блоков.

```js
document.querySelectorAll('.packing').forEach((panel, index) => {
  const key = [location.pathname, 'packing', index].join('/');
  panel.open = sessionStorage.getItem(key) === 'open';
  panel.addEventListener('toggle', () => {
    sessionStorage.setItem(key, panel.open ? 'open' : 'closed');
  });
});
```

При сборке CSS и JS попадают в `dist/public/_components/`. Слоты подставляются только в HTML. Данные страницы передавайте через экранированные атрибуты или размеченное содержимое блока. В [демо](../demo/generated/components/gallery.js) галерея читает подписи, изображения и категории из отрендеренного Markdown. Не полагайтесь на порядок выполнения скриптов разных компонентов.

## Сервер на Kova

Для `build` и `dev` с файлами `generated/server/*.kova` нужен установленный `kova`. Даже при попадании в кеш сборщик сверяет версию компилятора. Обработчики компилируются автоматически. Для запуска собранных обработчиков через `serve` достаточно CLI и каталога `dist/`. Если проекту нужен статический экспорт, используйте `servakov build --static --strict` и предусмотрите в клиенте работу без API.

Файл `generated/server/echo.kova` определяет адрес `/api/echo`. Поддерживаются плоские имена в snake_case. Каждый файл представляет собой самостоятельную программу Kova со стандартной библиотекой. На каждое обращение процесс получает один объект JSON через stdin и возвращает один документ JSON через stdout. Строки журналов отправляйте в stderr.

```json
{
  "method": "POST",
  "query": {"name": "Ира"},
  "body": "Добрый день"
}
```

`method` принимает `GET` или `POST`. `query` содержит декодированные параметры URL, при повторении сохраняется последнее значение. `body` содержит текст UTF-8. Если клиент отправил JSON, разберите эту строку вторым вызовом `json::deserialize`.

```kova
import std
import std::fs
import std::json
import std::serde
import std::stdout

struct Request implements serde::Deserialize {
    query: Map<String, String> #key("query"),
    body: String #key("body"),
}

fn main(io: std::Io) !std::IoError {
    var input = fs::FileReader.stdin(io)
    let request = json::deserialize<Request>(try input->read_all(1024 * 1024, io))
    if request.error != null {
        return std::IoError.BadBody
    }
    let name = request.query.get("name") ?? "Гость"
    let reply = json::serialize("${name}, ${request.body}")
    if reply.error != null {
        return std::IoError.BadBody
    }
    try stdout::print(reply, io)
}
```

Соберите проект и запустите сервер из корня сайта.

```bash
servakov build --strict
servakov serve --port 3030
```

В другом терминале проверьте ответ.

```bash
curl -X POST --data-binary 'добрый день' 'http://127.0.0.1:3030/api/echo?name=Ira'
# "Ira, добрый день"
```

В [обработчике галереи](../demo/generated/server/views.kova) метод GET возвращает число открытий снимка, а POST увеличивает его. Чтение и запись защищены файловой блокировкой. Клиент переживает отсутствие API на статическом хостинге.

## Границы выполнения

- Сборщик копирует программу в рабочий кеш перед `kova check` и `kova build --release`. Автоформатирование Kova не меняет исходный файл обработчика.
- Сервер запускает готовый бинарник из `dist/api/` без shell. Для него создаётся каталог `dist/data/<name>/`, используемый как текущий. Окружение очищается. Выделенный каталог не ограничивает системные права программы. Проверяйте код от агента перед запуском. Работайте от непривилегированного пользователя и изолируйте недоверенные проекты.
- Содержимое `pages/`, `generated/`, кеш, программы и файлы состояния недоступны как статические ресурсы. Через HTTP публикуется только `dist/public/`. Секреты нельзя класть в `public/` или выводить в шаблоны.
- Обработчик поддерживает текстовое тело до 64 КиБ и время исполнения до 5 секунд. Нормальный ответ имеет статус 200 и тип `application/json`. Сообщения о прикладных ошибках передавайте в JSON. Слишком большое тело приводит к 413, некорректный UTF-8 к 400, ошибка запуска или неверный ответ обработчика к 502.
- Реализация рассчитана на небольшие сайты. Сборка держит публикуемые файлы в памяти, отдельный файл ограничен 64 МиБ. Сервис не предоставляет TLS, ограничение частоты запросов, пользовательские сессии и песочницу обработчиков. Для внешней публикации учитывайте эти границы и стоимость отдельного процесса на обращение.
