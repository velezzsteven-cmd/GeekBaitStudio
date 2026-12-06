import argparse
import concurrent.futures
import datetime
import json
import os
import subprocess
import sys

BASE_STUDIO = os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio"))
EPISODIOS_DIR = os.path.join(BASE_STUDIO, "episodios")
PROD_SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "anime-productor-video", "scripts"))
REPORTE_PATH = os.path.join(BASE_STUDIO, "ultimo_lote_reporte.json")


def resolver_ep_dir(item: str) -> str:
    if os.path.isdir(item):
        return os.path.abspath(item)
    return os.path.join(EPISODIOS_DIR, item)


def cargar_episodio(ep_dir: str) -> dict:
    ruta = os.path.join(ep_dir, "episodio.json")
    if not os.path.isfile(ruta):
        raise FileNotFoundError(f"No existe episodio.json en {ep_dir}")
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def ejecutar_script(script_name: str, ep_dir: str, timeout_s: int) -> tuple[bool, str]:
    script_path = os.path.join(PROD_SCRIPTS, script_name)
    cmd = [sys.executable, script_path, ep_dir]
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return False, f"TIMEOUT>{timeout_s}s en {script_name}"
    if p.returncode != 0:
        tail = (p.stderr or p.stdout or "").strip()[-400:]
        return False, f"ERROR({p.returncode}) en {script_name}: {tail}"
    return True, "OK"


def preparar_episodio(ep_dir: str) -> dict:
    slug = os.path.basename(ep_dir)
    res = {"slug": slug, "ep_dir": ep_dir, "fase": "prep", "estado": "OK", "detalle": ""}
    try:
        ep = cargar_episodio(ep_dir)
        formato = ep.get("formato_video", "estreno_9x16")
        res["formato_video"] = formato

        if formato == "estreno_9x16":
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                f_tts = pool.submit(ejecutar_script, "generar_tts.py", ep_dir, 60)
                f_dl = pool.submit(ejecutar_script, "descargar_oficiales.py", ep_dir, 90)
                ok_tts, msg_tts = f_tts.result()
                ok_dl, msg_dl = f_dl.result()
            if not ok_tts:
                res["estado"], res["detalle"] = "ERROR", msg_tts
                return res
            if not ok_dl:
                res["estado"], res["detalle"] = "ERROR", msg_dl
                return res
        else:
            ok_tts, msg_tts = ejecutar_script("generar_tts.py", ep_dir, 60)
            if not ok_tts:
                res["estado"], res["detalle"] = "ERROR", msg_tts
                return res

        ok_sub, msg_sub = ejecutar_script("ensamblar_audio_subs.py", ep_dir, 75)
        if not ok_sub:
            res["estado"], res["detalle"] = "ERROR", msg_sub
            return res

        resumen_path = os.path.join(ep_dir, "assets", "resumen_tiempos.json")
        if os.path.isfile(resumen_path):
            with open(resumen_path, "r", encoding="utf-8") as f:
                rt = json.load(f)
            res["duracion_s"] = rt.get("total_duration_s")
        res["requiere_shot_plan"] = formato == "estreno_9x16"
        return res
    except Exception as exc:
        res["estado"] = "ERROR"
        res["detalle"] = str(exc)
        return res


def renderizar_episodio(ep_dir: str) -> dict:
    slug = os.path.basename(ep_dir)
    res = {"slug": slug, "ep_dir": ep_dir, "fase": "render", "estado": "OK", "detalle": ""}
    try:
        ep = cargar_episodio(ep_dir)
        formato = ep.get("formato_video", "estreno_9x16")
        res["formato_video"] = formato
        timeout_s = 210 if formato == "recap_4x3" else 180

        ok, msg = ejecutar_script("construir_video_final.py", ep_dir, timeout_s)
        if not ok:
            res["estado"], res["detalle"] = "ERROR", msg
            return res

        mp4_name = "VIDEO_FINAL_4x3.mp4" if formato == "recap_4x3" else "VIDEO_FINAL_9x16.mp4"
        mp4_path = os.path.join(ep_dir, mp4_name)
        qc_path = os.path.join(ep_dir, "assets", "qc_strip_final.jpg")
        res["mp4"] = mp4_path if os.path.isfile(mp4_path) else ""
        res["qc_strip"] = qc_path if os.path.isfile(qc_path) else ""
        if not res["mp4"]:
            res["estado"] = "ERROR"
            res["detalle"] = f"No se encontró {mp4_name} tras el render"
        return res
    except Exception as exc:
        res["estado"] = "ERROR"
        res["detalle"] = str(exc)
        return res


