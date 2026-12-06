# Anime Shorts Studio — Reglas de Eficiencia, Formatos y Paralelismo

Carpeta única: `%USERPROFILE%\Desktop\anime_studio\` (`config_canal.json`, `banco_tendencias.md`, `muestras_voz\`, `episodios\<slug>\`, `entregas\<slug>\`).

## 2 formatos soportados (preguntar SIEMPRE al iniciar en `anime-guionista`)
- **Formato A — `estreno_9x16` (estilo `@sectoranimetv`):** Vertical `1080×1920`, PVs oficiales + cierre con póster desenfocado + karaoke amarillo `#FFE600`, duraciones `S (60–75s)`, `M (120–150s)` o `L (180–220s)`. **Sin zoom extremo que corte personajes o baje calidad:** usa siempre bordes superior/inferior desenfocados en 2 vistas configurables: `cine_blur` (imagen completa 16:9 + blur) o `hibrido_4x3_blur` (4:3 suave + blur corto, por defecto).
- **Formato B — `recap_4x3` (estilo `@z7resumendeanime`):** Resumen de 1 capítulo en horizontal `4:3` (`1080×810`), **máximo `4:30` (`270s`)**, subtítulos blancos limpios de 1–2 líneas abajo y narrativa estilo *"el prota"* (`anime-resumen-capitulo`).

## Continuidad cronológica y ritmo variable (Guion + Video en ambos formatos)
- **Gancho (`Bloque 1` / `0–3.5 s`) — ÚNICA excepción temporal:** Tanto en texto como en imagen, busca siempre **el mejor panel o momento de mayor impacto de la serie/capítulo** para atrapar la atención desde el primer instante.
- **Camino recto obligatorio desde `Bloque 2` (`0:04` en adelante):** **Prohibido retroceder en los sucesos o en el metraje** (ej. nunca saltar del cap. 1 al 25 y volver al 3). Tanto el **guion** (`orden_temporal` en `episodio.json`: Cap. 1 → Cap. 2 → … o inicio → desarrollo → clímax del capítulo) como los **planos del video** (`(trailer_idx, start_s)` siempre creciente, PV1 → PV2 → PV3 o avance lineal) deben avanzar siempre en línea recta.
- **Duración según escena (`tipo` en `shot_plan.json`):** `gancho` (`1.2–1.8 s`), `narrativa` (`3.5–5.0 s`), `accion` (**`5.0–7.5 s`** continuos). Si una pelea dura más de `7.5 s`, haz un micro-salto de `0.8–1.2 s` **dentro de la misma pelea** para mantener fluidez visual sin activar Content ID.

## Enrutamiento óptimo de modelos (equilibrio multi-IA y ahorro de cuota)
- **Fase 0 — Radar (`radar-estrenos-tendencias` / `radar-estrenos-agent`):** `flash` en chat normal (`Gemini 4 Hydrogen` en `/swarm`) para investigar fechas de estreno, datos confirmados, opiniones populares, datos curiosos, misiones y bugs y guardar `banco_tendencias.md`.
- **Fase 1 — Guion (`anime-guionista` / `anime-resumen-capitulo`):** **`inherit`** en chat normal (abrir el chat en **Claude Sonnet 5.5**, o **Claude Opus 5.5** solo en recaps `4:30` complejos; respaldo **Gemini 4 Carbon**). En `/swarm`, asignar explícitamente a **Claude Sonnet 5.5** (o **Claude Opus 5.5** si el usuario lo pide).
- **Fase 2 — Producción (`anime-productor-video` / `anime-productor-agent`):** `flash` (`Gemini 4 Hydrogen` en `/swarm`) para scripts + `contact_sheet` y `qc_strip_final`. Todo el render corre local (FFmpeg + Edge-TTS = \$0).
- **Fase 3 — Distribución (`anime-distribuidor-redes` / `anime-distribuidor-agent`):** `flash_lite` (`Gemini 4 Hydrogen` en `/swarm`, o `Claude Sonnet 5.5` Low si el usuario prioriza copy humano) para `tiktok.md`, `youtube.md`, `facebook.md`; usar `flash` solo si el usuario pide asistente `browser`.

