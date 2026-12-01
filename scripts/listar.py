"""Consulta modelos y voces disponibles, para elegir siempre lo más nuevo.

Uso:
    python3 scripts/listar.py modelos              # modelos de voz de ElevenLabs y OpenAI (según tus claves)
    python3 scripts/listar.py voces [texto]        # voces de tu cuenta de ElevenLabs (filtra por texto)
    python3 scripts/listar.py voces-locales        # voces de Kokoro para el proveedor "local"
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402


def modelos() -> None:
    if os.environ.get("ELEVENLABS_API_KEY"):
        datos = json.loads(comun.http("https://api.elevenlabs.io/v1/models", headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}))
        print("ElevenLabs (texto a voz):")
        for m in datos:
            if m.get("can_do_text_to_speech", True):
                print(f"  {m['model_id']:<28} {m.get('name', '')}")
    else:
        print("ElevenLabs: sin ELEVENLABS_API_KEY")
    if os.environ.get("OPENAI_API_KEY"):
        datos = json.loads(comun.http("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}))
        ids = sorted(m["id"] for m in datos["data"] if any(s in m["id"] for s in ("tts", "realtime", "transcribe", "whisper")))
        print("OpenAI (voz y transcripción):")
        for i in ids:
            print(f"  {i}")
    else:
        print("OpenAI: sin OPENAI_API_KEY")


def voces(filtro: str = "") -> None:
    url = "https://api.elevenlabs.io/v2/voices?page_size=100"
    if filtro:
        url += "&search=" + urllib.parse.quote(filtro)
    datos = json.loads(comun.http(url, headers={"xi-api-key": comun.clave("ELEVENLABS_API_KEY")}))
    for v in datos["voices"]:
        lab = v.get("labels") or {}
        print(f"{v['voice_id']}  {v['name'][:48]:<48} {v.get('category', ''):<12} {lab.get('accent', '')} {lab.get('gender', '')}")


def main() -> None:
    comun.cargar_env()
    accion = sys.argv[1] if len(sys.argv) > 1 else "modelos"
    if accion == "modelos":
        modelos()
    elif accion == "voces":
        voces(" ".join(sys.argv[2:]))
    elif accion == "voces-locales":
        comun.npx_hyperframes("tts", "--list")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
