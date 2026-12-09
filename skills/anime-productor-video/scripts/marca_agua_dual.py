"""Generador de marca de agua dual ([Mini-Avatar + @GeekBaitStudio]) para FFmpeg.

Renderiza un PNG RGBA limpio con la opacidad configurada en `config_canal.json`
y devuelve la ruta del PNG + coordenadas seguras (x, y) según resolución:
- 9:16 (1080x1920): zona segura superior izquierda (bajo barra de UI TikTok/Reels/Shorts)
- 4:3  (1080x810):  esquina superior izquierda
- 16:9 (1920x1080): esquina superior izquierda
"""

import os
from PIL import Image, ImageDraw, ImageFont


def _cargar_fuente(size: int) -> ImageFont.FreeTypeFont:
    for ruta in (
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if os.path.isfile(ruta):
            try:
                return ImageFont.truetype(ruta, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _recortar_circular(img: Image.Image, size: int) -> Image.Image:
    im = img.convert("RGBA")
    w, h = im.size
    lado = min(w, h)
    left = (w - lado) // 2
    top = (h - lado) // 2
    im = im.crop((left, top, left + lado, top + lado)).resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    # Borde sutil blanco/cian para legibilidad sobre cualquier fondo
    ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse((1, 1, size - 2, size - 2), outline=(255, 255, 255, 220), width=2)
    return Image.alpha_composite(out, ring)


def _aplicar_opacidad(img: Image.Image, opacidad: float) -> Image.Image:
    im = img.convert("RGBA")
    r, g, b, a = im.split()
    op = max(0.05, min(1.0, float(opacidad)))
    a = a.point(lambda p: int(round(p * op)))
    return Image.merge("RGBA", (r, g, b, a))


def obtener_geometria_segura(out_w: int, out_h: int) -> dict:
    """Devuelve posición (x, y), tamaño del mini-avatar y tamaño de fuente según formato."""
    if out_h > out_w:  # 9:16 (1080x1920)
        return {"x": 36, "y": 148, "avatar_sz": 56, "font_sz": 32, "gap": 12}
    if out_w >= 1600:  # 16:9 (1920x1080)
        return {"x": 40, "y": 32, "avatar_sz": 60, "font_sz": 34, "gap": 14}
    # 4:3 (1080x810) u otros horizontales medianos
    return {"x": 28, "y": 24, "avatar_sz": 46, "font_sz": 26, "gap": 10}


def resolver_ruta_icono_marca(cfg: dict) -> str | None:
    canal = cfg.get("canal", {})
    if not canal.get("marca_agua_mostrar_avatar", True):
        return None
    if canal.get("marca_agua_usar_logo", False):
        cand = canal.get("marca_agua_logo") or cfg.get("identidad_visual", {}).get("logo_oficial", {}).get("png_transparente")
        if cand and os.path.isfile(cand):
            return cand
    cand = canal.get("marca_agua_avatar")
    if cand and os.path.isfile(cand):
        return cand
    av_cfg = cfg.get("identidad_visual", {}).get("avatar_oficial", {})
    for key in ("avatar_03_espalda_sonrisa_circular_png", "avatar_03_espalda_sonrisa_png", "avatar_03_espalda_sonrisa_jpg"):
        p = av_cfg.get(key)
        if p and os.path.isfile(p):
            return p
    return None


def generar_png_marca_agua_dual(cfg: dict, out_w: int, out_h: int, out_png: str) -> tuple[str | None, int, int]:
    """Crea el PNG de marca de agua dual y retorna `(ruta_png, x, y)`.

    Si `canal.marca_agua` está vacío, retorna `(None, 0, 0)`.
    """
    canal = cfg.get("canal", {})
    marca = (canal.get("marca_agua") or "").strip()
    if not marca:
        return None, 0, 0

    opac = float(canal.get("marca_agua_opacidad", 0.55))
    geo = obtener_geometria_segura(out_w, out_h)
    font = _cargar_fuente(geo["font_sz"])
    icon_path = resolver_ruta_icono_marca(cfg)
    usar_logo = bool(canal.get("marca_agua_usar_logo", False))

    tmp = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    tb = td.textbbox((0, 0), marca, font=font, stroke_width=3)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]

    av_sz = geo["avatar_sz"] if icon_path else 0
    gap = geo["gap"] if icon_path else 0
    pad = 8
    total_w = pad * 2 + av_sz + gap + tw + 8
    total_h = pad * 2 + max(av_sz, th + 8)

    canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    cur_x = pad
    if icon_path:
        with Image.open(icon_path) as raw_icon:
            if usar_logo:
                icon = raw_icon.convert("RGBA")
                icon.thumbnail((av_sz, av_sz), Image.Resampling.LANCZOS)
            else:
                icon = _recortar_circular(raw_icon, av_sz)
        iy = (total_h - icon.height) // 2
        canvas.alpha_composite(icon, (cur_x, iy))
        cur_x += av_sz + gap

    ty = (total_h - th) // 2 - tb[1]
    draw.text(
        (cur_x, ty),
        marca,
        font=font,
        fill=(255, 255, 255, 255),
        stroke_width=3,
        stroke_fill=(0, 0, 0, 235),
    )

    final_img = _aplicar_opacidad(canvas, opac)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    final_img.save(out_png, "PNG")
    return out_png, geo["x"], geo["y"]
