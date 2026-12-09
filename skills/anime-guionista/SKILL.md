---
name: anime-guionista
description: Puerta de entrada narrativa de Anime Shorts Studio. Siempre pregunta primero el formato — A: Noticias/Novedades @sectoranimetv (9:16 S/M/L), B: Resumen de capítulo @z7resumendeanime (4:3 máx. 4:30, derivando a anime-resumen-capitulo), o C: Lectura de manga — más el anime/manga y la voz (01_jorge_mx_dinamico, 02_jorge_mx_grave_epico, 03_hibrida_charon_grave o 04_hibrida_puck_dinamico). Usar con Claude Sonnet 5.5 (inherit en chat normal o fijado en /swarm; respaldo Gemini 4 Carbon).
---

# Skill: anime-guionista (Selector de Formato + Modo Conciso)

## Regla base "Anti-IA" (obligatoria en todos los formatos)
- **Prohibido usar:** *"En un mundo donde"*, *"Sin embargo"*, *"Cabe destacar"*, *"Prepárate para"*, *"Adéntrate en"*, *"fascinante"*, *"épico"*, *"increíble"*, *"lo que no sabía es que"*.
- **Obligatorio:** Mezclar frases cortas con alguna larga para dar ritmo oral; hablar como alguien contándoselo a un amigo; usar verbos concretos (*golpea, traiciona, calla*) en vez de adjetivos vacíos; escribir con puntos y pausas pensadas para leerse en voz alta.
- **Anclaje en español para TTS (obligatorio en todos los bloques):** Nunca abras el **Bloque 1** (ni ningún bloque en `episodio.json`) directamente con un título, franquicia o nombre en inglés (prohibido *"Black Clover soltó..."*; usa siempre al menos **2–3 palabras iniciales en español**, p. ej. *"El anime Black Clover soltó..."* o *"La nueva temporada de Mashle..."*). Evita cadenas largas de palabras en inglés (`≥3` palabras seguidas) cuando no sean el nombre oficial de la obra o plataforma (adapta al español técnicas, ataques o vehículos secundarios para evitar que el modelo TTS derive a inglés o spanglish).

## Paso 0 — Pregunta obligatoria SIEMPRE al iniciar *(salvo en Modo Lote)*
Antes de escribir nada, pregunta en **un solo mensaje corto** cualquier dato faltante:

> **Excepción — Modo Lote (`/teamwork` o `cola_diaria.json`):** Si el usuario o el coordinador ya entrega los datos completos del episodio (tipo A/B/C, anime/tema, duración/vista, voz y ruta `fuente_local` si es B) o señala una entrada de `%USERPROFILE%\Desktop\anime_studio\cola_diaria.json`, **salta el Paso 0** y redacta directamente `guion_y_storyboard.md` + `episodio.json`. Si existe `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md`, aplícalo para elegir ganchos y ritmo ganador.

1. **Tipo de video:**
   - **A — Noticias / Novedades (`estreno_9x16`, estilo `@sectoranimetv`):** Tráiler oficial + póster final + karaoke amarillo (`XS: 35–50s` [default noticias rápidas], `S: 60–75s`, `M: 120–150s` o `L: 180–220s`).
   - **B — Resumen de capítulo (`recap_4x3`, estilo `@z7resumendeanime`, máx. `4:30`):** Resume 1 capítulo completo estilo *"el prota"* con cortes rápidos y subtítulos blancos abajo *(si elige B, activa y sigue `anime-resumen-capitulo`)*.
   - **C — Lectura de manga:** Narración cinematográfica panel por panel *(si elige C, confirmar también el modo de lectura: **C1** describir viñeta → diálogo, o **C2** diálogo → describir viñeta de impacto/cambio de contexto)*.
2. **Anime / manga / tema** *(y número de capítulo + ruta de video/imágenes local si elige B o C; si pide buscar estrenos, series, videojuegos, opiniones populares, misiones, bugs o datos curiosos primero, invoca `radar-estrenos-tendencias` en `flash` o lee el tema elegido de `%USERPROFILE%\Desktop\anime_studio\banco_tendencias.md`)*.
3. **Duración y vista** *(si elige A o C: `XS` [default noticias rápidas], `S`, `M` o `L`, y vista configurable `cine_blur` [completa 16:9 + blur] o `hibrido_4x3_blur` [4:3 suave + blur corto, por defecto]; si elige B: máx. `4:30` / `270s`)*.
4. **Modo de presentación (Steven y/o Agatha):**
   - **Opción 1 — `agatha_duo_extremos`:** Todo el desarrollo con **Agatha** (`05_hibrida_leda_cohost`), dejando **inicio y cierre en dúo** (Steven + Agatha) para presentar y despedir.
   - **Opción 2 — `duo_completo`:** Todo el video en **dúo** alternando a **Steven** (analítico/hype) y **Agatha** (sarcástica/curiosa/dormilona), más inicio y cierre juntos.
   - **Opción 3 — `steven_duo_extremos`:** Todo el desarrollo con **Steven**, dejando **inicio y cierre en dúo** para presentar y despedir.
