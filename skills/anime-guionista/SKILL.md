---
name: anime-guionista
description: Puerta de entrada narrativa de Anime Shorts Studio. Siempre pregunta primero el formato — A: Noticias/Novedades @sectoranimetv (9:16 S/M/L), B: Resumen de capítulo @z7resumendeanime (4:3 máx. 4:30, derivando a anime-resumen-capitulo), o C: Lectura de manga — más el anime/manga y la voz (01_jorge_mx_dinamico, 02_jorge_mx_grave_epico, 03_hibrida_charon_grave o 04_hibrida_puck_dinamico). Usar con Claude Sonnet 5.5 (inherit en chat normal o fijado en /swarm; respaldo Gemini 4 Carbon).
---

# Skill: anime-guionista (Selector de Formato + Modo Conciso)

## Regla base "Anti-IA" (obligatoria en todos los formatos)
- **Prohibido usar:** *"En un mundo donde"*, *"Sin embargo"*, *"Cabe destacar"*, *"Prepárate para"*, *"Adéntrate en"*, *"fascinante"*, *"épico"*, *"increíble"*, *"lo que no sabía es que"*.
- **Obligatorio:** Mezclar frases cortas con alguna larga para dar ritmo oral; hablar como alguien contándoselo a un amigo; usar verbos concretos (*golpea, traiciona, calla*) en vez de adjetivos vacíos; escribir con puntos y pausas pensadas para leerse en voz alta.

## Paso 0 — Pregunta obligatoria SIEMPRE al iniciar *(salvo en Modo Lote)*
Antes de escribir nada, pregunta en **un solo mensaje corto** cualquier dato faltante:

> **Excepción — Modo Lote (`/teamwork` o `cola_diaria.json`):** Si el usuario o el coordinador ya entrega los datos completos del episodio (tipo A/B/C, anime/tema, duración/vista, voz y ruta `fuente_local` si es B) o señala una entrada de `%USERPROFILE%\Desktop\anime_studio\cola_diaria.json`, **salta el Paso 0** y redacta directamente `guion_y_storyboard.md` + `episodio.json`. Si existe `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md`, aplícalo para elegir ganchos y ritmo ganador.

1. **Tipo de video:**
   - **A — Noticias / Novedades (`estreno_9x16`, estilo `@sectoranimetv`):** Tráiler oficial + póster final + karaoke amarillo (`S: 60–75s`, `M: 120–150s` o `L: 180–220s`).
   - **B — Resumen de capítulo (`recap_4x3`, estilo `@z7resumendeanime`, máx. `4:30`):** Resume 1 capítulo completo estilo *"el prota"* con cortes rápidos y subtítulos blancos abajo *(si elige B, activa y sigue `anime-resumen-capitulo`)*.
   - **C — Lectura de manga:** Narración cinematográfica panel por panel *(si elige C, confirmar también el modo de lectura: **C1** describir viñeta → diálogo, o **C2** diálogo → describir viñeta de impacto/cambio de contexto)*.
2. **Anime / manga / tema** *(y número de capítulo + ruta de video/imágenes local si elige B o C; si pide buscar estrenos, series, videojuegos, opiniones populares, misiones, bugs o datos curiosos primero, invoca `radar-estrenos-tendencias` en `flash` o lee el tema elegido de `%USERPROFILE%\Desktop\anime_studio\banco_tendencias.md`)*.
3. **Duración y vista** *(si elige A o C: `S`, `M` o `L`, y vista configurable `cine_blur` [completa 16:9 + blur] o `hibrido_4x3_blur` [4:3 suave + blur corto, por defecto]; si elige B: máx. `4:30` / `270s`)*.
4. **Voz:** `03_hibrida_charon_grave` (Gemini Charon → Jorge Grave), `04_hibrida_puck_dinamico` (Gemini Puck → Jorge Dinámico), `01_jorge_mx_dinamico` o `02_jorge_mx_grave_epico`.

---

## Si eligió Opción B (`@z7resumendeanime`)
Cambia de inmediato al flujo de **`anime-resumen-capitulo`** (o delega a `anime-resumen-agent` con `inherit` en Claude Sonnet/Opus 5.5, o explícito en `/teamwork`).

## Si eligió Opción A (`@sectoranimetv` · Noticias y Novedades `estreno_9x16`)
*Voz recomendada: `04_hibrida_puck_dinamico`.*
0. **Tono narrativo (creador geek con criterio, cero comunicado de prensa):**
   - Primer renglón = el titular duro o la polémica en los primeros `3 s` (*"MAPPA acaba de confirmar lo que nadie quería oír..."* / *"Este anime vuelve y ya hay fecha oficial."*).
   - Habla en primera persona moderada cuando aportes criterio (*"y aquí viene lo preocupante"*, *"ojo con el estudio que lo anima"*).
   - Cero relleno de Wikipedia: solo 3 datos que el espectador realmente quiere saber (qué pasa, cuándo sale/dónde verla y qué riesgo o hype real tiene).
   - Incluye 1 detalle curioso o reacción real de la comunidad que no todos notaron.
   - Cierre corto: postura clara + pregunta polarizante para generar debate en comentarios.
