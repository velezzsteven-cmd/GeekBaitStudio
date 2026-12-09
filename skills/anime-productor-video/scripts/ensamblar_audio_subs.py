import datetime
import json
import math
import os
import re
import struct
import subprocess
import sys
import wave
import imageio_ffmpeg

CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def save_status(assets_dir, step, pct, state, detail=""):
    path = os.path.join(assets_dir, "estado_tarea.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({
            "script": "ensamblar_audio_subs.py",
            "paso": step,
            "progreso_pct": pct,
            "estado": state,
            "detalle": detail,
            "ultima_actualizacion": datetime.datetime.now().isoformat(timespec="seconds"),
        }, f, ensure_ascii=False, indent=2)


def run_ff(args, timeout_s=90):
    try:
        p = subprocess.run([FFMPEG, "-y"] + args, capture_output=True, text=True, errors="replace", timeout=timeout_s)
    except subprocess.TimeoutExpired:
        print(f"[ATORADO/FFMPEG] FFmpeg excedio {timeout_s}s en ensamblar_audio_subs.py", flush=True)
        sys.exit(4)
    if p.returncode != 0:
        raise RuntimeError(f"FFmpeg error:\n{p.stderr[-1200:]}")
    return p


def get_duration(path):
    p = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", p.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def fmt_ass_time(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = min(99, int(round((sec - math.floor(sec)) * 100)))
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def fmt_srt_time(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = min(999, int(round((sec - math.floor(sec)) * 1000)))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def generate_dark_synth_beat(wav_path, duration_s, sr=44100):
    """Fast 4-bar loop royalty-free rhythmic electronic bed (118 BPM)."""
    bpm = 118.0
    beat_dur = 60.0 / bpm
    bar_dur = beat_dur * 4.0
    loop_dur = bar_dur * 4.0
    loop_samples = int(round(loop_dur * sr))
    step_dur = beat_dur / 4.0

    bass_freqs = [73.42, 73.42, 58.27, 65.41]
    arp_notes = [293.66, 349.23, 440.00, 329.63, 293.66, 349.23, 523.25, 440.00]

    loop_vals = []
    seed = 1234567
    for i in range(loop_samples):
        t = i / sr
        bar = int(t // bar_dur) % len(bass_freqs)
        beat_pos = (t % beat_dur) / beat_dur
        step_idx = int(t // step_dur)
        step_pos = (t % step_dur) / step_dur

        kick_env = math.exp(-beat_pos * 18.0)
        kick_freq = 48.0 + 75.0 * math.exp(-beat_pos * 35.0)
        kick = math.sin(2.0 * math.pi * kick_freq * (beat_pos * beat_dur)) * kick_env * 0.42

        bf = bass_freqs[bar]
        sidechain = min(1.0, beat_pos * 3.5)
        bass = (0.7 * math.sin(2.0 * math.pi * bf * t) + 0.25 * math.sin(2.0 * math.pi * bf * 2 * t)) * sidechain * 0.26

        af = arp_notes[step_idx % len(arp_notes)]
        arp_env = math.exp(-step_pos * 6.5) * (0.6 if step_idx % 2 == 0 else 0.35)
        arp = math.sin(2.0 * math.pi * af * t) * arp_env * 0.14

        pad = (math.sin(2.0 * math.pi * (bf * 2) * t) + 0.6 * math.sin(2.0 * math.pi * (bf * 3) * t)) * 0.08

        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        noise = ((seed / 0x7FFFFFFF) * 2.0 - 1.0)
        hat_pos = ((t + beat_dur * 0.5) % beat_dur) / beat_dur
        hat = noise * math.exp(-hat_pos * 45.0) * 0.07

        loop_vals.append(max(-0.95, min(0.95, kick + bass + arp + pad + hat)))

    total_samples = int(duration_s * sr)
    fade_in_n = int(0.4 * sr)
    fade_out_n = int(1.2 * sr)
    frames = bytearray(total_samples * 2)
    for i in range(total_samples):
        s = loop_vals[i % loop_samples]
        if i < fade_in_n:
            s *= i / fade_in_n
        elif i > total_samples - fade_out_n:
            s *= max(0.0, (total_samples - i) / fade_out_n)
        struct.pack_into("<h", frames, i * 2, int(s * 32767))

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(frames)


def build_karaoke_subtitles(all_words, ass_path, srt_path, font_size=58):
    """Style @sectoranimetv (9:16): 2-3 bold uppercase words, yellow #FFE600 active highlight."""
    chunks, cur = [], []
    for w in all_words:
        cur.append(w)
        char_len = sum(len(x["text"]) for x in cur) + len(cur)
        if len(cur) >= 3 or char_len >= 15:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    srt_lines = []
    for idx, ch in enumerate(chunks, 1):
        st = ch[0]["start"]
        next_st = chunks[idx][0]["start"] - 0.01 if idx < len(chunks) else ch[-1]["end"] + 0.06
        en = min(ch[-1]["end"] + 0.06, next_st)
        txt = " ".join(x["text"] for x in ch).upper()
        srt_lines.append(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(en)}\n{txt}\n")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))

    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,Arial Black,{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,2,40,40,320,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for ci, ch in enumerate(chunks):
        next_chunk_start = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else None
        for wi, active_w in enumerate(ch):
            st = active_w["start"]
            if wi + 1 < len(ch):
                en = ch[wi + 1]["start"]
            else:
                en = active_w["end"] + 0.06
                if next_chunk_start is not None:
                    en = min(en, next_chunk_start - 0.005)
            if en <= st:
                en = st + 0.03

            parts = []
            for j, w in enumerate(ch):
                wt = w["text"].upper().replace("{", "").replace("}", "")
                if j == wi:
                    parts.append(r"{\c&H0000E6FF&}" + wt + r"{\c&H00FFFFFF&}")
                else:
                    parts.append(wt)
            events.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},Karaoke,,0,0,0,,{' '.join(parts)}")

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events) + "\n")


def build_recap_4x3_subtitles(all_words, ass_path, srt_path):
    """Style @z7resumendeanime (4:3 1080x810): clean white CapCut-style 1-2 line lower-center subtitles."""
    chunks, cur = [], []
    for w in all_words:
        cur.append(w)
        char_len = sum(len(x["text"]) for x in cur) + len(cur)
        if len(cur) >= 7 or char_len >= 34:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    srt_lines = []
    events = []
    ass_header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 810
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Recap,Arial,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3.5,1,2,64,64,46,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for idx, ch in enumerate(chunks, 1):
        st = ch[0]["start"]
        next_st = chunks[idx][0]["start"] - 0.01 if idx < len(chunks) else ch[-1]["end"] + 0.06
        en = max(st + 0.1, min(ch[-1]["end"] + 0.06, next_st))
        txt = " ".join(x["text"] for x in ch).replace("{", "").replace("}", "")
        srt_lines.append(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(en)}\n{txt}\n")
        events.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},Recap,,0,0,0,,{txt}")

    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events) + "\n")


