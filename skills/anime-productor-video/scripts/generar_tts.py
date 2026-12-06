import asyncio
import datetime
import json
import os
import socket
import sys
import edge_tts

CONFIG_PATH = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "config_canal.json")


def save_status(assets_dir, step, pct, state, detail=""):
    path = os.path.join(assets_dir, "estado_tarea.json")
    data = {
        "script": "generar_tts.py",
        "paso": step,
        "progreso_pct": pct,
        "estado": state,
        "detalle": detail,
        "ultima_actualizacion": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


async def synth_segment(seg, voice, rate, pitch, assets_dir):
    mp3_path = os.path.join(assets_dir, f"seg_{seg['id']:02d}.mp3")
    comm = edge_tts.Communicate(seg["text"], voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "offset_s": chunk["offset"] / 10_000_000.0,
                    "duration_s": chunk["duration"] / 10_000_000.0,
                })
    return {
        "id": seg["id"],
        "label": seg.get("label", f"Bloque {seg['id']}"),
        "clip_hint": seg.get("clip_hint", ""),
        "is_poster": bool(seg.get("is_poster", False)),
        "text": seg["text"],
        "mp3": mp3_path,
        "words": words,
    }


_ULTIMA_LLAMADA_GEMINI = 0.0  # timestamp para espaciar peticiones y evitar 429 RPM


class GeminiQuotaError(RuntimeError):
    pass


def _call_gemini_tts(texto, v, wav_path):
    import base64, time
    from google import genai
    global _ULTIMA_LLAMADA_GEMINI

    c = genai.Client(http_options={"api_version": "v1beta"})
    last_err = None
    for intento in (1, 2):
        ahora = time.monotonic()
        transcurrido = ahora - _ULTIMA_LLAMADA_GEMINI
        if _ULTIMA_LLAMADA_GEMINI > 0 and transcurrido < 5.5:
            time.sleep(5.5 - transcurrido)
        try:
            _ULTIMA_LLAMADA_GEMINI = time.monotonic()
            i = c.interactions.create(
                model=v.get("gemini_model", "gemini-3.8-flash-lite-tts"),
                input=[{"type": "user_input", "content": [{"type": "text", "text": texto,
                        "annotations": [{"type": "speech_metadata", "style": v["gemini_style"]}]}]}],
                response_format={"type": "audio"},
                generation_config={"speech_config": [{"voice": v["gemini_voice"]}]})
            with open(wav_path, "wb") as f:
                f.write(base64.b64decode(i.output_audio.data))
            return
        except Exception as e:
            last_err = e
            err_txt = str(e)
            es_diario = ("per day" in err_txt.lower()) or ("retry in" in err_txt.lower() and "h" in err_txt.lower())
            es_cuota = ("429" in err_txt) or ("RESOURCE_EXHAUSTED" in err_txt) or ("quota" in err_txt.lower())
            if intento == 1 and es_cuota and not es_diario:
                print(f"⏳ Límite por minuto en Gemini TTS ({err_txt[:100]}). Esperando 62s para 1 reintento...", flush=True)
                time.sleep(62.0)
                continue
            raise GeminiQuotaError(err_txt) from e
    if last_err is not None:
        raise GeminiQuotaError(str(last_err)) from last_err


def _words_from_duration(text, dur):
    toks = text.split()
    weights = [len(t) + 2 for t in toks]
    tot = float(sum(weights)) or 1.0
    words, t = [], 0.0
    for tok, wt in zip(toks, weights):
        d = dur * wt / tot
        words.append({"text": tok, "offset_s": t, "duration_s": d})
        t += d
    return words


