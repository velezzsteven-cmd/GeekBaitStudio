import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import imageio_ffmpeg
from PIL import Image

from marca_agua_dual import generar_png_marca_agua_dual

CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
_STATUS_ASSETS_DIR = None


def save_status(step, pct, state, detail=""):
    if not _STATUS_ASSETS_DIR:
        return
    path = os.path.join(_STATUS_ASSETS_DIR, "estado_tarea.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({
            "script": "construir_video_final.py",
            "paso": step,
            "progreso_pct": pct,
            "estado": state,
            "detalle": detail,
            "ultima_actualizacion": datetime.datetime.now().isoformat(timespec="seconds"),
        }, f, ensure_ascii=False, indent=2)


def run_ff(args, timeout_s=120):
    try:
        p = subprocess.run([FFMPEG, "-y"] + args, capture_output=True, text=True, errors="replace", timeout=timeout_s)
    except subprocess.TimeoutExpired:
        msg = f"FFmpeg excedio {timeout_s}s y fue detenido para evitar bloqueo."
        save_status("ffmpeg_timeout", 0, "atorado", msg)
        print(f"[ATORADO/FFMPEG] {msg}", flush=True)
        sys.exit(4)
    if p.returncode != 0:
        err = p.stderr[-1200:]
        save_status("ffmpeg_error", 0, "error", err[-300:])
        raise RuntimeError(f"FFmpeg error:\n{err}")
    return p


def probe_video(path):
    p = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True, errors="replace")
    dm = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", p.stderr)
    dur = int(dm.group(1)) * 3600 + int(dm.group(2)) * 60 + float(dm.group(3)) if dm else 60.0
    rm = re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", p.stderr)
    w, h = (int(rm.group(1)), int(rm.group(2))) if rm else (1920, 1080)
    return w, h, dur


def progress_bar(done, total, label):
    pct = int(round((done / max(1, total)) * 100))
    filled = int(round((pct / 100) * 10))
    bar = "#" * filled + "-" * (10 - filled)
    print(f"[{bar}] {pct:3d}% · {label}", flush=True)
    save_status(label, pct, "completado" if pct >= 100 else "en_progreso", f"{done}/{total}")


def build_default_shot_plan_9x16(trailers_meta, pre_poster_dur):
    """Strictly chronological PV1 -> PV2 -> PV3 plan with variable pacing (hook 1.7s, narrative 4.2s, action 6.0s)."""
    plan = []
    usable = []
    for t in sorted(trailers_meta, key=lambda x: x["idx"]):
        _, _, d = probe_video(t["path"])
        s_min = 6.0
        s_max = max(18.0, d - 14.0)
        usable.append((t["idx"], s_min, s_max, max(10.0, s_max - s_min)))

    # 1. Brief initial hook (2 shots of 1.7s = 3.4s from peak action)
    last_t_idx, ls_min, _, l_span = usable[-1]
    plan.append({"trailer_idx": last_t_idx, "start_s": round(ls_min + l_span * 0.65, 2), "dur_s": 1.7, "tipo": "gancho", "x_bias": 0.50, "desc": "Gancho 1"})
    plan.append({"trailer_idx": last_t_idx, "start_s": round(ls_min + l_span * 0.78, 2), "dur_s": 1.7, "tipo": "gancho", "x_bias": 0.50, "desc": "Gancho 2"})

    rem = max(4.0, pre_poster_dur - 3.4)
    # Allocate remaining time sequentially across trailers (PV1 -> PV2 -> PV3) without jumping back
    total_avail = sum(u[3] for u in usable)
    acc = 0.0
    for ti, (t_idx, s_min, s_max, span) in enumerate(usable):
        share = rem * (span / max(1.0, total_avail))
        is_action_phase = (ti == len(usable) - 1)
        # First 60% narrative (~4.2s), last 40% action (~5.8s continuous with 0.9s micro-jumps)
        cur_t = s_min
        local_rem = share
        idx_local = 0
        while local_rem > 1.5 and cur_t + 2.0 < s_max:
            progress = acc / max(1.0, rem)
            in_action = is_action_phase or progress >= 0.55
            target_d = 5.8 if in_action else 4.2
            d_shot = min(target_d, local_rem, s_max - cur_t)
            if local_rem - d_shot < 1.8 and local_rem <= 7.5:
                d_shot = min(local_rem, s_max - cur_t)
            if d_shot < 1.0:
                break
            tipo = "accion" if in_action else "narrativa"
            plan.append({
                "trailer_idx": t_idx,
                "start_s": round(cur_t, 2),
                "dur_s": round(d_shot, 3),
                "tipo": tipo,
                "x_bias": 0.50,
                "desc": f"PV{t_idx} {tipo} {idx_local+1}"
            })
            # Micro-jump (0.9s) during action keeps same fight continuous; wider step in narrative
            jump = 0.9 if in_action else max(1.2, (span / max(3, int(share / 4.2))) - d_shot)
            cur_t += d_shot + jump
            local_rem -= d_shot
            acc += d_shot
            idx_local += 1
    return plan


