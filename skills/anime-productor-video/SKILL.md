---
name: anime-productor-video
description: Produce VIDEO_FINAL_9x16.mp4 (estilo @sectoranimetv) o VIDEO_FINAL_4x3.mp4 (resumen @z7resumendeanime máx. 4:30) y carpeta_capcut desde episodio.json ejecutando los scripts reutilizables en paralelo con barra de progreso y watchdog. Usar con modelo flash.
---

# Skill: anime-productor-video (Soporta `estreno_9x16` y `recap_4x3` · Modelo `flash`)

Scripts fijos: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-productor-video\scripts\`
**Prohibido reescribir scripts** salvo fallo técnico real.

## Entrada esperada
Solo la ruta `EP_DIR = %USERPROFILE%\Desktop\anime_studio\episodios\<slug>` (leer `formato_video` en `episodio.json`: `estreno_9x16` por defecto o `recap_4x3`).

## Ejecución optimizada según formato

### A) Si `formato_video == "estreno_9x16"` (estilo `@sectoranimetv`)
1. **En paralelo (con red):**
   - `python <SCRIPTS>\generar_tts.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 45`)
   - `python <SCRIPTS>\descargar_oficiales.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 75`)
   - **Filtro anti-Content ID (Netflix y Toei Animation):** Prohibido usar tráilers de `Netflix` / `Netflix Anime` / `Netflix Japan` y avances o clips de episodios recientes de **`Toei Animation`** (en especial *One Piece* / *Dragon Ball*, que disparan bloqueo global). Priorizar siempre **video real en movimiento** de bajo riesgo (Bandai Namco, Jump Channel / Manga PVs, videojuegos oficiales como *PW4* / *Odyssey*, teasers de eventos). En franquicias sensibles usar cortes cortos (`2.4–3.5 s`) y saltos reales hacia adelante `≥10 s` desde el primer render.
2. **Audio + Subs karaoke `#FFE600` (local):** `python <SCRIPTS>\ensamblar_audio_subs.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 60`)
3. **Selección visual cronológica (`flash`):** leer `episodio.json` (campo `orden_temporal`) + `assets\contact_sheet_*.jpg` y escribir `assets\shot_plan.json` (`{trailer_idx, start_s, dur_s, tipo, x_bias, desc}`) cuya suma iguale `pre_poster_duration_s`:
   - **Gancho (`0–3.5 s`) — Única excepción temporal:** busca y selecciona **el mejor plano/panel visual más llamativo de todo el material** para atrapar la atención en el primer instante (`tipo: "gancho"`, `1.2–1.8 s`).
   - **Camino recto obligatorio desde `0:04`:** sigue estrictamente el `orden_temporal` del guion (Cap. 1 en adelante / PV1 → PV2 → PV3), con `(trailer_idx, start_s)` **siempre creciente** y cero saltos hacia atrás.
   - **Ritmo variable:** `gancho` (`1.2–1.8 s`), `narrativa` (`3.5–5.0 s`), `accion` (**`5.0–7.5 s`** continuos; en peleas largas usar micro-salto de `0.8–1.2 s` dentro de la misma pelea sin cambiar de escenario).
4. **Render `1080×1920` + QC (local):** `python <SCRIPTS>\construir_video_final.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 150`).
   - Preserva los personajes completos y la nitidez HD evitando recortes cerrados: aplica la vista configurada en `episodio.json` (`vista_encuadre`) o `config_canal.json` entre **`cine_blur`** (16:9 completa + bordes superior/inferior desenfocados) y **`hibrido_4x3_blur`** (4:3 suave + bordes desenfocados cortos, por defecto), dejando los subtítulos karaoke en el borde inferior desenfocado sin tapar personajes.

