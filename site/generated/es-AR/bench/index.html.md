<!-- servakov: 3c52e0212ba01bf8514ad2bbfc4e9d48c42354d1dac888f3a311fdb307fc6c1f -->
---
title: Rendimiento — ServaKov
description: Entrega de documentos y rendimiento de la API en ServaKov, FastAPI y Axum.
plot: Cargando resultados…
method: Cómo hicimos la prueba
hardware: Usamos HTTP/1.1 en Linux x86-64 con un AMD EPYC 9V45. Los gráficos muestran la mediana de tres rondas. Cambiamos el orden de los servidores en cada una. Después de un calentamiento de 0,3 segundos, medimos 2 segundos con 16 conexiones persistentes y 1 segundo con una sola conexión.
cache: ServaKov 0.3.0 guarda documentos en memoria de forma predeterminada. «Sin caché» usa la misma versión con
servers: Las demás configuraciones usaron sus mecanismos habituales de entrega de archivos con la caché del sistema operativo ya cargada. FastAPI usó StaticFiles con Uvicorn y Axum usó ServeDir.
counter: Todas las implementaciones guardan el contador en un archivo con bloqueo, reemplazo atómico y sincronización con el disco. ServaKov 0.3.0 usa un proceso persistente para atender las solicitudes sucesivas. Las consultas a la API no usan la caché de páginas.
results: Resultados completos en JSON
test_code: Descargá el código de la prueba
no_cache: Sin caché
read: Lecturas de la API
write: Escrituras de la API
fetch_error: No se pudieron cargar los resultados.
load: Carga
many: 16 conexiones
one: 1 conexión
metric: Métrica
rate: Solicitudes/s
median: Mediana
throughput: Cuantas más solicitudes por segundo, mejor. Cada gráfico tiene su propia escala.
latency: Tiempo de respuesta en milisegundos. Cuanto menos, mejor. Cada gráfico tiene su propia escala.
---
{bench}
# Rendimiento

Comparamos cómo entregan páginas ya generadas y gestionan un contador de vistas ServaKov, FastAPI con Uvicorn y Axum en Rust. Los servidores corrieron en la misma máquina y usaron el mismo núcleo. El cliente usó otro núcleo.
{/bench}
