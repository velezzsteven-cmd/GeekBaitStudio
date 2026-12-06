import argparse
import json
import os
import subprocess
import sys
import tempfile
import textwrap

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE_ENTREGAS = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "entregas")


def cargar_fuente(size: int) -> ImageFont.FreeTypeFont:
    candidatas = [
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ]
    for ruta in candidatas:
        if os.path.isfile(ruta):
            try:
                return ImageFont.truetype(ruta, size)
            except OSError:
                continue
    return ImageFont.load_default()


def localizar_video(ep_dir: str) -> str:
    for nombre in ("VIDEO_FINAL_9x16.mp4", "VIDEO_FINAL_4x3.mp4"):
        p = os.path.join(ep_dir, nombre)
        if os.path.isfile(p):
            return p
    fuente_mp4 = os.path.join(ep_dir, "fuente", "capitulo.mp4")
    if os.path.isfile(fuente_mp4):
        return fuente_mp4
    raise FileNotFoundError(f"No se encontró VIDEO_FINAL_*.mp4 en {ep_dir}")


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
    nw, nh = int(src_w * scale), int(src_h * scale)
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def aplicar_degradado_inferior(img: Image.Image, altura_ratio: float = 0.48, max_alpha: int = 215) -> Image.Image:
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    y_start = int(h * (1.0 - altura_ratio))
    span = max(1, h - y_start)
    for y in range(y_start, h):
        alpha = int(max_alpha * ((y - y_start) / span) ** 1.35)
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def dibujar_texto_bloque(
    canvas: Image.Image,
    titulo: str,
    etiqueta: str,
    y_base_ratio: float,
    font_size: int,
    max_chars: int,
) -> Image.Image:
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    font_title = cargar_fuente(font_size)
    font_badge = cargar_fuente(max(28, int(font_size * 0.42)))

    lines = textwrap.wrap(titulo.upper().strip(), width=max_chars)[:3]
    line_heights = []
    line_widths = []
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font_title, stroke_width=6)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])

    spacing = int(font_size * 0.16)
    total_h = sum(line_heights) + spacing * max(0, len(lines) - 1)
    y_cur = int(h * y_base_ratio) - total_h // 2

    if etiqueta:
        etq = etiqueta.upper().strip()
        eb = draw.textbbox((0, 0), etq, font=font_badge)
        ew, eh = eb[2] - eb[0], eb[3] - eb[1]
        pad_x, pad_y = 26, 12
        bx0 = (w - (ew + pad_x * 2)) // 2
        by0 = max(40, y_cur - eh - pad_y * 2 - 22)
        draw.rounded_rectangle(
            [bx0, by0, bx0 + ew + pad_x * 2, by0 + eh + pad_y * 2],
            radius=14,
            fill=(255, 230, 0, 245),
            outline=(0, 0, 0, 255),
            width=4,
        )
        draw.text((bx0 + pad_x, by0 + pad_y - 2), etq, font=font_badge, fill=(10, 10, 10, 255))

    for i, ln in enumerate(lines):
        x = (w - line_widths[i]) // 2
        fill = (255, 230, 0, 255) if i == 0 else (255, 255, 255, 255)
        draw.text(
            (x, y_cur),
            ln,
            font=font_title,
            fill=fill,
            stroke_width=max(5, font_size // 14),
            stroke_fill=(0, 0, 0, 255),
        )
        y_cur += line_heights[i] + spacing

    return canvas.convert("RGB")


def generar_9x16(frame: Image.Image, titulo: str, etiqueta: str, out_path: str) -> None:
    canvas = ajustar_cover(frame, 1080, 1920)
    canvas = aplicar_degradado_inferior(canvas, altura_ratio=0.52, max_alpha=210)
    # Zona segura central-inferior (sin tapar UI de TikTok/Reels abajo)
    final = dibujar_texto_bloque(canvas, titulo, etiqueta, y_base_ratio=0.66, font_size=104, max_chars=14)
    final.save(out_path, "PNG", optimize=True)


def generar_16x9(frame: Image.Image, titulo: str, etiqueta: str, out_path: str) -> None:
    bg = ajustar_cover(frame, 1280, 720).filter(ImageFilter.GaussianBlur(radius=16))
    fg = frame.copy()
    fg.thumbnail((1280, 720), Image.Resampling.LANCZOS)
    ox = (1280 - fg.width) // 2
    oy = (720 - fg.height) // 2
    bg.paste(fg, (ox, oy))
    canvas = aplicar_degradado_inferior(bg, altura_ratio=0.58, max_alpha=225)
    final = dibujar_texto_bloque(canvas, titulo, etiqueta, y_base_ratio=0.72, font_size=88, max_chars=18)
    final.save(out_path, "PNG", optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generador de portadas 9:16 y miniaturas YouTube 16:9 ($0).")
    parser.add_argument("ep_dir", help="Ruta a la carpeta del episodio")
    parser.add_argument("--titulo", default="", help="Titular corto de 2-5 palabras")
    parser.add_argument("--etiqueta", default="", help="Badge superior opcional (ej. ESTRENO, CAP. 1)")
    parser.add_argument("--segundo", type=float, default=1.2, help="Segundo del video para extraer frame (default: 1.2)")
    parser.add_argument("--formato", choices=["ambas", "9x16", "16x9"], default="ambas")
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
        if ep_data.get("formato_video") == "recap_4x3" and ep_data.get("capitulo"):
            etiqueta = f"RESUMEN CAP. {ep_data['capitulo']}"
        else:
            etiqueta = "ANIME"

    video_path = localizar_video(ep_dir)
    out_dir = os.path.join(BASE_ENTREGAS, slug)
    os.makedirs(out_dir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        raw_frame = os.path.join(tmp, "frame.png")
        extraer_frame(video_path, args.segundo, raw_frame)
        frame = Image.open(raw_frame).convert("RGB")

        generados = []
        if args.formato in ("ambas", "9x16"):
            p9 = os.path.join(out_dir, "portada_vertical_9x16.png")
            generar_9x16(frame, titulo, etiqueta, p9)
            generados.append(p9)
        if args.formato in ("ambas", "16x9"):
            p16 = os.path.join(out_dir, "miniatura_youtube_16x9.png")
            generar_16x9(frame, titulo, etiqueta, p16)
            generados.append(p16)

    for g in generados:
        print(f"[OK] {g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