def synth_gemini_episode_sync(segments, v, assets_dir):
    """Sintetiza todo el episodio en 1 sola llamada a Gemini TTS (ahorra cuota diaria y garantiza 1 sola voz)."""
    import hashlib, subprocess, wave
    import imageio_ffmpeg

    cache_dir = os.path.join(assets_dir, "cache_gemini")
    os.makedirs(cache_dir, exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()

    # Si ya existen todos los WAVs individuales cacheados (p. ej. episodio previo), reutilizarlos sin llamar a la API
    indiv_wavs = [
        os.path.join(cache_dir, f"{hashlib.sha1((v['gemini_voice'] + v['gemini_style'] + s['text']).encode('utf-8')).hexdigest()[:16]}.wav")
        for s in segments
    ]
    if indiv_wavs and all(os.path.exists(p) for p in indiv_wavs):
        results = []
        for seg, wav_path in zip(segments, indiv_wavs):
            mp3_path = os.path.join(assets_dir, f"seg_{seg['id']:02d}.mp3")
            subprocess.run([ff, "-y", "-loglevel", "error", "-i", wav_path, "-codec:a", "libmp3lame", "-q:a", "3", mp3_path], check=True)
            with wave.open(wav_path) as w:
                dur = w.getnframes() / float(w.getframerate())
            results.append({
                "id": seg["id"], "label": seg.get("label", f"Bloque {seg['id']}"),
                "clip_hint": seg.get("clip_hint", ""), "is_poster": bool(seg.get("is_poster", False)),
                "text": seg["text"], "mp3": mp3_path, "words": _words_from_duration(seg["text"], dur),
                "motor": "gemini_tts"
            })
        return results

    full_text = "\n... ".join(s["text"].strip() for s in segments)
    full_key = hashlib.sha1((v["gemini_voice"] + v["gemini_style"] + full_text).encode("utf-8")).hexdigest()[:16]
    full_wav = os.path.join(cache_dir, f"{full_key}_full.wav")
    if not os.path.exists(full_wav):
        _call_gemini_tts(full_text, v, full_wav)

    with wave.open(full_wav) as w:
        total_dur = w.getnframes() / float(w.getframerate())

    seg_weights = [max(1, sum(len(t) + 2 for t in s["text"].split())) for s in segments]
    tot_w = float(sum(seg_weights)) or 1.0
    results = []
    cursor = 0.0
    for idx, (seg, wt) in enumerate(zip(segments, seg_weights)):
        dur = (total_dur - cursor) if idx == len(segments) - 1 else (total_dur * wt / tot_w)
        dur = max(0.2, dur)
        mp3_path = os.path.join(assets_dir, f"seg_{seg['id']:02d}.mp3")
        subprocess.run([
            ff, "-y", "-loglevel", "error", "-ss", f"{cursor:.3f}", "-t", f"{dur:.3f}",
            "-i", full_wav, "-codec:a", "libmp3lame", "-q:a", "3", mp3_path
        ], check=True)
        results.append({
            "id": seg["id"], "label": seg.get("label", f"Bloque {seg['id']}"),
            "clip_hint": seg.get("clip_hint", ""), "is_poster": bool(seg.get("is_poster", False)),
            "text": seg["text"], "mp3": mp3_path, "words": _words_from_duration(seg["text"], dur),
            "motor": "gemini_tts"
        })
        cursor += dur
    return results


def synth_gemini_sync(seg, v, assets_dir):
    """Compatibilidad por segmento individual con Gemini TTS (nunca mezcla con Edge-TTS)."""
    import hashlib, subprocess, wave
    import imageio_ffmpeg

    key = hashlib.sha1((v["gemini_voice"] + v["gemini_style"] + seg["text"]).encode("utf-8")).hexdigest()[:16]
    cache_dir = os.path.join(assets_dir, "cache_gemini")
    os.makedirs(cache_dir, exist_ok=True)
    wav_path = os.path.join(cache_dir, f"{key}.wav")
    if not os.path.exists(wav_path):
        _call_gemini_tts(seg["text"], v, wav_path)

    mp3_path = os.path.join(assets_dir, f"seg_{seg['id']:02d}.mp3")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", wav_path, "-codec:a", "libmp3lame", "-q:a", "3", mp3_path], check=True)
    with wave.open(wav_path) as w:
        dur = w.getnframes() / float(w.getframerate())
    return {"id": seg["id"], "label": seg.get("label", f"Bloque {seg['id']}"), "clip_hint": seg.get("clip_hint", ""),
            "is_poster": bool(seg.get("is_poster", False)), "text": seg["text"], "mp3": mp3_path,
            "words": _words_from_duration(seg["text"], dur), "motor": "gemini_tts"}


async def synth_auto(seg, v, assets_dir, cfg):
    if v.get("motor") == "gemini_tts":
        # Cero mezcla de voces: siempre Gemini TTS (reutiliza cache_gemini/*.wav y reintenta 1 vez si es 429 RPM)
        return await asyncio.wait_for(asyncio.to_thread(synth_gemini_sync, seg, v, assets_dir), timeout=140.0)
    return await asyncio.wait_for(synth_segment(seg, v["voice"], v["rate"], v["pitch"], assets_dir), timeout=25.0)


async def main():
    if len(sys.argv) < 2:
        print("Uso: python generar_tts.py <carpeta_episodio>")
        sys.exit(1)

    ep_dir = os.path.abspath(sys.argv[1])
    ep_json = os.path.join(ep_dir, "episodio.json")
    assets_dir = os.path.join(ep_dir, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    save_status(assets_dir, "verificando_red", 5, "en_progreso", "Comprobando conexion a Edge-TTS")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    with open(ep_json, "r", encoding="utf-8") as f:
        ep = json.load(f)

    voz_id = ep.get("voz_id")
    if voz_id not in cfg["voces_disponibles"]:
        msg = f"voz_id '{voz_id}' invalida."
        save_status(assets_dir, "validacion", 0, "error", msg)
        raise ValueError(msg)

    v = cfg["voces_disponibles"][voz_id]
    tam = ep.get("duracion_tamano", "S")
    dur_cfg = cfg["duraciones_objetivo"].get(tam, cfg["duraciones_objetivo"]["S"])

    # Fast 5s network reachability check so offline sandbox never hangs
    try:
        conn = socket.create_connection(("speech.platform.bing.com", 443), timeout=5)
        conn.close()
    except Exception as e:
        msg = f"Sin conexion a Edge-TTS (ejecutar con acceso a red): {e}"
        save_status(assets_dir, "verificando_red", 5, "atorado", msg)
        print(f"[ATORADO/RED] {msg}", flush=True)
        sys.exit(2)

    print(f"Episodio: {ep.get('titulo_anime')} | Tamano: {tam} ({dur_cfg['nombre']}) | Voz: {v['etiqueta']}", flush=True)
    results = []
    total_words = 0
    total_segs = len(ep["segments"])

    if v.get("motor") == "gemini_tts":
        save_status(assets_dir, "tts_episodio_completo", 15, "en_progreso", f"Sintetizando episodio completo en 1 peticion ({total_segs} bloques)")
        try:
            results = await asyncio.wait_for(asyncio.to_thread(synth_gemini_episode_sync, ep["segments"], v, assets_dir), timeout=180.0)
        except GeminiQuotaError as qe:
            msg = f"Cuota/limite de Gemini TTS: {str(qe)[:220]}"
            save_status(assets_dir, "tts_episodio_completo", 15, "cuota_agotada", msg)
            print(f"[CUOTA_AGOTADA] {msg}", flush=True)
            sys.exit(4)
        except asyncio.TimeoutError:
            msg = "Timeout (>180s) sintetizando episodio completo en Gemini TTS"
            save_status(assets_dir, "tts_episodio_completo", 15, "atorado", msg)
            print(f"[ATORADO/TIMEOUT] {msg}", flush=True)
            sys.exit(3)
        for res in results:
            total_words += len(res["words"])
            print(f"  Bloque {res['id']:02d}/{total_segs:02d}: {len(res['words'])} palabras", flush=True)
    else:
        for idx, seg in enumerate(ep["segments"], 1):
            pct = int(round((idx - 1) / max(1, total_segs) * 90)) + 5
            save_status(assets_dir, f"tts_bloque_{idx}", pct, "en_progreso", f"Sintetizando bloque {idx}/{total_segs}")
            try:
                res = await synth_auto(seg, v, assets_dir, cfg)
            except asyncio.TimeoutError:
                msg = f"Timeout (>25s) sintetizando bloque {idx}/{total_segs}"
                save_status(assets_dir, f"tts_bloque_{idx}", pct, "atorado", msg)
                print(f"[ATORADO/TIMEOUT] {msg}", flush=True)
                sys.exit(3)
            total_words += len(res["words"])
            print(f"  Bloque {seg['id']:02d}/{total_segs:02d}: {len(res['words'])} palabras", flush=True)
            results.append(res)

    meta_path = os.path.join(assets_dir, "tts_segments.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    save_status(assets_dir, "tts_completado", 100, "completado", f"{total_words} palabras generadas")
    print(f"TTS completado ({total_words} palabras): {meta_path}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
