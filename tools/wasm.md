# ServaKov for browsers

This WebAssembly library uses the same Kova Markdown and YAML parsers as the CLI. Serve the extracted directory over HTTP with the MIME type `application/wasm` for `app.wasm`. Keep `app.js` and `app.wasm` together.

```html
<script type="module">
  import { instantiate } from './app.js';
  const renderer = await instantiate();
  const result = JSON.parse(renderer.render_localized('# Hello', 'en'));
  console.log(result.error || result.html, result.md);
</script>
```

`render(source)` defaults to Russian. `render_localized(source, locale)` supports `ru`, `en` and `es-AR` and sets the HTML language. Supply the translated content yourself. Successful JSON results include `html`, `body` and `md`. Check `error` before using them.

The browser library knows the sample `gallery` and `note` blocks. Use the native CLI for file-based projects, templates and API handlers. The renderer accepts raw HTML. Sanitize untrusted input before inserting the result into a document.
