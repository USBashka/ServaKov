<!-- servakov: 5827053bd3eced17a40a5b73ed247a68fb62861ce5d318bfa90407e52a7423de -->
---
title: Documentation — ServaKov
description: Installing the CLI, writing .html.md pages, using templates, external agents, translations, the API and caching.
---
# Documentation

ServaKov turns `.html.md` files into a website. Every page includes both HTML and a readable Markdown version. The build runs locally.

## Installation

[Download ServaKov](https://github.com/USBashka/ServaKov/releases/latest) for Linux, macOS or Windows and extract the archive. On Windows, run `.\servakov.exe` in PowerShell. Here is an example for [Linux x86-64](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-linux-x86_64.tar.gz).

```bash
tar -xzf ServaKov-linux-x86_64.tar.gz
cd ServaKov-linux-x86_64
./servakov init mysite
./servakov dev mysite
```

The starter page is available at [localhost:3000](http://127.0.0.1:3000/). You can move `servakov` to a directory on your `PATH`. This one file is enough to build and serve static sites.

The archive includes the CLI and an agent skill. Open the [photo gallery](https://usbashka.github.io/ServaKov/demo/en/) in your browser. To run it locally, download [Source code (zip)](https://github.com/USBashka/ServaKov/releases/latest) and extract the project into a sibling directory named `ServaKov`.

```bash
./servakov dev ../ServaKov/demo --static --port 3030
```

To build the CLI yourself, install [Kova](https://github.com/kovalang-org/kova) and run `kova build --release` from the project root. Find the binary in `kova-out/release/`.

## Pages and templates

Replace the contents of `mysite/pages/index.html.md`. The YAML field `title` sets the browser tab title, `<title>`. Write a line starting with `#` in the body to create a visible `<h1>`. If you skip that line, the YAML title stays out of the page body.

```markdown
---
title: A hike to the lake
description: A weekend route
---
# Day one

We cross the **mountain pass**.
```

Put your shared layout in `pages/template.html.md`. ServaKov inserts each page body into `{{content}}`. A section template wraps its pages before the outer template is applied. Files in `public/` are served from the site root. Add `public/style.css` to customize the design.

```html
<header><a href="{{home}}">{{site}}</a></header>
<main>{{content}}</main>
<footer><a href="{{md_url}}">Markdown</a></footer>
```

## Components and translations

ServaKov renders plain pages directly. To add a carousel, use a `{gallery}` block. Start a new line with `//` and a space, then describe the task. This instruction appears in `servakov plan` and is omitted from HTML and clean Markdown. Put the example images in `mysite/public/`.

```markdown
{gallery}
// Make a carousel with arrow buttons
![Mountain lake](/lake.webp)
![At the pass](/pass.webp)
![Quiet valley](/valley.webp)
{/gallery}
```

Copy `.agents/skills/servakov/SKILL.md` from the archive to `mysite/.agents/skills/servakov/SKILL.md` or [download the skill separately](/SKILL.md). Open the project in an external agent that supports skills and give it this task.

> Use the servakov skill. Read the plan and create the missing components and translations. Keep pages/ unchanged. Verify the strict build.

For a Russian source, set `"lang": "ru"` and `"languages": ["en", "es-AR"]` in `servakov.json`. The agent stores translations in `generated/en/` and `generated/es-AR/` and ties them to source hashes. Run the plan again after editing the original.

```bash
./servakov plan mysite
./servakov build mysite --strict
```

## Server handlers

Save the following code in `mysite/generated/server/hello.kova`. The first line enables a persistent process. ServaKov generates the request loop and compiles the handler during the build. The Kova compiler must be on your PATH for this step.

```kova
// servakov: worker
import std

fn handle(_: String, _: std::Io) String!std::IoError {
    return """{"message":"Hello!"}"""
}
```

```bash
./servakov build mysite --strict
./servakov serve mysite --workers 2
```

Open the [API response](http://127.0.0.1:3000/api/hello). The function receives a single line of JSON with `method`, `query` and `body`. Return one line of JSON. Send logs to stderr. Review the code before running it because handlers have the server’s permissions. Regular programs with `main` run once per request.

## Caching and deployment

The builder stores results in `.servakov/` and rebuilds only affected pages. Use `build --force` to bypass the build cache. By default the server keeps up to 32 MiB of HTML, Markdown and `llms.txt` in memory. Change the limit with `--cache-mb` or set it to 0 to disable the memory cache.

```bash
./servakov build mysite --strict
./servakov serve mysite --cache-mb 64
```

For a standalone server, copy the CLI and the entire `dist/` directory, preserving executable permissions. For static hosting, run `./servakov build mysite --static --strict` and publish only the contents of `dist/public/`.

Open the [short Markdown URL](/en/docs.md) or the [full URL](/en/docs/index.md) for this page. You can also request the page with the `Accept: text/markdown` header. The English home page uses `/en/index.md`. The [page index](/llms.txt) lists each page once in English, falling back to the primary language if a translation is missing.
