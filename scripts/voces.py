"""Genera la voz de cada línea de guion.json y los tiempos de cada palabra.

Uso:
    python3 scripts/voces.py                  # genera las líneas que todavía no tienen audio
    python3 scripts/voces.py --solo e2,e4     # solo esas líneas (rehace aunque existan)
    python3 scripts/voces.py --forzar         # rehace todas
    python3 scripts/voces.py --tomas 1 --sin-control   # una toma por línea, sin transcribir

Salida en assets/vo/:  <id>.mp3  y  <id>.words.json  ([{text, start, end}], segundos desde el inicio de la línea).
Las tomas descartadas quedan en assets/vo/tomas/ (ignorado por git).

Proveedores (campo "proveedor" de cada voz en guion.json):
    elevenlabs       Eleven v4 por defecto; tiempos por carácter de la propia API. Necesita ELEVENLABS_API_KEY.
    openai           gpt-4o-mini-tts por REST; tiempos con whisper-1. Necesita OPENAI_API_KEY.
    openai-realtime  gpt-realtime-2.1 por WebSocket; tiempos con whisper-1. Necesita OPENAI_API_KEY y `pip install websockets`.
    local            Kokoro-82M en tu máquina (`npx hyperframes tts`); gratis. Necesita `pip install kokoro-onnx soundfile`.

Control de tomas: cada toma se transcribe y se compara con el guion (WER). Si el motor leyó una etiqueta
en voz alta, cambió palabras o se cortó, el WER sube y la toma se descarta. Se generan hasta --tomas tomas.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402
from comun import TOMAS, VO  # noqa: E402


# ---------------------------------------------------------------- proveedores
# Cada uno escribe el audio en `destino` (mp3) y devuelve las palabras oídas [{text,start,end}] o None
# si hay que transcribir para obtenerlas.

def _palabras_desde_caracteres(al: dict) -> list[dict]:
    """Alineación por carácter de ElevenLabs → palabras. Lo que va entre [ ] es una etiqueta: no se dice."""
    palabras, actual, t0, t1, dentro = [], "", None, None, False
    for c, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if c == "[":
            dentro = True
        if dentro:
            dentro = c != "]"
            continue
        if c.isspace():
            if actual:
                palabras.append({"text": actual, "start": t0, "end": t1})
            actual, t0 = "", None
            continue
        if t0 is None:
            t0 = s
        actual += c
        t1 = e
    if actual:
        palabras.append({"text": actual, "start": t0, "end": t1})
    return palabras


def elevenlabs(texto: str, voz: dict, destino: Path) -> list[dict] | None:
    modelo = voz.get("modelo", "eleven_v4")
    ajustes = {"stability": voz.get("stability", 0.5), "similarity_boost": voz.get("similarity_boost", 0.75)}
    if not modelo.startswith(("eleven_v3", "eleven_v4")):  # v2 y anteriores aceptan más ajustes
        ajustes.update({"style": voz.get("style", 0.15), "use_speaker_boost": True})
        if "velocidad" in voz:
            ajustes["speed"] = voz["velocidad"]
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voz['voice_id']}/with-timestamps?output_format=mp3_44100_128"
    datos = json.loads(comun.http(url, cuerpo={"text": texto, "model_id": modelo, "voice_settings": ajustes},
                                  headers={"xi-api-key": comun.clave("ELEVENLABS_API_KEY")}))
    destino.write_bytes(base64.b64decode(datos["audio_base64"]))
    return _palabras_desde_caracteres(datos["alignment"])


def openai(texto: str, voz: dict, destino: Path) -> list[dict] | None:
    cuerpo = {
        "model": voz.get("modelo", "gpt-4o-mini-tts"),
        "voice": voz.get("voz", "marin"),
        "input": texto,
        "instructions": voz.get("instrucciones", ""),
        "response_format": "mp3",
    }
    if "velocidad" in voz:
        cuerpo["speed"] = voz["velocidad"]
    destino.write_bytes(comun.http("https://api.openai.com/v1/audio/speech", cuerpo=cuerpo,
                                   headers={"Authorization": f"Bearer {comun.clave('OPENAI_API_KEY')}"}))
    return None


def openai_realtime(texto: str, voz: dict, destino: Path) -> list[dict] | None:
    try:
        import openai_realtime as rt  # noqa: PLC0415
    except ModuleNotFoundError:
        sys.exit("openai-realtime necesita websockets: python3 -m venv .venv && .venv/bin/pip install websockets, "
                 "y corre los scripts con .venv/bin/python")
    comun.clave("OPENAI_API_KEY")
    with tempfile.TemporaryDirectory() as tmp:
        crudo = Path(tmp) / "crudo.mp3"
        rt.a_mp3(texto, voz.get("voz", "marin"), voz.get("instrucciones", ""), voz.get("modelo", "gpt-realtime-2.1"), crudo)
        comun.recortar_silencios(crudo, destino)  # el modelo deja aire al principio y al final
    return None


def local(texto: str, voz: dict, destino: Path) -> list[dict] | None:
    comun.aviso_primera_vez("voz local (Kokoro)")
    # --lang solo si la voz lo pide: si no, HyperFrames lo deduce del prefijo de la voz (ef_/em_ → es, af_/am_ → en-us)
    lang = ["--lang", voz["idioma"]] if voz.get("idioma") else []
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "voz.wav"
        r = comun.npx_hyperframes("tts", texto, "--voice", voz.get("voz", "ef_dora"), *lang,
                                  "--speed", str(voz.get("velocidad", 1.0)), "-o", str(wav), "--json", capture_output=True, text=True)
        try:
            info = json.loads(r.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            sys.exit(f"`hyperframes tts` falló:\n{r.stderr[-800:]}")
        if not info.get("ok"):
            msg = info.get("error", {}).get("message", info)
            sys.exit(f"`hyperframes tts` falló: {msg}\nInstala el motor local (Python 3.10 o más nuevo): "
                     "python3 -m venv .venv && .venv/bin/pip install kokoro-onnx soundfile")
        comun.a_mp3(wav, destino)
    return None


PROVEEDORES = {"elevenlabs": elevenlabs, "openai": openai, "openai-realtime": openai_realtime, "local": local}


# ---------------------------------------------------------------- tomas

def generar_linea(linea: dict, voz: dict, idioma: str, tomas: int, umbral: float, control: bool) -> None:
    k = linea["id"]
    proveedor = voz["proveedor"]
    if proveedor not in PROVEEDORES:
        sys.exit(f"Proveedor desconocido \"{proveedor}\" (usa: {', '.join(PROVEEDORES)})")
    texto_tts = linea.get("tts", linea["texto"])
    if proveedor != "elevenlabs" and "[" in texto_tts:
        print(f"  aviso {k}: las etiquetas [ ] son de ElevenLabs v3/v4; {proveedor} las leería en voz alta. Uso \"texto\".")
        texto_tts = linea["texto"]
    umbral = linea.get("umbral", umbral)
    candidatas = []
    for n in range(tomas):
        toma = TOMAS / f"{k}-t{n}.mp3"
        oidas = PROVEEDORES[proveedor](texto_tts, voz, toma)
        dur = comun.duracion(toma)
        error = None
        if control or oidas is None:
            transcripcion = comun.transcribir(toma, idioma)
            error = comun.wer(linea["texto"], " ".join(w["text"] for w in transcripcion))
            if oidas is None:
                oidas = transcripcion
        palabras = comun.alinear(linea["texto"], oidas, dur)
        candidatas.append((error if error is not None else 0.0, n, toma, palabras, dur))
        estado = "" if error is None else f" WER {error:.0%}"
        print(f"  {k} toma {n}: {dur:5.2f} s{estado}")
        if not control or error <= umbral:
            break
    error, n, toma, palabras, dur = min(candidatas, key=lambda c: c[0])
    if control and error > umbral:
        print(f"  ⚠ {k}: ninguna toma bajó del umbral ({umbral:.0%}); me quedo con la toma {n} (WER {error:.0%}). Escúchala.")
    shutil.copy(toma, VO / f"{k}.mp3")
    (VO / f"{k}.words.json").write_text(json.dumps(palabras, ensure_ascii=False, indent=1))
    print(f"{k}: {proveedor:<15} toma {n}  {dur:5.2f} s  {len(palabras)} palabras  → assets/vo/{k}.mp3")


def _usar_venv_si_hace_falta(g: dict) -> None:
    """openai-realtime necesita websockets: si este Python no lo tiene y existe .venv, relanza el script con ese Python."""
    if not any(v.get("proveedor") == "openai-realtime" for v in g["voces"].values()):
        return
    try:
        import websockets  # noqa: F401, PLC0415
    except ModuleNotFoundError:
        venv = comun.RAIZ / ".venv"
        venv_py = venv / "bin" / "python"
        # se compara sys.prefix (no el ejecutable: el python del venv es un enlace al del sistema)
        if venv_py.exists() and Path(sys.prefix).resolve() != venv.resolve():
            print("  (openai-realtime: relanzo con .venv/bin/python, que tiene websockets)")
            os.execv(str(venv_py), [str(venv_py), *sys.argv])


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--solo", help="ids separados por coma (las rehace aunque existan)")
    p.add_argument("--forzar", action="store_true", help="rehace todas las líneas")
    p.add_argument("--tomas", type=int, default=3, help="máximo de tomas por línea (por defecto 3)")
    p.add_argument("--umbral", type=float, default=0.12, help="WER máximo aceptado (por defecto 0.12)")
    p.add_argument("--sin-control", action="store_true", help="una sola toma por línea, sin medir el WER (más rápido)")
    a = p.parse_args()
    comun.cargar_env()
    g = comun.guion()
    _usar_venv_si_hace_falta(g)
    VO.mkdir(parents=True, exist_ok=True)
    TOMAS.mkdir(parents=True, exist_ok=True)
    solo = set(a.solo.split(",")) if a.solo else None
    if solo and (faltan := solo - {l["id"] for l in g["lineas"]}):
        sys.exit(f"No existen en guion.json: {', '.join(sorted(faltan))}")
    idioma = g.get("idioma", "es")
    for linea in g["lineas"]:
        k = linea["id"]
        if solo is not None and k not in solo:
            continue
        if solo is None and not a.forzar and (VO / f"{k}.mp3").exists():
            print(f"{k}: ya existe (usa --solo {k} o --forzar para rehacerla)")
            continue
        generar_linea(linea, g["voces"][linea["voz"]], idioma, max(1, a.tomas), a.umbral, not a.sin_control)
    print("\nSiguiente paso: python3 scripts/tiempos.py")


if __name__ == "__main__":
    main()
