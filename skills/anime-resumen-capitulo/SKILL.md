---
name: anime-resumen-capitulo
description: Redacta guiones de resumen de 1 capítulo de anime en máximo 4:30 (210–270 s) al estilo @z7resumendeanime (formato 4:3, lenguaje directo "el prota", gancho in media res, continuidad cronológica lineal, secuencias de pelea largas de 5–7.5 s, 0 tiempos muertos y subtítulos blancos abajo). Genera episodio.json compatible con anime-productor-video y anime-distribuidor-redes en paralelo. Usar con Claude Sonnet/Opus 5.5 (inherit en chat normal o fijado en /swarm; respaldo Gemini 4 Carbon).
---

# Skill: anime-resumen-capitulo (Estilo `@z7resumendeanime` · Máx. `4:30`)

## Reglas de eficiencia y cumplimiento
- Cero relleno ni teoría. Habla solo lo necesario.
- **Límite duro de duración:** **MÁXIMO `4:30` (`270 segundos`)**. Objetivo ideal: `4:05 – 4:25` (`245 – 265 s`).
- **Fuente visual segura:** Pregunta al usuario la ruta local de su archivo de capítulo (ej. `C:\...\capitulo_01.mp4`) o sus clips/subtítulos `.srt`. **Nunca descargues capítulos completos de sitios piratas.** Si el usuario aún no tiene el video local, puedes redactar el guion + storyboard verificado y dejar el episodio listo para ensamblar en cuanto coloque el `.mp4` en `episodios\<slug>\fuente\capitulo.mp4`.

## Datos mínimos a confirmar (solo los que falten; saltar en Modo Lote)
> **Modo Lote (`/teamwork` o `cola_diaria.json`):** Si el coordinador ya entregó anime, capítulo, voz y `fuente_local` (o está en `cola_diaria.json`), **no preguntes** y pasa directo al Paso 1. Si existe `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md`, aplícalo al gancho y ritmo.

1. **Anime y número de capítulo** (ej. *Solo Leveling Cap. 1*).
2. **Modo de presentación (`modo_presentacion`):**
   - `agatha_duo_extremos`: desarrollo narrado por **Agatha** (`05_hibrida_leda_cohost`), cierre **permanente** en **Dúo ping-pong** e inicio en dúo **opcional** según criterio del guionista.
   - `duo_completo`: todo el resumen alternando **Steven** y **Agatha**, cierre **permanente** en **Dúo ping-pong** e inicio opcional.
   - `steven_duo_extremos`: desarrollo narrado por **Steven**, cierre **permanente** en **Dúo ping-pong** e inicio opcional.
   *(Nota: en **Reels** derivados, el cierre en dúo también es opcional a criterio del video; cuando haya presentación inicial, usar siempre el estilo Dúo ping-pong. En `duo_completo`, alternar por actos y usar ping-pong solo en 1 discusión/broma clave + cierre para ahorrar llamadas TTS y dar química real entre Steven y Agatha).*
3. **Voz de Steven** *(si aplica)*: `04_hibrida_puck_dinamico`, `03_hibrida_charon_grave`, `01_jorge_mx_dinamico` o `02_jorge_mx_grave_epico`. *(Agatha usa `05_hibrida_leda_cohost`).*
4. **Archivo fuente local** (ruta del `.mp4` del capítulo y opcionalmente `.srt`, si ya lo tiene en su PC).

## Regla base "Anti-IA" y tono narrativo (obligatorio)
- **Prohibido usar:** *"En un mundo donde"*, *"Sin embargo"*, *"Cabe destacar"*, *"Prepárate para"*, *"Adéntrate en"*, *"fascinante"*, *"épico"*, *"increíble"*, *"lo que no sabía es que"*.
- **Personalidad:** Narrador latino de anime con calle, directo y sarcástico cuando toca, pero serio en los momentos duros. Cuéntale el capítulo a un amigo en menos de 4 minutos sin aburrirlo ni un segundo.
- **Arranque en seco:** Entra directo en medio del problema (cero *"Hoy vamos a resumir..."*).
- **Tensión y respiro:** Después de una escena pesada, suelta un remate seco o irónico de `4–6` palabras (*"Spoiler: salió mal."*, *"Y ahí se acabó la paciencia."*).
- **Acciones físicas, no abstracciones:** Describe gestos y hechos concretos (*"le tiembla la mano al sacar la espada"* en vez de *"sentía mucho miedo"*).
- **Ritmo oral:** Mezcla frases cortas con alguna larga, con puntos y pausas pensadas para voz alta.

## Paso 1 — Extraer la trama exacta del capítulo (bajo consumo)
- Si el usuario dio un `.srt` local: léelo para seguir el orden exacto de escenas.
- Si no hay `.srt`: haz máximo **1–2 `search_web`** de la sinopsis oficial / wiki del capítulo específico para no inventar eventos ni nombres.

