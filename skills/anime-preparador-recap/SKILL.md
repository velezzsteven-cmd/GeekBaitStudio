---
name: anime-preparador-recap
description: Valida archivos locales de capítulos (.mp4/.mkv) para recap_4x3, extrae subtítulos .srt embebidos automáticamente con FFmpeg y prepara la carpeta fuente\ del episodio antes de lanzar /teamwork. Nunca descarga material pirata; solo procesa archivos locales del usuario. Usar con modelo flash.
---

# Skill: anime-preparador-recap (Preparación Local de Capítulos · Modelo `flash`)

Script fijo: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-preparador-recap\scripts\preparar_recap.py`

## Propósito
Eliminar el principal cuello de botella de `recap_4x3` antes de iniciar `/teamwork`: verifica que el video local exista, mide su duración/resolución, extrae automáticamente la pista de subtítulos `.srt` embebida (priorizando español `spa`/`es`) para que `anime-resumen-capitulo` no tenga que adivinar escenas, y registra la ruta lista en `fuente\`.

> **Regla estricta de derechos:** Solo opera sobre archivos locales que el usuario ya tiene en su disco. **Nunca** descarga episodios completos de internet.

## Cómo ejecutarla
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-preparador-recap\scripts\preparar_recap.py --origen "C:\ruta\al\capitulo.mkv" --slug "solo_leveling_cap_01_recap"
```
- **Qué hace el script:**
  1. Crea `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\fuente\`.
  2. Inspecciona pistas con `ffprobe` (video, duración y subtítulos).
  3. Si el video es `.mp4`, crea un enlace/copia o registra su ruta directa (con `--copiar` lo copia a `fuente\capitulo.mp4`; por defecto guarda la referencia sin duplicar gigabytes).
  4. Si detecta subtítulos embebidos (SRT/ASS en español o inglés), los extrae a `fuente\subtitulos.srt` y genera un resumen limpio de texto sin timestamps largos (`fuente\dialogos_limpios.txt`) para ahorrar tokens al guionista.
  5. Guarda `fuente\manifest_recap.json` con `fuente_local`, `srt_local`, `dialogos_limpios`, `duracion_s` y `resolucion`.

## Salida al coordinador (máx. 4 líneas)
- Estado del archivo (`OK`), duración del capítulo, si se extrajo `.srt` (`sí/no`) y rutas listas para pasar a `anime-resumen-capitulo` o `cola_diaria.json`.
