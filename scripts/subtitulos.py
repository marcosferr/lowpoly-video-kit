"""Subtítulos .vtt y .srt a partir de assets/vo/tiempos.json.

Uso:
    python3 scripts/subtitulos.py [nombre]     # escribe renders/<nombre>.<idioma>.vtt y .srt

Corta cada línea del guion en grupos de hasta 8 palabras o en la puntuación. Las voces que no son
la primera de guion.json se marcan con su "etiqueta" (o su nombre de voz): <v Agente> en VTT, [Agente] en SRT.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402
from comun import RAIZ, VO  # noqa: E402

MAX_PALABRAS = 8


def grupos(tiempos: dict):
    cierra = lambda w: w["text"][-1] in ".,:;?…!"  # noqa: E731
    for k, l in tiempos["lineas"].items():
        actual = []
        ps = l["palabras"]
        for i, w in enumerate(ps):
            actual.append(w)
            # no dejar 1-2 palabras huérfanas: si la frase termina enseguida, se esperan
            resto = next((j - i for j in range(i + 1, len(ps)) if cierra(ps[j])), len(ps) - 1 - i)
            if cierra(w) or (len(actual) >= MAX_PALABRAS and resto > 2):
                yield l["voz"], actual[0]["start"], actual[-1]["end"] + 0.15, " ".join(x["text"] for x in actual)
                actual = []
        if actual:
            yield l["voz"], actual[0]["start"], actual[-1]["end"] + 0.15, " ".join(x["text"] for x in actual)


def ts(s: float, sep: str) -> str:
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", sep)


def escribir(nombre: str) -> tuple[Path, Path]:
    g = comun.guion()
    archivo = VO / "tiempos.json"
    if not archivo.exists():
        sys.exit("Falta assets/vo/tiempos.json: corre python3 scripts/tiempos.py")
    tiempos = json.loads(archivo.read_text())
    principal = next(iter(g["voces"]))
    etiqueta = {k: v.get("etiqueta", k.capitalize()) for k, v in g["voces"].items() if k != principal}
    gs = list(grupos(tiempos))
    gs = [(v, a, min(b, gs[i + 1][1] - 0.02) if i + 1 < len(gs) else b, txt) for i, (v, a, b, txt) in enumerate(gs)]
    vtt, srt = ["WEBVTT", ""], []
    for i, (v, a, b, txt) in enumerate(gs, 1):
        quien = etiqueta.get(v)
        vtt += [f"{ts(a, '.')} --> {ts(b, '.')}", f"<v {quien}>{txt}" if quien else txt, ""]
        srt += [str(i), f"{ts(a, ',')} --> {ts(b, ',')}", f"[{quien}] {txt}" if quien else txt, ""]
    idioma = g.get("idioma", "es")
    (RAIZ / "renders").mkdir(exist_ok=True)
    pv = RAIZ / "renders" / f"{nombre}.{idioma}.vtt"
    ps = RAIZ / "renders" / f"{nombre}.{idioma}.srt"
    pv.write_text("\n".join(vtt), encoding="utf-8")
    ps.write_text("\n".join(srt), encoding="utf-8")
    print(f"{len(gs)} subtítulos → {pv.relative_to(RAIZ)}, {ps.relative_to(RAIZ)}")
    return pv, ps


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nombre", nargs="?", help='nombre de los archivos en renders/ (por defecto, "nombre" de guion.json)')
    escribir(ap.parse_args().nombre or comun.guion().get("nombre", "video"))
