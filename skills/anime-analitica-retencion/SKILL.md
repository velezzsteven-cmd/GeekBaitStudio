---
name: anime-analitica-retencion
description: Analiza 1 vez por semana las métricas reales de tus videos publicados (vistas, retención a 3s, % completado, comentarios) y actualiza aprendizajes_retencion.md para que anime-guionista, anime-resumen-capitulo y anime-planificador-lotes apliquen los ganchos y formatos ganadores. Usar con Gemini 4 Carbon (o inherit).
---

# Skill: anime-analitica-retencion (Mejora Continua Semanal · `anime-analitica-agent` · Modelo `Gemini 4 Carbon`)

## Propósito y momento de ejecución
Evitar repetir semanas enteras un gancho, título, duración o formato que no retiene.
- **Cuándo ejecutarla (regla semanal):** Correrla **como primera tarea de la semana el mismo día en que se renuevan los tokens/cuota**, antes de lanzar `radar-estrenos-tendencias` y `anime-planificador-lotes`, para aprovechar las capacidades completas y que toda la semana nazca optimizada.
- Destila reglas concretas y ultra cortas (**≤ 40 líneas**) en `aprendizajes_retencion.md` para retroalimentar a **`anime-guionista`**, **`anime-resumen-capitulo`**, **`anime-planificador-lotes`**, **`anime-distribuidor-redes`** y **`anime-miniaturas-portadas`** sin inflar contexto.

## Recolección automática de métricas (`browser` · modelo `flash`)
Por defecto, el subagente `anime-analitica-agent` entra directamente con `browser` (`flash`) a los paneles de analítica de los últimos 7 días:
1. **YouTube Studio (`@GeekBaitStudio`):** `https://studio.youtube.com/channel/<YOUTUBE_CHANNEL_ID>/analytics/tab-overview/period-week` (y pestaña Contenido / Shorts: vistas, % visto / retención, CTR, comentarios).
2. **TikTok Studio (`@geekbaitstudio`):** `https://www.tiktok.com/tiktokstudio/analytics` (vistas, tiempo promedio visto, % completado, comentarios, guardados/compartidos).
3. **Meta Business Suite (Facebook `GeekBaitStudio` + Instagram `@geekbaitstudio`):** `https://business.facebook.com/latest/insights/content_summary?asset_id=<META_ASSET_ID>` (reproducciones, alcance, retención/tiempo promedio, interacciones y compartidos en FB e IG).
*(Respaldo manual: si el usuario pega una tabla, capturas o CSV exportado, usar esa entrada directamente sin abrir `browser`.)*

## Análisis en 5 bloques concretos
1. **Top 3 ganadores de la semana:** qué gancho (primeros 3 s), título, portada, duración y tema disparó vistas, retención y compartidos/guardados.
2. **Bottom 3 (qué cortar):** qué formato, voz, título o estructura perdió audiencia antes de los 5 segundos.
3. **Títulos, descripciones y doble gancho:** qué títulos llamativos, preguntas detonadoras y hashtags trajeron más clics y comentarios (para `anime-distribuidor-redes` y `anime-miniaturas-portadas`).
4. **Ajuste de mezcla semanal:** proporción recomendada para los próximos 7 días (ej. subir `estreno_9x16 XS/S` o priorizar ciertos nichos/horarios).
5. **3–5 reglas operativas nuevas** (frases imperativas de 1 línea) listas para aplicar de inmediato en el siguiente lote.

## Entregables en disco
1. `%USERPROFILE%\Desktop\anime_studio\reportes_semanales\semana_YYYY-MM-DD.md` *(análisis completo de la semana con tabla comparativa por plataforma)*.
2. `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md` *(sobrescrito y mantenido siempre **≤ 40 líneas** con: `Ganchos ganadores (0–3 s)`, `Títulos, descripciones y portadas con mayor CTR`, `Evitar / Cortar`, `Formato, duración y voz óptimos` y `Temas y horarios con mayor tracción`)*.

## Salida al usuario (máx. 6 líneas)
- Resumen con el hallazgo #1 de la semana y el cambio principal recomendado para los próximos 7 días.
- Enlaces a `aprendizajes_retencion.md` y al reporte semanal.
