<!-- servakov: 5827053bd3eced17a40a5b73ed247a68fb62861ce5d318bfa90407e52a7423de -->
---
title: Documentación — ServaKov
description: Instalación de la CLI, páginas .html.md, plantillas, agentes externos, traducciones, API y caché.
---
# Documentación

ServaKov transforma archivos `.html.md` en un sitio web. De cada página obtenés una versión en HTML y otra en Markdown para leer sin la interfaz. Todo se genera en tu equipo.

## Instalación

[Descargá ServaKov](https://github.com/USBashka/ServaKov/releases/latest) para Linux, macOS o Windows y descomprimí el archivo. En Windows, usá `.\servakov.exe` desde PowerShell. Este ejemplo es para [Linux x86-64](https://github.com/USBashka/ServaKov/releases/latest/download/ServaKov-linux-x86_64.tar.gz).

```bash
tar -xzf ServaKov-linux-x86_64.tar.gz
cd ServaKov-linux-x86_64
./servakov init mysite
./servakov dev mysite
```

La página de inicio está en [localhost:3000](http://127.0.0.1:3000/). Podés mover `servakov` a una carpeta de tu `PATH`. Con ese archivo alcanza para generar y servir un sitio estático.

El archivo incluye la CLI y las instrucciones para el agente. Abrí la [galería de fotos](https://usbashka.github.io/ServaKov/demo/es-AR/) en el navegador. Para verla en tu equipo, descargá [Source code (zip)](https://github.com/USBashka/ServaKov/releases/latest) y descomprimí el proyecto en una carpeta llamada `ServaKov`, junto a la carpeta de la CLI.

```bash
./servakov dev ../ServaKov/demo --static --port 3030
```

Para compilar la CLI, instalá [Kova](https://github.com/kovalang-org/kova) y ejecutá `kova build --release` en la raíz del proyecto. El ejecutable queda en `kova-out/release/`.

## Páginas y plantillas

Reemplazá el contenido de `mysite/pages/index.html.md`. El campo `title` de YAML define el título de la pestaña, `<title>`. Para que aparezca un encabezado `<h1>`, escribí una línea con `#` en el cuerpo de la página. Si la omitís, el título de YAML solo se verá en la pestaña.

```markdown
---
title: Caminata al lago
description: Un recorrido de fin de semana
---
# Primer día

Cruzamos el **paso de montaña**.
```

Escribí la estructura común en `pages/template.html.md`. ServaKov inserta el cuerpo de cada página en `{{content}}`. Primero aplica la plantilla de la sección y después la general. Los archivos de `public/` se sirven desde la raíz del sitio. Agregá `public/style.css` para personalizar el diseño.

```html
<header><a href="{{home}}">{{site}}</a></header>
<main>{{content}}</main>
<footer><a href="{{md_url}}">Markdown</a></footer>
```

## Componentes y traducciones

ServaKov procesa directamente las páginas simples. Para hacer un carrusel, agregá un bloque `{gallery}`. Empezá una línea con `//` y un espacio y escribí la tarea para el agente. La instrucción aparece en `servakov plan` y se omite en el HTML y el Markdown limpio. Guardá las imágenes del ejemplo en `mysite/public/`.

```markdown
{gallery}
// Armá un carrusel con flechas
![Lago de montaña](/lake.webp)
![En el paso de montaña](/pass.webp)
![Valle tranquilo](/valley.webp)
{/gallery}
```

Copiá `.agents/skills/servakov/SKILL.md` del archivo en `mysite/.agents/skills/servakov/SKILL.md` o [descargá las instrucciones por separado](/SKILL.md). Abrí el proyecto en un agente externo compatible con Skills y dale esta tarea.

> Usá la habilidad servakov. Leé el plan, creá los componentes y las traducciones que faltan. Dejá pages/ sin cambios. Verificá la compilación en modo estricto.

Para traducir un original en ruso, configurá `"lang": "ru"` y `"languages": ["en", "es-AR"]` en `servakov.json`. El agente guarda las traducciones en `generated/en/` y `generated/es-AR/` y las vincula al original mediante su hash. Cuando edites el texto, volvé a consultar el plan.

```bash
./servakov plan mysite
./servakov build mysite --strict
```

## Código del servidor

Guardá este código en `mysite/generated/server/hello.kova`. La primera línea activa un proceso persistente. ServaKov genera el bucle que lee las solicitudes y compila el código al construir el sitio. Para este paso necesitás el compilador de Kova en tu PATH.

```kova
// servakov: worker
import std

fn handle(_: String, _: std::Io) String!std::IoError {
    return """{"message":"¡Hola!"}"""
}
```

```bash
./servakov build mysite --strict
./servakov serve mysite --workers 2
```

Abrí la [respuesta de la API](http://127.0.0.1:3000/api/hello). La función recibe una línea de JSON con los campos `method`, `query` y `body`. Devolvé una sola línea de JSON y enviá los registros a stderr. Revisá el código antes de ejecutarlo porque usa los permisos del servidor. Los programas convencionales con `main` se ejecutan una vez por solicitud.

## Caché y publicación

ServaKov guarda los resultados en `.servakov/` y solo vuelve a generar las páginas afectadas. Usá `build --force` para ignorar la caché de compilación. Por defecto, el servidor conserva en memoria hasta 32 MiB de HTML, Markdown y `llms.txt`. Ajustá el límite con `--cache-mb` o usá 0 para desactivar la caché en memoria.

```bash
./servakov build mysite --strict
./servakov serve mysite --cache-mb 64
```

Para usar un servidor independiente, copiá la CLI y toda la carpeta `dist/` con sus permisos de ejecución. Para un hosting estático, ejecutá `./servakov build mysite --static --strict` y publicá solo el contenido de `dist/public/`.

Podés consultar la [URL corta](/es-AR/docs.md) o la [URL completa](/es-AR/docs/index.md) de esta página en Markdown. También podés pedir la página con la cabecera `Accept: text/markdown`. Para la portada en español usá `/es-AR/index.md`. El [índice](/llms.txt) incluye cada página una sola vez en inglés o, si falta la traducción, en el idioma principal del sitio.
