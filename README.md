# Anime Shorts Studio (`anime-shorts-studio`)

Plugin multi-modelo para **Antigravity** creado para la producción diaria y en lote (`/teamwork`) de videos de anime, series y videojuegos (**GeekBaitStudio**).

Incluye **11 skills**, **6 subagentes especializados**, reglas operativas (`rules/AGENTS.md`) y scripts en Python (FFmpeg + Edge-TTS + Pillow = \$0 en render local) para producir:
- **Formato A (`estreno_9x16`)**: Shorts / Reels / TikTok verticales `1080×1920` (XS: 35–50s, S: 60–75s, M: 120–150s, L: 180–220s) con subtítulos karaoke amarillo `#FFE600` y vista `hibrido_4x3_blur` o `cine_blur`.
- **Formato B (`recap_4x3`)**: Resúmenes de capítulo en horizontal `4:3` (`1080×810`, máx. `4:30`) con ritmo narrativo directo y subtítulos limpios.
- **Formato C (`manga_9x16` / `manga_16x9` / `manga_4x3`)**: Reviews de hasta 10 capítulos de manga desde carpeta local con ordenamiento natural, pre-análisis de densidad y Avatar Presenter (`catalogo_avatares.json` + `expresiones_cache/`).

Todos los formatos incorporan marca de agua dual (`[Mini-Avatar + @GeekBaitStudio]`) y caché reutilizable de avatares/cosplays.

---

## Rutas de instalación y trabajo

### 1. Ruta donde instalar este plugin (Antigravity)
Clona o copia el contenido de este repositorio en la carpeta de plugins de Antigravity:

- **Windows:** `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio`
- **macOS / Linux:** `~/.gemini/config/plugins/anime-shorts-studio`

```powershell
git clone https://github.com/velezzsteven-cmd/GeekBaitStudio.git "$env:USERPROFILE\.gemini\config\plugins\anime-shorts-studio"
```

### 2. Ruta de la carpeta de trabajo del estudio
Por defecto, los scripts y skills leen y guardan episodios, audios y entregas en:

- **Windows:** `%USERPROFILE%\Desktop\anime_studio\`
- **Personalizable:** puedes cambiar la ruta definiendo la variable de entorno `ANIME_STUDIO_DIR`.

Estructura esperada dentro de `anime_studio\`:
```text
anime_studio/
├── config_canal.json        # Copiar desde config_canal.example.json y personalizar
├── banco_tendencias.md      # Generado por radar-estrenos-tendencias
├── cola_diaria.json         # Generado por anime-planificador-lotes
├── aprendizajes_retencion.md# Actualizado por anime-analitica-retencion
├── episodios/<slug>/        # Guion, episodio.json, assets y VIDEO_FINAL_*.mp4
└── entregas/<slug>/         # tiktok.md, youtube.md, facebook.md y portadas PNG
```

### 3. Requisitos locales (Python)
```powershell
pip install edge-tts imageio-ffmpeg pillow yt-dlp
```

---

## Prompts listos para usar

Copia y pega cualquiera de estos prompts en Antigravity según lo que necesites producir:

### 1. Radar de tendencias + plan del día (Modo Lote)
> ```text
> Usa anime-shorts-studio: busca estrenos confirmados, opiniones populares, bugs y datos curiosos de anime y videojuegos esta semana, guarda banco_tendencias.md y arma el lote del día en cola_diaria.json.
> ```

### 2. Producir el lote del día en paralelo (`/teamwork`)
> ```text
> Produce el lote del día de cola_diaria.json en Modo Lote con guiones, cola FFmpeg, portadas y copies de redes para GeekBaitStudio.
> ```

### 3. Crear 1 solo video vertical 9:16 (noticias / novedades / curiosidades)
> ```text
> Quiero crear un video formato 9:16 con anime-guionista sobre [NOMBRE DEL ANIME O TEMA], duración [S/M/L] y voz 01_jorge_mx_dinamico. Cuando apruebe episodio.json, lanza producción y redes en paralelo.
> ```

### 4. Crear 1 resumen de capítulo 4:3 (máx. 4:30)
> ```text
> Prepara y redacta un resumen de capítulo formato recap_4x3 (máx. 4:30) usando anime-preparador-recap y anime-resumen-capitulo para [NOMBRE DEL ANIME - CAPÍTULO X] con mi archivo local en episodios/<slug>/fuente/.
> ```

### 5. Crear un Review de Manga con Avatar Presenter
> ```text
> Usa anime-manga-review con la carpeta local de capítulos de [NOMBRE DEL MANGA]: ejecuta primero el pre-análisis de densidad, propón duración y formato (9:16, 16:9 o 4:3) y reutiliza el Avatar Presenter desde catalogo_avatares.json.
> ```

### 6. Analítica semanal de retención
> ```text
> Usa anime-analitica-retencion: analiza las métricas de esta semana (vistas, retención a 3s, % completado y comentarios) y actualiza aprendizajes_retencion.md para mejorar los próximos guiones.
> ```

---

## Contenido del repositorio

| Carpeta / Archivo | Descripción |
| :--- | :--- |
| `plugin.json` | Manifiesto del plugin (`v1.4.0`) y prompts sugeridos. |
| `rules/AGENTS.md` | Reglas de formatos, continuidad cronológica, enrutamiento multi-IA, marca de agua dual, avatares/cosplay, watchdog y publicación escalonada. |
| `agents/` | 6 subagentes: `radar-estrenos-agent`, `anime-guionista-agent`, `anime-resumen-agent`, `anime-productor-agent`, `anime-distribuidor-agent`, `anime-analitica-agent`. |
| `skills/` | 11 skills completas (`SKILL.md` + scripts Python de TTS, descarga oficial, subtítulos, render FFmpeg, manga review, marca de agua dual, gestor de avatares, cola por lotes, preparador de recaps y portadas). |
| `config_canal.example.json` | Plantilla de configuración del canal sin datos privados. |
