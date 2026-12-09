"""Gestor central del catálogo y caché de avatares/expresiones/cosplays.

Consulta `catalogo_avatares.json` antes de invocar `image-generator` para reutilizar
sprites existentes, registrar nuevos cosplays/expresiones y limpiar fondos blancos
para garantizar transparencia PNG real.
"""

import argparse
from collections import deque
import json
import os
import re
import unicodedata
from PIL import Image

CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")
DEFAULT_BASE = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "identidad_canal_loto", "edicion_sombrero")
DEFAULT_CATALOG = os.path.join(DEFAULT_BASE, "catalogo_avatares.json")


def normalizar_clave(texto: str) -> str:
    s = unicodedata.normalize("NFKD", (texto or "").strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def obtener_ruta_catalogo() -> str:
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            ruta = cfg.get("identidad_visual", {}).get("catalogo_avatares")
            if ruta:
                return ruta
        except Exception:
            pass
    return DEFAULT_CATALOG


def cargar_catalogo(catalogo_path: str | None = None) -> dict:
    path = catalogo_path or obtener_ruta_catalogo()
    if not os.path.isfile(path):
        return {
            "version": "1.0",
            "carpeta_base": DEFAULT_BASE,
            "carpeta_personaje_transparentes": os.path.join(DEFAULT_BASE, "personaje_transparentes"),
            "carpeta_expresiones_cache": os.path.join(DEFAULT_BASE, "expresiones_cache"),
            "avatares": [],
        }
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolver_ruta_avatar(entry: dict, catalogo: dict) -> str:
    archivo = entry.get("archivo", "")
    if os.path.isabs(archivo):
        return archivo
    base = catalogo.get("carpeta_base") or DEFAULT_BASE
    return os.path.join(base, archivo)


def buscar_avatar(
    emocion: str = "neutral",
    franquicia: str = "general",
    uso: str | None = None,
    preferir_cosplay: bool = False,
    personaje: str | None = None,
    catalogo_path: str | None = None,
) -> dict | None:
    """Devuelve el mejor match existente en disco desde `catalogo_avatares.json`.

    Prioridad:
    1. Si `preferir_cosplay` y `franquicia != "general"`: cosplay exacto (franquicia + emoción), luego cosplay de esa franquicia.
    2. Sprite base con emoción exacta o alias de emoción coincidente.
    3. Fallback a sprite base neutral/sonrisa existente en disco.
    """
    cat = cargar_catalogo(catalogo_path)
    avatares = cat.get("avatares", [])
    emo_norm = normalizar_clave(emocion or "neutral")
    fran_norm = normalizar_clave(franquicia or "general")
    uso_norm = normalizar_clave(uso) if uso else ""
    pers_norm = normalizar_clave(personaje) if personaje else ""

    disponibles = []
    for av in avatares:
        if pers_norm and normalizar_clave(av.get("personaje", "steven")) != pers_norm:
            continue
        ruta = resolver_ruta_avatar(av, cat)
        if os.path.isfile(ruta):
            item = dict(av)
            item["ruta_absoluta"] = ruta
            disponibles.append(item)

    if not disponibles:
        return None

    def coincide_emocion(av: dict) -> bool:
        if normalizar_clave(av.get("emocion", "")) == emo_norm:
            return True
        aliases = [normalizar_clave(a) for a in av.get("alias_emociones", [])]
        return emo_norm in aliases

    def score_uso(av: dict) -> int:
        if not uso_norm:
            return 0
        usos = [normalizar_clave(u) for u in av.get("uso_recomendado", [])]
        return 2 if uso_norm in usos else 0

    # 1. Cosplay exacto para franquicia
    if preferir_cosplay and fran_norm and fran_norm != "general":
        exact_cos = [
            a for a in disponibles
            if normalizar_clave(a.get("franquicia", "")) == fran_norm and coincide_emocion(a)
        ]
        if exact_cos:
            exact_cos.sort(key=score_uso, reverse=True)
            return exact_cos[0]
        any_cos = [
            a for a in disponibles
            if normalizar_clave(a.get("franquicia", "")) == fran_norm
        ]
        if any_cos:
            any_cos.sort(key=score_uso, reverse=True)
            return any_cos[0]

    # 2. Emoción exacta en base/general
    emo_matches = [a for a in disponibles if coincide_emocion(a)]
    if emo_matches:
        emo_matches.sort(
            key=lambda a: (
                1 if normalizar_clave(a.get("franquicia", "")) == fran_norm else 0,
                1 if a.get("tipo") == "base" else 0,
                score_uso(a),
            ),
            reverse=True,
        )
        return emo_matches[0]

    # 3. Fallback neutral
    for a in disponibles:
        if normalizar_clave(a.get("emocion", "")) in ("neutral", "sonrisa", "presentacion"):
            return a
    return disponibles[0]


def tiene_match_exacto(emocion: str, franquicia: str = "general", tipo: str = "base") -> bool:
    cat = cargar_catalogo()
    emo_norm = normalizar_clave(emocion)
    fran_norm = normalizar_clave(franquicia)
    for av in cat.get("avatares", []):
        if av.get("tipo") != tipo:
            continue
        if normalizar_clave(av.get("franquicia", "")) != fran_norm:
            continue
        aliases = [normalizar_clave(a) for a in av.get("alias_emociones", [])]
        if normalizar_clave(av.get("emocion", "")) == emo_norm or emo_norm in aliases:
            if os.path.isfile(resolver_ruta_avatar(av, cat)):
                return True
    return False


def registrar_avatar(
    archivo: str,
    tipo: str,
    franquicia: str,
    emocion: str,
    uso_recomendado: list[str],
    alias_emociones: list[str] | None = None,
    avatar_id: str | None = None,
    personaje: str = "steven",
    catalogo_path: str | None = None,
) -> dict:
    """Registra o actualiza una entrada en `catalogo_avatares.json`."""
    path = catalogo_path or obtener_ruta_catalogo()
    cat = cargar_catalogo(path)
    base = cat.get("carpeta_base") or DEFAULT_BASE

    rel_archivo = archivo
    if os.path.isabs(archivo):
        try:
            rel_archivo = os.path.relpath(archivo, base)
        except ValueError:
            rel_archivo = archivo

    av_id = avatar_id or normalizar_clave(os.path.splitext(os.path.basename(rel_archivo))[0])
    nuevo = {
        "id": av_id,
        "personaje": normalizar_clave(personaje) or "steven",
        "archivo": rel_archivo,
        "tipo": tipo,
        "franquicia": normalizar_clave(franquicia) or "general",
        "emocion": normalizar_clave(emocion) or "neutral",
        "alias_emociones": [normalizar_clave(a) for a in (alias_emociones or []) if a],
        "uso_recomendado": uso_recomendado,
    }

    avatares = cat.setdefault("avatares", [])
    actualizado = False
    for idx, av in enumerate(avatares):
        if av.get("id") == av_id or av.get("archivo", "").lower() == rel_archivo.lower():
            avatares[idx] = nuevo
            actualizado = True
            break
    if not actualizado:
        avatares.append(nuevo)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cat, f, ensure_ascii=False, indent=2)
    return nuevo


