<!-- servakov: 5827053bd3eced17a40a5b73ed247a68fb62861ce5d318bfa90407e52a7423de -->
---
title: Документация — ServaKov
description: Установка CLI, исходники .html.md, шаблоны, внешние агенты, переводы, API и кеш.
---
# Документация

ServaKov превращает файлы `.html.md` в сайт. На выходе у каждой страницы есть HTML и версия для чтения в Markdown. Сборка выполняется локально.

## Установка

[Скачайте ServaKov](https://github.com/USBashka/ServaKov/releases/latest) для Linux, macOS или Windows и распакуйте архив. В Windows используйте `.\servakov.exe` в PowerShell. Пример для [Linux x86-64](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-linux-x86_64.tar.gz).

```bash
tar -xzf ServaKov-linux-x86_64.tar.gz
cd ServaKov-linux-x86_64
./servakov init mysite
./servakov dev mysite
```

Стартовая страница доступна на [localhost:3000](http://127.0.0.1:3000/). Файл `servakov` можно перенести в каталог из `PATH`. Для работы со статическим сайтом достаточно этого файла.

Архив содержит CLI и инструкцию для агента. Откройте [фотогалерею](https://usbashka.github.io/ServaKov/demo/) в браузере. Для локального запуска скачайте [Source code (zip)](https://github.com/USBashka/ServaKov/releases/latest) и распакуйте исходники в соседнюю папку `ServaKov`.

```bash
./servakov dev ../ServaKov/demo --static --port 3030
```

Для сборки самого CLI из исходников установите [Kova](https://github.com/kovalang-org/kova), затем выполните `kova build --release` в корне проекта. Бинарник появится в `kova-out/release/`.

## Страницы и шаблоны

Замените содержимое `mysite/pages/index.html.md`. Поле `title` в YAML задаёт заголовок вкладки `<title>`. Видимый заголовок `<h1>` задаёт строка с `#` в теле страницы. Если её пропустить, на странице не появится заголовок из YAML.

```markdown
---
title: Поход к озеру
description: Маршрут на выходные
---
# Первый день

Идём через **перевал**.
```

Напишите в `pages/template.html.md` общую разметку. ServaKov подставит тело каждой страницы в `{{content}}`. Шаблон внутри раздела оборачивает его страницы перед применением общего шаблона. Файлы из `public/` доступны от корня сайта. Для своего оформления добавьте `public/style.css`.

```html
<header><a href="{{home}}">{{site}}</a></header>
<main>{{content}}</main>
<footer><a href="{{md_url}}">Markdown</a></footer>
```

## Компоненты и переводы

Обычную страницу ServaKov рендерит сразу. Для карусели добавьте блок `{gallery}`. Начните отдельную строку с `//` и пробела, затем напишите задачу для агента. Инструкция появится в `servakov plan` и исчезнет из HTML и чистого Markdown. Поместите изображения из этого примера в `mysite/public/`.

```markdown
{gallery}
// Сделай карусель со стрелками
![Горное озеро](/lake.webp)
![На перевале](/pass.webp)
![Тихая долина](/valley.webp)
{/gallery}
```

Скопируйте `.agents/skills/servakov/SKILL.md` из архива в `mysite/.agents/skills/servakov/SKILL.md` или [скачайте инструкцию отдельно](/SKILL.md). Откройте проект во внешнем агенте, который поддерживает Skills, и передайте задание.

> Используй навык servakov. Прочитай план, создай недостающие компоненты и переводы. Не изменяй pages/. Проверь строгую сборку.

Для перевода на английский задайте `"languages": ["en"]` в `servakov.json`. Сохраните основной язык `"lang": "ru"`. Агент разместит переводы в `generated/en/` и свяжет их с оригиналами по хешу. После изменения текста повторите план.

```bash
./servakov plan mysite
./servakov build mysite --strict
```

## Серверные обработчики

Положите следующий код в `mysite/generated/server/hello.kova`. Пометка в первой строке включает постоянный процесс. ServaKov сгенерирует цикл чтения запросов и скомпилирует обработчик при сборке. Для этого в PATH нужен компилятор Kova.

```kova
// servakov: worker
import std

fn handle(_: String, _: std::Io) String!std::IoError {
    return """{"message":"Привет!"}"""
}
```

```bash
./servakov build mysite --strict
./servakov serve mysite --workers 2
```

Откройте [ответ API](http://127.0.0.1:3000/api/hello). Функция получает одну строку JSON с полями `method`, `query` и `body`. Верните один JSON без переносов строк. Отправляйте логи в stderr. Обработчики запускаются с правами сервера, поэтому проверяйте их код перед запуском. Для обычных программ с `main` сохранён запуск на каждый запрос.

## Кеш и публикация

Сборщик хранит результаты в `.servakov/` и пересобирает только затронутые страницы. Команда `build --force` игнорирует кеш сборки. Во время работы сервер по умолчанию загружает в память до 32 МиБ HTML, Markdown и `llms.txt`. Измените лимит флагом `--cache-mb`, значение 0 отключает кеш в памяти.

```bash
./servakov build mysite --strict
./servakov serve mysite --cache-mb 64
```

Для отдельного сервера скопируйте CLI и весь каталог `dist/` с правами на исполнение. Для статической публикации выполните `./servakov build mysite --static --strict` и разместите на хостинге только содержимое `dist/public/`.

У страницы `/docs/` есть два адреса Markdown — [короткий](/docs.md) и [полный](/docs/index.md). Можно также отправить запрос к самой странице с заголовком `Accept: text/markdown`. Для главной страницы используйте `/index.md`. В [списке страниц](/llms.txt) каждой странице соответствует одна запись на английском или, если перевода нет, на основном языке сайта.