## Paso 2 — Fórmula narrativa exacta de `@z7resumendeanime`
- **Extensión estricta:**
  - Con `01_jorge_mx_dinamico` o `04_hibrida_puck_dinamico`: **`650 – 730 palabras`** (`~240 – 265 s`, nunca pasar de `740` palabras).
  - Con `02_jorge_mx_grave_epico` o `03_hibrida_charon_grave`: **`600 – 670 palabras`** (`~240 – 265 s`, nunca pasar de `685` palabras).
- **Estilo verbal y temporalidad obligatoria:**
  - **Gancho *in media res* (`Bloque 1` · ÚNICA excepción temporal):** Busca siempre **el mejor panel o momento más impactante del capítulo/serie** para realzar la atención desde el primer segundo (*«El prota nunca imaginó que…»* / *«Nadie podía creer lo que el prota acababa de hacer…»*).
  - **Camino recto cronológico (`Bloque 2` a `Bloque 14`):** Prohibido saltar adelante y atrás entre escenas. Desde el Bloque 2 se cuentan los hechos **estrictamente en línea recta desde el inicio del capítulo hasta el cierre** (etiquetando `"orden_temporal"` en cada bloque de `episodio.json`).
  - **Tercera persona simplificada:** Llama **`el prota`** al protagonista y usa apodos claros para secundarios (*el hermano mayor, el comandante, el líder del gremio*) evitando saturar con nombres japoneses difíciles.
  - **Ritmo acción → reacción exagerada → consecuencia:** Cada 2–3 frases marca una reacción clara (*«se quedó con la boca abierta»*, *«no podía creer lo que veía»*, *«pero cometió el peor error»*).
  - **Cierre con gancho a Parte 2 / Cap. siguiente (`Bloque 14`):** Corta en el clímax o revelación final del episodio invitando a comentar/seguir para el siguiente capítulo (`~20–25 palabras`).

## Estructura en 14 bloques (`~45–55 palabras` por bloque · estrictamente cronológica)
1. **Gancho *in media res*** (único adelanto del clímax · `2` planos rápidos `1.5–1.8 s`)
2. **Regreso al inicio / situación del prota** *(desde aquí todo avanza siempre en orden cronológico)*
3. **Reglas del mundo o desventaja inicial** *(narrativa `3.5–5.0 s`)*
4. **Primer detonante / humillación o descubrimiento**
5. **Desarrollo del conflicto #1**
6. **Primer momento de sorpresa / habilidad oculta**
7. **Reacción de los testigos / escalada**
8. **Nuevo obstáculo o rival del capítulo**
9. **Preparación / tensión antes del choque**
10. **Enfrentamiento o prueba central (parte 1)** *(acción continua `5.0–7.5 s` con micro-salto `0.8–1.2 s` dentro de la misma pelea)*
11. **Giro inesperado del combate o trama (parte 2)** *(acción continua `5.0–7.5 s`)*
12. **Resolución contundente / reacción en shock**
13. **Consecuencia o nueva amenaza que abre el capítulo siguiente**
14. **Cierre relámpago + CTA** (*«Si quieres el resumen del capítulo X, guarda este video y sígueme»*)

## Paso 3 — Guardar entregables compatibles con Productor + Distribuidor en paralelo
Guarda en `%USERPROFILE%\Desktop\anime_studio\episodios\<slug>\`:
1. `guion_y_storyboard.md`: Guion completo + guía rápida de escenas del capítulo.
2. `episodio.json`:
```json
{
  "slug": "anime_cap_01_recap",
  "titulo_anime": "Nombre del Anime — Capítulo 1",
  "capitulo": 1,
  "formato_video": "recap_4x3",
  "duracion_tamano": "RECAP",
  "voz_id": "01_jorge_mx_dinamico",
  "fuente_local": "C:\\ruta\\al\\capitulo.mp4",
  "segments": [
    {"id": 1, "orden_temporal": "gancho_mejor_momento", "label": "GANCHO · Escena de impacto", "clip_hint": "Mejor panel/momento del capítulo", "is_poster": false, "text": "..."}
  ]
}
```
*(En `recap_4x3` todos los bloques llevan `"is_poster": false` porque el cierre continúa con metraje del capítulo en `4:3` hasta el último segundo).*

## Salida al usuario / coordinador (máx. 6 líneas)
- `[██░░░░░░░░] 20% · Guion recap (máx. 4:30) y episodio.json listos`
- Enlaces a `guion_y_storyboard.md` y `episodio.json`, conteo exacto de palabras, voz elegida y confirmación de `fuente_local`.
- Pregunta: `¿Apruebas el guion para lanzar producción (4:3) y redes en paralelo?`