5. **Voz de Steven** *(cuando participe)*: `03_hibrida_charon_grave` (Gemini Charon → Jorge Grave), `04_hibrida_puck_dinamico` (Gemini Puck → Jorge Dinámico), `01_jorge_mx_dinamico` o `02_jorge_mx_grave_epico`. *(La voz de Agatha es siempre `05_hibrida_leda_cohost` — Gemini Leda).*

## Regla de formato Dúo en `episodio.json` (compatible con `generar_tts.py` y `construir_video_manga.py`)
- Añade en la raíz de `episodio.json`: `"modo_presentacion": "agatha_duo_extremos" | "duo_completo" | "steven_duo_extremos"`, `"voz_steven": "<voz_steven>"`, `"voz_agatha": "05_hibrida_leda_cohost"`.
- En cada bloque de `"segments"`, indica `"personaje": "steven" | "agatha" | "duo"`.
- **Regla de inicio y cierre en Dúo ping-pong (estilo oficial):**
  - **Inicio (presentación):** **opcional** según criterio del guionista y ritmo del video (en Shorts/Reels rápidos conviene entrar directo al gancho `0–5 s` sin saludo; cuando sí haya presentación, usar siempre el estilo **Dúo ping-pong** con `"personaje": "duo"` y `"dialogo"`).
  - **Cierre (despedida + CTA):** **permanente** en todos los videos principales/largos usando **Dúo ping-pong** (`"personaje": "duo"` + `"dialogo"` de despedida/like/suscripción); en **Reels** queda **opcional** a criterio del video.
- Para bloques `"personaje": "duo"`: incluye siempre `"dialogo": [{"personaje": "steven", "text": "..."}, {"personaje": "agatha", "text": "..."}]` además del `"text"` completo concatenado *(usar `"modo_audio": "unisono"` solo en frases muy cortas de 2–4 palabras si se pide coro)*.

## Química Steven & Agatha y Ahorro de Llamadas TTS
- **Relación y tonos de interacción (dúo vivo, cero robots leyendo turnos):** Steven y Agatha son compañeros con mucha química; según la escena del anime/manga, el guionista debe variar su dinámica:
  - **Cómplice / Cariñosa (`carinosa`, `ronroneando`, `hombro_saludando`):** Agatha se pone del lado de Steven, celebra un acierto o suaviza una escena emotiva (*"Ahí sí te doy la razón, Steven..."*).
  - **Bromista / Sarcástica (`risa`, `duda`, `ignorando`, `distraida`, `sueno`):** si un arco o diálogo es lento o cliché, Agatha suelta un remate irónico, bosteza o lo interrumpe con humor seco, y Steven le sigue el juego antes de retomar el hilo.
  - **Discusión / Pelea acalorada en paneles polémicos (`duo_discutiendo`):** cuando una decisión del protagonista, un *power-up* o una teoría divide a los fans, **usen un bloque `duo` en ping-pong corto** donde Steven defiende una postura y Agatha le discute la contraria con energía (sin gritos vacíos, argumentos reales de fan).
  - **Seria / Tensa (`analisis`, `sorpresa`, `enojo`):** en traiciones, muertes o giros oscuros, ambos bajan las bromas y reaccionan con peso dramático real.
- **Reglas de ahorro de llamadas TTS y sprites:**
  1. **Alternar por actos, no por frase** (`máx. 3–4 cambios de voz` en videos largos; `1–2` en Shorts/Reels).
  2. **Ping-pong reservado a momentos clave:** inicio opcional, 1 discusión/chiste central en paneles polémicos y cierre.
  3. **Cero redundancia:** Agatha nunca repite o parafrasea lo que Steven acaba de decir; cada cambio de voz aporta contraste, giro o remate.
  4. **Cierres estándar cacheables:** usar 2–3 variantes fijas de despedida en Dúo ping-pong para aprovechar la caché global sin gastar llamadas extra.
  5. **Reutilización estricta:** usar siempre los sprites existentes de `steven`, `agatha` y `duo` en `catalogo_avatares.json` antes de crear imágenes nuevas.

---

## Si eligió Opción B (`@z7resumendeanime`)
Cambia de inmediato al flujo de **`anime-resumen-capitulo`** (o delega a `anime-resumen-agent` con `inherit` en Claude Sonnet/Opus 5.5, o explícito en `/teamwork`).