def cargar_slugs_desde_cola(cola_path: str) -> list[str]:
    with open(cola_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [v["slug"] for v in data.get("videos", []) if v.get("slug")]


def actualizar_cola(cola_path: str, resultados: list[dict], fase: str) -> None:
    if not cola_path or not os.path.isfile(cola_path):
        return
    with open(cola_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    mapa = {r["slug"]: r for r in resultados}
    for v in data.get("videos", []):
        r = mapa.get(v.get("slug"))
        if not r:
            continue
        if r["estado"] == "OK":
            v["estado"] = "renderizado" if fase in ("render", "todo") else "preparado"
        else:
            v["estado"] = f"error_{fase}"
    with open(cola_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cola de producción en lote para Anime Shorts Studio.")
    parser.add_argument("slugs", nargs="*", help="Slugs o rutas absolutas de episodios")
    parser.add_argument("--cola", help="Ruta a cola_diaria.json")
    parser.add_argument("--fase", choices=["prep", "render", "todo"], default="prep")
    parser.add_argument("--max-prep", type=int, default=3, help="Workers paralelos para descargas/TTS (default: 3)")
    parser.add_argument("--max-ffmpeg", type=int, default=1, help="Renders FFmpeg simultáneos (default: 1)")
    args = parser.parse_args()

    items = list(args.slugs)
    if args.cola:
        items.extend(cargar_slugs_desde_cola(args.cola))
    # deduplicar manteniendo orden
    seen = set()
    ep_dirs = []
    for it in items:
        d = resolver_ep_dir(it)
        if d not in seen:
            seen.add(d)
            ep_dirs.append(d)

    if not ep_dirs:
        print("ERROR: Indica al menos un slug o --cola cola_diaria.json", file=sys.stderr)
        return 2

    resultados = []
    if args.fase in ("prep", "todo"):
        print(f"[LOTE] Fase PREP en paralelo (max_workers={args.max_prep}) para {len(ep_dirs)} episodios...", flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.max_prep)) as pool:
            resultados = list(pool.map(preparar_episodio, ep_dirs))
        for r in resultados:
            print(f"  - {r['slug']}: {r['estado']} {r.get('detalle', '')}", flush=True)

    if args.fase in ("render", "todo"):
        targets = ep_dirs if args.fase == "render" else [r["ep_dir"] for r in resultados if r["estado"] == "OK"]
        print(f"[LOTE] Fase RENDER en cola FFmpeg (max_ffmpeg={args.max_ffmpeg}) para {len(targets)} episodios...", flush=True)
        render_res = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.max_ffmpeg)) as pool:
            for r in pool.map(renderizar_episodio, targets):
                render_res.append(r)
                print(f"  - {r['slug']}: {r['estado']} {r.get('mp4') or r.get('detalle', '')}", flush=True)
        resultados = render_res

    os.makedirs(BASE_STUDIO, exist_ok=True)
    reporte = {
        "fecha": datetime.datetime.now().isoformat(timespec="seconds"),
        "fase": args.fase,
        "total": len(resultados),
        "ok": sum(1 for r in resultados if r["estado"] == "OK"),
        "errores": sum(1 for r in resultados if r["estado"] != "OK"),
        "resultados": resultados,
    }
    with open(REPORTE_PATH, "w", encoding="utf-8") as f:
        json.dump(reporte, f, ensure_ascii=False, indent=2)

    actualizar_cola(args.cola, resultados, args.fase)
    print(f"[LOTE] Reporte guardado en: {REPORTE_PATH}", flush=True)
    return 0 if reporte["errores"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
