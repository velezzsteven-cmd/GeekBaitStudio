r"""Renderizador dedicado de Reviews de Manga con Avatar Presenter (FFmpeg + Pillow).

Soporta:
- `manga_9x16` (1080x1920)
- `manga_16x9` (1920x1080)
- `manga_4x3`  (1080x810)

Alterna dinámicamente por bloque de `episodio.json` entre:
1. `pip_manga`: Página/viñeta del manga con zoompan suave + Avatar Presenter en esquina inferior
   cambiando de sprite desde `catalogo_avatares.json` con animación sutil de respiración/rebote.
2. `full_avatar`: Avatar en primer plano sobre fondo estilizado/difuminado del manga y paleta del canal
   (`#0E0D1F` + acentos `#00E5FF` / `#F8CE4E`) para intro, giros clave y cierre.

Mantiene compatibilidad total: marca de agua dual (`@GeekBaitStudio` + Mini-Avatar), subtítulos quemados,
`carpeta_capcut\` y `qc_strip_final.jpg`.
"""

import datetime
import json
import os
import shutil
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

PROD_SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "anime-productor-video", "scripts"))
PORT_SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "anime-miniaturas-portadas", "scripts"))
for p in (PROD_SCRIPTS, PORT_SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

from analizar_manga import listar_paginas_ordenadas
from gestor_avatares import buscar_avatar, normalizar_clave
from marca_agua_dual import generar_png_marca_agua_dual

CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
_STATUS_ASSETS_DIR = None


def save_status(step: str, pct: int, state: str, detail: str = "") -> None:
    if not _STATUS_ASSETS_DIR:
        return
    path = os.path.join(_STATUS_ASSETS_DIR, "estado_tarea.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({
            "script": "construir_video_manga.py",
            "paso": step,
            "progreso_pct": pct,
            "estado": state,
            "detalle": detail,
            "ultima_actualizacion": datetime.datetime.now().isoformat(timespec="seconds"),
        }, f, ensure_ascii=False, indent=2)


def run_ff(args: list[str], timeout_s: int = 180) -> subprocess.CompletedProcess:
    try:
        p = subprocess.run([FFMPEG, "-y"] + args, capture_output=True, text=True, errors="replace", timeout=timeout_s)
    except subprocess.TimeoutExpired:
        msg = f"FFmpeg excedió {timeout_s}s en construir_video_manga.py"
        save_status("ffmpeg_timeout", 0, "atorado", msg)
        print(f"[ATORADO/FFMPEG] {msg}", flush=True)
        sys.exit(4)
    if p.returncode != 0:
        err = p.stderr[-1200:]
        save_status("ffmpeg_error", 0, "error", err[-300:])
        raise RuntimeError(f"FFmpeg error:\n{err}")
    return p


def progress_bar(done: int, total: int, label: str) -> None:
    pct = int(round((done / max(1, total)) * 100))
    filled = int(round((pct / 100) * 10))
    bar = "#" * filled + "-" * (10 - filled)
    print(f"[{bar}] {pct:3d}% · {label}", flush=True)
    save_status(label, pct, "completado" if pct >= 100 else "en_progreso", f"{done}/{total}")


def obtener_dimensiones(formato: str) -> tuple[int, int, str]:
    if formato == "manga_16x9":
        return 1920, 1080, "16x9"
    if formato == "manga_4x3":
        return 1080, 810, "4x3"
    return 1080, 1920, "9x16"


def preparar_fondo_estilizado(page_path: str, out_w: int, out_h: int, out_png: str) -> str:
    """Crea un fondo estilizado del manga con paleta del canal (#0E0D1F + acentos #00E5FF / #F8CE4E)."""
    with Image.open(page_path) as im:
        src = im.convert("RGB")
        scale = max(out_w / src.width, out_h / src.height)
        nw, nh = max(out_w, int(round(src.width * scale))), max(out_h, int(round(src.height * scale)))
        bg = src.resize((nw, nh), Image.Resampling.LANCZOS)
        left, top = (nw - out_w) // 2, (nh - out_h) // 2
        bg = bg.crop((left, top, left + out_w, top + out_h)).filter(ImageFilter.GaussianBlur(radius=20))
        bg = ImageEnhance.Brightness(bg).enhance(0.32).convert("RGBA")

    tint = Image.new("RGBA", (out_w, out_h), (14, 13, 31, 145))
    canvas = Image.alpha_composite(bg, tint)
    draw = ImageDraw.Draw(canvas)
    # Barras de acento sutiles en paleta GeekBaitStudio
    draw.rectangle([0, 0, out_w, 8], fill=(0, 229, 255, 220))
    draw.rectangle([0, out_h - 8, out_w, out_h], fill=(248, 206, 78, 220))
    canvas.convert("RGB").save(out_png, "PNG")
    return out_png