## Si eligió Opción A (`@sectoranimetv` · Noticias y Novedades `estreno_9x16`)
*Voz recomendada: `04_hibrida_puck_dinamico`.*
0. **Tono narrativo (creador geek con criterio, cero comunicado de prensa):**
   - **Regla de los 5 segundos (cero *clickbait* tardío):** Si el título promete una fecha exacta, confirmación o anuncio, **entrégalo en la primera frase del Bloque 1 (`0–5 s`)** (*"Shangri-La Frontier T3 ya tiene fecha oficial: llega en abril y con 2 cours..."*). Nunca escondas el dato clave hasta el segundo 20.
   - Habla en primera persona moderada cuando aportes criterio (*"y aquí viene lo preocupante"*, *"ojo con el estudio que lo anima"*).
   - Cero relleno de Wikipedia: solo 3 datos que el espectador realmente quiere saber (el anuncio/fecha en `0–5 s`, qué cambia o qué trae nuevo, y qué riesgo o hype real tiene).
   - **Re-gancho antes del segundo 20:** Mete 1 detalle curioso, postura fuerte o reacción real de la comunidad antes de la mitad del Short para frenar la caída de retención.
   - Cierre corto: postura clara + pregunta polarizante para generar debate en comentarios (en `XS`, póster final de solo `4–5 s`).
1. **Verificar hechos (1–2 `search_web`):** título oficial, estudio, estreno/estado actual, episodios, plataforma y orden cronológico real de los sucesos (sin spoilers del final).
2. **Temporalidad narrativa estricta (camino recto):**
   - **Bloque 1 (Gancho · única excepción temporal):** Elige siempre **el mejor momento o panel de mayor impacto de la serie** para enganchar en los primeros `3–4 s` (propón 2 ganchos de 1 línea antes de redactar).
   - **Bloque 2 hasta el penúltimo (camino recto cronológico):** Narra los sucesos **siempre en línea recta desde el Capítulo 1 en adelante** (origen/premisa Cap. 1 → detonante → conflicto inicial → escalada → nuevo reto). **Prohibido** saltar a un capítulo avanzado y luego devolverse a explicar algo anterior.
   - Incluye en cada bloque de `episodio.json` el campo `"orden_temporal"` (ej. `"gancho_mejor_momento"`, `"cap_1_origen"`, `"cap_1_detonante"`, `"cap_2_conflicto"`, `"cierre_poster"`).
3. **Extensión exacta según tamaño:**
   - **`XS` (`35–50s`, default noticias rápidas):** `95–135` palabras · `4 bloques` *(Bloque 1: dato clave `0–5 s` · Bloque 2: contexto/estudio · Bloque 3: re-gancho/dato curioso antes del s 20 · Bloque 4: póster corto `4–5 s` + CTA)*.
   - **`S` (`60–75s`):** `165–205` palabras · `6 bloques` *(usar cuando haya varios anuncios fuertes)*.
   - **`M` (`120–150s`):** `330–415` palabras · `9 bloques` *(especiales o análisis)*.
   - **`L` (`180–220s`):** `495–610` palabras · `12 bloques`.
   - Ajuste por voz: `02_jorge_mx_grave_epico` / `03_hibrida_charon_grave` → parte baja-media; `01_jorge_mx_dinamico` / `04_hibrida_puck_dinamico` → parte media-alta.
   - Último bloque obligatorio: `"is_poster": true` (nombre oficial + CTA de guardado + pregunta de debate).
4. **Guardar en `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\`:**
   - `guion_y_storyboard.md`
   - `episodio.json`:
     ```json
     {"slug":"","titulo_anime":"","formato_video":"estreno_9x16","vista_encuadre":"hibrido_4x3_blur","busqueda_anilist":"","busquedas_trailer":[""],"duracion_tamano":"S","voz_id":"04_hibrida_puck_dinamico","segments":[{"id":1,"orden_temporal":"gancho_mejor_momento","label":"","clip_hint":"","is_poster":false,"text":""}]}
     ```

## Si eligió Opción C (Review / Lectura de Manga — carpeta local con Avatar Presenter)
*Activa y sigue la skill dedicada **`anime-manga-review`** (`analizar_manga.py` + `construir_video_manga.py`). Voz recomendada: `03_hibrida_charon_grave` o `04_hibrida_puck_dinamico`.*
0. **Pre-análisis obligatorio (Gate de densidad):** Antes de redactar el guion, ejecuta `analizar_manga.py "<CARPETA_MANGA>"` (con ordenamiento natural de páginas), presenta al usuario el diagnóstico (páginas totales, páginas dobles, duración ideal a ~140–150 ppm y formato recomendado `manga_9x16` vs `manga_16x9` / `manga_4x3`) y espera su confirmación.
1. **Tono narrativo (audiolibro / review cinematográfica con Avatar Presenter):**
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