def main():
    if len(sys.argv) < 2:
        print("Uso: python ensamblar_audio_subs.py <carpeta_episodio>")
        sys.exit(1)

    ep_dir = os.path.abspath(sys.argv[1])
    assets_dir = os.path.join(ep_dir, "assets")
    save_status(assets_dir, "iniciando_audio", 10, "en_progreso", "Recortando pausas y ensamblando voz")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(ep_dir, "episodio.json"), "r", encoding="utf-8") as f:
        ep = json.load(f)
    with open(os.path.join(assets_dir, "tts_segments.json"), "r", encoding="utf-8") as f:
        segments = json.load(f)

    formato = ep.get("formato_video", "estreno_9x16")
    is_recap = (formato == "recap_4x3")
    is_manga = formato.startswith("manga_")
    no_poster = is_recap or is_manga
    use_lower_subs = is_recap or formato in ("manga_16x9", "manga_4x3")

    trimmed_files, all_words, seg_timings = [], [], []
    cur_t = 0.0
    pause_gap = 0.12 if no_poster else 0.14

    for seg in segments:
        raw_mp3 = seg["mp3"]
        raw_dur = get_duration(raw_mp3)
        words = seg["words"]
        if words:
            t_start = max(0.0, words[0]["offset_s"] - 0.04)
            t_end = min(raw_dur, words[-1]["offset_s"] + words[-1]["duration_s"] + pause_gap)
        else:
            t_start, t_end = 0.0, raw_dur

        trim_wav = os.path.join(assets_dir, f"seg_{seg['id']:02d}_trim.wav")
        run_ff(["-i", raw_mp3, "-ss", f"{t_start:.4f}", "-to", f"{t_end:.4f}", "-ar", "44100", "-ac", "1", trim_wav])
        actual_dur = get_duration(trim_wav)

        seg_timings.append({
            "id": seg["id"],
            "label": seg["label"],
            "clip_hint": seg["clip_hint"],
            "is_poster": False if no_poster else bool(seg.get("is_poster", False)),
            "start": round(cur_t, 3),
            "duration": round(actual_dur, 3),
            "end": round(cur_t + actual_dur, 3),
        })

        for w in words:
            ws = cur_t + max(0.0, w["offset_s"] - t_start)
            we = ws + max(0.06, w["duration_s"])
            all_words.append({"text": w["text"], "start": ws, "end": we})

        trimmed_files.append(trim_wav)
        cur_t += actual_dur

    tail_pad = 0.5 if is_recap else 0.8
    total_dur = cur_t + tail_pad
    seg_timings[-1]["duration"] = round(seg_timings[-1]["duration"] + tail_pad, 3)
    seg_timings[-1]["end"] = round(total_dur, 3)

    if no_poster:
        poster_start = total_dur
        poster_dur = 0.0
    else:
        if not any(s["is_poster"] for s in seg_timings):
            seg_timings[-1]["is_poster"] = True
        poster_start = next(s["start"] for s in seg_timings if s["is_poster"])
        poster_dur = round(total_dur - poster_start, 3)

    tam = ep.get("duracion_tamano", "RECAP" if is_recap else ("MANGA" if is_manga else "S"))
    dur_cfg = cfg["duraciones_objetivo"].get(tam, cfg["duraciones_objetivo"]["S"])
    in_range = dur_cfg["min_segundos"] <= total_dur <= dur_cfg["max_segundos"]
    print(f"Formato: {formato} | Duracion exacta: {total_dur:.2f}s (Objetivo {tam}: {dur_cfg['min_segundos']}-{dur_cfg['max_segundos']}s | En rango: {in_range})", flush=True)
    if is_recap and total_dur > 270.0:
        print(f"[AVISO_LIMITE] El resumen dura {total_dur:.1f}s y supera el tope de 4:30 (270s). Recorta ~{int((total_dur-265)*2.8)} palabras.", flush=True)

    concat_txt = os.path.join(assets_dir, "concat_audio.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for tf in trimmed_files:
            f.write(f"file '{tf}'\n")

    save_status(assets_dir, "normalizando_voz", 45, "en_progreso", "Compresion y normalizacion de voz")
    target_lufs = "-11" if is_recap else "-12"
    voice_clean = os.path.join(ep_dir, "voz_limpia.mp3")
    run_ff([
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-af", f"acompressor=threshold=-16dB:ratio=3.2:attack=5:release=60,loudnorm=I={target_lufs}:TP=-1.0:LRA=6,apad=pad_dur={tail_pad}",
        "-t", f"{total_dur:.3f}", "-b:a", "192k", voice_clean
    ])

    save_status(assets_dir, "mezclando_musica", 70, "en_progreso", "Generando beat sin copyright y mezclando")
    bgm_wav = os.path.join(assets_dir, "musica_fondo_original.wav")
    generate_dark_synth_beat(bgm_wav, total_dur)

    mixed_mp3 = os.path.join(ep_dir, "mezcla_audio.mp3")
    bgm_vol = "0.24" if is_recap else "0.22"
    run_ff([
        "-i", voice_clean, "-i", bgm_wav,
        "-filter_complex", f"[1:a]volume={bgm_vol}[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
        "-map", "[out]", "-b:a", "192k", mixed_mp3
    ])

    save_status(assets_dir, "generando_subtitulos", 90, "en_progreso", "Creando SRT y ASS")
    srt_path = os.path.join(ep_dir, "subtitulos.srt")
    if use_lower_subs:
        ass_path = os.path.join(ep_dir, "subtitulos_recap.ass")
        build_recap_4x3_subtitles(all_words, ass_path, srt_path)
    else:
        font_size = cfg.get("estilo_subtitulos", {}).get("tamano_720p", 58)
        ass_path = os.path.join(ep_dir, "subtitulos_karaoke.ass")
        build_karaoke_subtitles(all_words, ass_path, srt_path, font_size=font_size)

    summary_path = os.path.join(assets_dir, "resumen_tiempos.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({
            "formato_video": formato,
            "total_duration_s": round(total_dur, 2),
            "pre_poster_duration_s": round(poster_start, 2),
            "poster_duration_s": round(poster_dur, 2),
            "duracion_tamano": tam,
            "en_rango_objetivo": in_range,
            "word_count": len(all_words),
            "ass_path": ass_path,
            "segments": seg_timings,
        }, f, ensure_ascii=False, indent=2)

    save_status(assets_dir, "audio_subs_completados", 100, "completado", f"{total_dur:.2f}s listos")
    print("Audio y subtitulos generados correctamente.", flush=True)


if __name__ == "__main__":
    main()
