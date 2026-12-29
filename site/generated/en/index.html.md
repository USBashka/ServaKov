<!-- servakov: 4f9eee95d7cd7068aa19db98fe57cf0a77c4156dcb16031e55cdca74632bad13 -->
---
title: ServaKov — An agentic web framework built with Kova
description: Write pages in Markdown. ServaKov builds a fast site with components, translations and an API. It runs without AI.
version: 0.3.1
---
{hero}
# From Markdown to a live site

An agentic web framework built with **Kova**. You write the text. An AI agent builds the components and API. Your site runs on its own.
{/hero}

{playground}
## Try it in your browser

```markdown
---
title: A trip to the mountains
---
# A trip to the mountains

Three days by the **alpine lakes**.
{gallery}
// Make a carousel with arrow buttons
![Mountain lake](/lake.webp)
![At the pass](/pass.webp)
![Quiet valley](/valley.webp)
{/gallery}
```
{/playground}

{steps}
## How it works

### Write a page
Save your text in `pages/index.html.md`. Add a heading, links and a list. A shared template and styles apply to every page.

### Connect an agent
Describe your component on a line starting with `//`. Your external agent reads the SKILL and writes code in `generated/`. Your source stays intact.

### Publish your site
Upload `dist/public/` to a static host or run ServaKov with the API. The finished site runs without a model, API keys or a connection to an AI provider.
{/steps}

{start}
## Quick start

Download ServaKov for your platform. Extract the archive and run these commands from its directory.

```bash
./servakov init mysite
./servakov dev mysite
```

Open [localhost:3000](http://127.0.0.1:3000/) and edit `mysite/pages/index.html.md`. The browser reloads automatically.
{/start}
