---
name: anime-planificador-lotes
description: Convierte banco_tendencias.md (o una lista de temas del usuario) en un plan semanal y una cola diaria lista para /teamwork (cola_diaria.json), asignando formato (estreno_9x16 o recap_4x3), duración, voz y slugs para producir 3–4 videos/día en Modo Lote sin pausas. Usar con modelo flash (Gemini 4 Hydrogen en /teamwork).
---

# Skill: anime-planificador-lotes (Planificación Semanal y Cola Diaria · Modelo `flash`)

## Propósito
Eliminar el bloqueo creativo diario y las pausas interactivas en `/teamwork` durante retos de producción diaria (30 días). Lee `banco_tendencias.md` + `aprendizajes_retencion.md` (si existe) y genera un lote estructurado listo para disparar guionistas y productores en paralelo.

## Archivos que lee y escribe
- **Entrada:**
  - `%USERPROFILE%\Desktop\anime_studio\banco_tendencias.md` *(opcional si el usuario da temas directos)*
  - `%USERPROFILE%\Desktop\anime_studio\aprendizajes_retencion.md` *(opcional, para priorizar formatos/ganchos ganadores)*
  - `%USERPROFILE%\Desktop\anime_studio\config_canal.json` *(opcional, para defaults de voz y vista)*
- **Salida:**
  - `%USERPROFILE%\Desktop\anime_studio\cola_diaria.json` *(lote activo del día para `/teamwork`)*
  - `%USERPROFILE%\Desktop\anime_studio\plan_semanal.md` *(calendario legible de 7 días si el usuario pide plan semanal)*

## Reglas de composición del lote diario (punto dulce sostenible)
- **Por defecto (si el usuario no especifica cantidad):** armar un lote de **3 a 4 videos/día**:
  - `2–3` videos `estreno_9x16`: priorizar **`XS` (`35–50 s`)** como default para noticias rápidas; usar **`S` (`60–75 s`)** solo cuando el tema combine varios anuncios fuertes (ej. fecha + película + pausa) y reservar **`M` (`120–150 s`)** solo para especiales o análisis profundos. Vista `hibrido_4x3_blur`, voz `04_hibrida_puck_dinamico` o `01_jorge_mx_dinamico`.
  - `1` video `recap_4x3` (máx. `4:30`, voz `04_hibrida_puck_dinamico` o `03_hibrida_charon_grave`) **solo si** el usuario indicó capítulos locales disponibles; si no, completar con `estreno_9x16`.
- **Slugs limpios y únicos:** `YYYYMMDD_<anime>_<tipo>` (minúsculas, sin acentos ni espacios, ej. `20261205_solo_leveling_s2_news`).
- **Sin duplicados:** revisar carpetas existentes en `%USERPROFILE%\Desktop\anime_studio\episodios\` para no repetir temas recientes.

## Esquema exacto de `cola_diaria.json`
```json
{
  "fecha": "YYYY-MM-DD",
  "modo_lote": true,
  "videos": [
    {
      "orden": 1,
      "slug": "20261205_ejemplo_news",
      "tipo": "A",
      "formato_video": "estreno_9x16",
      "titulo_anime": "Nombre oficial del anime",
      "tema_enfoque": "Fecha confirmada / polémica / dato curioso",
      "duracion_tamano": "XS",
      "vista_encuadre": "hibrido_4x3_blur",
      "voz_id": "04_hibrida_puck_dinamico",
      "fuente_local": "",
      "srt_local": "",
      "estado": "pendiente"
    }
  ]
}
```
*(Para `recap_4x3`: `"tipo": "B"`, `"formato_video": "recap_4x3"`, `"duracion_tamano": "RECAP"`, incluir `"capitulo": N` y `"fuente_local"`).*

## Salida al usuario / coordinador (máx. 6 líneas)
- Tabla compacta con `orden`, `slug`, `formato`, `duración`, `voz` y `tema_enfoque`.
- Enlace a `cola_diaria.json` (y `plan_semanal.md` si se pidió semana completa).
- Indicación lista para copiar/lanzar: *"Lote listo en `cola_diaria.json`. ¿Apruebas para lanzar los guionistas en `/teamwork` en Modo Lote?"*
