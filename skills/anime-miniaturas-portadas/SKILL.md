---
name: anime-miniaturas-portadas
description: Genera automáticamente portadas/miniaturas PNG de alto contraste (1280x720 para YouTube estándar en recaps 4:3 y 1080x1920 para TikTok/Reels/Shorts) extrayendo el mejor frame del video final y estampando titular corto con Python + Pillow ($0 costo externo). Usar con modelo flash.
---

# Skill: anime-miniaturas-portadas (Portadas Automáticas $0 · Modelo `flash`)

Script fijo: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\generar_portadas.py`

## Propósito
Ahorrar 10–15 min/día de edición manual en Canva/CapCut generando portadas listas para publicar apenas termina el render del MP4:
- **`portada_vertical_9x16.png` (`1080×1920`):** portada para TikTok, Reels y YouTube Shorts (zona segura central para que no la tape la UI).
- **`miniatura_youtube_16x9.png` (`1280×720`):** miniatura de alto contraste para YouTube estándar (obligatoria para `recap_4x3` y videos `L` >180s).

## Cómo ejecutarla
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\generar_portadas.py "<EP_DIR>" --titulo "TEXTO CORTO 2-5 PALABRAS" --etiqueta "CAP. 1"
```
- **Parámetros opcionales:**
  - `--titulo`: titular de alto impacto (2–5 palabras en MAYÚSCULAS; si se omite, toma un titular corto desde `episodio.json`).
  - `--etiqueta`: badge superior opcional (ej. `ESTRENO`, `CONFIRMADO`, `RESUMEN CAP. 1`).
  - `--segundo`: segundo exacto del MP4 para extraer el frame (por defecto extrae el frame del gancho inicial en `1.2 s`, donde ya está el plano más llamativo).
  - `--formato`: `ambas` (por defecto), `9x16` o `16x9`.
- **Salida en disco:** `%USERPROFILE%\Desktop\anime_studio\entregas\<slug>\portada_vertical_9x16.png` y/o `miniatura_youtube_16x9.png`.

## Reglas de diseño y QC
1. Titular máximo **4–5 palabras** (legible en pantalla de celular).
2. Abrir la imagen generada con `read_file` para verificar que el texto no tape rostros clave ni se corte en los bordes.
3. Si el frame en `1.2 s` tiene desenfoque de transición, re-ejecutar **máximo 1 vez** con `--segundo 2.2` o `--segundo 4.0`.

## Salida al coordinador (máx. 3 líneas)
- Enlaces a los PNG generados en `entregas\<slug>\` + confirmación de lectura visual `OK`.
