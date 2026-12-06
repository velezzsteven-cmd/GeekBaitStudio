---
name: anime-cola-render
description: Ejecuta lotes de 2 a 6 episodios ya aprobados en /teamwork paralelizando descargas y TTS pero encolando el render FFmpeg de 1 en 1 para no saturar CPU ni disparar watchdogs falsos. Genera un resumen consolidado de QC. Usar con modelo flash (Gemini 4 Hydrogen en /teamwork).
---

# Skill: anime-cola-render (Productor Batch con Cola FFmpeg · Modelo `flash`)

Script fijo: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-cola-render\scripts\encolar_lote.py`

## Cuándo usar esta skill
Siempre que haya **2 o más episodios** con `episodio.json` aprobados en el mismo turno (especialmente dentro de `/teamwork`). Evita que múltiples workers ejecuten `construir_video_final.py` simultáneamente y colapsen la CPU.

## Flujo en 2 fases (rápido y seguro)

### Fase 1 — Preparación paralela (`--fase prep`)
Corre en paralelo (red + CPU ligera) `generar_tts.py`, `descargar_oficiales.py` (en `estreno_9x16`) y `ensamblar_audio_subs.py` para todos los slugs del lote:
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-cola-render\scripts\encolar_lote.py --fase prep <slug1> <slug2> <slug3>
```
*(También acepta `--cola %USERPROFILE%\Desktop\anime_studio\cola_diaria.json` para leer todos los slugs automáticamente).*
- `NotificationTimeoutSeconds`: `150`.

### Fase 2 — Selección visual (`shot_plan.json`) en `estreno_9x16`
Para cada slug de tipo `estreno_9x16` que terminó la Fase 1:
- Abrir su `assets\contact_sheet_*.jpg` (en subagente `flash`) y generar `assets\shot_plan.json` siguiendo estrictamente el camino recto cronológico y ritmo variable de `anime-productor-video`.
- Los slugs `recap_4x3` no requieren `shot_plan.json` manual.

### Fase 3 — Render FFmpeg en cola secuencial (`--fase render`)
Ejecuta `construir_video_final.py` **de 1 en 1** (o `--max-ffmpeg 2` solo en PCs de alto rendimiento) con watchdog independiente por episodio:
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-cola-render\scripts\encolar_lote.py --fase render <slug1> <slug2> <slug3>
```
- `NotificationTimeoutSeconds`: `240` por lote de 2–3 videos (`360` si son 4+ o incluye recaps largos).
- El script escribe `%USERPROFILE%\Desktop\anime_studio\ultimo_lote_reporte.json` con estado `OK`/`ERROR`, duración, ruta del MP4 y ruta de `qc_strip_final.jpg` de cada episodio.

## QC final consolidado
1. Leer `ultimo_lote_reporte.json`.
2. Abrir con `read_file` cada `assets\qc_strip_final.jpg` exitoso para confirmar encuadre limpio y subtítulos legibles.
3. Si algún episodio falló, reportar solo ese slug sin repetir los que ya quedaron `OK` (máx. 1 reintento).

## Salida al coordinador (máx. 6 líneas)
- Tabla compacta: `slug | formato | duración | estado QC | MP4`.
- Enlace a `ultimo_lote_reporte.json`.