## Ejecución en paralelo y Modo Lote (`/teamwork`)
- **Apenas el usuario aprueba `episodio.json` (1 video o lote de 3–4):** lanza en el **mismo turno** en paralelo a:
  1. `anime-productor-agent` (`flash` / `Gemini 4 Hydrogen`) → produce audio, video (`9:16` o `4:3`) y QC. Para lotes de 2+ episodios usar **`anime-cola-render`** (descargas/TTS en paralelo + FFmpeg en cola de 1 en 1 para no saturar CPU).
  2. `anime-distribuidor-agent` (`flash_lite` / `Gemini 4 Hydrogen`) → redacta `tiktok.md`, `youtube.md` y `facebook.md` desde `episodio.json` mientras se renderiza.
  3. **`anime-miniaturas-portadas`** (`flash`) → genera portadas PNG listas para YouTube/TikTok/Reels al terminar cada MP4.
- **Pipeline de productividad mensual (skills de soporte):**
  - `anime-planificador-lotes`: convierte `banco_tendencias.md` en `cola_diaria.json` (3–4 videos/día) para que `anime-guionista` y `anime-resumen-capitulo` corran en **Modo Lote sin pausas**.
  - `anime-preparador-recap`: valida `.mp4` locales y extrae `.srt` embebidos antes de lanzar `/teamwork`.
  - `anime-analitica-retencion`: consolida métricas semanales en `aprendizajes_retencion.md` para mejorar ganchos y ritmo cada semana.
- **Dentro de `anime-productor-agent`:** en `estreno_9x16` corre `generar_tts.py` y `descargar_oficiales.py` en paralelo; en `recap_4x3` corre `generar_tts.py` mientras prepara la hoja de contacto del video fuente local.

## Barra de progreso obligatoria (~0% costo extra)
- `[██░░░░░░░░]  20% · Guion y episodio.json listos`
- `[████░░░░░░]  40% · Producción (flash) y redes (flash_lite) en paralelo`
- `[██████░░░░]  60% · Voz, medios y copies de redes listos`
- `[████████░░]  80% · Planos seleccionados → renderizando video final`
- `[██████████] 100% · VIDEO_FINAL + carpeta_capcut + redes listos (QC OK)`

## Detección de bloqueos / Watchdog (aviso inmediato si se atora)
- Usar siempre `NotificationTimeoutSeconds` (`generar_tts`: `45s`, `descargar_oficiales`: `75s`, `ensamblar_audio_subs`: `60s`, `construir_video_final`: `180s` en recap / `150s` en 9:16).
- Si vence el tiempo y `assets\estado_tarea.json` lleva >`30s` sin cambiar, matar con `manage_task(kill)` y avisar en 1–2 líneas:
  `⚠️ ATORADO en [paso] · Motivo: [red/timeout/clip] · Acción: [solución]`.

## Freno de recursos, límites y barra de consumo
1. **Máximo 1 reintento automático:** Si un script, render, descarga o generación falla por segunda vez, **detenerse de inmediato y avisar** (prohibido reintentar en bucle quemando tokens).
2. **Prohibido escalar gasto sin permiso:** Nunca subir automáticamente a un modelo más costoso (`flash_lite → flash → pro`) ni gastar créditos de imagen/video IA sin confirmación explícita del usuario.
3. **Límite alcanzado y tiempo de restauración:** Si un modelo o servicio devuelve error de cuota/límite, parar y reportar de inmediato:
   `⚠️ LÍMITE en [herramienta/modelo] · Restauración: [tiempo exacto que reporte el error, o "no indicado por el servidor — revisar panel de cuenta"] · ¿Esperamos o cambiamos de opción?` *(Nunca inventar tiempos ni porcentajes de cuenta real).*
4. **Barra de consumo tras cada operación (1 línea fija):** Mostrar al cierre de cada fase/operación el gasto externo real y la carga estimada del chat (etiquetada honestamente como estimada):
   `📊 Recursos · Externos: $0 | Carga chat (est.): [██░░░░░░░░] ~20% (modelo: flash)`
   Si la carga estimada del chat llega a `≥70%`, sugerir `/compact` o abrir un chat nuevo.

