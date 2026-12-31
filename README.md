# ServaKov

[![Kova 0.4.0](site/public/kova-version.svg)](https://github.com/kovalang-org/kova/releases/tag/v0.4.0)

Веб-фреймворк на Kova для сайтов из `.html.md`. Автор редактирует Markdown в `pages/`. Внешний агент читает [SKILL.md](.agents/skills/servakov/SKILL.md) и готовит компоненты, переводы и обработчики в `generated/`. Обычная страница собирается сразу. В ServaKov нет встроенного агента, клиента LLM и фоновых запросов к провайдерам.

[Сайт ServaKov](https://usbashka.github.io/ServaKov/) · [Редактор](https://usbashka.github.io/ServaKov/#example) · [Демогалерея](https://usbashka.github.io/ServaKov/demo/) · [Документация](https://usbashka.github.io/ServaKov/docs/)

## [Скачать ServaKov](https://github.com/USBashka/ServaKov/releases/latest)

В каждом нативном архиве два файла — `servakov` (в Windows `servakov.exe`) и `.agents/skills/servakov/SKILL.md`. Из распакованного каталога выполните `./servakov init mysite` и `./servakov dev mysite`. Для Windows используйте `.\servakov.exe` в PowerShell. Откройте [localhost:3000](http://127.0.0.1:3000/).

| Система | x86-64 | ARM64 |
| --- | --- | --- |
| Linux | [tar.gz](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-linux-x86_64.tar.gz) | [tar.gz](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-linux-arm64.tar.gz) |
| macOS 15+ | — | [Apple Silicon](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-macos-arm64.tar.gz) |
| Windows 11+ | [ZIP](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-windows-x86_64.zip) | [ZIP](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-windows-arm64.zip) |

Kova 0.4.0 также поддерживает Windows Server 2025+ на x86-64. Сборки Windows поставляются без цифровой подписи, сборка macOS без нотариального заверения Apple. Версия компилятора не поддерживает выпуск бинарников для Intel Mac.

Для браузера скачайте [библиотеку WebAssembly](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-browser-wasm.zip) с [примером использования](tools/wasm.md). [SHA256SUMS](https://github.com/USBashka/ServaKov/releases/latest/download/SHA256SUMS) содержит контрольные суммы шести архивов. На Linux сверить скачанные файлы можно командой `sha256sum --check --ignore-missing SHA256SUMS`.

## Сайт ServaKov

[Сайт фреймворка](site/) собран на самом ServaKov. Посмотрите [главную](site/pages/index.html.md), [общую оболочку](site/pages/template.html.md), [документацию](site/pages/docs/index.html.md) и [реализацию редактора](site/generated/components/playground.js). Редактор вызывает те же парсеры Kova, что и CLI, через WebAssembly. Он не отправляет набранный текст на сервер.

Скачайте стандартный архив **Source code (zip)** или **Source code (tar.gz)** в [последнем релизе](https://github.com/USBashka/ServaKov/releases/latest). Внутри есть исходники CLI, сайта, демогалереи и [сравнения серверов](benchmarks/http/). Для сборки сайта потребуются Kova, Make и Python 3.11+. Выполните в корне распакованного проекта или репозитория следующие команды.

```bash
make website
./kova-out/release/servakov serve site
```

Откройте [пример](http://127.0.0.1:3000/#example), [руководство](http://127.0.0.1:3000/docs/) и [результаты замеров](http://127.0.0.1:3000/bench/). Для публикации достаточно содержимого `site/dist/public/`. Готовая сборка сайта автономна. `make playground` обновляет WebAssembly после изменений парсеров.

### GitHub Pages

Команда `make pages` собирает сайт и галерею на трёх языках в `kova-out/pages/` с относительными ссылками. Для публикации перенесите содержимое этого каталога вместе с `.nojekyll` в корень ветки `gh-pages`. Исходники остаются в `master`. На статическом хостинге работают редактор, карусели, поиск, фильтры, избранное и переключение языка. Счётчик просмотров доступен при запуске демо с API.

Сайт и галерея выбирают первый поддерживаемый язык из списка браузера. Для испанского открывается [аргентинская версия](https://usbashka.github.io/ServaKov/es-AR/), для английского — [английская](https://usbashka.github.io/ServaKov/en/). Основной язык и запасной вариант — русский. Прямые ссылки с префиксом языка сохраняют его. Тема следует настройкам системы и меняется вместе с ними. Ручной выбор сохраняется в браузере. В меню языка можно вернуть настройки браузера и системную тему.

Команда `make release` собирает пять нативных архивов и библиотеку WebAssembly в `kova-out/release-assets/`, проверяет архитектуру CLI и пишет `SHA256SUMS`. В релиз на GitHub загружайте только эти семь файлов. GitHub сам добавляет архивы исходного кода по тегу. Сборка релиза независима от сборки демо и сайта. Для запуска `make pages` и `make release` не требуется каталог `.git`.

## Быстрый старт с готовым CLI

Для статического сайта достаточно одного файла `servakov`. Разбор Markdown и YAML реализован на Kova и входит в CLI. С версии 0.2.0 сборщику не нужны Pandoc, Python и PyYAML. Если вы скачали отдельный файл для Linux x86-64, сохраните его под именем `servakov`.

```bash
chmod +x ./servakov
./servakov init journal
./servakov build journal --strict
./servakov dev journal
```

Откройте [локальный сайт](http://127.0.0.1:3000/) и отредактируйте `journal/pages/index.html.md`. Команда `dev` пересоберёт страницу и перезагрузит вкладку. Для статического хостинга скопируйте содержимое `journal/dist/public/`.

| Задача | Что понадобится |
| --- | --- |
| Создать, собрать и запустить сайт без серверного кода | Готовый `servakov` |
| Экспортировать проект с обработчиками, пропустив API | Готовый `servakov` и флаг `--static` |
| Запустить готовый сайт с API | `servakov serve ./dist` и собранный каталог `dist/` для той же платформы |
| Собрать ServaKov из исходников или собрать сайт с API | Установленный компилятор Kova |

## Запуск демо

Готовая [фотогалерея](https://usbashka.github.io/ServaKov/demo/) опубликована на GitHub Pages. Для локального запуска со счётчиком просмотров распакуйте стандартный архив исходников GitHub и выполните следующие команды. Проверено на Linux x86-64 с [Kova 0.3.2](https://github.com/kovalang-org/kova/releases/tag/v0.3.2).

```bash
# Официальная установка актуальной Kova, если её ещё нет
curl -fsSL https://raw.githubusercontent.com/kovalang-org/kova/main/install.sh | sh
kova version

# Из корня ServaKov
kova build --release
./kova-out/release/servakov build demo --strict
./kova-out/release/servakov dev demo
```

С готовым CLI можно запустить исходники демо без компилятора командой `./servakov dev demo --static`. В этом режиме счётчик отключён. Откройте [галерею](http://127.0.0.1:3000/), [английскую версию](http://127.0.0.1:3000/en/), [аргентинскую версию](http://127.0.0.1:3000/es-AR/), [Markdown](http://127.0.0.1:3000/index.md) и [llms.txt](http://127.0.0.1:3000/llms.txt).

### Что попробовать

1. Нажмите «Смотреть фото». Сервер увеличит счётчик. Листайте снимки стрелками и закройте просмотр клавишей Esc.
2. Отметьте фотографию сердечком, откройте «Избранное» и смените язык. Выбор сохраняется в браузере.
3. Примените фильтр «Озёра» и поищите «Италия». Карточки строятся из списка в [русском исходнике](demo/pages/index.html.md).
4. Посмотрите [подробности проекта](http://127.0.0.1:3000/about/). У этой страницы есть [вложенный шаблон](demo/pages/about/template.html.md) и [общая шапка](demo/pages/template.html.md).

В Windows перед заменой исполняемого файла работающего обработчика остановите сервер. После сборки запустите его снова. Статические страницы можно пересобирать во время работы сервера.

## Markdown и llms.txt

Для страницы `/about/` доступны `/about.md`, `/about/index.md` и запрос к `/about/` с заголовком `Accept: text/markdown`. Оба файла входят в статическую сборку. Для главной страницы используйте `/index.md`, для главной на английском — `/en/index.md`. Файл из `public/` сохраняет приоритет, если он занимает короткий адрес.

В `/llms.txt` каждая страница встречается один раз. Сборщик берёт английскую версию (`en`), а при отсутствии готового перевода использует основной язык проекта.

## Свой сайт

В репозитории фреймворка `make install` собирает CLI с помощью Kova и устанавливает его в `~/.local/bin`. Этот каталог должен быть в `PATH`. С уже установленным CLI пропустите первую команду.

```bash
make install
servakov init ../journal
make skill SITE=../journal
servakov dev ../journal --port 3030
```

Отредактируйте `../journal/pages/index.html.md`. Для текста без заданий агент не нужен.

```markdown
---
title: Утро в горах
description: Поход к озеру
---
# Утро в горах

До рассвета мы дошли до **перевала**.
```

Значение `title` задаёт `<title>` вкладки. На самой странице заголовок `<h1>` появится только из строки `# Утро в горах`. Эти два текста могут отличаться.

Для компонента добавьте в документ блок и напишите инструкцию на отдельной строке с `//` и пробелом. Она появится в `servakov plan` и будет удалена из HTML и чистого Markdown. Положите изображения в `public/photos/`.

```markdown
{gallery}
// Покажи снимки в карусели со стрелками и подписями
![Перевал](/photos/pass.webp)
![Озеро](/photos/lake.webp)
{/gallery}
```

Откройте проект во внешнем агенте с поддержкой Skills. `make skill` копирует в него [инструкцию](.agents/skills/servakov/SKILL.md) для агентов, читающих `.agents/skills/`. Для другого клиента укажите этот же файл в его каталоге навыков или передайте файл в контекст. Например, дайте агенту такое задание.

> Примени навык servakov. Прочитай план, реализуй недостающие компоненты и переводы, проверь строгую сборку. Сохрани авторские файлы в pages/ без изменений.

Для английской версии задайте `"languages": ["en"]` в `servakov.json`. Агент получает отдельную задачу на каждую страницу и каждый шаблон. Сравните [исходник](demo/pages/index.html.md), [отметку о выполнении](demo/generated/ru/index.html.md), [перевод](demo/generated/en/index.html.md) и [код компонента](demo/generated/components/gallery.html).

## CLI

| Команда | Результат |
| --- | --- |
| `servakov init [DIR]` | Создаёт каркас и отказывается перезаписывать проект |
| `servakov plan [DIR]` | Пишет в stdout план JSON с инструкциями, языками, хешами и недостающими компонентами |
| `servakov build [DIR]` | Собирает HTML, Markdown, ресурсы, llms.txt и серверные программы |
| `servakov dev [DIR]` | Собирает, следит за файлами и обновляет открытые страницы |
| `servakov serve [DIR]` | Обслуживает готовый проект или отдельный каталог `dist` |
| `servakov version` | Показывает версию фреймворка |

По умолчанию `DIR` обозначает текущий каталог. Параметры `--host` и `-p`/`--port` задают адрес сервера, по умолчанию `127.0.0.1:3000`. Команды `build` и `dev` понимают `--strict` для проверки нерешённых задач и `--force` для обхода кеша. Перед публикацией используйте `--strict`.

`build --static` и `dev --static` пропускают `generated/server/` и удаляют ранее опубликованные обработчики из `dist/api/`. Исходники, кеш обработчиков и `dist/data/` сохраняются. Обычная сборка восстанавливает API. `serve --static` только отключает маршруты API на время работы сервера.

## Настройки сервера в 0.3.0

- `serve` и `dev` держат в памяти до 32 МиБ готовых HTML, Markdown и `llms.txt`. Задайте лимит в МиБ через `--cache-mb N`. Значение `0` отключает этот кеш. Отдельный дисковый кеш сборки сохраняется.
- Файлы с первой строкой `// servakov: worker` обрабатывают запросы в постоянных процессах. По умолчанию запускается один процесс на каждый запрошенный маршрут. Параметр `--workers N` принимает числа от 1 до 16. Обычные программы с `main` по-прежнему запускаются для каждого запроса.
- Для серверных задач смотрите [пример обработчика](demo/generated/server/views.kova) и [формат сообщений](docs/components.md). После обновления версии заново соберите проект с API.

## Автономный запуск

Скопируйте на совместимую машину файл `kova-out/release/servakov` и каталог `demo/dist/`, сохранив права на выполнение. В отдельном каталоге запустите `./servakov serve ./dist --host 127.0.0.1 --port 3000`. Сборочные инструменты, исходники, ключи API и доступ в интернет для этого не нужны. Для работы обработчика просмотров процессу нужно право записи в `dist/data/`. Для внешнего доступа используйте свой HTTPS-прокси и лимиты запросов.

Если нужен только статический сайт, отдавайте **содержимое `dist/public/`** с корня домена. В демо без API скрывается счётчик, а галерея, фильтры, языки и избранное остаются доступны. Никогда не используйте всю папку `dist/` как корень статического сервера.

## Документация и проверка

- [Синтаксис, наследование, кеш и протокол агента](docs/guide.md)
- [Клиентские компоненты и серверные обработчики](docs/components.md)
- [Замеры сборки и времени ответа, методика и исходные данные](docs/benchmarks.md)
- [Сравнение с FastAPI и Axum, воспроизводимый тест](benchmarks/http/README.md)
- [Ресурсы демонстрационного сайта](demo/CREDITS.md)
- [Инструкция для внешнего агента](.agents/skills/servakov/SKILL.md)

`make test` запускает тесты Kova и интеграционные сценарии на Python 3. Для проверок в браузере нужны Python-пакет `playwright` и Chromium. Задайте `CHROMIUM=/путь/к/chromium` либо установите браузер командой `python3 -m playwright install chromium`. Команда `make browser` проверяет галерею, Live Reload, анимацию карусели и сайт фреймворка. Команда `make verify` выполняет весь набор, собирает релиз и проверяет его файлы, контрольные суммы и запуск CLI. Тесты работают на временных копиях, используют свободные порты и автоматически останавливают серверы. Для повторения замеров выполните `make bench` с установленными Kova и Python 3.
