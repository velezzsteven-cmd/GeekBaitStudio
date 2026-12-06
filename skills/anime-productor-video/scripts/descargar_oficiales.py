import datetime
import json
import os
import re
import socket
import subprocess
import sys
import urllib.request
import imageio_ffmpeg
import yt_dlp
from PIL import Image, ImageDraw

CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
OFFICIAL_CHANNELS = ("crunchyroll", "toho", "aniplex", "kadokawa", "muse", "mappa", "netflix", "shonen", "bandai", "pony canyon")


def save_status(assets_dir, step, pct, state, detail=""):
    path = os.path.join(assets_dir, "estado_tarea.json")
    data = {
        "script": "descargar_oficiales.py",
        "paso": step,
        "progreso_pct": pct,
        "estado": state,
        "detalle": detail,
        "ultima_actualizacion": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def download_poster(search_term, assets_dir):
    poster_path = os.path.join(assets_dir, "poster_oficial.jpg")
    query = """
    query ($search: String) {
      Page(page: 1, perPage: 5) {
        media(search: $search, type: ANIME) {
          title { romaji english }
          seasonYear
          coverImage { extraLarge large }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"search": search_term}}).encode("utf-8")
    req = urllib.request.Request(
        "https://graphql.anilist.co",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "Mozilla/5.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    media_list = data.get("data", {}).get("Page", {}).get("media", [])
    if not media_list:
        raise RuntimeError(f"No se encontro poster en AniList para: {search_term}")
    chosen = media_list[0]
    img_url = chosen["coverImage"].get("extraLarge") or chosen["coverImage"].get("large")
    print(f"Descargando poster oficial ({chosen['title']}): {img_url}")
    req2 = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req2, timeout=15) as r2, open(poster_path, "wb") as f:
        f.write(r2.read())
    print(f"Poster guardado: {poster_path} ({os.path.getsize(poster_path):,} bytes)")
    return poster_path


def make_contact_sheet(video_path, out_jpg, step=2.5):
    tmp_dir = os.path.join(os.path.dirname(out_jpg), f"_frames_{os.path.basename(video_path)}")
    os.makedirs(tmp_dir, exist_ok=True)
    subprocess.run([FFMPEG, "-y", "-i", video_path, "-vf", f"fps=1/{step},scale=320:-1", os.path.join(tmp_dir, "f_%03d.jpg")], capture_output=True)
    files = sorted(f for f in os.listdir(tmp_dir) if f.endswith(".jpg"))
    if not files:
        return
    cols = 6
    rows = (len(files) + cols - 1) // cols
    tw, th = 320, 180
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    for i, fn in enumerate(files):
        im = Image.open(os.path.join(tmp_dir, fn)).resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(im, (x, y))
        sec = i * step + step / 2.0
        draw.rectangle([x + 4, y + 4, x + 92, y + 26], fill=(0, 0, 0))
        draw.text((x + 8, y + 8), f"{sec:05.1f}s", fill=(255, 230, 0))
    sheet.save(out_jpg, quality=85)
    print(f"Hoja de contacto: {out_jpg} ({len(files)} cuadros)")


def download_trailers(queries, max_count, assets_dir):
    seen_ids = set()
    chosen_entries = []

    with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": True}) as ydl:
        for q in queries:
            if len(chosen_entries) >= max_count:
                break
            info = ydl.extract_info(f"ytsearch6:{q}", download=False)
            entries = info.get("entries", []) or []
            # First pass: official channels
            for e in entries:
                vid = e.get("id")
                ch = (e.get("channel") or e.get("uploader") or "").lower()
                title = (e.get("title") or "").lower()
                dur = e.get("duration") or 0
                if vid in seen_ids or not (45 <= dur <= 260):
                    continue
                if any(oc in ch for oc in OFFICIAL_CHANNELS) and any(k in title for k in ("trailer", "teaser", "pv", "opening", "preview")):
                    seen_ids.add(vid)
                    chosen_entries.append(e)
                    if len(chosen_entries) >= max_count:
                        break
            # Second pass fallback if still needed
            if len(chosen_entries) < max_count:
                for e in entries:
                    vid = e.get("id")
                    dur = e.get("duration") or 0
                    if vid in seen_ids or not (50 <= dur <= 260):
                        continue
                    seen_ids.add(vid)
                    chosen_entries.append(e)
                    if len(chosen_entries) >= max_count:
                        break

    saved = []
    for idx, entry in enumerate(chosen_entries, 1):
        out_mp4 = os.path.join(assets_dir, f"trailer_{idx:02d}.mp4")
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        url = entry.get("url")
        if url and not url.startswith("http"):
            url = f"https://www.youtube.com/watch?v={url}"
        print(f"Descargando trailer {idx}/{len(chosen_entries)}: {entry.get('title')} ({entry.get('channel')})")
        ydl_opts = {
            "format": "bestvideo[height<=1080][ext=mp4]/best[height<=1080][ext=mp4]/best[ext=mp4]/best",
            "outtmpl": out_mp4,
            "noplaylist": True,
            "quiet": True,
            "socket_timeout": 20,
            "retries": 2,
            "merge_output_format": "mp4",
        }
        save_status(assets_dir, f"descargando_trailer_{idx}", int(20 + (idx - 1) * 50 / max(1, len(chosen_entries))), "en_progreso", entry.get("title", ""))
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        make_contact_sheet(out_mp4, os.path.join(assets_dir, f"contact_sheet_{idx:02d}.jpg"))
        saved.append({"idx": idx, "path": out_mp4, "title": entry.get("title"), "channel": entry.get("channel"), "url": url})

    with open(os.path.join(assets_dir, "trailers_meta.json"), "w", encoding="utf-8") as f:
        json.dump(saved, f, ensure_ascii=False, indent=2)
    return saved


def main():
    if len(sys.argv) < 2:
        print("Uso: python descargar_oficiales.py <carpeta_episodio>")
        sys.exit(1)

    ep_dir = os.path.abspath(sys.argv[1])
    assets_dir = os.path.join(ep_dir, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    save_status(assets_dir, "verificando_red", 5, "en_progreso", "Comprobando conexion a YouTube/AniList")

    try:
        conn = socket.create_connection(("www.youtube.com", 443), timeout=5)
        conn.close()
    except Exception as e:
        msg = f"Sin conexion a YouTube (ejecutar con acceso a red): {e}"
        save_status(assets_dir, "verificando_red", 5, "atorado", msg)
        print(f"[ATORADO/RED] {msg}", flush=True)
        sys.exit(2)

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(ep_dir, "episodio.json"), "r", encoding="utf-8") as f:
        ep = json.load(f)

    tam = ep.get("duracion_tamano", "S")
    n_trailers = cfg["duraciones_objetivo"].get(tam, {}).get("trailers_sugeridos", 1)
    queries = ep.get("busquedas_trailer") or [f"{ep['titulo_anime']} Official Trailer Crunchyroll"]
    if len(queries) < n_trailers:
        queries.extend([
            f"{ep['titulo_anime']} Official Trailer 2",
            f"{ep['titulo_anime']} Official Opening PV",
        ])

    try:
        download_trailers(queries, n_trailers, assets_dir)
        save_status(assets_dir, "descargando_poster", 85, "en_progreso", "Consultando AniList")
        download_poster(ep.get("busqueda_anilist") or ep["titulo_anime"], assets_dir)
        save_status(assets_dir, "descargas_completadas", 100, "completado", "Trailers y poster listos")
    except Exception as e:
        save_status(assets_dir, "descarga_fallida", 50, "atorado", str(e))
        print(f"[ATORADO/DESCARGA] {e}", flush=True)
        sys.exit(3)


if __name__ == "__main__":
    main()