def preparar_sprite_escalado(sprite_path: str, max_w: int, max_h: int, out_png: str, aura_rgb=(0, 229, 255)) -> tuple[str, int, int]:
    """Recorta, añade ligero resplandor cian/dorado y guarda sprite RGBA listo para FFmpeg overlay."""
    sp = Image.open(sprite_path).convert("RGBA")
    bbox = sp.getbbox()
    if bbox:
        sp = sp.crop(bbox)
    sp.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

    pad = 16
    canvas = Image.new("RGBA", (sp.width + pad * 2, sp.height + pad * 2), (0, 0, 0, 0))
    alpha = sp.split()[3]
    glow = Image.new("RGBA", sp.size, (*aura_rgb, 230))
    glow.putalpha(alpha)
    gcanvas = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gcanvas.paste(glow, (pad, pad))
    gcanvas = gcanvas.filter(ImageFilter.GaussianBlur(radius=10))
    canvas = Image.alpha_composite(canvas, gcanvas)
    canvas.alpha_composite(sp, (pad, pad))
    canvas.save(out_png, "PNG")
    return out_png, canvas.width, canvas.height


def resolver_pagina_segmento(seg: dict, idx: int, total_segs: int, paginas: list[str]) -> str:
    if "pagina" in seg and seg["pagina"]:
        p_idx = max(1, min(len(paginas), int(seg["pagina"]))) - 1
        return paginas[p_idx]
    if "paginas" in seg and isinstance(seg["paginas"], list) and seg["paginas"]:
        p_idx = max(1, min(len(paginas), int(seg["paginas"][0]))) - 1
        return paginas[p_idx]
    # Distribución lineal proporcional si el bloque no especificó número de página
    pos = int(round((idx / max(1, total_segs - 1)) * (len(paginas) - 1))) if total_segs > 1 else 0
    return paginas[max(0, min(len(paginas) - 1, pos))]


def resolver_paginas_segmento(seg: dict, idx: int, total_segs: int, paginas: list[str]) -> list[str]:
    if "paginas" in seg and isinstance(seg["paginas"], list) and seg["paginas"]:
        res = []
        for p in seg["paginas"]:
            p_idx = max(1, min(len(paginas), int(p))) - 1
            res.append(paginas[p_idx])
        return res
    return [resolver_pagina_segmento(seg, idx, total_segs, paginas)]


def render_clip_pip_manga(
    page_path: str,
    sprite_png: str,
    sp_w: int,
    sp_h: int,
    dur_s: float,
    out_w: int,
    out_h: int,
    pan_dir: str,
    out_clip: str,
) -> None:
    """Modo Viñeta + Avatar Presenter (PiP) con zoompan suave y rebote/respiración del avatar."""
    frames_n = max(1, int(round(dur_s * 30)))
    # Pan/zoom suave sobre la página de manga
    if pan_dir == "down":
        z_expr = f"min(1.12,1.02+0.10*on/{frames_n})"
        y_expr = f"(ih-ih/zoom)*on/{frames_n}"
        x_expr = "iw/2-(iw/zoom/2)"
    elif pan_dir == "up":
        z_expr = f"min(1.12,1.02+0.10*on/{frames_n})"
        y_expr = f"(ih-ih/zoom)*(1-on/{frames_n})"
        x_expr = "iw/2-(iw/zoom/2)"
    else:
        z_expr = f"min(1.10,1.00+0.10*on/{frames_n})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"

    # Posición del avatar PiP en esquina inferior derecha (sin chocar con subtítulos)
    if out_h > out_w:  # 9:16
        av_x = out_w - sp_w - 18
        av_y_base = out_h - sp_h - 300
        fg_w, fg_h = 1040, 1280
        fg_y = 210
    elif out_w >= 1600:  # 16:9
        av_x = out_w - sp_w - 28
        av_y_base = out_h - sp_h - 20
        fg_w, fg_h = 1480, 980
        fg_y = 50
    else:  # 4:3
        av_x = out_w - sp_w - 16
        av_y_base = out_h - sp_h - 14
        fg_w, fg_h = 880, 740
        fg_y = 35

    # Leve animación sinusoidal de respiración/rebote sincronizada a la voz (~1.8 Hz, amplitud 6px)
    y_anim = f"{max(0, av_y_base)}+6*sin(2*PI*1.6*t)"

    fc = (
        f"[0:v]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h},"
        f"gblur=sigma=26,eq=brightness=-0.22:saturation=0.85[bg];"
        f"[0:v]scale={int(fg_w * 1.4)}:{int(fg_h * 1.4)}:force_original_aspect_ratio=decrease,"
        f"pad={int(fg_w * 1.4)}:{int(fg_h * 1.4)}:(ow-iw)/2:(oh-ih)/2:color=0x0E0D1F,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames_n}:s={fg_w}x{fg_h}:fps=30,"
        f"pad={fg_w + 8}:{fg_h + 8}:4:4:color=0x00E5FF[panel];"
        f"[bg][panel]overlay={(out_w - fg_w - 8) // 2}:{fg_y}:shortest=1[scene];"
        f"[scene][1:v]overlay={av_x}:'{y_anim}':shortest=1,format=yuv420p[vout]"
    )
    run_ff([
        "-loop", "1", "-t", f"{dur_s:.3f}", "-i", page_path,
        "-loop", "1", "-t", f"{dur_s:.3f}", "-i", sprite_png,
        "-filter_complex", fc, "-map", "[vout]",
        "-t", f"{dur_s:.3f}", "-r", "30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        out_clip,
    ])


