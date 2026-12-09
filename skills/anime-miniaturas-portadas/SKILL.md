---
name: anime-miniaturas-portadas
description: Genera portadas/miniaturas PNG dinámicas de alto impacto (1280x720 y 1080x1920) combinando caché de avatares/cosplays (`catalogo_avatares.json` + `expresiones_cache\`), composiciones variadas y composición local en Python + Pillow. Usar con modelo flash.
---

# Skill: anime-miniaturas-portadas (Portadas Dinámicas con Cosplay, Expresiones y Caché · Modelo `flash`)

Scripts fijos:
- `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\gestor_avatares.py`
- `%USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\generar_portadas.py`

Índice maestro y caché:
- Catálogo: `%USERPROFILE%\Desktop\anime_studio\identidad_canal_loto\edicion_sombrero\catalogo_avatares.json`
- Caché de expresiones/cosplays: `%USERPROFILE%\Desktop\anime_studio\identidad_canal_loto\edicion_sombrero\expresiones_cache\`
- Identidad base obligatoria: `%USERPROFILE%\Desktop\anime_studio\identidad_canal_loto\edicion_sombrero\avatar_03_espalda_sonrisa\avatar_03_espalda_sonrisa_800x800.png`, `personaje_transparentes\` y `agatha_referencias\`

## Paso 1 — Consulta obligatoria al catálogo (`catalogo_avatares.json`)
Antes de invocar `image-generator`, analiza `episodio.json` (franquicia principal y emoción dominante: `sorpresa`, `hype`, `enojo`, `analisis`, `tristeza`, `risa`, `duda`) y consulta el catálogo:
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\gestor_avatares.py buscar --personaje "<steven|agatha|duo>" --franquicia "<franquicia>" --emocion "<emocion>" --uso miniatura --preferir-cosplay
```
- **Regla estricta de reutilización:**
  - Si ya existe un **cosplay** de esa franquicia o una **expresión base** de **Steven**, **Agatha** o **Dúo** que encaja, **reutilízalo directamente** sin llamar a `image-generator` (\$0 costo).
  - **Solo si es una franquicia nueva** donde el usuario aprobó/pide cosplay contextual (o falta una emoción que no existe en `catalogo_avatares.json`), invoca `image-generator` usando como referencia facial obligatoria el avatar base del personaje (`avatar_03_espalda_sonrisa_800x800.jpg` para Steven o `co_host_femenina_sombrero_1796776395862.jpg` para Agatha), caracterizándolo con el vestuario del protagonista del tema sobre fondo blanco sólido `#FFFFFF` (pide siempre foto de referencia previa al usuario).
  - Luego limpia el fondo y regístralo inmediatamente en el catálogo para futuras producciones:
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\gestor_avatares.py registrar --personaje "<steven|agatha|duo>" --archivo "<ruta_en_expresiones_cache.png>" --tipo cosplay --franquicia "<franquicia>" --emocion "<emocion>" --uso miniatura full_avatar --limpiar-fondo
```

## Paso 2 — Composición dinámica (4 layouts + paleta del canal)
Ejecuta `generar_portadas.py` (usa automáticamente `catalogo_avatares.json`, paleta `#0E0D1F` / `#00E5FF` / `#1CF2A8` / `#7C4DFF` / `#F8CE4E` / `#E8323E` y alterna layouts):
```powershell
python %USERPROFILE%\.gemini\config\plugins\anime-shorts-studio\skills\anime-miniaturas-portadas\scripts\generar_portadas.py "<EP_DIR>" --titulo "TEXTO 2-4 PALABRAS" --etiqueta "CAP. 1" --emocion "<emocion>" --franquicia "<franquicia>" --layout auto
```
- **Layouts disponibles (`--layout`):**
  - `auto` (default): alterna automáticamente por episodio entre los 4 layouts para cero repetición visual.
  - `izquierda`: plano medio del avatar en primer plano a la izquierda con aura cian + fondo dramático difuminado + titular a la derecha.
  - `duelo`: composición cara a cara con diagonal rojo/dorado, escena/antagonista a la izquierda y avatar reaccionando a la derecha.
  - `split`: pantalla dividida con separador neón `#00E5FF`, escena clave vs reacción del avatar.
  - `clasico`: frame central dramático + avatar en esquina + degradado inferior.
- **Parámetros opcionales:** `--segundo 1.2`, `--formato ambas|9x16|16x9`, `--avatar "<ruta_png>"`, `--fondo "<imagen>"`, `--sin-avatar`.
- **Salida:** `%USERPROFILE%\Desktop\anime_studio\entregas\<slug>\portada_vertical_9x16.png` y/o `miniatura_youtube_16x9.png`.

## Reglas de diseño y QC
1. **Doble gancho (Portada ≠ Título):** Nunca repetir el título del video; usar **2–4 palabras gigantes de impacto emocional** (*"¿EL FINAL?!"*, *"NO PUEDE SER"*, *"TRAICIÓN TOTAL"*).
2. **Cero obstrucción facial:** Abrir el PNG generado con `read_file` para confirmar que el titular nunca tapa el rostro del avatar ni del personaje clave.
3. Si el frame en `1.2 s` tiene desenfoque, re-ejecutar **máximo 1 vez** con `--segundo 2.2` o `--segundo 4.0`.

## Salida al coordinador (máx. 3 líneas)
- Enlaces a los PNG generados en `entregas\<slug>\`, layout/avatar utilizado y confirmación visual `OK`.