def build_default_shot_plan_recap(src_video, total_dur):
    """Chronological @z7resumendeanime plan: 3.4s hook + linear narrative (4.2s) + longer action runs (6.0s w/ 1.0s micro-jumps)."""
    _, _, src_dur = probe_video(src_video)
    s_min = 95.0 if src_dur > 720 else 8.0
    s_max = (src_dur - 95.0) if src_dur > 720 else max(20.0, src_dur - 10.0)
    span = max(20.0, s_max - s_min)

    plan = []
    # 1. Hook preview (only allowed forward jump: 2 x 1.7s = 3.4s)
    plan.append({"trailer_idx": 1, "start_s": round(s_min + span * 0.62, 2), "dur_s": 1.7, "tipo": "gancho", "x_bias": 0.50, "desc": "Gancho 1"})
    plan.append({"trailer_idx": 1, "start_s": round(s_min + span * 0.78, 2), "dur_s": 1.7, "tipo": "gancho", "x_bias": 0.50, "desc": "Gancho 2"})

    # 2. Strictly linear progression from s_min -> s_max
    rem = max(4.0, total_dur - 3.4)
    # Build variable durations: narrative 4.2s, mid/late action runs 6.0s
    durs = []
    t_acc = 0.0
    while t_acc < rem - 0.5:
        frac = t_acc / max(1.0, rem)
        # Action bursts around 55%-88% of chapter (typical anime episode climax fight)
        is_action = (0.55 <= frac <= 0.88)
        d = 6.0 if is_action else 4.2
        if rem - t_acc < d + 1.8 and rem - t_acc <= 7.5:
            d = rem - t_acc
        else:
            d = min(d, rem - t_acc)
        durs.append((round(d, 3), "accion" if is_action else "narrativa"))
        t_acc += d

    n_shots = len(durs)
    cur_src = s_min
    for i, (d, tipo) in enumerate(durs):
        # In action stretches, advance smoothly with ~1.0s micro-jump inside same fight; otherwise pace linearly across episode
        if i > 0 and tipo == "accion" and durs[i - 1][1] == "accion":
            cur_src = min(s_max - d, cur_src + durs[i - 1][0] + 1.0)
        else:
            frac = i / max(1, n_shots)
            target_pos = s_min + (span - d) * min(0.98, frac)
            cur_src = max(cur_src + 0.8, target_pos)
            cur_src = min(s_max - d, cur_src)
        plan.append({
            "trailer_idx": 1,
            "start_s": round(max(s_min, cur_src), 2),
            "dur_s": d,
            "tipo": tipo,
            "x_bias": 0.50,
            "desc": f"{tipo.capitalize()} {i+1}/{n_shots}"
        })
    return plan


def validate_shot_plan(shot_plan):
    """Enforces strict forward chronology after the initial hook (only hook may jump to peak moment) and flags clips >8s."""
    prev_key = None
    in_hook = True
    t_cum = 0.0
    retrocesos = 0
    for i, s in enumerate(shot_plan, 1):
        tipo = s.get("tipo", "gancho" if t_cum < 3.6 else "narrativa")
        dur = float(s.get("dur_s", 3.0))
        if dur > 8.0:
            print(f"[AVISO_COPYRIGHT] Plano {i} dura {dur:.1f}s (>8s). Recomendado micro-salto de 1s para peleas largas.", flush=True)
        if t_cum >= 3.6 and tipo != "gancho":
            in_hook = False
        if not in_hook:
            key = (int(s.get("trailer_idx", 1)), float(s.get("start_s", 0.0)))
            if prev_key is not None and key < prev_key:
                retrocesos += 1
                print(f"[ERROR_CRONOLOGIA] Plano {i} retrocede de T{prev_key[0]}@{prev_key[1]:.1f}s a T{key[0]}@{key[1]:.1f}s (prohibido tras el gancho).", flush=True)
            prev_key = key
        t_cum += dur
    if retrocesos > 0:
        raise ValueError(f"shot_plan.json rompe el camino recto cronologico con {retrocesos} retroceso(s) tras el gancho. Corrige los timestamps en orden creciente.")


