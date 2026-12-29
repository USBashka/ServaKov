<!-- servakov: 4f9eee95d7cd7068aa19db98fe57cf0a77c4156dcb16031e55cdca74632bad13 -->
---
title: ServaKov — Framework web con agentes en Kova
description: Escribí en Markdown. ServaKov genera un sitio rápido con componentes, traducciones y una API. Una vez publicado, funciona sin IA.
version: 0.3.1
---
{hero}
# De Markdown a tu sitio web

Un framework web con agentes hecho en **Kova**. Vos escribís el texto y un agente de IA crea los componentes y la API. Tu sitio funciona por su cuenta.
{/hero}

{playground}
## Probalo en tu navegador

```markdown
---
title: Viaje a la montaña
---
# Viaje a la montaña

Tres días junto a los **lagos alpinos**.
{gallery}
// Armá un carrusel con flechas
![Lago de montaña](/lake.webp)
![En el paso de montaña](/pass.webp)
![Valle tranquilo](/valley.webp)
{/gallery}
```
{/playground}

{steps}
## Cómo funciona

### Escribí una página
Guardá el texto en `pages/index.html.md`. Agregá un título, enlaces y una lista. La plantilla general y los estilos se aplican a todas las páginas.

### Conectá un agente
Describí el componente que necesitás en una línea que empiece con `//`. El agente externo lee el SKILL y escribe el código en `generated/`. Tu texto original queda intacto.

### Publicá tu sitio
Subí `dist/public/` a un hosting estático o ejecutá ServaKov con la API. El sitio funciona sin modelo, claves ni conexión a un proveedor de IA.
{/steps}

{start}
## Inicio rápido

Descargá ServaKov para tu sistema. Descomprimí el archivo y ejecutá estos comandos desde esa carpeta.

```bash
./servakov init mysite
./servakov dev mysite
```

Abrí [localhost:3000](http://127.0.0.1:3000/) y editá `mysite/pages/index.html.md`. El navegador se actualiza automáticamente.
{/start}
