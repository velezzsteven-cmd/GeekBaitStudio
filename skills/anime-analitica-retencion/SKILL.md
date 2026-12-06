---
name: anime-analitica-retencion
description: Analiza 1 vez por semana las métricas reales de tus videos publicados (vistas, retención a 3s, % completado, comentarios) y actualiza aprendizajes_retencion.md para que anime-guionista, anime-resumen-capitulo y anime-planificador-lotes apliquen los ganchos y formatos ganadores. Usar con Gemini 4 Carbon (o inherit).
---

# Skill: anime-analitica-retencion (Mejora Continua Semanal · Modelo `Gemini 4 Carbon`)

## Propósito
Evitar repetir 30 días seguidos un gancho, duración o formato que no retiene. Cada 7 días toma tus métricas reales y destila reglas concretas y ultra cortas (≤ 35 líneas) en `aprendizajes_retencion.md` para que los guionistas las lean sin inflar contexto.

## Entrada esperada
Cualquiera de estas opciones (lo que el usuario pegue o comparta):
- Lista rápida en texto de los últimos 7–25 videos: `título/slug | formato (9:16 S/M o recap 4:3) | plataforma | vistas | retención 3s % | % promedio visto | comentarios/guardados`.
- O captura de pantalla / CSV exportado de TikTok Studio, YouTube Studio o Meta Business Suite.

## Análisis en 4 bloques concretos
1. **Top 3 ganadores de la semana:** qué patrón de gancho (primeros 3s), duración y tema disparó la retención y los guardados.
2. **Bottom 3 (qué cortar):** qué formato, voz o estructura perdió audiencia antes de los 5 segundos.
3. **Ajuste de mezcla semanal:** proporción recomendada para los próximos 7 días (ej. subir `estreno_9x16 S` de 50% a 70%, o priorizar recaps de isekai/shonen).
4. **3 reglas operativas nuevas** (frases imperativas de 1 línea) listas para que `anime-guionista` y `anime-resumen-capitulo` las sigan.

## Entregables en disco
1. `%USERPROFILE%\Desktop\anime_studio\reportes_semanales\semana_YYYY-MM-DD.md` *(análisis completo de la semana)*.
2. `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md` *(sobrescrito y mantenido siempre ≤ 35 líneas con: `Ganchos ganadores`, `Evitar`, `Duración/voz óptima` y `Temas con mayor tracción`)*.

## Salida al usuario (máx. 6 líneas)
- Resumen con el hallazgo #1 de la semana y el cambio principal recomendado para los próximos 7 días.
- Enlaces a `aprendizajes_retencion.md` y al reporte semanal.
