import argparse
import json
import os
import re
import shutil
import subprocess
import sys

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE_EPISODIOS = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "episodios")


def inspeccionar_video(video_path: str) -> dict:
    p = subprocess.run(
        [FFMPEG, "-i", video_path],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=30,
    )
    info = p.stderr or ""
    dur_s = 0.0
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", info)
    if m_dur:
        h, m, s = int(m_dur.group(1)), int(m_dur.group(2)), float(m_dur.group(3))
        dur_s = round(h * 3600 + m * 60 + s, 2)

    resolucion = ""
    m_res = re.search(r"Video:.*?(\d{3,4}x\d{3,4})", info)
    if m_res:
        resolucion = m_res.group(1)

    sub_streams = []
    for m in re.finditer(r"Stream #(\d+:\d+)(?:\((\w+)\))?:\s*Subtitle:\s*([^\r\n,]+)", info):
        sub_streams.append({
            "map": m.group(1),
            "lang": (m.group(2) or "und").lower(),
            "codec": m.group(3).strip().lower(),
        })

    return {"duracion_s": dur_s, "resolucion": resolucion, "sub_streams": sub_streams}


def elegir_subtitulo(streams: list[dict]) -> dict | None:
    if not streams:
        return None
    # Ignorar subtítulos basados en imagen (pgs/dvdsub) que no se convierten directo a SRT texto
    texto = [s for s in streams if not any(k in s["codec"] for k in ("pgs", "dvd", "dvb", "xsub"))]
    if not texto:
        return None
    for s in texto:
        if s["lang"] in ("spa", "es", "esp", "lat"):
            return s
    for s in texto:
        if s["lang"] in ("eng", "en"):
            return s
    return texto[0]


def limpiar_srt_a_texto(srt_path: str, txt_path: str) -> int:
    with open(srt_path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()
    lineas_out = []
    anterior = ""
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.isdigit() or "-->" in s:
            continue
        s = re.sub(r"<[^>]+>", "", s)
        s = re.sub(r"\{[^}]+\}", "", s).strip()
        if s and s != anterior:
            lineas_out.append(s)
            anterior = s
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas_out))
    return len(lineas_out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara archivo local de capítulo para recap_4x3.")
    parser.add_argument("--origen", required=True, help="Ruta local al .mp4/.mkv del capítulo")
    parser.add_argument("--slug", required=True, help="Slug del episodio (ej. solo_leveling_cap_01_recap)")
    parser.add_argument("--copiar", action="store_true", help="Copiar el video a fuente\\capitulo.mp4")
    args = parser.parse_args()

    origen = os.path.abspath(args.origen)
    if not os.path.isfile(origen):
        print(f"ERROR: No existe el archivo local: {origen}", file=sys.stderr)
        return 2

    fuente_dir = os.path.join(BASE_EPISODIOS, args.slug, "fuente")
    os.makedirs(fuente_dir, exist_ok=True)

    meta = inspeccionar_video(origen)
    fuente_local = origen
    if args.copiar:
        ext = os.path.splitext(origen)[1].lower() or ".mp4"
        destino = os.path.join(fuente_dir, f"capitulo{ext}")
        shutil.copy2(origen, destino)
        fuente_local = destino

    srt_local = ""
    dialogos_limpios = ""
    lineas_dialogo = 0
    sub = elegir_subtitulo(meta["sub_streams"])
    if sub:
        srt_out = os.path.join(fuente_dir, "subtitulos.srt")
        p = subprocess.run(
            [FFMPEG, "-y", "-i", origen, "-map", sub["map"], srt_out],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
        )
        if p.returncode == 0 and os.path.isfile(srt_out) and os.path.getsize(srt_out) > 20:
            srt_local = srt_out
            dialogos_limpios = os.path.join(fuente_dir, "dialogos_limpios.txt")
            lineas_dialogo = limpiar_srt_a_texto(srt_out, dialogos_limpios)

    manifest = {
        "slug": args.slug,
        "fuente_local": fuente_local,
        "duracion_s": meta["duracion_s"],
        "resolucion": meta["resolucion"],
        "srt_local": srt_local,
        "dialogos_limpios": dialogos_limpios,
        "lineas_dialogo": lineas_dialogo,
        "sub_stream_elegido": sub,
    }
    manifest_path = os.path.join(fuente_dir, "manifest_recap.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"[OK] Manifest: {manifest_path}")
    print(f"     Duración: {meta['duracion_s']}s | Resolución: {meta['resolucion'] or 'N/D'} | SRT extraído: {'SI (' + str(lineas_dialogo) + ' líneas)' if srt_local else 'NO'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