def render_clip_full_avatar(
    bg_png: str,
    sprite_png: str,
    sp_w: int,
    sp_h: int,
    dur_s: float,
    out_w: int,
    out_h: int,
    out_clip: str,
) -> None:
    """Modo Segmento Full-Avatar (Intro / Opinión / Giro / Cierre) con fondo estilizado."""
    frames_n = max(1, int(round(dur_s * 30)))
    av_x = (out_w - sp_w) // 2
    av_y_base = (out_h - sp_h - 320) if out_h > out_w else (out_h - sp_h - 10)
    y_anim = f"{max(20, av_y_base)}+8*sin(2*PI*1.3*t)"

    fc = (
        f"[0:v]scale={int(out_w * 1.1)}:{int(out_h * 1.1)},"
        f"zoompan=z='min(1.06,1.00+0.06*on/{frames_n})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames_n}:s={out_w}x{out_h}:fps=30[bg];"
        f"[bg][1:v]overlay={av_x}:'{y_anim}':shortest=1,format=yuv420p[vout]"
    )
    run_ff([
        "-loop", "1", "-t", f"{dur_s:.3f}", "-i", bg_png,
        "-loop", "1", "-t", f"{dur_s:.3f}", "-i", sprite_png,
        "-filter_complex", fc, "-map", "[vout]",
        "-t", f"{dur_s:.3f}", "-r", "30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        out_clip,
    ])