def quitar_fondo_blanco(img_path: str, umbral: int = 238, margen_recorte: int = 8) -> bool:
    """Convierte fondo blanco exterior conectado a los bordes en transparencia real (alpha=0).

    Usa flood-fill desde los bordes para NO borrar blanco interior (ojos, dientes, camisa).
    Retorna True si modificó la imagen.
    """
    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    pix = im.load()

    # Si ya tiene transparencia significativa en los bordes, no tocar
    border_transparent = 0
    border_total = 0
    for x in range(0, w, max(1, w // 40)):
        for y in (0, h - 1):
            border_total += 1
            if pix[x, y][3] < 20:
                border_transparent += 1
    if border_total > 0 and (border_transparent / border_total) > 0.70:
        return False

    def es_fondo(r: int, g: int, b: int, a: int) -> bool:
        if a < 15:
            return True
        return r >= umbral and g >= umbral and b >= umbral and (max(r, g, b) - min(r, g, b)) <= 22

    visited = [[False] * h for _ in range(w)]
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if es_fondo(*pix[x, y]):
                visited[x][y] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[x][y] and es_fondo(*pix[x, y]):
                visited[x][y] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        r, g, b, _ = pix[cx, cy]
        pix[cx, cy] = (r, g, b, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[nx][ny]:
                if es_fondo(*pix[nx, ny]):
                    visited[nx][ny] = True
                    q.append((nx, ny))

    # Suavizado ligero de halo blanco de 1px pegado al fondo transparente
    halo_pixels = []
    for x in range(1, w - 1):
        for y in range(1, h - 1):
            r, g, b, a = pix[x, y]
            if a > 0 and r >= 210 and g >= 210 and b >= 210 and (max(r, g, b) - min(r, g, b)) <= 25:
                if any(pix[nx, ny][3] == 0 for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                    halo_pixels.append((x, y, r, g, b))
    for x, y, r, g, b in halo_pixels:
        pix[x, y] = (r, g, b, 80)

    # Recorte limpio al contenido con pequeño margen
    bbox = im.getbbox()
    if bbox:
        x0 = max(0, bbox[0] - margen_recorte)
        y0 = max(0, bbox[1] - margen_recorte)
        x1 = min(w, bbox[2] + margen_recorte)
        y1 = min(h, bbox[3] + margen_recorte)
        im = im.crop((x0, y0, x1, y1))

    im.save(img_path, "PNG", optimize=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Gestor de catálogo de avatares y caché de expresiones.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_find = sub.add_parser("buscar", help="Buscar mejor avatar en caché")
    p_find.add_argument("--emocion", default="neutral")
    p_find.add_argument("--franquicia", default="general")
    p_find.add_argument("--uso", default="")
    p_find.add_argument("--personaje", default="")
    p_find.add_argument("--preferir-cosplay", action="store_true")

    p_reg = sub.add_parser("registrar", help="Registrar un nuevo sprite en catalogo_avatares.json")
    p_reg.add_argument("--archivo", required=True)
    p_reg.add_argument("--tipo", choices=["base", "cosplay"], default="cosplay")
    p_reg.add_argument("--franquicia", required=True)
    p_reg.add_argument("--emocion", required=True)
    p_reg.add_argument("--personaje", default="steven")
    p_reg.add_argument("--uso", nargs="+", default=["miniatura"])
    p_reg.add_argument("--alias", nargs="*", default=[])
    p_reg.add_argument("--limpiar-fondo", action="store_true")

    p_clean = sub.add_parser("limpiar-fondo", help="Remover fondo blanco de uno o varios PNG")
    p_clean.add_argument("rutas", nargs="+")

    args = parser.parse_args()
    if args.cmd == "buscar":
        res = buscar_avatar(
            emocion=args.emocion,
            franquicia=args.franquicia,
            uso=args.uso or None,
            preferir_cosplay=args.preferir_cosplay,
            personaje=args.personaje or None,
        )
        print(json.dumps(res or {}, ensure_ascii=False, indent=2))
        return 0 if res else 1
    if args.cmd == "registrar":
        if args.limpiar_fondo and os.path.isfile(args.archivo):
            quitar_fondo_blanco(args.archivo)
        entry = registrar_avatar(
            archivo=args.archivo,
            tipo=args.tipo,
            franquicia=args.franquicia,
            emocion=args.emocion,
            uso_recomendado=args.uso,
            alias_emociones=args.alias,
            personaje=args.personaje,
        )
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "limpiar-fondo":
        for ruta in args.rutas:
            changed = quitar_fondo_blanco(ruta)
            print(f"[{'LIMPIO' if changed else 'YA_TRANSPARENTE'}] {ruta}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
