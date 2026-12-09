---
name: anime-manga-review
description: Flujo dedicado de Review de Manga desde carpeta local con ordenamiento natural, pre-análisis de densidad (gate obligatorio de duración y formato 9:16 vs 16:9/4:3), presencia constante del Avatar Presenter desde catalogo_avatares.json (PiP + Full-Avatar) y renderizado dedicado en FFmpeg.
---

# Skill: anime-manga-review (Review de Manga con Avatar Presenter)

Scripts fijos:
- Pre-análisis: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-manga-review\scripts\analizar_manga.py`
- Render dedicado: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-manga-review\scripts\construir_video_manga.py`
- Catálogo de avatares: `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\gestor_avatares.py`

## Paso 1 — Ordenamiento natural y Pre-análisis de densidad (Gate obligatorio)
Antes de redactar una sola línea de guion, ejecuta el pre-analizador sobre la carpeta local de imágenes del capítulo:
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-manga-review\scripts\analizar_manga.py "<CARPETA_MANGA>" --out-dir "<EP_DIR>\assets"
```
- Garantiza **ordenamiento natural** (`1.jpg, 2.jpg ... 10.jpg` en orden cronológico exacto).
- Abre `<EP_DIR>\assets\manga_contact_sheet.jpg` (o inspecciona páginas clave con `read_file`) para evaluar globos de texto, páginas dobles y clímax.
- **Presenta SIEMPRE un diagnóstico breve al usuario y espera confirmación** antes de escribir `guion_y_storyboard.md` y `episodio.json`:
  - Total de páginas, páginas dobles detectadas y densidad de diálogos (soporta reviews de **hasta 10 capítulos de manga** de diferentes autores e historias).
  - **Duración ideal recomendada** (~140–150 palabras/minuto; autorizado rango largo de **7 a 15 minutos**, con mediana cercana a **12 minutos** en reviews de varios capítulos) y justificación.
  - **Formato recomendado** (`manga_9x16` para capítulos ligeros/acción rápida o `manga_16x9` / `manga_4x3` para capítulos densos de historia).
  - **Reels / cortes derivados por capítulo completo:** Cuando el usuario solicite Reels derivados de la review, cada Reel debe cubrir **al menos 1 capítulo completo del manga** (prohibido hacer cortes inesperados a mitad de capítulo) e indicar claramente en la descripción de qué capítulo se habla.

## Paso 2 — Guion + `episodio.json` (respetando reglas Anti-IA y anclaje en español)
Tras la confirmación del usuario, guarda `guion_y_storyboard.md` y `episodio.json` en `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\`:
- Mantén **todas** las reglas de `AGENTS.md`: estilo Anti-IA, anclaje de 2–3 palabras en español al inicio de cada bloque, continuidad cronológica lineal desde el Bloque 2 (solo Bloque 1 puede ser gancho con el panel más impactante).
- En cada bloque de `episodio.json` incluye:
  - `"modo_visual"`: `"full_avatar"` (intro, giros clave, opinión fuerte, cierre) o `"pip_manga"` (narración de viñetas con avatar en esquina).
  - `"emocion"`: emoción del catálogo (`sorpresa`, `analisis`, `hype`, `enojo`, `risa`, `tristeza`, `explicando`, `duda`, `epico`, `neutral`, `cierre`).
  - `"pagina"`: número de página (1-indexado según orden natural).
  - `"pan_dir"`: `"zoom"`, `"down"` o `"up"`.
- Campos raíz adicionales: `"formato_video": "manga_16x9"` (o `"manga_9x16"` / `"manga_4x3"`), `"carpeta_manga": "<ruta_absoluta>"`, `"duracion_tamano": "MANGA"`, `"modo_presentacion": "agatha_duo_extremos" | "duo_completo" | "steven_duo_extremos"`, `"voz_agatha": "05_hibrida_leda_cohost"`.
- En cada bloque indica `"personaje": "steven" | "agatha" | "duo"`:
  - **Inicio (presentación):** opcional según criterio del guionista; si lleva presentación, usar **Dúo ping-pong** (`"personaje": "duo"` + `"dialogo"`).
  - **Cierre (despedida):** **permanente** en **Dúo ping-pong** para toda review principal (y opcional en Reels según criterio del video).
  - **Química y ahorro de llamadas:** alternar por actos (`máx. 3–4` cambios de voz) y reservar el ping-pong (`duo_discutiendo` / broma / cariño) para paneles polémicos, reacciones clave y cierre; variar tonos (cómplice, sarcástico, discusión seria o humor felino) sin repetir lo ya dicho.
  - Emociones Dúo disponibles: `hombro_saludando`, `discutiendo`, `despedida`, `like`; emociones Agatha disponibles: `neutral`, `sorpresa`, `hype`, `risa`, `duda`, `explicando`, `ignorando`, `distraida`, `sueno`, `dormida`, `carinosa`, `ronroneando`, `suscribete_campanita`, `click_suscribirse`.

## Paso 3 — Reutilización estricta de avatares (`catalogo_avatares.json`)
- Consulta siempre `catalogo_avatares.json` mediante `gestor_avatares.py` pasando `--personaje steven|agatha|duo`.
- Reutiliza directamente los sprites base existentes de **Steven**, **Agatha** y **Dúo** en `personaje_transparentes\` y `expresiones_cache\`.
- Recuerda que la regla de **cosplays temáticos por franquicia** aplica tanto a **Steven** como a **Agatha** (pide siempre referencia visual antes de crear un cosplay nuevo).

## Paso 4 — Producción, Gate auditivo y QC
1. **TTS:** `python <PROD_SCRIPTS>\generar_tts.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 45`).
2. **Gate auditivo obligatorio** en voces híbridas (`03`/`04`): escuchar `assets\seg_01.mp3` con `read_file`.
3. **Audio y subtítulos:** `python <PROD_SCRIPTS>\ensamblar_audio_subs.py "<EP_DIR>"` (`NotificationTimeoutSeconds: 60`).
4. **Render dedicado de manga:**
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-manga-review\scripts\construir_video_manga.py "<EP_DIR>"
```
5. **QC visual:** abrir `assets\qc_strip_final.jpg` con `read_file` y verificar encuadre de viñetas, avatar PiP/Full-Avatar, marca de agua dual `[Mini-Avatar + @GeekBaitStudio]` y subtítulos legibles.
6. En paralelo al render, `anime-distribuidor-agent` genera `tiktok.md`, `youtube.md`, `facebook.md` y al finalizar `anime-miniaturas-portadas` genera las portadas PNG con cosplay/expresión desde caché.