### B) Si `formato_video == "recap_4x3"` (estilo `@z7resumendeanime` · máx. `4:30`)
1. **TTS (con red):** `python <SCRIPTS>\generar_tts.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 45`).
2. **Audio + Subs blancos inferiores `4:3` (local):** `python <SCRIPTS>\ensamblar_audio_subs.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 60`).
   - Verificar en `assets\resumen_tiempos.json` que `total_duration_s <= 270` (`4:30` máx.).
3. **Fuente local:** confirmar que `fuente_local` en `episodio.json` (o `EP_DIR\fuente\capitulo.mp4`) exista en disco. Si no existe, pedir al usuario colocarlo ahí antes del render.
4. **Render `1080×810` (`4:3`) + QC (local):** `python <SCRIPTS>\construir_video_final.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 180`).
   - El script mantiene **estricto orden cronológico** del capítulo tras el gancho inicial (`1.5–1.8 s`), con planos respirados de `3.5–5.0 s` en narrativa y secuencias de **`5.0–7.5 s`** en peleas/acción (micro-salto `0.8–1.2 s` dentro de la misma pelea), audio 100% silenciado, subtítulos blancos limpios abajo + marca de agua opcional y exporta `VIDEO_FINAL_4x3.mp4` + `carpeta_capcut\`.

### C) Si `formato_video` empieza por `"manga_"` (`manga_9x16` / `manga_16x9` / `manga_4x3`)
1. **TTS (con red):** `python <SCRIPTS>\generar_tts.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 45`) + gate auditivo obligatorio en `assets\seg_01.mp3`.
2. **Audio + Subs (local):** `python <SCRIPTS>\ensamblar_audio_subs.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 60`).
3. **Render dedicado de Manga + Marca de agua dual + QC:** `python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-manga-review\scripts\construir_video_manga.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 210`).
   - Alterna por bloque entre `pip_manga` (viñeta con `zoompan` + avatar desde `catalogo_avatares.json` con rebote sutil) y `full_avatar` (intro, giros clave, cierre), incrusta marca de agua dual `[Mini-Avatar + @GeekBaitStudio]` y genera `VIDEO_FINAL_MANGA_<tag>.mp4`, `carpeta_capcut\` y `qc_strip_final.jpg`.

## QC y Watchdog obligatorios (ambos formatos)
- **Gate auditivo obligatorio en voces híbridas (`03_hibrida_*` / `04_hibrida_*`):** Antes de ejecutar `ensamblar_audio_subs.py` y `construir_video_final.py`, leer/escuchar `assets\seg_01.mp3` con `read_file` para confirmar español latinoamericano limpio (sin inglés ni spanglish). Si hay deriva al inglés que no haya sido conmutada automáticamente al respaldo `es-MX-JorgeNeural`, limpiar `assets\cache_gemini`, `assets\seg_*.mp3` y `assets\tts_segments.json`, anclar el inicio de `episodio.json` con 2–3 palabras en español (o cambiar a voz `01`/`02`) y regenerar TTS antes de ensamblar.
- Abrir `assets\qc_strip_final.jpg` con `read_file` para validar encuadre, cero subtítulos residuales y texto legible.
- Si vence `NotificationTimeoutSeconds` y `assets\estado_tarea.json` lleva >`30s` sin cambiar, matar con `manage_task(kill)` y reportar: `⚠️ ATORADO en [paso] · Motivo: [...] · Acción: [...]`.
- **Regla `/teamwork` (lotes de 2+ videos):** Nunca ejecutar más de **1–2 renders FFmpeg (`construir_video_final.py`) simultáneos** en la misma PC para no saturar CPU ni disparar falsos watchdogs. Para lotes de 2+ episodios, usar la skill **`anime-cola-render`** (`encolar_lote.py`), que paraleliza descargas/TTS y encola los renders FFmpeg de forma segura.

## Salida al coordinador (máx. 4 líneas)
- Estado QC (`OK`), formato (`9:16` o `4:3`), duración exacta (`s`) y marca de agua (`activa`/`vacía`).
- Enlaces a `VIDEO_FINAL_*.mp4` y `carpeta_capcut\`.
