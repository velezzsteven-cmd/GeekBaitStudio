import asyncio
from collections import Counter
import datetime
import glob
import json
import os
import re
import shutil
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


def _gemini_cache_key(v, texto):
    import hashlib
    raw = "|".join([
        str(v.get("gemini_model", "") or ""),
        str(v.get("gemini_language", "") or ""),
        str(v.get("gemini_voice", "") or ""),
        str(v.get("gemini_style", "") or ""),
        texto,
    ])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _build_speech_config(v, use_language=True):
    sc = {"voice": v["gemini_voice"]}
    lang = (v.get("gemini_language") or "").strip()
    if use_language and lang:
        sc["language"] = lang
    return sc


def _call_gemini_tts(texto, v, wav_path):
    import base64, time
    from google import genai
    global _ULTIMA_LLAMADA_GEMINI

    c = genai.Client(http_options={"api_version": "v1beta"})
    use_language = bool((v.get("gemini_language") or "").strip())
    lang_retried = False
    quota_retried = False
    last_err = None
    while True:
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
                generation_config={"speech_config": [_build_speech_config(v, use_language=use_language)]})
            with open(wav_path, "wb") as f:
                f.write(base64.b64decode(i.output_audio.data))
            return
        except Exception as e:
            last_err = e
            err_txt = str(e)
            es_arg_invalido = ("400" in err_txt) or ("INVALID_ARGUMENT" in err_txt)
            if use_language and not lang_retried and es_arg_invalido:
                print(f"⚠️ speech_config.language no aceptado ({err_txt[:100]}). Reintentando sin 'language'...", flush=True)
                use_language = False
                lang_retried = True
                continue
            es_diario = ("per day" in err_txt.lower()) or ("retry in" in err_txt.lower() and "h" in err_txt.lower())
            es_cuota = ("429" in err_txt) or ("RESOURCE_EXHAUSTED" in err_txt) or ("quota" in err_txt.lower())
            if not quota_retried and es_cuota and not es_diario:
                print(f"⏳ Límite por minuto en Gemini TTS ({err_txt[:100]}). Esperando 62s para 1 reintento...", flush=True)
                quota_retried = True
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
    import subprocess, wave
    import imageio_ffmpeg

    cache_dir = os.path.join(assets_dir, "cache_gemini")
    os.makedirs(cache_dir, exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()

    # Si ya existen todos los WAVs individuales cacheados (p. ej. episodio previo), reutilizarlos sin llamar a la API
    indiv_wavs = [
        os.path.join(cache_dir, f"{_gemini_cache_key(v, s['text'])}.wav")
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
    full_key = _gemini_cache_key(v, full_text)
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


GLOBAL_TTS_CACHE = os.path.join(os.environ.get("ANIME_STUDIO_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "anime_studio")), "cache_tts_global")


def synth_gemini_sync(seg, v, assets_dir):
    """Compatibilidad por segmento individual con Gemini TTS (con caché local y global)."""
    import subprocess, wave
    import imageio_ffmpeg

    key = _gemini_cache_key(v, seg["text"])
    cache_dir = os.path.join(assets_dir, "cache_gemini")
    os.makedirs(cache_dir, exist_ok=True)
    os.makedirs(GLOBAL_TTS_CACHE, exist_ok=True)
    wav_path = os.path.join(cache_dir, f"{key}.wav")
    global_wav = os.path.join(GLOBAL_TTS_CACHE, f"{key}.wav")
    if not os.path.exists(wav_path):
        if os.path.exists(global_wav):
            shutil.copy2(global_wav, wav_path)
        else:
            _call_gemini_tts(seg["text"], v, wav_path)
            shutil.copy2(wav_path, global_wav)

    mp3_path = os.path.join(assets_dir, f"seg_{seg['id']:02d}.mp3")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", wav_path, "-codec:a", "libmp3lame", "-q:a", "3", mp3_path], check=True)
    with wave.open(wav_path) as w:
        dur = w.getnframes() / float(w.getframerate())
    return {"id": seg["id"], "label": seg.get("label", f"Bloque {seg['id']}"), "clip_hint": seg.get("clip_hint", ""),
            "is_poster": bool(seg.get("is_poster", False)), "text": seg["text"], "mp3": mp3_path,
            "words": _words_from_duration(seg["text"], dur), "motor": "gemini_tts"}


_ENGLISH_INTRUDER_WORDS = {
    "the", "and", "with", "for", "from", "that", "this", "these", "those",
    "episode", "episodes", "season", "chapter", "movie", "trailer", "official",
    "solves", "enters", "celebrates", "debuts", "animated", "manifests",
    "which", "what", "where", "when", "who", "how", "why",
    "design", "temporary", "arc", "incursion", "rain", "squadron",
    "until", "december", "november", "october", "january", "february",
    "is", "are", "was", "were", "it", "its", "they", "their", "them",
    "he", "she", "his", "her", "you", "your", "we", "our",
    "but", "not", "if", "into", "between", "about", "because", "while",
    "after", "before", "over", "under", "again", "only", "also",
    "in", "of", "on", "at", "by", "to", "an",
}


def detectar_ingles_intruso(transcript, expected_text):
    """Detecta palabras inglesas intrusas no presentes en el texto esperado (comparando frecuencias)."""
    if not transcript or not transcript.strip():
        return True, []
    exp_tokens = re.findall(r"[a-záéíóúüñ]+", (expected_text or "").lower())
    tr_tokens = re.findall(r"[a-záéíóúüñ]+", transcript.lower())
    extra_counts = Counter(tr_tokens) - Counter(exp_tokens)
    intrusas = []
    for tok, cnt in extra_counts.items():
        if tok in _ENGLISH_INTRUDER_WORDS:
            intrusas.extend([tok] * cnt)
    # Exigir >= 2 ocurrencias intrusas (o >= 1 palabra larga inequívoca >= 5 letras + otra) para evitar falsos positivos
    es_espanol_valido = len(intrusas) < 2
    return es_espanol_valido, intrusas


def _transcribir_audio_ligero(mp3_path):
    """Inspecciona un MP3 con Gemini Flash-Lite para detectar palabras inglesas habladas; retorna texto o None ante fallo."""
    if not os.path.exists(mp3_path):
        return None
    try:
        import time
        from google import genai
        from google.genai import types
        c = genai.Client()
        with open(mp3_path, "rb") as f:
            audio_bytes = f.read()
        prompt = (
            "Audio quality check: listen closely to the spoken words. Did the narrator say English "
            "function/common words such as the, and, with, in, episode, solves, enters instead of Spanish? "
            'Answer strictly with JSON: {"spanglish_detected": true/false, "english_words_heard": ["..."]}'
        )
        for intento in range(2):
            if intento > 0:
                time.sleep(2.0)
            for model_id in ("gemini-3.5-flash-lite", "gemini-flash-lite-latest"):
                try:
                    resp = c.models.generate_content(
                        model=model_id,
                        contents=[
                            types.Part.from_bytes(data=audio_bytes, mime_type="audio/mp3"),
                            prompt,
                        ],
                    )
                    txt = (getattr(resp, "text", None) or "").strip()
                    if not txt:
                        continue
                    m = re.search(r"\{.*\}", txt, re.DOTALL)
                    if m:
                        try:
                            parsed = json.loads(m.group(0))
                            words = parsed.get("english_words_heard")
                            if isinstance(words, list):
                                return " ".join(str(w) for w in words)
                        except Exception:
                            pass
                    return txt
                except Exception:
                    continue
    except Exception:
        return None
    return None


def verificar_espanol_audio(mp3_path, expected_text):
    """Verifica post-TTS que seg_01.mp3 no haya derivado al inglés. Ante fallo de API, no bloquea."""
    heard_text = _transcribir_audio_ligero(mp3_path)
    if heard_text is None:
        return True, "verificacion_omitida_api", []
    es_valido, intrusas = detectar_ingles_intruso(heard_text, expected_text)
    return es_valido, heard_text, intrusas


def _check_edge_tts_network(assets_dir):
    # Fast 5s network reachability check so offline sandbox never hangs
    try:
        conn = socket.create_connection(("speech.platform.bing.com", 443), timeout=5)
        conn.close()
    except Exception as e:
        msg = f"Sin conexion a Edge-TTS (ejecutar con acceso a red): {e}"
        save_status(assets_dir, "verificando_red", 5, "atorado", msg)
        print(f"[ATORADO/RED] {msg}", flush=True)
        sys.exit(2)


async def _synth_edge_tts_episode(segments, v, assets_dir, total_segs):
    results = []
    total_words = 0
    for idx, seg in enumerate(segments, 1):
        pct = int(round((idx - 1) / max(1, total_segs) * 90)) + 5
        save_status(assets_dir, f"tts_bloque_{idx}", pct, "en_progreso", f"Sintetizando bloque {idx}/{total_segs}")
        try:
            res = await asyncio.wait_for(synth_segment(seg, v["voice"], v["rate"], v["pitch"], assets_dir), timeout=25.0)
        except asyncio.TimeoutError:
            msg = f"Timeout (>25s) sintetizando bloque {idx}/{total_segs}"
            save_status(assets_dir, f"tts_bloque_{idx}", pct, "atorado", msg)
            print(f"[ATORADO/TIMEOUT] {msg}", flush=True)
            sys.exit(3)
        total_words += len(res["words"])
        print(f"  Bloque {seg['id']:02d}/{total_segs:02d}: {len(res['words'])} palabras", flush=True)
        results.append(res)
    return results, total_words


async def synth_auto(seg, v, assets_dir, cfg):
    if v.get("motor") == "gemini_tts":
        # Cero mezcla de voces: siempre Gemini TTS (reutiliza cache_gemini/*.wav y reintenta 1 vez si es 429 RPM)
        return await asyncio.wait_for(asyncio.to_thread(synth_gemini_sync, seg, v, assets_dir), timeout=140.0)
    return await asyncio.wait_for(synth_segment(seg, v["voice"], v["rate"], v["pitch"], assets_dir), timeout=25.0)


VOZ_AGATHA_DEFAULT = "05_hibrida_leda_cohost"
VOZ_STEVEN_DEFAULT = "04_hibrida_puck_dinamico"


def _resolver_voz_id_personaje(personaje, ep, cfg):
    voces = cfg["voces_disponibles"]
    ep_voz = ep.get("voz_id")
    if personaje == "agatha":
        vid = ep.get("voz_agatha") or VOZ_AGATHA_DEFAULT
        return vid if vid in voces else ep_voz
    if personaje == "steven":
        vid = ep.get("voz_steven") or (ep_voz if ep_voz != VOZ_AGATHA_DEFAULT else VOZ_STEVEN_DEFAULT)
        return vid if vid in voces else ep_voz
    return ep_voz


def _resolver_plan_segmento(seg, ep, cfg):
    """Devuelve ('single', voz_id) o ('duo_dialogo', [(voz_id, text), ...]) o ('duo_unisono', (v_st, v_ag))."""
    voces = cfg["voces_disponibles"]
    if seg.get("voz_id") and seg["voz_id"] in voces:
        return "single", seg["voz_id"]
    pers = (seg.get("personaje") or "").strip().lower()
    if pers == "duo":
        dialogo = seg.get("dialogo")
        if isinstance(dialogo, list) and dialogo:
            lineas = []
            for item in dialogo:
                p_sub = (item.get("personaje") or "steven").strip().lower()
                v_sub = item.get("voz_id") if item.get("voz_id") in voces else _resolver_voz_id_personaje(p_sub, ep, cfg)
                txt_sub = (item.get("text") or "").strip()
                if txt_sub:
                    lineas.append((v_sub, txt_sub))
            if lineas:
                return "duo_dialogo", lineas
        v_st = _resolver_voz_id_personaje("steven", ep, cfg)
        v_ag = _resolver_voz_id_personaje("agatha", ep, cfg)
        return "duo_unisono", (v_st, v_ag)
    if pers in ("steven", "agatha"):
        return "single", _resolver_voz_id_personaje(pers, ep, cfg)
    return "single", ep.get("voz_id")


def _medir_duracion_audio(audio_path):
    import subprocess
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run([ff, "-i", audio_path], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    return 1.0


async def _synth_texto_con_voz(tmp_id, texto, voz_id, assets_dir, cfg, suffix):
    v = cfg["voces_disponibles"][voz_id]
    tmp_seg = {"id": tmp_id, "text": texto, "label": suffix, "clip_hint": "", "is_poster": False}
    if v.get("motor") != "gemini_tts":
        _check_edge_tts_network(assets_dir)
    res = await synth_auto(tmp_seg, v, assets_dir, cfg)
    out_mp3 = os.path.join(assets_dir, f"_tmp_{suffix}_{voz_id}.mp3")
    shutil.move(res["mp3"], out_mp3)
    res["mp3"] = out_mp3
    return res


async def _synth_segmento_multiprotagonista(seg, ep, assets_dir, cfg):
    import subprocess
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    modo, payload = _resolver_plan_segmento(seg, ep, cfg)
    mp3_final = os.path.join(assets_dir, f"seg_{seg['id']:02d}.mp3")

    if modo == "single":
        v = cfg["voces_disponibles"][payload]
        if v.get("motor") != "gemini_tts":
            _check_edge_tts_network(assets_dir)
        res = await synth_auto(seg, v, assets_dir, cfg)
        res["personaje"] = seg.get("personaje") or ("agatha" if payload == VOZ_AGATHA_DEFAULT else "steven")
        res["voz_id"] = payload
        return res

    if modo == "duo_dialogo":
        sub_results = []
        words = []
        cursor = 0.0
        tmp_files = []
        for idx, (v_id, txt) in enumerate(payload, 1):
            r = await _synth_texto_con_voz(900 + idx, txt, v_id, assets_dir, cfg, f"d{seg['id']}_{idx}")
            tmp_files.append(r["mp3"])
            dur = _medir_duracion_audio(r["mp3"])
            for w in r["words"]:
                words.append({"text": w["text"], "offset_s": cursor + w["offset_s"], "duration_s": w["duration_s"]})
            cursor += dur
            sub_results.append(r["mp3"])
        concat_txt = os.path.join(assets_dir, f"_concat_d{seg['id']}.txt")
        with open(concat_txt, "w", encoding="utf-8") as f:
            for p in sub_results:
                f.write("file '" + p.replace("'", "'\\''") + "'\n")
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-codec:a", "libmp3lame", "-q:a", "2", mp3_final], check=True)
        for p in tmp_files + [concat_txt]:
            if os.path.exists(p):
                os.remove(p)
        full_txt = " ".join(txt for _, txt in payload)
        return {
            "id": seg["id"], "label": seg.get("label", f"Bloque {seg['id']}"),
            "clip_hint": seg.get("clip_hint", ""), "is_poster": bool(seg.get("is_poster", False)),
            "text": full_txt, "mp3": mp3_final, "words": words,
            "personaje": "duo", "voz_id": "duo_dialogo", "motor": "multiprotagonista",
        }

    # duo_unisono: mezcla ambas voces al unísono con ajuste sutil atempo + separación estéreo
    v_st, v_ag = payload
    r_st = await _synth_texto_con_voz(951, seg["text"], v_st, assets_dir, cfg, f"u{seg['id']}_st")
    r_ag = await _synth_texto_con_voz(952, seg["text"], v_ag, assets_dir, cfg, f"u{seg['id']}_ag")
    d_st = _medir_duracion_audio(r_st["mp3"])
    d_ag = _medir_duracion_audio(r_ag["mp3"])
    ratio = max(0.75, min(1.35, d_ag / max(0.1, d_st)))
    subprocess.run([
        ff, "-y", "-loglevel", "error",
        "-i", r_st["mp3"], "-i", r_ag["mp3"],
        "-filter_complex",
        f"[0:a]pan=stereo|c0=0.85*c0|c1=0.65*c0[a0];"
        f"[1:a]atempo={ratio:.4f},pan=stereo|c0=0.65*c0|c1=0.85*c0[a1];"
        f"[a0][a1]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[out]",
        "-map", "[out]", "-codec:a", "libmp3lame", "-q:a", "2", mp3_final,
    ], check=True)
    for p in (r_st["mp3"], r_ag["mp3"]):
        if os.path.exists(p):
            os.remove(p)
    dur_final = _medir_duracion_audio(mp3_final)
    return {
        "id": seg["id"], "label": seg.get("label", f"Bloque {seg['id']}"),
        "clip_hint": seg.get("clip_hint", ""), "is_poster": bool(seg.get("is_poster", False)),
        "text": seg["text"], "mp3": mp3_final, "words": _words_from_duration(seg["text"], dur_final),
        "personaje": "duo", "voz_id": "duo_unisono", "motor": "multiprotagonista",
    }


async def main():
    if len(sys.argv) < 2:
        print("Uso: python generar_tts.py <carpeta_episodio>")
        sys.exit(1)

    ep_dir = os.path.abspath(sys.argv[1])
    ep_json = os.path.join(ep_dir, "episodio.json")
    assets_dir = os.path.join(ep_dir, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    save_status(assets_dir, "validacion", 5, "en_progreso", "Leyendo configuracion y episodio")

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

    modo_pres = (ep.get("modo_presentacion") or "").strip().lower()
    segs = ep["segments"]
    for idx, s in enumerate(segs):
        if not s.get("personaje") and not s.get("voz_id"):
            es_extremo = (idx == 0) or (idx == len(segs) - 1)
            if modo_pres == "agatha_duo_extremos":
                s["personaje"] = "duo" if es_extremo else "agatha"
            elif modo_pres == "steven_duo_extremos":
                s["personaje"] = "duo" if es_extremo else "steven"
            elif modo_pres == "duo_completo":
                s["personaje"] = "duo" if es_extremo else ("steven" if idx % 2 == 1 else "agatha")

    planes = [_resolver_plan_segmento(s, ep, cfg) for s in segs]
    es_multiprotagonista = any(m != "single" or p != voz_id for m, p in planes)

    print(f"Episodio: {ep.get('titulo_anime')} | Tamano: {tam} ({dur_cfg['nombre']}) | Voz base: {v['etiqueta']} | Modo: {modo_pres or 'unico'}", flush=True)
    results = []
    total_words = 0
    total_segs = len(segs)

    if es_multiprotagonista:
        for idx, seg in enumerate(segs, 1):
            pct = int(round((idx - 1) / max(1, total_segs) * 90)) + 5
            save_status(assets_dir, f"tts_bloque_{idx}", pct, "en_progreso", f"Sintetizando bloque {idx}/{total_segs} ({seg.get('personaje', 'base')})")
            res = await _synth_segmento_multiprotagonista(seg, ep, assets_dir, cfg)
            total_words += len(res["words"])
            print(f"  Bloque {seg['id']:02d}/{total_segs:02d} [{res.get('personaje', 'base')}]: {len(res['words'])} palabras", flush=True)
            results.append(res)
    elif v.get("motor") == "gemini_tts":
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

        if results:
            save_status(assets_dir, "verificando_idioma", 85, "en_progreso", "Validando español latinoamericano en seg_01.mp3")
            first_res = results[0]
            es_espanol_ok, detalle_verif, intrusas = await asyncio.to_thread(
                verificar_espanol_audio, first_res["mp3"], first_res["text"]
            )
            if detalle_verif == "verificacion_omitida_api":
                print("ℹ️ Verificación ligera de idioma omitida (sin respuesta del endpoint); continuando.", flush=True)
            elif not es_espanol_ok:
                respaldo_voz = v.get("voice", "es-MX-JorgeNeural")
                print(
                    f"[AVISO_IDIOMA_TTS] Deriva al ingles detectada en {os.path.basename(first_res['mp3'])} "
                    f"({', '.join(intrusas)}) -> descartando cache_gemini/seg_*.mp3 y conmutando episodio completo a respaldo {respaldo_voz}",
                    flush=True,
                )
                shutil.rmtree(os.path.join(assets_dir, "cache_gemini"), ignore_errors=True)
                for old_mp3 in glob.glob(os.path.join(assets_dir, "seg_*.mp3")):
                    try:
                        os.remove(old_mp3)
                    except OSError:
                        pass
                save_status(assets_dir, "verificando_red", 10, "en_progreso", f"Fallback Edge-TTS ({respaldo_voz}): comprobando red")
                _check_edge_tts_network(assets_dir)
                results, total_words = await _synth_edge_tts_episode(ep["segments"], v, assets_dir, total_segs)
    else:
        save_status(assets_dir, "verificando_red", 5, "en_progreso", "Comprobando conexion a Edge-TTS")
        _check_edge_tts_network(assets_dir)
        results, total_words = await _synth_edge_tts_episode(ep["segments"], v, assets_dir, total_segs)

    meta_path = os.path.join(assets_dir, "tts_segments.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    save_status(assets_dir, "tts_completado", 100, "completado", f"{total_words} palabras generadas")
    print(f"TTS completado ({total_words} palabras): {meta_path}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
