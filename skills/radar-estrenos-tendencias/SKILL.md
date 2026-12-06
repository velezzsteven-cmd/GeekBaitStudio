---
name: radar-estrenos-tendencias
description: Investiga con modelo flash y recomienda fechas de estreno verificadas de animes, capítulos semanales, series y videojuegos, junto con opiniones más populares de la comunidad, misiones destacadas, bugs virales, datos curiosos y datos 100% CONFIRMADOS. Ofrece siempre elegir nicho y tipo de búsqueda (o todas las opciones), guarda banco_tendencias.md y alimenta directamente a anime-guionista.
---

# Skill: radar-estrenos-tendencias (Fase 0 · Modelo `flash`)

## Paso 0 — Selector obligatorio de nicho y enfoque (si el usuario no lo especificó)
Si el usuario aún no indicó **qué nicho** o **qué tipo de datos** investigar, muéstrale estas opciones en **un solo mensaje corto** (puedes usar `ask_question` con selección múltiple o lista numerada compacta) antes de buscar:

1. **¿Sobre qué nicho investigamos?**
   - **`1` · Animes** *(estrenos de temporada, nuevas temporadas, películas)*
   - **`2` · Capítulos semanales** *(episodios recién emitidos en tendencia)*
   - **`3` · Series** *(Netflix, Max, Prime Video, Disney+, Apple TV+)*
   - **`4` · Videojuegos** *(lanzamientos, DLCs, actualizaciones)*
   - **`5` · Todos los nichos** *(radar mixto general)*
2. **¿Qué quieres que investigue?** *(elige una, varias o todas)*
   - **`A` · Fechas de estreno y datos `✅ CONFIRMADOS`**
   - **`B` · Opiniones más populares / debates de la comunidad**
   - **`C` · Datos curiosos y detalles ocultos**
   - **`D` · Misiones destacadas/secretas y bugs virales**
   - **`E` · Todas las opciones** *(búsqueda completa)*

*(Si el usuario ya indicó explícitamente nicho y enfoque en su mensaje, pasa directo a investigar sin repetir el menú).*

---

## Reglas de eficiencia y veracidad
- **Modelo óptimo:** ejecutar siempre con **`flash`** (`Gemini 4 Hydrogen` en `/teamwork`) antes de pasar a `anime-guionista` (`Claude Sonnet 5.5` / `inherit`).
- **Modo automatizado (`/schedule` o `anime-planificador-lotes`):** Si se invoca con nicho y enfoque predefinidos (ej. *"Nicho 1+2, Enfoque E"*), ejecuta directo sin mostrar el menú del Paso 0 y sobrescribe/actualiza `banco_tendencias.md` con la fecha del día.
- **Separación estricta de hechos:** etiqueta **`✅ CONFIRMADO`** solo datos verificados en fuentes oficiales/confiables (fecha, estudio/desarrolladora, plataforma, episodios, parche). Jamás mezcles rumores con datos confirmados; si mencionas un rumor relevante, márcalo **`⚠️ RUMOR`**.
- **Búsquedas eficientes:** `2–4` consultas `search_web` enfocadas estrictamente a los nichos y opciones elegidas por el usuario y a la fecha actual. Cero relleno.

## Estructura por recomendación (Top 3 a 5 según las opciones elegidas)
Incluye los bloques solicitados por el usuario (o todos si eligió `E`):
- **`✅ DATOS CONFIRMADOS`:** título oficial, fecha exacta, estudio/desarrolladora, plataforma/consola y fuente verificada.
- **Opiniones populares:** qué ama la comunidad, qué critica y el debate principal en comentarios.
- **Datos curiosos:** *easter eggs*, récords o detalles ocultos.
- **Misiones y bugs:** misiones secretas/imperdibles, retos y bugs virales o parches recientes.
- **Listo para video:** 1 gancho (1 línea) + formato sugerido (`estreno_9x16` S/M/L o `recap_4x3` máx. `4:30`).

## Entregable y Hand-off (mínimo consumo de tokens)
1. Guarda las fichas completas en `%USERPROFILE%\Desktop\anime_studio\banco_tendencias.md` (con fecha y filtros elegidos).
2. En el chat responde solo una **tabla resumen compacta (Top 3–5)** + enlace a `banco_tendencias.md` y pregunta:
   `¿De cuál número quieres hacer guion/video? (lo paso directo a anime-guionista)`
3. Cuando el usuario elija un número (o pase el banco a `anime-planificador-lotes`), entrega solo esa ficha a `anime-guionista` (`Claude Sonnet 5.5` / `inherit`) para que inicie sin repetir búsquedas.
