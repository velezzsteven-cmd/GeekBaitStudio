---
name: anime-distribuidor-redes
description: Crea paquetes diferenciados (tiktok.md, youtube.md, facebook.md) directamente desde episodio.json — corre en paralelo al productor — adaptados tanto a estrenos 9:16 (@sectoranimetv) como a resúmenes de capítulo 4:3 (@z7resumendeanime, máx. 4:30). Usar con modelo flash_lite.
---

# Skill: anime-distribuidor-redes (Soporta `estreno_9x16` y `recap_4x3` · Modelo `flash_lite`)

## Reglas de bajo consumo y paralelismo
- Lee **únicamente** `<EP_DIR>\episodio.json` (y `assets\resumen_tiempos.json` solo si ya existe). **Prohibido** abrir videos, imágenes o logs.
- Salida directa a disco en `%USERPROFILE%\Desktop\anime_studio\entregas\<slug>\` sin pegar los copies enteros en el chat.

## Adaptación según `formato_video`

### Si `formato_video == "estreno_9x16"` (estilo `@sectoranimetv`)
1. **`tiktok.md`:** gancho ≤120 car. con emojis, sinopsis breve + título EN/JP, 10–14 hashtags mixtos (`#RecomendacionesAnime #AnimeFYP`), comentario detonador y portada sugerida.
2. **`youtube.md`:** título SEO ≤60 car., descripción con ficha técnica, 12–15 tags, comentario fijado. *(Si `duracion_tamano == "L"` o >`180s`, avisar que YouTube lo publica como video vertical estándar).*
3. **`facebook.md`:** copy conversacional de 2–3 párrafos, 3–5 hashtags limpios, pregunta abierta y primer comentario con nombre oficial.

### Si `formato_video == "recap_4x3"` (estilo `@z7resumendeanime`, máx. `4:30`)
1. **`tiktok.md`:** gancho estilo *"El prota..."* (≤120 car.), resumen en 1 frase sin arruinar el final, `#resumen #resumendeanime #anime #animefyp` + nombre del anime/capítulo, comentario fijado pidiendo *"Comenta PARTE 2 / Cap. X si quieres la continuación"*.
2. **`youtube.md`:** **aviso automático:** supera `180 s`, subir como **video estándar** (no Shorts) con título SEO tipo *"Resumen Capítulo X de [Anime] en 4 minutos"*, descripción con palabras clave y 12–15 tags.
3. **`facebook.md`:** copy narrativo intrigante de 2 párrafos cortos orientado a retención larga y compartidos + 3–5 hashtags + primer comentario con el nombre del anime.

## Salida al coordinador (máx. 4 líneas)
- Enlaces a `tiktok.md`, `youtube.md`, `facebook.md` y ruta esperada del MP4 (`VIDEO_FINAL_9x16.mp4` o `VIDEO_FINAL_4x3.mp4`).
- Aviso de formato YouTube si >`180 s`. Nunca publicar sin confirmación explícita.
