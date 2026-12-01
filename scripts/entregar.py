"""Render final: MP4 + sonoridad normalizada + subtítulos.

Uso:
    python3 scripts/entregar.py [nombre]     # renders/<nombre>.mp4, .vtt y .srt

1. `npx hyperframes@<versión de package.json> render --quality delivery`.
2. Normaliza el audio a -16 LUFS con pico de -1,5 dBTP (loudnorm en dos pasadas; el video no se recodifica).
3. Escribe los subtítulos con scripts/subtitulos.py.
Antes de entregar, corre `npm run check` y mira fotogramas con `npm run snapshot -- --at 2,9,18`.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402
import subtitulos  # noqa: E402
from comun import RAIZ  # noqa: E402


def normalizar(video: Path, lufs: float = -16.0) -> None:
    filtro = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    salida = subprocess.run(["ffmpeg", "-nostats", "-i", str(video), "-af", filtro + ":print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    if '"input_i"' not in salida:
        print("  (el video no tiene audio: no normalizo)")
        return
    g = lambda k: re.search(rf'"{k}" : "([^"]+)"', salida).group(1)  # noqa: E731
    medido = (f"measured_I={g('input_i')}:measured_TP={g('input_tp')}:measured_LRA={g('input_lra')}:"
              f"measured_thresh={g('input_thresh')}:offset={g('target_offset')}:linear=true")
    tmp = video.with_name("tmp-" + video.name)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c:v", "copy", "-af", f"{filtro}:{medido}",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True)
    tmp.replace(video)
    print(f"  audio normalizado a {lufs:g} LUFS (antes {g('input_i')} LUFS)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nombre", nargs="?", help='nombre del archivo en renders/ (por defecto, "nombre" de guion.json)')
    ap.add_argument("--lufs", type=float, default=-16.0, help="sonoridad final (por defecto -16)")
    a = ap.parse_args()
    nombre = a.nombre or comun.guion().get("nombre", "video")
    if not re.fullmatch(r"[\w.-]+", nombre):
        sys.exit(f"nombre inválido: {nombre!r} (usa letras, números, guiones y puntos)")
    if not (RAIZ / "assets" / "vo" / "tiempos.js").exists():
        sys.exit("Falta assets/vo/tiempos.js: corre python3 scripts/voces.py y python3 scripts/tiempos.py")
    (RAIZ / "renders").mkdir(exist_ok=True)
    salida = RAIZ / "renders" / f"{nombre}.mp4"
    comun.npx_hyperframes("render", "--quality", "delivery", "--output", str(salida.relative_to(RAIZ)), cwd=RAIZ, check=True)
    normalizar(salida, a.lufs)
    subtitulos.escribir(nombre)
    print(f"listo: {salida.relative_to(RAIZ)}  ({comun.duracion(salida):.1f} s)")


if __name__ == "__main__":
    main()
