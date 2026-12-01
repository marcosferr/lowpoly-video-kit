"""Utilidades compartidas por los scripts del kit (solo librería estándar + ffmpeg/ffprobe).

- Carga las claves desde `.env` en la raíz del repo (nunca las imprime).
- Lee y valida `guion.json`.
- Mide duraciones, transcribe con tiempos por palabra y calcula el WER.
- Alinea las palabras del guion con las palabras oídas (alineación por caracteres),
  así una palabra partida o unida por el motor de voz ("low-poly" → "low" "poly") no rompe los tiempos.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VO = RAIZ / "assets" / "vo"
TOMAS = VO / "tomas"


# ---------------------------------------------------------------- entorno y claves

def cargar_env() -> None:
    """Carga `.env` de la raíz sin pisar variables ya definidas. Acepta ELEVEN_LABS_API_KEY como alias."""
    env = RAIZ / ".env"
    if env.exists():
        for linea in env.read_text().splitlines():
            linea = linea.strip()
            if "=" in linea and not linea.startswith("#"):
                k, v = linea.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    if not os.environ.get("ELEVENLABS_API_KEY") and os.environ.get("ELEVEN_LABS_API_KEY"):
        os.environ["ELEVENLABS_API_KEY"] = os.environ["ELEVEN_LABS_API_KEY"]
    venv_py = RAIZ / ".venv" / "bin" / "python"
    if venv_py.exists():  # para `npx hyperframes tts` (kokoro-onnx) y openai-realtime (websockets)
        os.environ.setdefault("HYPERFRAMES_PYTHON", str(venv_py))


def clave(nombre: str) -> str:
    valor = os.environ.get(nombre)
    if not valor:
        sys.exit(f"Falta {nombre}. Cópiala en .env (ver .env.example) o usa el proveedor \"local\", que no necesita claves.")
    return valor


def version_hyperframes() -> str:
    """La versión de HyperFrames fijada en package.json, para que todo use la misma."""
    pkg = json.loads((RAIZ / "package.json").read_text())
    m = re.search(r"hyperframes@([\w.\-]+)", pkg["scripts"]["render"])
    return m.group(1) if m else "latest"


def npx_hyperframes(*args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["npx", "--yes", f"hyperframes@{version_hyperframes()}", *args], **kw)


# ---------------------------------------------------------------- guion

def guion() -> dict:
    ruta = RAIZ / "guion.json"
    try:
        g = json.loads(ruta.read_text())
    except FileNotFoundError:
        sys.exit("No existe guion.json en la raíz del repositorio")
    except json.JSONDecodeError as e:
        sys.exit(f"guion.json no es JSON válido (línea {e.lineno}, columna {e.colno}): {e.msg}. "
                 "Ojo: JSON no admite comentarios ni comas al final.")
    voces, lineas = g.get("voces") or {}, g.get("lineas") or []
    if not voces:
        sys.exit("guion.json: falta \"voces\" (al menos una)")
    if not lineas:
        sys.exit("guion.json: falta \"lineas\" (al menos una)")
    for k, v in voces.items():
        if "proveedor" not in v:
            sys.exit(f"guion.json: a la voz \"{k}\" le falta \"proveedor\" (elevenlabs, openai, openai-realtime o local)")
        if v["proveedor"] == "elevenlabs" and not v.get("voice_id"):
            sys.exit(f"guion.json: a la voz \"{k}\" (elevenlabs) le falta \"voice_id\" (búscalo con python3 scripts/listar.py voces)")
    ids = []
    for i, l in enumerate(lineas):
        for campo in ("id", "voz", "texto"):
            if not l.get(campo):
                sys.exit(f"guion.json: a la línea {i + 1} le falta \"{campo}\"")
        if not re.fullmatch(r"[A-Za-z][\w-]*", l["id"]):
            sys.exit(f"guion.json: el id \"{l['id']}\" debe empezar con una letra y no tener espacios")
        if l["voz"] not in voces:
            sys.exit(f"guion.json: la línea {l['id']} usa la voz \"{l['voz']}\", que no está en \"voces\"")
        ids.append(l["id"])
    if len(ids) != len(set(ids)):
        sys.exit("guion.json: hay ids de línea repetidos")
    return g


# ---------------------------------------------------------------- HTTP

def http(url: str, *, cuerpo: dict | None = None, headers: dict | None = None, timeout: int = 180) -> bytes:
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    h = dict(headers or {})
    if datos is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=datos, headers=h)
    return _enviar(req, url, timeout)


def _enviar(req: urllib.request.Request, url: str, timeout: int = 180) -> bytes:
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and intento < 3:
                time.sleep(3 * (intento + 1))
                continue
            sys.exit(f"HTTP {e.code} en {url.split('?')[0]}: {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError) as e:
            if intento < 3:
                time.sleep(3 * (intento + 1))
                continue
            sys.exit(f"No pude conectar con {url.split('?')[0]}: {e}. ¿Hay internet? Sin conexión, usa el proveedor \"local\".")
    raise RuntimeError("inalcanzable")


def multipart(url: str, campos: list[tuple[str, str]], archivo: Path, headers: dict) -> bytes:
    limite = "----lowpolykit7d2b"
    partes = [f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in campos]
    partes.append(
        f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="{archivo.name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode() + archivo.read_bytes() + b"\r\n"
    )
    partes.append(f"--{limite}--\r\n".encode())
    req = urllib.request.Request(url, data=b"".join(partes), headers={**headers, "Content-Type": f"multipart/form-data; boundary={limite}"})
    return _enviar(req, url)


# ---------------------------------------------------------------- audio

def duracion(audio: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def a_mp3(origen: Path, destino: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(origen), "-ar", "44100", "-b:a", "160k", str(destino)], check=True)


def recortar_silencios(origen: Path, destino: Path) -> None:
    """Quita el silencio del principio y del final (no el de adentro)."""
    borde = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(origen), "-af", f"{borde},areverse,{borde},areverse", "-b:a", "160k", str(destino)],
        check=True,
    )


# ---------------------------------------------------------------- transcripción y control

def transcribir(audio: Path, idioma: str = "es") -> list[dict]:
    """Palabras oídas con tiempos: [{text, start, end}].

    Con OPENAI_API_KEY usa whisper-1 (el modelo de OpenAI que devuelve tiempos por palabra).
    Sin clave, usa la transcripción local de HyperFrames (whisper.cpp; la primera vez descarga el modelo).
    """
    if os.environ.get("OPENAI_API_KEY"):
        campos = [("model", "whisper-1"), ("language", idioma), ("response_format", "verbose_json"), ("timestamp_granularities[]", "word")]
        datos = json.loads(multipart("https://api.openai.com/v1/audio/transcriptions", campos, audio, {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}))
        return [{"text": w["word"], "start": float(w["start"]), "end": float(w["end"])} for w in datos.get("words", [])]
    aviso_primera_vez("transcripción local (whisper.cpp)")
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / audio.name
        shutil.copy(audio, copia)
        r = npx_hyperframes("transcribe", str(copia), "--language", idioma, "--model", "small", "--json", "-d", tmp, capture_output=True, text=True)
        try:
            info = json.loads(r.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            sys.exit(f"La transcripción local falló:\n{r.stderr[-800:]}")
        if not info.get("ok"):
            sys.exit(f"La transcripción local falló: {info.get('error')}")
        palabras = json.loads(Path(info["transcriptPath"]).read_text())
    return [{"text": w["text"], "start": float(w["start"]), "end": float(w["end"])} for w in palabras]


_avisados: set[str] = set()


def aviso_primera_vez(que: str) -> None:
    if que not in _avisados:
        _avisados.add(que)
        print(f"  ({que}: la primera vez instala el motor y descarga el modelo; puede tardar unos minutos)", flush=True)


def _plano(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if c.isalnum() and unicodedata.category(c) != "Mn")


def normalizar(s: str) -> list[str]:
    return [p for p in (_plano(x) for x in re.split(r"[\s\-–—/]+", s)) if p]


def wer(referencia: str, hipotesis: str) -> float:
    r, h = normalizar(referencia), normalizar(hipotesis)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev = cur
    return d[len(h)] / max(1, len(r))


def alinear(texto: str, oidas: list[dict], total: float | None = None) -> list[dict]:
    """Da a cada palabra del guion (con su ortografía) el tiempo de lo que se oyó.

    Alinea carácter por carácter (sin tildes, mayúsculas ni signos). Las palabras del guion que no
    aparecen en el audio (por ejemplo "3D" leído como "tres de") toman el hueco entre sus vecinas.
    """
    guion = texto.split()
    if not guion:
        return []
    # caracteres oídos con su tiempo (interpolado dentro de cada palabra)
    oc, ot = [], []
    for w in oidas:
        p = _plano(w["text"])
        for i, c in enumerate(p):
            oc.append(c)
            ot.append((w["start"] + (w["end"] - w["start"]) * i / max(1, len(p)), w["start"] + (w["end"] - w["start"]) * (i + 1) / max(1, len(p))))
    gc, dueno = [], []
    for k, g in enumerate(guion):
        for c in _plano(g):
            gc.append(c)
            dueno.append(k)
    t_ini: list[float | None] = [None] * len(guion)
    t_fin: list[float | None] = [None] * len(guion)
    emparejados = [0] * len(guion)
    sm = difflib.SequenceMatcher(None, "".join(gc), "".join(oc), autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for i in range(n):
            k = dueno[a + i]
            s, e = ot[b + i]
            emparejados[k] += 1
            t_ini[k] = s if t_ini[k] is None else min(t_ini[k], s)
            t_fin[k] = e if t_fin[k] is None else max(t_fin[k], e)
    # una palabra que casi no aparece en lo oído ("3D" dicho "tres D", "USD" dicho "dólares")
    # no se ancla a una letra suelta: queda sin tiempo y toma el hueco entre sus vecinas
    for k, g in enumerate(guion):
        if emparejados[k] < 0.6 * len(_plano(g)):
            t_ini[k] = t_fin[k] = None
    # rellena las palabras sin coincidencia repartiendo el hueco entre vecinas
    fin_audio = total if total is not None else (oidas[-1]["end"] if oidas else 0.0)
    k = 0
    while k < len(guion):
        if t_ini[k] is not None:
            k += 1
            continue
        j = k
        while j < len(guion) and t_ini[j] is None:
            j += 1
        izq = t_fin[k - 1] if k > 0 else (oidas[0]["start"] if oidas else 0.0)
        der = t_ini[j] if j < len(guion) else fin_audio
        paso = max(0.0, (der - izq)) / (j - k)
        for m in range(k, j):
            t_ini[m] = izq + paso * (m - k)
            t_fin[m] = izq + paso * (m - k + 1)
        k = j
    res = []
    for g, s, e in zip(guion, t_ini, t_fin):
        res.append({"text": g, "start": round(float(s), 3), "end": round(float(max(e, s)), 3)})
    return res
