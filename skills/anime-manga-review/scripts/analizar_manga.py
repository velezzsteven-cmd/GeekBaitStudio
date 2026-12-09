"""Pre-analizador de carpetas de capítulos de manga con ordenamiento natural.

Inspecciona una carpeta local de imágenes de manga, las ordena con natural sorting
(para que 2.jpg siempre vaya antes que 10.jpg), detecta páginas dobles, estima
densidad visual/textual y recomienda duración ideal (~145 ppm) + formato (9:16 vs 16:9 / 4:3).
"""

import argparse
import json
import os
import re
import sys
from PIL import Image

EXTS_VALIDAS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def natural_sort_key(nombre: str) -> list:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", nombre)]


def listar_paginas_ordenadas(carpeta: str) -> list[str]:
    if not os.path.isdir(carpeta):
        raise FileNotFoundError(f"No existe la carpeta de manga: {carpeta}")
    archivos = [
        f for f in os.listdir(carpeta)
        if os.path.splitext(f)[1].lower() in EXTS_VALIDAS
        and os.path.isfile(os.path.join(carpeta, f))
    ]
    archivos.sort(key=natural_sort_key)
    return [os.path.join(carpeta, f) for f in archivos]


def estimar_densidad_pagina(img_path: str) -> dict:
    """Heurística rápida $0 en Pillow: analiza aspect ratio (página doble) y complejidad de bordes/tinta."""
    with Image.open(img_path) as im:
        w, h = im.size
        ratio = w / max(1, h)
        es_doble = ratio >= 1.15
        # Reducir a miniatura en grises para medir varianza / zonas blancas (globos de texto) vs tinta
        small = im.convert("L").resize((160, 220), Image.Resampling.BILINEAR)
        pixels = list(small.getdata())
        total = len(pixels)
        blancos = sum(1 for p in pixels if p >= 235)
        oscuros = sum(1 for p in pixels if p <= 60)
        medios = total - blancos - oscuros
        pct_blanco = blancos / total
        pct_oscuro = oscuros / total
        # Páginas con mucho contraste texto/globo suelen tener balance alto de blanco + trazos finos
        # Páginas dobles de acción tienen más tinta/medios
        if es_doble:
            nivel = "climax_doble"
            segundos_est = 14.0
        elif pct_blanco > 0.42 and pct_oscuro > 0.14:
            nivel = "alta_dialogo"
            segundos_est = 11.5
        elif pct_oscuro > 0.48:
            nivel = "accion_oscura"
            segundos_est = 7.5
        else:
            nivel = "media"
            segundos_est = 9.0

        return {
            "archivo": os.path.basename(img_path),
            "ruta": img_path,
            "ancho": w,
            "alto": h,
            "ratio": round(ratio, 2),
            "es_pagina_doble": es_doble,
            "densidad": nivel,
            "segundos_estimados": segundos_est,
        }


def generar_hoja_contacto_manga(paginas: list[dict], out_jpg: str, cols: int = 5) -> str:
    """Crea una hoja de contacto numerada para que el guionista visualice el capítulo rápido."""
    thumb_w, thumb_h = 240, 320
    rows = (len(paginas) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb_w, max(1, rows) * thumb_h), (18, 18, 28))
    for idx, p in enumerate(paginas):
        r, c = divmod(idx, cols)
        try:
            with Image.open(p["ruta"]) as im:
                cp = im.convert("RGB")
                cp.thumbnail((thumb_w - 8, thumb_h - 8), Image.Resampling.LANCZOS)
                ox = c * thumb_w + (thumb_w - cp.width) // 2
                oy = r * thumb_h + (thumb_h - cp.height) // 2
                sheet.paste(cp, (ox, oy))
        except Exception:
            continue
    os.makedirs(os.path.dirname(out_jpg), exist_ok=True)
    sheet.save(out_jpg, "JPEG", quality=85)
    return out_jpg


def analizar_carpeta(carpeta: str, out_dir: str | None = None) -> dict:
    rutas = listar_paginas_ordenadas(carpeta)
    if not rutas:
        raise ValueError(f"No se encontraron imágenes (.jpg/.png/.webp) en {carpeta}")

    paginas = []
    for idx, r in enumerate(rutas, 1):
        info = estimar_densidad_pagina(r)
        info["indice"] = idx
        paginas.append(info)

    total_pags = len(paginas)
    dobles = [p["indice"] for p in paginas if p["es_pagina_doble"]]
    altas_dialogo = sum(1 for p in paginas if p["densidad"] == "alta_dialogo")
    duracion_base_s = sum(p["segundos_estimados"] for p in paginas)
    # Añadir margen para intro Full-Avatar (10s) + cierre/opinión (14s)
    duracion_rec_s = int(round(duracion_base_s + 24))
    palabras_rec = int(round((duracion_rec_s / 60.0) * 145))

    # Decisión de formato recomendado
    if duracion_rec_s <= 135 and len(dobles) <= 1 and altas_dialogo <= max(3, total_pags // 3):
        formato_rec = "manga_9x16"
        motivo_fmt = (
            f"Capítulo ágil ({total_pags} págs., densidad ligera/acción rápida): ideal en Vertical 9:16 "
            f"(Shorts/TikTok/Reels) de ~{duracion_rec_s // 60}:{duracion_rec_s % 60:02d}."
        )
    else:
        formato_rec = "manga_16x9"
        motivo_fmt = (
            f"Capítulo denso ({total_pags} págs., {len(dobles)} página(s) doble(s), {altas_dialogo} págs. con diálogo denso): "
            f"ideal en Horizontal 16:9 (YouTube) o 4:3 para lucir las viñetas sin recortar texto, "
            f"con duración estimada de ~{duracion_rec_s // 60}:{duracion_rec_s % 60:02d}."
        )

    contact_sheet = None
    if out_dir:
        contact_sheet = generar_hoja_contacto_manga(paginas, os.path.join(out_dir, "manga_contact_sheet.jpg"))

    return {
        "carpeta_manga": os.path.abspath(carpeta),
        "total_paginas": total_pags,
        "paginas_dobles": dobles,
        "paginas_dialogo_denso": altas_dialogo,
        "duracion_recomendada_s": duracion_rec_s,
        "duracion_recomendada_mmss": f"{duracion_rec_s // 60}:{duracion_rec_s % 60:02d}",
        "palabras_objetivo_145ppm": palabras_rec,
        "formato_recomendado": formato_rec,
        "justificacion": motivo_fmt,
        "contact_sheet": contact_sheet,
        "paginas": paginas,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-analizador de carpetas de manga con ordenamiento natural.")
    parser.add_argument("carpeta_manga", help="Ruta a la carpeta con las imágenes del capítulo")
    parser.add_argument("--out-dir", default="", help="Carpeta opcional para guardar diagnostico_manga.json y hoja de contacto")
    args = parser.parse_args()

    out_dir = os.path.abspath(args.out_dir) if args.out_dir else None
    diag = analizar_carpeta(args.carpeta_manga, out_dir=out_dir)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        out_json = os.path.join(out_dir, "diagnostico_manga.json")
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(diag, f, ensure_ascii=False, indent=2)
        print(f"[OK] Diagnóstico guardado en: {out_json}")
        if diag["contact_sheet"]:
            print(f"[OK] Hoja de contacto: {diag['contact_sheet']}")

    print(json.dumps({k: v for k, v in diag.items() if k != "paginas"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
