---
name: anime-distribuidor-redes
description: Crea paquetes diferenciados (tiktok.md, youtube.md, facebook.md) directamente desde episodio.json — corre en paralelo al productor — adaptados tanto a estrenos 9:16 (@sectoranimetv) como a resúmenes de capítulo 4:3 (@z7resumendeanime, máx. 4:30). Usar con modelo flash_lite.
---

# Skill: anime-distribuidor-redes (Soporta `estreno_9x16` y `recap_4x3` · Modelo `flash_lite`)

## Reglas de bajo consumo y paralelismo
- Lee **únicamente** `<EP_DIR>\episodio.json`, `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md` (si existe, para aplicar títulos, ganchos y hashtags ganadores de la semana) y `assets\resumen_tiempos.json` solo si ya existe. **Prohibido** abrir videos, imágenes o logs.
- Salida directa a disco en `%USERPROFILE%\Desktop\anime_studio\entregas\<slug>\` sin pegar los copies enteros en el chat.

## Reglas de títulos, descripciones y retención (OBLIGATORIAS)
1. **Títulos llamativos y humanos (cero lenguaje técnico):** Máximo **50–55 caracteres** (legibles en celular), tono natural de fan y curiosidad real. **Prohibido** usar palabras frías/técnicas como *"Detalles confirmados"*, *"Ficha técnica"*, *"Anuncio oficial"*, *"Novedades"* o fechas frías al inicio.
2. **Descripción con gancho SIN spoiler (máx. 3 líneas):** **Prohibido** resumir todo el video o pegar fichas técnicas largas (mata la retención). Usar siempre esta estructura corta:
   - **Línea 1 (visible antes del *"ver más"*):** 1 frase corta con intriga o reacción relacionada con el video, sin revelar el dato clave.
   - **Línea 2 (detonador de comentarios):** 1 pregunta específica de bando/elección/emoción *(evitar el genérico "¿Qué opinas?")*.
   - **Línea 3 (SEO limpio):** Nombre oficial del anime/franquicia + **4–6 hashtags precisos** del nicho (evitar bloques de 12–14 hashtags genéricos como `#fyp #viral`).
3. **Doble gancho (Título ≠ Portada):** El texto sugerido de portada debe ser **distinto y complementario** al título (2–4 palabras gigantes de impacto).

## Adaptación según `formato_video`

### Si `formato_video == "estreno_9x16"` (estilo `@sectoranimetv`)
1. **`tiktok.md`:** copy de 3 líneas (gancho sin spoiler ≤100 car. + pregunta de bando + nombre oficial y 4–6 hashtags específicos), comentario detonador y texto de portada corto distinto al título.
2. **`youtube.md`:** título llamativo ≤55 car. (no técnico), descripción corta de 3 líneas (gancho sin spoiler + pregunta de bando + nombre oficial y 4–5 hashtags), 10–12 tags SEO en campo de etiquetas y primer comentario detonador. *(Si `duracion_tamano == "L"` o >`180s`, avisar que YouTube lo publica como video vertical estándar).*
3. **`facebook.md` (sirve también para Instagram simultáneo):** copy corto de 3 líneas (gancho sin spoiler + pregunta de bando al final como CTA + 4–5 hashtags limpios).

### Si `formato_video == "recap_4x3"` (estilo `@z7resumendeanime`, máx. `4:30`)
1. **`tiktok.md`:** gancho intrigante estilo *"El prota..."* sin arruinar el final (≤100 car.), pregunta de bando + `#resumendeanime #anime` y 2–4 hashtags del anime, comentario detonador pidiendo *"Comenta PARTE 2 / Cap. X si quieres la continuación"*.
2. **`youtube.md`:** **aviso automático:** supera `180 s`, subir como **video estándar** (no Shorts) con título llamativo estilo fan (no robótico), descripción de 3 líneas con intriga sin spoiler + pregunta de bando y 10–12 tags SEO.
3. **`facebook.md` (simultáneo FB + IG):** copy intrigante de 2–3 líneas cortas sin contar el final + pregunta de bando + 4–5 hashtags limpios.

## Publicación post-QC optimizada (`browser` · modelo `flash`)
1. **Pre-staging previo:** Antes de lanzar `browser`, consolidar todos los textos en `<Artifact Directory Path>\browser_sandbox\references\textos_publicacion.md` y copiar los MP4 del lote en `<Artifact Directory Path>\browser_sandbox\uploads\` (nombres cortos de 1 segmento) para evitar pausas manuales en TikTok y Meta.
2. **URLs directas de carga:**
   - YouTube Studio: `https://studio.youtube.com/channel/<YOUTUBE_CHANNEL_ID>`
   - TikTok Studio: `https://www.tiktok.com/tiktokstudio/upload`
   - Meta Business Suite (Reels FB + IG): `https://business.facebook.com/latest/reels_composer?asset_id=<META_ASSET_ID>`
3. **YouTube Studio en 1 sola pausa manual:** Entregar al usuario **en un solo bloque** todas las rutas absolutas copiables de Windows de los MP4 del lote para que los cargue **todos juntos en Privado** en una sola acción; luego `browser` completa metadatos, valida `Checks: Sin restricciones` y programa todo en bloque.
4. **Meta Business Suite simultáneo (FB + IG):** Marcar siempre **`☑ Geekbaitstudio` (Facebook) + `☑ geekbaitstudio` (Instagram)** en el mismo compositor. **Nunca** usar ni publicar en la cuenta personal del propietario.
5. **Límites web conocidos (sin reintentos):** Omitir `pin` en YouTube (publicar comentario normal), omitir primer comentario en Reels programados de Meta (CTA al final del copy), y nunca intentar OAuth Meta/IG ni editar enlaces de bio en Instagram Web (pedirlo desde la app móvil).

## Salida al coordinador (máx. 4 líneas)
- Enlaces a `tiktok.md`, `youtube.md`, `facebook.md` y ruta esperada del MP4 (`VIDEO_FINAL_9x16.mp4` o `VIDEO_FINAL_4x3.mp4`).
- Aviso de formato YouTube si >`180 s`. Nunca publicar sin confirmación explícita.
