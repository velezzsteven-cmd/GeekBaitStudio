import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import textwrap

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from gestor_avatares import buscar_avatar, normalizar_clave

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE_ENTREGAS = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "entregas")
CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")

PALETA_DEFAULT = {
    "fondo_noche": (14, 13, 31),
    "cian_electrico": (0, 229, 255),
    "verde_menta": (28, 242, 168),
    "violeta_neon": (124, 77, 255),
    "dorado": (248, 206, 78),
    "rojo": (232, 50, 62),
    "blanco": (255, 255, 255),
}


def cargar_fuente(size: int) -> ImageFont.FreeTypeFont:
    for ruta in (
        r"C:\Windows\Fonts\impact.ttf",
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


def localizar_video(ep_dir: str) -> str | None:
    for nombre in (
        "VIDEO_FINAL_9x16.mp4",
        "VIDEO_FINAL_4x3.mp4",
        "VIDEO_FINAL_16x9.mp4",
        "VIDEO_FINAL_MANGA_9x16.mp4",
        "VIDEO_FINAL_MANGA_16x9.mp4",
        "VIDEO_FINAL_MANGA_4x3.mp4",
    ):
        p = os.path.join(ep_dir, nombre)
        if os.path.isfile(p):
            return p
    fuente_mp4 = os.path.join(ep_dir, "fuente", "capitulo.mp4")
    if os.path.isfile(fuente_mp4):
        return fuente_mp4
    return None


def extraer_frame(video_path: str, segundo: float, out_png: str) -> None:
    cmd = [
        FFMPEG, "-y",
        "-ss", f"{segundo:.2f}",
        "-i", video_path,
        "-frames:v", "1",
        "-q:v", "2",
        out_png,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=45)
    if p.returncode != 0 or not os.path.isfile(out_png):
        raise RuntimeError(f"Error extrayendo frame en {segundo}s:\n{p.stderr[-600:]}")


def ajustar_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    nw, nh = max(target_w, int(round(src_w * scale))), max(target_h, int(round(src_h * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def aplicar_degradado_inferior(img: Image.Image, altura_ratio: float = 0.48, max_alpha: int = 215, color=(14, 13, 31)) -> Image.Image:
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    y_start = int(h * (1.0 - altura_ratio))
    span = max(1, h - y_start)
    for y in range(y_start, h):
        alpha = int(max_alpha * ((y - y_start) / span) ** 1.35)
        draw.line([(0, y), (w, y)], fill=(color[0], color[1], color[2], alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def aplicar_degradado_lateral(img: Image.Image, lado: str = "derecha", ancho_ratio: float = 0.58, max_alpha: int = 225, color=(14, 13, 31)) -> Image.Image:
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    span = max(1, int(w * ancho_ratio))
    if lado == "derecha":
        x_start = w - span
        for x in range(x_start, w):
            alpha = int(max_alpha * ((x - x_start) / span) ** 1.2)
            draw.line([(x, 0), (x, h)], fill=(color[0], color[1], color[2], alpha))
    else:
        for x in range(0, span):
            alpha = int(max_alpha * (1.0 - x / span) ** 1.2)
            draw.line([(x, 0), (x, h)], fill=(color[0], color[1], color[2], alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def preparar_sprite_con_aura(sprite_path: str, max_w: int, max_h: int, glow_color=(0, 229, 255), flip_x: bool = False) -> Image.Image:
    sp = Image.open(sprite_path).convert("RGBA")
    bbox = sp.getbbox()
    if bbox:
        sp = sp.crop(bbox)
    if flip_x:
        sp = sp.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    sp.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

    pad = 24
    canvas = Image.new("RGBA", (sp.width + pad * 2, sp.height + pad * 2), (0, 0, 0, 0))
    alpha = sp.split()[3]
    glow = Image.new("RGBA", sp.size, (*glow_color, 255))
    glow.putalpha(alpha)
    glow_canvas = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    glow_canvas.paste(glow, (pad, pad))
    glow_canvas = glow_canvas.filter(ImageFilter.GaussianBlur(radius=14))

    canvas = Image.alpha_composite(canvas, glow_canvas)
    canvas.alpha_composite(sp, (pad, pad))
    return canvas


def dibujar_texto_en_zona(
    canvas: Image.Image,
    titulo: str,
    etiqueta: str,
    x_center: int,
    y_center: int,
    font_size: int,
    max_chars: int,
    accent_color=(248, 206, 78),
    badge_bg=(0, 229, 255),
) -> Image.Image:
    w, h = canvas.size
    out = canvas.convert("RGBA")
    draw = ImageDraw.Draw(out)
    font_title = cargar_fuente(font_size)
    font_badge = cargar_fuente(max(26, int(font_size * 0.40)))

    lines = textwrap.wrap(titulo.upper().strip(), width=max_chars)[:3]
    line_heights, line_widths = [], []
    stroke_w = max(5, font_size // 13)
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font_title, stroke_width=stroke_w)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])

    spacing = int(font_size * 0.16)
    total_h = sum(line_heights) + spacing * max(0, len(lines) - 1)
    y_cur = max(90, min(h - total_h - 40, y_center - total_h // 2))

    if etiqueta:
        etq = etiqueta.upper().strip()
        eb = draw.textbbox((0, 0), etq, font=font_badge)
        ew, eh = eb[2] - eb[0], eb[3] - eb[1]
        pad_x, pad_y = 22, 10
        bx0 = max(24, min(w - (ew + pad_x * 2) - 24, x_center - (ew + pad_x * 2) // 2))
        by0 = max(32, y_cur - eh - pad_y * 2 - 20)
        draw.rounded_rectangle(
            [bx0, by0, bx0 + ew + pad_x * 2, by0 + eh + pad_y * 2],
            radius=14,
            fill=(*badge_bg, 245),
            outline=(14, 13, 31, 255),
            width=4,
        )
        draw.text((bx0 + pad_x, by0 + pad_y - 2), etq, font=font_badge, fill=(14, 13, 31, 255))

    for i, ln in enumerate(lines):
        x = max(24, min(w - line_widths[i] - 24, x_center - line_widths[i] // 2))
        fill = (*accent_color, 255) if i == 0 else (255, 255, 255, 255)
        draw.text(
            (x, y_cur),
            ln,
            font=font_title,
            fill=fill,
            stroke_width=stroke_w,
            stroke_fill=(0, 0, 0, 255),
        )
        y_cur += line_heights[i] + spacing

    return out.convert("RGB")


def inferir_emocion(ep_data: dict, titulo: str) -> str:
    txt = f"{titulo} {ep_data.get('titulo_anime', '')} " + " ".join(
        s.get("text", "") for s in ep_data.get("segments", [])[:2]
    )
    low = txt.lower()
    if any(k in low for k in ("muere", "muerte", "triste", "despedida", "final", "llorar")):
        return "tristeza"
    if any(k in low for k in ("polemica", "horrible", "arruin", "enojo", "cancel", "peor", "traicion")):
        return "enojo"
    if any(k in low for k in ("teoria", "secreto", "misterio", "oculto", "significa", "analisis")):
        return "analisis"
    if any(k in low for k in ("no puede ser", "shock", "revel", "giro", "brutal", "impacto", "inesperado")):
        return "sorpresa"
    if any(k in low for k in ("duda", "sospecha", "mentira", "trampa")):
        return "duda"
    return "hype"


def elegir_layout(layout_arg: str, slug: str) -> str:
    if layout_arg != "auto":
        return layout_arg
    opciones = ("izquierda", "duelo", "split", "clasico")
    h = int(hashlib.md5(slug.encode("utf-8")).hexdigest(), 16)
    return opciones[h % len(opciones)]


def componer_16x9(frame: Image.Image, titulo: str, etiqueta: str, avatar_path: str | None, layout: str) -> Image.Image:
    W, H = 1280, 720
    if not avatar_path or not os.path.isfile(avatar_path):
        layout = "clasico"

    if layout == "izquierda":
        bg = ajustar_cover(frame, W, H).filter(ImageFilter.GaussianBlur(radius=9))
        bg = ImageEnhance.Brightness(bg).enhance(0.72)
        bg = aplicar_degradado_lateral(bg, lado="derecha", ancho_ratio=0.64, max_alpha=235)
        sp = preparar_sprite_con_aura(avatar_path, max_w=540, max_h=690, glow_color=PALETA_DEFAULT["cian_electrico"])
        bg.alpha_composite(sp, (max(-20, 260 - sp.width // 2), H - sp.height + 16))
        return dibujar_texto_en_zona(bg, titulo, etiqueta, x_center=890, y_center=385, font_size=92, max_chars=12)

    if layout == "duelo":
        bg = ajustar_cover(frame, W, H)
        bg = ImageEnhance.Contrast(bg).enhance(1.12)
        bg = aplicar_degradado_lateral(bg, lado="derecha", ancho_ratio=0.52, max_alpha=210, color=PALETA_DEFAULT["fondo_noche"])
        bg = aplicar_degradado_inferior(bg, altura_ratio=0.45, max_alpha=200)
        # Línea diagonal de energía
        line_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(line_ov)
        ld.line([(690, 0), (590, H)], fill=(*PALETA_DEFAULT["rojo"], 235), width=10)
        ld.line([(700, 0), (600, H)], fill=(*PALETA_DEFAULT["dorado"], 240), width=4)
        bg = Image.alpha_composite(bg, line_ov)
        sp = preparar_sprite_con_aura(avatar_path, max_w=520, max_h=670, glow_color=PALETA_DEFAULT["rojo"], flip_x=True)
        bg.alpha_composite(sp, (min(W - sp.width + 20, 960 - sp.width // 2), H - sp.height + 18))
        return dibujar_texto_en_zona(bg, titulo, etiqueta, x_center=360, y_center=510, font_size=84, max_chars=12, badge_bg=PALETA_DEFAULT["dorado"])

    if layout == "split":
        canvas = Image.new("RGBA", (W, H), (*PALETA_DEFAULT["fondo_noche"], 255))
        left_scene = ajustar_cover(frame, 680, H)
        canvas.paste(left_scene, (0, 0))
        right_bg = ajustar_cover(frame, 600, H).filter(ImageFilter.GaussianBlur(radius=22))
        right_bg = ImageEnhance.Brightness(right_bg).enhance(0.45)
        canvas.paste(right_bg, (680, 0))
        sp = preparar_sprite_con_aura(avatar_path, max_w=520, max_h=660, glow_color=PALETA_DEFAULT["verde_menta"])
        canvas.alpha_composite(sp, (980 - sp.width // 2, H - sp.height + 18))
        div = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(div)
        dd.rectangle([674, 0, 686, H], fill=(*PALETA_DEFAULT["cian_electrico"], 255))
        canvas = Image.alpha_composite(canvas, div)
        canvas = aplicar_degradado_inferior(canvas, altura_ratio=0.48, max_alpha=220)
        return dibujar_texto_en_zona(canvas, titulo, etiqueta, x_center=340, y_center=525, font_size=84, max_chars=12)

    # Clasico mejorado
    bg = ajustar_cover(frame, W, H).filter(ImageFilter.GaussianBlur(radius=14))
    fg = frame.copy()
    fg.thumbnail((W, H), Image.Resampling.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    canvas = aplicar_degradado_inferior(bg, altura_ratio=0.58, max_alpha=225)
    if avatar_path and os.path.isfile(avatar_path):
        sp = preparar_sprite_con_aura(avatar_path, max_w=360, max_h=450, glow_color=PALETA_DEFAULT["dorado"])
        canvas.alpha_composite(sp, (W - sp.width - 12, H - sp.height + 12))
        return dibujar_texto_en_zona(canvas, titulo, etiqueta, x_center=470, y_center=510, font_size=88, max_chars=14)
    return dibujar_texto_en_zona(canvas, titulo, etiqueta, x_center=W // 2, y_center=520, font_size=88, max_chars=16)


def componer_9x16(frame: Image.Image, titulo: str, etiqueta: str, avatar_path: str | None, layout: str) -> Image.Image:
    W, H = 1080, 1920
    if not avatar_path or not os.path.isfile(avatar_path):
        layout = "clasico"

    if layout == "split":
        canvas = Image.new("RGBA", (W, H), (*PALETA_DEFAULT["fondo_noche"], 255))
        top_scene = ajustar_cover(frame, W, 940)
        canvas.paste(top_scene, (0, 0))
        bot_bg = ajustar_cover(frame, W, 980).filter(ImageFilter.GaussianBlur(radius=24))
        bot_bg = ImageEnhance.Brightness(bot_bg).enhance(0.45)
        canvas.paste(bot_bg, (0, 940))
        div = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(div).rectangle([0, 934, W, 946], fill=(*PALETA_DEFAULT["cian_electrico"], 255))
        canvas = Image.alpha_composite(canvas, div)
        sp = preparar_sprite_con_aura(avatar_path, max_w=700, max_h=780, glow_color=PALETA_DEFAULT["dorado"])
        canvas.alpha_composite(sp, (W // 2 - sp.width // 2, H - sp.height - 120))
        return dibujar_texto_en_zona(canvas, titulo, etiqueta, x_center=W // 2, y_center=880, font_size=102, max_chars=13)

    if layout in ("izquierda", "duelo"):
        bg = ajustar_cover(frame, W, H).filter(ImageFilter.GaussianBlur(radius=8))
        bg = ImageEnhance.Brightness(bg).enhance(0.80)
        bg = aplicar_degradado_inferior(bg, altura_ratio=0.62, max_alpha=235)
        glow = PALETA_DEFAULT["rojo"] if layout == "duelo" else PALETA_DEFAULT["cian_electrico"]
        sp = preparar_sprite_con_aura(avatar_path, max_w=640, max_h=760, glow_color=glow, flip_x=(layout == "duelo"))
        x_sp = 20 if layout == "izquierda" else (W - sp.width - 20)
        bg.alpha_composite(sp, (x_sp, 920))
        return dibujar_texto_en_zona(bg, titulo, etiqueta, x_center=W // 2, y_center=650, font_size=104, max_chars=13)

    # Clasico
    canvas = ajustar_cover(frame, W, H)
    canvas = aplicar_degradado_inferior(canvas, altura_ratio=0.56, max_alpha=220)
    if avatar_path and os.path.isfile(avatar_path):
        sp = preparar_sprite_con_aura(avatar_path, max_w=460, max_h=540, glow_color=PALETA_DEFAULT["dorado"])
        canvas.alpha_composite(sp, (W - sp.width - 10, 1080))
    return dibujar_texto_en_zona(canvas, titulo, etiqueta, x_center=W // 2, y_center=760, font_size=104, max_chars=13)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generador de portadas dinámicas 9:16 y 16:9 con caché de avatares/cosplay.")
    parser.add_argument("ep_dir", help="Ruta a la carpeta del episodio")
    parser.add_argument("--titulo", default="", help="Titular corto de 2-4 palabras (doble gancho)")
    parser.add_argument("--etiqueta", default="", help="Badge superior opcional (ej. ESTRENO, CAP. 1)")
    parser.add_argument("--segundo", type=float, default=1.2, help="Segundo del video para extraer frame (default: 1.2)")
    parser.add_argument("--formato", choices=["ambas", "9x16", "16x9"], default="ambas")
    parser.add_argument("--emocion", default="auto", help="Emoción para buscar sprite en catalogo_avatares.json")
    parser.add_argument("--franquicia", default="auto", help="Franquicia para buscar cosplay en catalogo_avatares.json")
    parser.add_argument("--personaje", choices=["auto", "steven", "agatha", "duo"], default="auto", help="Personaje para la portada (auto lee modo_presentacion)")
    parser.add_argument("--avatar", default="", help="Ruta explícita a un PNG transparente de avatar/cosplay")
    parser.add_argument("--layout", choices=["auto", "izquierda", "duelo", "split", "clasico"], default="auto")
    parser.add_argument("--fondo", default="", help="Imagen de fondo opcional si aún no existe MP4")
    parser.add_argument("--sin-avatar", action="store_true", help="Desactivar avatar overlay")
    args = parser.parse_args()

    ep_dir = os.path.abspath(args.ep_dir)
    slug = os.path.basename(ep_dir)
    ep_json_path = os.path.join(ep_dir, "episodio.json")
    ep_data = {}
    if os.path.isfile(ep_json_path):
        with open(ep_json_path, "r", encoding="utf-8") as f:
            ep_data = json.load(f)

    titulo = args.titulo.strip() or ep_data.get("titulo_anime", slug).split("—")[0].strip()
    etiqueta = args.etiqueta.strip()
    if not etiqueta:
        fmt = ep_data.get("formato_video", "")
        if fmt == "recap_4x3" and ep_data.get("capitulo"):
            etiqueta = f"RESUMEN CAP. {ep_data['capitulo']}"
        elif fmt.startswith("manga_"):
            etiqueta = f"MANGA CAP. {ep_data.get('capitulo', '')}".strip()
        else:
            etiqueta = "ANIME"

    emocion = inferir_emocion(ep_data, titulo) if args.emocion == "auto" else args.emocion
    franquicia = normalizar_clave(ep_data.get("titulo_anime", "general")) if args.franquicia == "auto" else normalizar_clave(args.franquicia)
    layout = elegir_layout(args.layout, slug)

    avatar_path = None
    avatar_info = "ninguno"
    if not args.sin_avatar:
        if args.avatar and os.path.isfile(args.avatar):
            avatar_path = args.avatar
            avatar_info = os.path.basename(avatar_path)
        else:
            personaje = args.personaje
            if personaje == "auto":
                modo_pres = (ep_data.get("modo_presentacion") or "").strip().lower()
                if modo_pres == "agatha_duo_extremos":
                    personaje = "agatha"
                elif modo_pres == "duo_completo":
                    personaje = "duo"
                else:
                    personaje = "steven"
            match = buscar_avatar(emocion=emocion, franquicia=franquicia, uso="miniatura", preferir_cosplay=True, personaje=personaje)
            if not match and personaje != "steven":
                match = buscar_avatar(emocion=emocion, franquicia=franquicia, uso="miniatura", preferir_cosplay=True, personaje="steven")
            if match:
                avatar_path = match["ruta_absoluta"]
                avatar_info = f"{match['id']} ({match['tipo']}/{match['franquicia']}/{match['emocion']})"

    out_dir = os.path.join(BASE_ENTREGAS, slug)
    os.makedirs(out_dir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        if args.fondo and os.path.isfile(args.fondo):
            frame = Image.open(args.fondo).convert("RGB")
        else:
            video_path = localizar_video(ep_dir)
            if video_path:
                raw_frame = os.path.join(tmp, "frame.png")
                extraer_frame(video_path, args.segundo, raw_frame)
                frame = Image.open(raw_frame).convert("RGB")
            else:
                poster = os.path.join(ep_dir, "assets", "poster_oficial.jpg")
                if not os.path.isfile(poster):
                    raise FileNotFoundError(f"No se encontró VIDEO_FINAL_*.mp4 ni --fondo ni poster_oficial.jpg en {ep_dir}")
                frame = Image.open(poster).convert("RGB")

        generados = []
        if args.formato in ("ambas", "9x16"):
            p9 = os.path.join(out_dir, "portada_vertical_9x16.png")
            componer_9x16(frame, titulo, etiqueta, avatar_path, layout).save(p9, "PNG", optimize=True)
            generados.append(p9)
        if args.formato in ("ambas", "16x9"):
            p16 = os.path.join(out_dir, "miniatura_youtube_16x9.png")
            componer_16x9(frame, titulo, etiqueta, avatar_path, layout).save(p16, "PNG", optimize=True)
            generados.append(p16)

    print(f"[INFO] Layout: {layout} | Emoción: {emocion} | Franquicia: {franquicia} | Avatar: {avatar_info}")
    for g in generados:
        print(f"[OK] {g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