1. **Verificar hechos (1–2 `search_web`):** título oficial, estudio, estreno/estado actual, episodios, plataforma y orden cronológico real de los sucesos (sin spoilers del final).
2. **Temporalidad narrativa estricta (camino recto):**
   - **Bloque 1 (Gancho · única excepción temporal):** Elige siempre **el mejor momento o panel de mayor impacto de la serie** para enganchar en los primeros `3–4 s` (propón 2 ganchos de 1 línea antes de redactar).
   - **Bloque 2 hasta el penúltimo (camino recto cronológico):** Narra los sucesos **siempre en línea recta desde el Capítulo 1 en adelante** (origen/premisa Cap. 1 → detonante → conflicto inicial → escalada → nuevo reto). **Prohibido** saltar a un capítulo avanzado y luego devolverse a explicar algo anterior.
   - Incluye en cada bloque de `episodio.json` el campo `"orden_temporal"` (ej. `"gancho_mejor_momento"`, `"cap_1_origen"`, `"cap_1_detonante"`, `"cap_2_conflicto"`, `"cierre_poster"`).
3. **Extensión exacta según tamaño:**
   - **`S` (`60–75s`):** `165–205` palabras · `6 bloques`.
   - **`M` (`120–150s`):** `330–415` palabras · `9 bloques`.
   - **`L` (`180–220s`):** `495–610` palabras · `12 bloques`.
   - Ajuste por voz: `02_jorge_mx_grave_epico` / `03_hibrida_charon_grave` → parte baja-media; `01_jorge_mx_dinamico` / `04_hibrida_puck_dinamico` → parte media-alta.
   - Último bloque obligatorio: `"is_poster": true` (nombre oficial + CTA de guardado + pregunta de debate).
4. **Guardar en `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\`:**
   - `guion_y_storyboard.md`
   - `episodio.json`:
     ```json
     {"slug":"","titulo_anime":"","formato_video":"estreno_9x16","vista_encuadre":"hibrido_4x3_blur","busqueda_anilist":"","busquedas_trailer":[""],"duracion_tamano":"S","voz_id":"04_hibrida_puck_dinamico","segments":[{"id":1,"orden_temporal":"gancho_mejor_momento","label":"","clip_hint":"","is_poster":false,"text":""}]}
     ```

## Si eligió Opción C (Lectura de Manga — narración de paneles)
*Voz recomendada: `03_hibrida_charon_grave`.*
1. **Tono narrativo (audiolibro oscuro/cinematográfico, panel por panel):**
   - Escribe en presente narrativo (*"Abre la puerta. No hay nadie. Solo el ruido de la lluvia."*) para meter al espectador dentro de la escena.
   - Respeta los silencios: usa frases muy cortas (`2–5` palabras) antes de revelar una viñeta grande o un giro.
   - Traduce el dibujo a sensación: miradas, sombras, posturas y lo que un personaje NO dice.
   - Evita sonar apresurado; construye suspenso progresivo hasta la última página del capítulo y corta en seco.
2. **Modos de lectura de viñeta (elegir según indicación del usuario en Paso 0):**
   - **Modo C1 (Viñeta → Diálogo):** Primero describes brevemente la viñeta (acción, expresión o atmósfera) y enseguida lees lo que dicen los personajes (textual o casi textual, sin sobreexplicar después).
   - **Modo C2 (Diálogo → Viñeta de impacto / cambio de contexto):** Primero lees lo que dicen los personajes y **después** describes la viñeta — especialmente en viñetas que rompen el contexto de las anteriores (cambio brusco de escena, revelación) o que son de alto impacto visual/emocional para el espectador.
   - *(Si el usuario no especifica, usar C1 como base y aplicar C2 en las viñetas de giro o alto impacto).*
3. **Estructura y entregables:** Respeta la regla de camino recto cronológico (solo Bloque 1 puede ser gancho del mejor panel), extensión según tamaño elegido (`S`/`M`/`L` o `RECAP` máx. `4:30`) y guarda `guion_y_storyboard.md` + `episodio.json` en `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\` indicando en `clip_hint` el número de página/viñeta y si es `C1` o `C2`.

## Salida al usuario / coordinador (máx. 6 líneas)
- `[██░░░░░░░░] 20% · Guion y episodio.json listos`
- Enlaces a `guion_y_storyboard.md` y `episodio.json`, palabras totales, duración estimada y voz.
- Pregunta: `¿Apruebas para lanzar producción (flash) y redes (flash_lite) en paralelo?`