## Comunicación mínima y seguridad
1. **Hand-off por ruta:** Pasa entre agentes solo `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>`. Máx. 5 líneas + enlaces al cerrar.
2. **Aislamiento visual:** Las imágenes (`contact_sheet`, `qc_strip_final`) se leen solo dentro de `anime-productor-agent` (`flash`).
3. **Preguntas obligatorias al iniciar:** Siempre confirmar **tipo de video (`@sectoranimetv` 9:16 vs `@z7resumendeanime` recap 4:3)**, **anime (+ capítulo si es recap)**, **duración** y **voz (`01_jorge_mx_dinamico` o `02_jorge_mx_grave_epico`)**.
4. **Marca de agua, derechos y regla anti-Content ID (Netflix):** Leer `canal.marca_agua` de `config_canal.json` (si está vacía, renderizar limpio). Audio original 100% silenciado. Para `recap_4x3`, trabajar únicamente sobre archivos locales aportados por el usuario o material promocional oficial (nunca descargar capítulos piratas). **Regla permanente para animes de Netflix (o distribuidores con bloqueo global en Content ID):** **prohibido copiar o usar metraje de tráilers subidos por Netflix (`Netflix`, `Netflix Anime`, `Netflix Japan`)**; sin embargo, **NO recurrir automáticamente a videos de paneles/viñetas estáticas (`imagen_kb`)** (preferencia del usuario: siempre priorizar **video real en movimiento**). Orden obligatorio de fuentes alternativas: (1) **PVs/tráilers oficiales del estudio o canal japonés** fuera de Netflix (TMS, Aniplex, KADOKAWA, Jump Channel, TV Tokyo, WIT Studio, Toei, etc.), (2) **videos promocionales alternativos** de la franquicia (teasers de Jump Festa/AnimeJapan, making-of/entrevistas oficiales del estudio, PVs de temporadas previas no-Netflix o tráilers de videojuegos oficiales), y (3) si no existe ningún video fuera de Netflix, **preguntar al usuario antes de renderizar** si prefiere cambiar de anime en el radar o aprobar paneles/imágenes como último recurso. Para todos los videos con tráilers, usar siempre cortes cortos con saltos reales hacia adelante (nunca reproducir un tráiler de corrido) para mantener `Checks: No issues found` y monetización limpia.
5. **Publicación automática post-QC y programación escalonada obligatoria (`redes.publicar_automatico: true`):** Solo después de confirmar que los videos son aptos para subir (`QC = OK` en `qc_strip_final.jpg` / `ultimo_lote_reporte.json`), subir automáticamente con el subagente `browser` (modelo `flash`) en el orden **`youtube` → `tiktok` → `facebook`**, usando el copy, título, descripción, tags y hashtags de `entregas\<slug>\<red>.md` y la portada correspondiente. **Regla obligatoria de programación por lote:** publicar siempre en modo escalonado cada **4 horas** respetando el orden del lote — **Video #1 ahora (inmediato)**, **Video #2 programado a `+4 h`**, **Video #3 programado a `+8 h`** (y `+4 h` adicionales por cada video extra del lote). Si una plataforma pide inicio de sesión, verificación humana o selección manual de archivo, pausar y pedir al usuario que lo complete en el navegador; **siempre que se pida al usuario subir un archivo manualmente, entregarle la ruta absoluta completa de Windows en formato código copiable** (ej. `` `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\VIDEO_FINAL_9x16.mp4` ``) para que pueda copiarla y pegarla directo en el selector de archivos.
   - **Archivo puente único (`textos_publicacion.md`):** Antes de lanzar `browser`, consolidar todos los títulos, copies, hashtags y comentarios del lote en `<Artifact Directory Path>\browser_sandbox\references\textos_publicacion.md` para que el subagente los lea con `read_file` y no se pierdan tras compactaciones.
   - **Formato 24 horas y horas fijas desde el inicio:** Al arrancar la publicación del lote, calcular las horas exactas en **formato 24 horas** (`HH:mm`, ej. `22:55`, `02:55`) para aplicarlas de forma uniforme en las 3 plataformas. En Meta Business Suite y cualquier selector horario, introducir siempre formato 24h; si falla tras 1 intento, pausar y pedir ajuste manual.
   - **Primer comentario en programados y pin en YouTube:** Si una plataforma no permite añadir el primer comentario por adelantado en Reels/videos programados (ej. Meta Business Suite), omitir el comentario sin reintentar y procurar incluir el CTA al final del copy. Si YouTube Studio exige verificación de funciones avanzadas para fijar (`pin`) comentarios, publicar el comentario normalmente y omitir el pin sin reintentos.
   - **Minimizar pausas manuales:** Siempre que sea posible, trabajar con `%USERPROFILE%\Desktop\anime_studio` como workspace activo (o pre-copiar el archivo en `browser_sandbox/uploads/` cuando el sandbox tenga acceso) antes de subir.