def main():
    global _STATUS_ASSETS_DIR
    if len(sys.argv) < 2:
        print("Uso: python construir_video_final.py <carpeta_episodio>")
        sys.exit(1)

    ep_dir = os.path.abspath(sys.argv[1])
    assets_dir = os.path.join(ep_dir, "assets")
    _STATUS_ASSETS_DIR = assets_dir
    clips_dir = os.path.join(assets_dir, "clips")
    capcut_dir = os.path.join(ep_dir, "carpeta_capcut")
    os.makedirs(clips_dir, exist_ok=True)
    os.makedirs(capcut_dir, exist_ok=True)
    save_status("iniciando_render", 0, "en_progreso", "Leyendo configuracion y tiempos")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(ep_dir, "episodio.json"), "r", encoding="utf-8") as f:
        ep = json.load(f)
    with open(os.path.join(assets_dir, "resumen_tiempos.json"), "r", encoding="utf-8") as f:
        timings = json.load(f)

    formato = ep.get("formato_video", "estreno_9x16")
    is_recap = (formato == "recap_4x3")
    default_vista = cfg.get("formatos_video", {}).get("estreno_9x16", {}).get("vista_encuadre_default", "hibrido_4x3_blur")
    vista_encuadre = ep.get("vista_encuadre") or default_vista
    if vista_encuadre not in ("cine_blur", "hibrido_4x3_blur"):
        vista_encuadre = "hibrido_4x3_blur"
    audio_mix = os.path.join(ep_dir, "mezcla_audio.mp3")
    srt_subs = os.path.join(ep_dir, "subtitulos.srt")
    ass_subs = timings.get("ass_path") or os.path.join(ep_dir, "subtitulos_recap.ass" if is_recap else "subtitulos_karaoke.ass")

    # Resolve source videos
    trailer_map = {}
    if is_recap:
        local_src = ep.get("fuente_local") or os.path.join(ep_dir, "fuente", "capitulo.mp4")
        if not os.path.exists(local_src):
            msg = f"No se encontro el video fuente local del capitulo: {local_src}"
            save_status("falta_fuente_local", 0, "atorado", msg)
            print(f"[ATORADO/FUENTE] {msg}", flush=True)
            sys.exit(5)
        trailer_map[1] = local_src
    else:
        with open(os.path.join(assets_dir, "trailers_meta.json"), "r", encoding="utf-8") as f:
            trailers_meta = json.load(f)
        trailer_map = {t["idx"]: t["path"] for t in trailers_meta}

    shot_plan_path = os.path.join(assets_dir, "shot_plan.json")
    if os.path.exists(shot_plan_path):
        with open(shot_plan_path, "r", encoding="utf-8") as f:
            shot_plan = json.load(f)
    else:
        if is_recap:
            shot_plan = build_default_shot_plan_recap(trailer_map[1], timings["total_duration_s"])
        else:
            shot_plan = build_default_shot_plan_9x16(trailers_meta, timings["pre_poster_duration_s"])

    validate_shot_plan(shot_plan)

    out_w, out_h = (1080, 810) if is_recap else (1080, 1920)
    total_steps = len(shot_plan) + (3 if is_recap else 4)
    step_done = 0

    clip_paths = []
    video_dims = {idx: probe_video(p) for idx, p in trailer_map.items()}
    for i, shot in enumerate(shot_plan, 1):
        t_idx = shot.get("trailer_idx", 1)
        src_video = trailer_map.get(t_idx, list(trailer_map.values())[0])
        sw, sh, _ = video_dims[t_idx if t_idx in video_dims else list(video_dims.keys())[0]]
        out_clip = os.path.join(clips_dir, f"shot_{i:03d}.mp4")

        if is_recap:
            # 4:3 native (1080x810) removing bottom ~12% in case source has burned subs
            crop_h = int((sh * 0.88) // 2 * 2)
            crop_w = int((crop_h * 4 / 3) // 2 * 2)
            if crop_w > sw:
                crop_w = sw // 2 * 2
                crop_h = int((crop_w * 3 / 4) // 2 * 2)
            max_x = max(0, sw - crop_w)
            cx = int(round(max_x * float(shot.get("x_bias", 0.50))))
            vf = (
                f"crop={crop_w}:{crop_h}:{cx}:0,"
                f"scale={out_w}:{out_h}:flags=lanczos,"
                f"eq=contrast=1.05:saturation=1.08,"
                f"fps=30,format=yuv420p"
            )
            run_ff([
                "-ss", f"{shot['start_s']:.2f}", "-i", src_video,
                "-t", f"{shot['dur_s']:.3f}", "-an",
                "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                out_clip
            ])
        else:
            # 9:16 preserving full characters & HD sharpness with top/bottom blurred borders
            # Slice off bottom ~16% of source first so zero English trailer subs ever appear
            clean_h = int((sh * 0.84) // 2 * 2)
            modo = shot.get("modo", "video")
            speed = float(shot.get("speed", 1.0))
            zoom_f = float(shot.get("zoom", 1.0))

            if modo == "imagen_kb":
                # Editorial mode: 100% Content-ID-safe HD poster/key-visual/character art with dynamic Ken Burns motion
                img_path = shot.get("image_path") or os.path.join(assets_dir, "poster_oficial.jpg")
                if not os.path.isabs(img_path):
                    img_path = os.path.join(assets_dir, img_path)
                frames_n = max(1, int(round(shot["dur_s"] * 30)))
                kb_dir = shot.get("kb_dir", "in" if i % 2 == 1 else "out")
                if kb_dir == "out":
                    z_expr = f"max(1.00,1.10-0.10*on/{max(1, frames_n)})"
                else:
                    z_expr = f"min(1.10,1.00+0.10*on/{max(1, frames_n)})"
                # Preserve aspect ratio cleanly: portrait/tall cards get vertical frame; landscape gets 4:3/wide frame
                with Image.open(img_path) as _im:
                    iw, ih = _im.size
                if ih >= iw:
                    # Portrait / character art / poster: centered vertical card (780x1040) over blurred bg
                    fc = (
                        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                        f"gblur=sigma=32,eq=brightness=-0.16:saturation=1.12[bg];"
                        f"[0:v]scale=1560:2080:force_original_aspect_ratio=increase,crop=1560:2080,"
                        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                        f"d={frames_n}:s=780x1040:fps=30,"
                        f"eq=contrast=1.05:saturation=1.08,pad=792:1052:6:6:color=0xFFE600[fg];"
                        f"[bg][fg]overlay=(W-w)/2:175:shortest=1,format=yuv420p[vout]"
                    )
                else:
                    # Landscape key visual: crisp 4:3/wide frame (1080x810) over blurred bg
                    fc = (
                        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                        f"gblur=sigma=32,eq=brightness=-0.16:saturation=1.12[bg];"
                        f"[0:v]scale=1620:1215:force_original_aspect_ratio=increase,crop=1620:1215,"
                        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                        f"d={frames_n}:s=1080x810:fps=30,"
                        f"eq=contrast=1.05:saturation=1.08,pad=1080:818:0:4:color=0xFFE600[fg];"
                        f"[bg][fg]overlay=0:(H-h)/2-55:shortest=1,format=yuv420p[vout]"
                    )
                run_ff([
                    "-loop", "1", "-t", f"{shot['dur_s']:.3f}", "-i", img_path,
                    "-filter_complex", fc, "-map", "[vout]",
                    "-t", f"{shot['dur_s']:.3f}", "-r", "30",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    out_clip
                ])
            elif modo == "still_kb":
                # Extract 1 clean HD frame and apply smooth Ken Burns zoom (breaks Content ID temporal matching)
                frame_jpg = os.path.join(clips_dir, f"frame_{i:03d}.jpg")
                run_ff([
                    "-ss", f"{shot['start_s']:.2f}", "-i", src_video,
                    "-frames:v", "1", "-q:v", "2", frame_jpg
                ])
                frames_n = max(1, int(round(shot["dur_s"] * 30)))
                crop_w = int((clean_h * 4 / 3) // 2 * 2)
                if crop_w > sw:
                    crop_w = sw // 2 * 2
                max_x = max(0, sw - crop_w)
                cx = int(round(max_x * float(shot.get("x_bias", 0.50))))
                fc = (
                    f"[0:v]crop={sw}:{clean_h}:0:0,split=2[s1][s2];"
                    f"[s1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                    f"gblur=sigma=28,eq=brightness=-0.16:saturation=1.10[bg];"
                    f"[s2]crop={crop_w}:{clean_h}:{cx}:0,scale=1620:1215:flags=lanczos,"
                    f"zoompan=z='min(1.08,1+0.0009*on)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                    f"d={frames_n}:s=1080x810:fps=30,"
                    f"eq=contrast=1.06:saturation=1.09,pad=1080:818:0:4:color=0xFFFFFF[fg];"
                    f"[bg][fg]overlay=0:(H-h)/2-55:shortest=1,format=yuv420p[vout]"
                )
                run_ff([
                    "-loop", "1", "-t", f"{shot['dur_s']:.3f}", "-i", frame_jpg,
                    "-filter_complex", fc, "-map", "[vout]",
                    "-t", f"{shot['dur_s']:.3f}", "-r", "30",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    out_clip
                ])
            elif vista_encuadre == "cine_blur":
                # Option 1: 100% full horizontal width + blurred top/bottom borders + subtle yellow line
                pts_f = f"setpts=PTS/{speed:.3f}," if abs(speed - 1.0) > 0.01 else ""
                fc = (
                    f"[0:v]{pts_f}crop={sw}:{clean_h}:0:0,split=2[s1][s2];"
                    f"[s1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                    f"gblur=sigma=28,eq=brightness=-0.16:saturation=1.10[bg];"
                    f"[s2]scale=1080:-2:flags=lanczos,eq=contrast=1.05:saturation=1.08,"
                    f"pad=1080:ih+8:0:4:color=0xFFE600[fg];"
                    f"[bg][fg]overlay=0:(H-h)/2-45,fps=30,format=yuv420p[vout]"
                )
                src_read_t = shot["dur_s"] * speed
                run_ff([
                    "-ss", f"{shot['start_s']:.2f}", "-i", src_video,
                    "-t", f"{src_read_t:.3f}", "-an",
                    "-filter_complex", fc, "-map", "[vout]",
                    "-t", f"{shot['dur_s']:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    out_clip
                ])
            else:
                # Option 3 (hibrido_4x3_blur): Soft 4:3 crop (no character loss, bigger on phone) + short blurred borders
                eff_h = int((clean_h / max(1.0, zoom_f)) // 2 * 2)
                crop_w = int((eff_h * 4 / 3) // 2 * 2)
                if crop_w > sw:
                    crop_w = sw // 2 * 2
                    eff_h = int((crop_w * 3 / 4) // 2 * 2)
                max_x = max(0, sw - crop_w)
                cx = int(round(max_x * float(shot.get("x_bias", 0.50))))
                cy = max(0, (clean_h - eff_h) // 2)
                pts_f = f"setpts=PTS/{speed:.3f}," if abs(speed - 1.0) > 0.01 else ""
                fc = (
                    f"[0:v]{pts_f}crop={sw}:{clean_h}:0:0,split=2[s1][s2];"
                    f"[s1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                    f"gblur=sigma=28,eq=brightness=-0.16:saturation=1.10[bg];"
                    f"[s2]crop={crop_w}:{eff_h}:{cx}:{cy},scale=1080:810:flags=lanczos,"
                    f"eq=contrast=1.06:saturation=1.09,pad=1080:818:0:4:color=0xFFFFFF[fg];"
                    f"[bg][fg]overlay=0:(H-h)/2-55,fps=30,format=yuv420p[vout]"
                )
                src_read_t = shot["dur_s"] * speed
                run_ff([
                    "-ss", f"{shot['start_s']:.2f}", "-i", src_video,
                    "-t", f"{src_read_t:.3f}", "-an",
                    "-filter_complex", fc, "-map", "[vout]",
                    "-t", f"{shot['dur_s']:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    out_clip
                ])

        clip_paths.append(out_clip)
        step_done += 1
        if i == 1 or i == len(shot_plan) or i % 5 == 0 or not is_recap:
            progress_bar(step_done, total_steps, f"Plano {i}/{len(shot_plan)} · {shot.get('desc', '')}")

    # Closing poster only for estreno_9x16
    if not is_recap:
        poster_path = os.path.join(assets_dir, "poster_oficial.jpg")
        poster_dur = timings["poster_duration_s"]
        poster_clip = os.path.join(clips_dir, "shot_poster.mp4")
        frames_n = int(round(poster_dur * 30))
        filter_poster = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "gblur=sigma=32,eq=brightness=-0.12:saturation=1.15[bg];"
            "[0:v]scale=1560:-2,zoompan=z='min(1.07,1+0.00024*on)':"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames_n}:s=780x1100:fps=30,"
            "pad=796:1116:8:8:color=0xFFE600[fg];"
            "[bg][fg]overlay=(W-w)/2:165:shortest=1,format=yuv420p[vout]"
        )
        run_ff([
            "-loop", "1", "-t", f"{poster_dur:.3f}", "-i", poster_path,
            "-filter_complex", filter_poster, "-map", "[vout]",
            "-t", f"{poster_dur:.3f}", "-r", "30",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19",
            poster_clip
        ])
        clip_paths.append(poster_clip)
        step_done += 1
        progress_bar(step_done, total_steps, f"Cierre con poster oficial ({poster_dur:.1f}s)")

    # Concatenate clean CapCut master
    concat_txt = os.path.join(assets_dir, "concat_clips.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for cp in clip_paths:
            f.write(f"file '{cp}'\n")

    tag = "4x3" if is_recap else "9x16"
    clean_capcut_mp4 = os.path.join(capcut_dir, f"01_video_editado_sin_subtitulos_{tag}.mp4")
    run_ff([
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", audio_mix, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        clean_capcut_mp4
    ])
    shutil.copy2(audio_mix, os.path.join(capcut_dir, "02_mezcla_audio.mp3"))
    shutil.copy2(srt_subs, os.path.join(capcut_dir, "03_subtitulos.srt"))
    if not is_recap and os.path.exists(os.path.join(assets_dir, "poster_oficial.jpg")):
        shutil.copy2(os.path.join(assets_dir, "poster_oficial.jpg"), os.path.join(capcut_dir, "04_poster_oficial.jpg"))
    step_done += 1
    progress_bar(step_done, total_steps, f"Video limpio CapCut ({tag}) ensamblado")

    # Burn subtitles + optional dual watermark ([Mini-Avatar + @GeekBaitStudio])
    final_mp4 = os.path.join(ep_dir, f"VIDEO_FINAL_{tag}.mp4")
    ass_esc = ass_subs.replace("\\", "/").replace(":", r"\:")
    wm_png_path = os.path.join(assets_dir, f"watermark_dual_{tag}.png")
    wm_png, wm_x, wm_y = generar_png_marca_agua_dual(cfg, out_w, out_h, wm_png_path)

    if wm_png and os.path.isfile(wm_png):
        fc_final = f"[0:v]ass='{ass_esc}'[vsub];[vsub][1:v]overlay={wm_x}:{wm_y}:format=auto[vout]"
        run_ff([
            "-i", clean_capcut_mp4, "-i", wm_png,
            "-filter_complex", fc_final, "-map", "[vout]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", final_mp4
        ], timeout_s=420)
    else:
        run_ff([
            "-i", clean_capcut_mp4, "-vf", f"ass='{ass_esc}'",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", final_mp4
        ], timeout_s=420)
    step_done += 1
    progress_bar(step_done, total_steps, f"Subtitulos quemados en VIDEO_FINAL_{tag}.mp4")

    # 6-frame visual QC strip
    total_d = timings["total_duration_s"]
    qc_times = [round(total_d * p, 1) for p in (0.04, 0.20, 0.40, 0.60, 0.80, 0.94)]
    qc_dir = os.path.join(assets_dir, "_qc")
    os.makedirs(qc_dir, exist_ok=True)
    imgs = []
    for i, t in enumerate(qc_times):
        p = os.path.join(qc_dir, f"q_{i}.jpg")
        run_ff(["-ss", str(t), "-i", final_mp4, "-frames:v", "1", "-vf", "scale=360:-1", p])
        imgs.append(Image.open(p))
    strip = Image.new("RGB", (360 * len(imgs), imgs[0].height))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * 360, 0))
    qc_out = os.path.join(assets_dir, "qc_strip_final.jpg")
    strip.save(qc_out, quality=90)
    step_done += 1
    progress_bar(step_done, total_steps, "Completado y QC generado")

    print(" -", final_mp4, f"({os.path.getsize(final_mp4):,} bytes)", flush=True)
    print(" -", clean_capcut_mp4, f"({os.path.getsize(clean_capcut_mp4):,} bytes)", flush=True)
    print(" - QC:", qc_out, flush=True)


if __name__ == "__main__":
    main()