def main() -> int:
    global _STATUS_ASSETS_DIR
    if len(sys.argv) < 2:
        print("Uso: python construir_video_manga.py <carpeta_episodio>")
        return 1

    ep_dir = os.path.abspath(sys.argv[1])
    assets_dir = os.path.join(ep_dir, "assets")
    _STATUS_ASSETS_DIR = assets_dir
    clips_dir = os.path.join(assets_dir, "clips_manga")
    sprites_tmp = os.path.join(assets_dir, "_sprites_manga")
    capcut_dir = os.path.join(ep_dir, "carpeta_capcut")
    for d in (clips_dir, sprites_tmp, capcut_dir):
        os.makedirs(d, exist_ok=True)

    save_status("iniciando_render_manga", 0, "en_progreso", "Leyendo configuracion, paginas y catalogo")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(ep_dir, "episodio.json"), "r", encoding="utf-8") as f:
        ep = json.load(f)
    with open(os.path.join(assets_dir, "resumen_tiempos.json"), "r", encoding="utf-8") as f:
        timings = json.load(f)

    formato = ep.get("formato_video", "manga_16x9")
    out_w, out_h, tag = obtener_dimensiones(formato)
    carpeta_manga = ep.get("carpeta_manga") or os.path.join(ep_dir, "fuente", "manga")
    paginas = listar_paginas_ordenadas(carpeta_manga)
    if not paginas:
        raise FileNotFoundError(f"No hay páginas de manga en {carpeta_manga}")

    franquicia = normalizar_clave(ep.get("titulo_anime", "general"))
    audio_mix = os.path.join(ep_dir, "mezcla_audio.mp3")
    srt_subs = os.path.join(ep_dir, "subtitulos.srt")
    ass_subs = timings.get("ass_path") or os.path.join(ep_dir, "subtitulos_karaoke.ass")

    ep_segs_by_id = {s["id"]: s for s in ep.get("segments", [])}
    seg_timings = timings.get("segments", [])
    modo_pres = (ep.get("modo_presentacion") or "").strip().lower()
    total_steps = len(seg_timings) + 3
    step_done = 0
    clip_paths = []

    for idx, st in enumerate(seg_timings):
        seg_id = st["id"]
        seg_meta = ep_segs_by_id.get(seg_id, {})
        dur_s = max(0.8, float(st["duration"]))
        es_extremo = (idx == 0) or (idx == len(seg_timings) - 1)
        # Modo visual por bloque: full_avatar en bloque 1 (gancho/intro), cierre o cuando se indique; pip_manga en narración
        modo_visual = seg_meta.get("modo_visual")
        if not modo_visual:
            modo_visual = "full_avatar" if es_extremo else "pip_manga"

        personaje = (seg_meta.get("personaje") or "").strip().lower()
        if not personaje:
            if modo_pres == "agatha_duo_extremos":
                personaje = "duo" if es_extremo else "agatha"
            elif modo_pres == "steven_duo_extremos":
                personaje = "duo" if es_extremo else "steven"
            elif modo_pres == "duo_completo":
                personaje = "duo" if es_extremo else ("steven" if idx % 2 == 1 else "agatha")
            else:
                personaje = "steven"

        emocion = seg_meta.get("emocion")
        if not emocion:
            if personaje == "duo":
                emocion = "despedida" if idx == len(seg_timings) - 1 else "hombro_saludando"
            else:
                emocion = "hype" if idx == 0 else "explicando"

        uso = "full_avatar" if modo_visual == "full_avatar" else "pip_manga"
        avatar_match = buscar_avatar(emocion=emocion, franquicia=franquicia, uso=uso, preferir_cosplay=False, personaje=personaje)
        if not avatar_match and personaje == "duo":
            avatar_match = buscar_avatar(emocion=emocion, franquicia=franquicia, uso=uso, preferir_cosplay=False, personaje="agatha")
        if not avatar_match:
            avatar_match = buscar_avatar(emocion=emocion, franquicia=franquicia, uso=uso, preferir_cosplay=False, personaje="steven")
        if not avatar_match:
            raise RuntimeError("No se encontró ningún sprite válido en catalogo_avatares.json")

        page_path = resolver_pagina_segmento(seg_meta, idx, len(seg_timings), paginas)
        out_clip = os.path.join(clips_dir, f"manga_seg_{seg_id:03d}.mp4")

        if modo_visual == "full_avatar":
            bg_png = os.path.join(sprites_tmp, f"bg_{seg_id:03d}.png")
            preparar_fondo_estilizado(page_path, out_w, out_h, bg_png)
            max_sw = int(out_w * 0.72) if out_h > out_w else int(out_w * 0.44)
            max_sh = int(out_h * 0.56) if out_h > out_w else int(out_h * 0.86)
            sp_png, sp_w, sp_h = preparar_sprite_escalado(
                avatar_match["ruta_absoluta"],
                max_w=max_sw,
                max_h=max_sh,
                out_png=os.path.join(sprites_tmp, f"sp_full_{seg_id:03d}.png"),
                aura_rgb=(248, 206, 78),
            )
            render_clip_full_avatar(bg_png, sp_png, sp_w, sp_h, dur_s, out_w, out_h, out_clip)
            clip_paths.append(out_clip)
        else:
            max_sw = int(out_w * 0.38) if out_h > out_w else int(out_w * 0.26)
            max_sh = int(out_h * 0.28) if out_h > out_w else int(out_h * 0.50)
            sp_png, sp_w, sp_h = preparar_sprite_escalado(
                avatar_match["ruta_absoluta"],
                max_w=max_sw,
                max_h=max_sh,
                out_png=os.path.join(sprites_tmp, f"sp_pip_{seg_id:03d}.png"),
                aura_rgb=(0, 229, 255),
            )
            seg_pages = resolver_paginas_segmento(seg_meta, idx, len(seg_timings), paginas)
            if len(seg_pages) == 1:
                pan_dir = seg_meta.get("pan_dir") or ("down" if idx % 2 == 0 else "zoom")
                render_clip_pip_manga(seg_pages[0], sp_png, sp_w, sp_h, dur_s, out_w, out_h, pan_dir, out_clip)
                clip_paths.append(out_clip)
            else:
                sub_dur = dur_s / len(seg_pages)
                base_pan = seg_meta.get("pan_dir") or "zoom"
                alt_pans = [base_pan, "down" if base_pan != "down" else "up", "zoom" if base_pan != "zoom" else "up"]
                for p_i, p_path in enumerate(seg_pages):
                    sub_clip = os.path.join(clips_dir, f"manga_seg_{seg_id:03d}_p{p_i + 1:02d}.mp4")
                    p_dir = alt_pans[p_i % len(alt_pans)]
                    render_clip_pip_manga(p_path, sp_png, sp_w, sp_h, sub_dur, out_w, out_h, p_dir, sub_clip)
                    clip_paths.append(sub_clip)

        step_done += 1
        progress_bar(step_done, total_steps, f"Bloque {seg_id}/{len(seg_timings)} ({modo_visual} · {emocion})")

    # 1. Master limpio para CapCut
    concat_txt = os.path.join(assets_dir, "concat_manga.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for cp in clip_paths:
            f.write(f"file '{cp}'\n")

    clean_capcut_mp4 = os.path.join(capcut_dir, f"01_video_manga_sin_subtitulos_{tag}.mp4")
    run_ff([
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", audio_mix, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        clean_capcut_mp4,
    ])
    shutil.copy2(audio_mix, os.path.join(capcut_dir, "02_mezcla_audio.mp3"))
    shutil.copy2(srt_subs, os.path.join(capcut_dir, "03_subtitulos.srt"))
    step_done += 1
    progress_bar(step_done, total_steps, f"Video manga limpio CapCut ({tag}) ensamblado")

    # 2. Subtítulos + Marca de agua dual ([Mini-Avatar + @GeekBaitStudio])
    final_mp4 = os.path.join(ep_dir, f"VIDEO_FINAL_MANGA_{tag}.mp4")
    ass_esc = ass_subs.replace("\\", "/").replace(":", r"\:")
    wm_png_path = os.path.join(assets_dir, f"watermark_dual_manga_{tag}.png")
    wm_png, wm_x, wm_y = generar_png_marca_agua_dual(cfg, out_w, out_h, wm_png_path)

    if wm_png and os.path.isfile(wm_png):
        fc_final = f"[0:v]ass='{ass_esc}'[vsub];[vsub][1:v]overlay={wm_x}:{wm_y}:format=auto[vout]"
        run_ff([
            "-i", clean_capcut_mp4, "-i", wm_png,
            "-filter_complex", fc_final, "-map", "[vout]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", final_mp4,
        ], timeout_s=720)
    else:
        run_ff([
            "-i", clean_capcut_mp4, "-vf", f"ass='{ass_esc}'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", final_mp4,
        ], timeout_s=720)
    step_done += 1
    progress_bar(step_done, total_steps, f"VIDEO_FINAL_MANGA_{tag}.mp4 renderizado")

    # 3. QC Strip 6 frames
    total_d = timings["total_duration_s"]
    qc_times = [round(total_d * p, 1) for p in (0.04, 0.20, 0.40, 0.60, 0.80, 0.94)]
    qc_dir = os.path.join(assets_dir, "_qc")
    os.makedirs(qc_dir, exist_ok=True)
    imgs = []
    for i, t in enumerate(qc_times):
        p = os.path.join(qc_dir, f"qm_{i}.jpg")
        run_ff(["-ss", str(t), "-i", final_mp4, "-frames:v", "1", "-vf", "scale=360:-1", p])
        imgs.append(Image.open(p))
    strip = Image.new("RGB", (360 * len(imgs), imgs[0].height))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * 360, 0))
    qc_out = os.path.join(assets_dir, "qc_strip_final.jpg")
    strip.save(qc_out, quality=90)
    step_done += 1
    progress_bar(step_done, total_steps, "Completado y QC Manga generado")

    print(" -", final_mp4, f"({os.path.getsize(final_mp4):,} bytes)", flush=True)
    print(" -", clean_capcut_mp4, f"({os.path.getsize(clean_capcut_mp4):,} bytes)", flush=True)
    print(" - QC:", qc_out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
