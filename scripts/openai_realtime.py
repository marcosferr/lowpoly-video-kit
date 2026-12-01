"""Voz con el modelo realtime de OpenAI (p. ej. gpt-realtime-2.1) por WebSocket.

Los modelos realtime no tienen endpoint REST de voz: se les pide que lean el texto palabra por palabra.
Lo usa scripts/voces.py con el proveedor "openai-realtime". Necesita `websockets`:

    python3 -m venv .venv && .venv/bin/pip install websockets
    .venv/bin/python scripts/voces.py

También se puede usar solo:
    .venv/bin/python scripts/openai_realtime.py --texto "Hola" --voz marin --salida hola.mp3
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

import websockets

SISTEMA = (
    "Eres una locución profesional. Tu única tarea es leer en voz alta EXACTAMENTE el texto que te da el usuario, "
    "palabra por palabra, sin agregar, quitar, traducir ni comentar nada, y sin saludar. "
)


async def _generar(texto: str, voz: str, instrucciones: str, modelo: str) -> bytes:
    url = f"wss://api.openai.com/v1/realtime?model={modelo}"
    cabeceras = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    pcm = bytearray()
    async with websockets.connect(url, additional_headers=cabeceras, max_size=None) as ws:
        await ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "type": "realtime",
                "output_modalities": ["audio"],
                "instructions": SISTEMA + instrucciones,
                "audio": {"output": {"voice": voz, "format": {"type": "audio/pcm", "rate": 24000}}},
            },
        }))
        await ws.send(json.dumps({
            "type": "conversation.item.create",
            "item": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": texto}]},
        }))
        await ws.send(json.dumps({"type": "response.create"}))
        async for crudo in ws:
            ev = json.loads(crudo)
            t = ev.get("type", "")
            if t in ("response.output_audio.delta", "response.audio.delta"):
                pcm += base64.b64decode(ev["delta"])
            elif t == "error":
                raise RuntimeError(json.dumps(ev.get("error", ev))[:400])
            elif t == "response.done":
                estado = ev.get("response", {}).get("status")
                if estado not in (None, "completed"):
                    raise RuntimeError(f"respuesta {estado}: {json.dumps(ev.get('response', {}).get('status_details'))[:300]}")
                break
    return bytes(pcm)


def a_mp3(texto: str, voz: str, instrucciones: str, modelo: str, salida: Path) -> None:
    pcm = asyncio.run(_generar(texto, voz, instrucciones, modelo))
    if not pcm:
        raise SystemExit("La API realtime no devolvió audio")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0", "-b:a", "160k", str(salida)],
        input=pcm, check=True,
    )


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import comun  # noqa: PLC0415

    ap = argparse.ArgumentParser()
    ap.add_argument("--texto", required=True)
    ap.add_argument("--voz", default="marin")
    ap.add_argument("--instrucciones", default="")
    ap.add_argument("--modelo", default="gpt-realtime-2.1")
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    comun.cargar_env()
    comun.clave("OPENAI_API_KEY")
    a_mp3(a.texto, a.voz, a.instrucciones, a.modelo, Path(a.salida))
    print(a.salida)


if __name__ == "__main__":
    main()
