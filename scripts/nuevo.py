"""Empieza un video nuevo desde la plantilla declarativa.

Uso:
    python3 scripts/nuevo.py          # muestra qué va a reemplazar, sin tocar nada
    python3 scripts/nuevo.py --si     # lo hace

Copia plantilla/guion.json → guion.json, plantilla/mundo.html → compositions/mundo.html y
plantilla/hud.html → compositions/hud.html, y borra las voces y los tiempos del video anterior.

Con la plantilla, la escena y los rótulos se describen en guion.json ("plano", "rotulo", "pantalla",
"cierre"): no hace falta tocar JavaScript. Para volver al ejemplo:
    git checkout -- guion.json compositions assets/vo index.html
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ, VO  # noqa: E402

COPIAS = [
    ("plantilla/guion.json", "guion.json"),
    ("plantilla/mundo.html", "compositions/mundo.html"),
    ("plantilla/hud.html", "compositions/hud.html"),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--si", action="store_true", help="hacerlo (sin esto, solo muestra qué haría)")
    a = ap.parse_args()
    generados = sorted(p for p in VO.glob("*") if p.is_file() and (p.suffix in (".mp3", ".wav") or p.name.endswith(".words.json") or p.stem == "tiempos"))
    print("Se reemplazan:")
    for origen, destino in COPIAS:
        print(f"  {destino}  ←  {origen}")
    print(f"Se borran {len(generados)} archivos generados de assets/vo/ (voces y tiempos del video anterior).")
    if not a.si:
        print("\nNo cambié nada. Para hacerlo: python3 scripts/nuevo.py --si")
        return
    for origen, destino in COPIAS:
        shutil.copy(RAIZ / origen, RAIZ / destino)
    for p in generados:
        p.unlink()
    print("\nListo. Ahora:")
    print("  1. Edita guion.json (texto, voces, plano, rotulo, pantalla, cierre).")
    print("  2. python3 scripts/voces.py")
    print("  3. python3 scripts/tiempos.py")
    print("  4. npm run check  y  npm run snapshot -- --at 2,8,14,20")
    print("  5. python3 scripts/entregar.py")


if __name__ == "__main__":
    main()
