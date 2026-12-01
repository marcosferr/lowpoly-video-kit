"""Arma la línea de tiempo a partir de las voces generadas.

Uso:
    python3 scripts/tiempos.py                 # escribe assets/vo/tiempos.{json,js} y actualiza index.html
    python3 scripts/tiempos.py --solo-mostrar  # solo imprime la tabla, no escribe nada

Qué hace:
1. Pone las líneas una detrás de otra: inicio de la primera = "inicio" de guion.json (0.6 s por defecto);
   entre una línea y la siguiente, "pausa" segundos (o "pausa_despues" de esa línea).
2. Escribe assets/vo/tiempos.json y assets/vo/tiempos.js (window.TIEMPOS) con el inicio, el fin y las
   palabras de cada línea en tiempo ABSOLUTO del video. La escena y los rótulos se anclan a esas palabras
   con LowPoly.palabra("e3", "cámara"), así que si regeneras una voz no hay que mover marcas a mano.
3. Reescribe en index.html el bloque entre <!-- voces:inicio --> y <!-- voces:fin --> (un <audio> por línea)
   y el data-duration del video (= fin de la última línea + "cola") y de las sub-composiciones que duraban
   todo el video. Las que duran menos (un bloque agregado con `hyperframes add`) no se tocan.

También copia a tiempos.js lo que la plantilla declarativa necesita: título, voces (para el aviso de IA),
y de cada línea "plano", "rotulo" y "pantalla", más el "cierre" del guion.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402
from comun import RAIZ, VO  # noqa: E402


def calcular(g: dict) -> dict:
    t = float(g.get("inicio", 0.6))
    pausa = float(g.get("pausa", 0.6))
    lineas = {}
    for linea in g["lineas"]:
        k = linea["id"]
        audio = VO / f"{k}.mp3"
        if not audio.exists():
            sys.exit(f"Falta {audio.relative_to(RAIZ)}: corre primero python3 scripts/voces.py")
        dur = comun.duracion(audio)
        tiempos_palabras = VO / f"{k}.words.json"
        if not tiempos_palabras.exists():
            sys.exit(f"Falta {tiempos_palabras.relative_to(RAIZ)}: rehaz esa voz con python3 scripts/voces.py --solo {k}")
        palabras = json.loads(tiempos_palabras.read_text())
        if "inicio" in linea:  # inicio fijo opcional (segundos absolutos)
            t = float(linea["inicio"])
        lineas[k] = {
            "voz": linea["voz"],
            "inicio": round(t, 3),
            "duracion": round(dur, 3),
            "fin": round(t + dur, 3),
            "palabras": [{"text": w["text"], "start": round(t + w["start"], 3), "end": round(t + w["end"], 3)} for w in palabras],
        }
        for campo in ("plano", "rotulo", "pantalla"):  # para la plantilla declarativa
            if campo in linea:
                lineas[k][campo] = linea[campo]
        t += dur + float(linea.get("pausa_despues", pausa))
    ultima = list(lineas.values())[-1]
    total = round(ultima["fin"] + float(g.get("cola", 2.5)), 2)
    voces = {k: {c: v[c] for c in ("nombre", "proveedor", "modelo", "voz", "etiqueta") if c in v} for k, v in g["voces"].items()}
    res = {"duracion": total, "titulo": g.get("titulo", ""), "principal": next(iter(g["voces"])), "voces": voces, "lineas": lineas}
    if "cierre" in g:
        res["cierre"] = g["cierre"]
    return res


def actualizar_index(tiempos: dict, g: dict) -> None:
    index = RAIZ / "index.html"
    html = index.read_text()
    pistas = {voz: 10 + i for i, voz in enumerate(g["voces"])}  # una pista de Studio por voz
    filas = []
    for k, l in tiempos["lineas"].items():
        filas.append(
            f'      <audio id="vo-{k}" class="clip" src="assets/vo/{k}.mp3" data-start="{l["inicio"]}" '
            f'data-duration="{l["duracion"]}" data-volume="1" data-track-index="{pistas[l["voz"]]}"></audio>'
        )
    bloque = "<!-- voces:inicio -->\n" + "\n".join(filas) + "\n      <!-- voces:fin -->"
    nuevo, n = re.subn(r"<!-- voces:inicio -->.*?<!-- voces:fin -->", bloque, html, flags=re.S)
    if n != 1:
        sys.exit("index.html: no encuentro el bloque <!-- voces:inicio --> … <!-- voces:fin -->")
    total = tiempos["duracion"]
    raiz = re.search(r'<div\s+id="root"[^>]*?data-duration="([\d.]+)"', nuevo, flags=re.S)
    if not raiz:
        sys.exit('index.html: no encuentro data-duration en <div id="root">')
    vieja = raiz.group(1)
    nuevo = nuevo[: raiz.start(1)] + str(total) + nuevo[raiz.end(1):]

    # sub-composiciones que duraban lo mismo que el video (escena, rótulos): pasan a la duración nueva
    def ajustar(m: re.Match) -> str:
        return m.group(1) + (str(total) if m.group(2) == vieja else m.group(2)) + m.group(3)

    nuevo = re.sub(r'(<div[^>]*?data-composition-src="[^"]+"[^>]*?data-duration=")([\d.]+)(")', ajustar, nuevo, flags=re.S)
    index.write_text(nuevo)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--solo-mostrar", action="store_true", help="imprime la tabla sin escribir archivos")
    a = p.parse_args()
    g = comun.guion()
    tiempos = calcular(g)
    for k, l in tiempos["lineas"].items():
        print(f"{k:<6} {l['voz']:<10} {l['inicio']:6.2f} → {l['fin']:6.2f} s")
        print("       " + "  ".join(f"{w['text']}@{w['start']:.2f}" for w in l["palabras"]))
    print(f"duración total: {tiempos['duracion']:.2f} s")
    if a.solo_mostrar:
        return
    (VO / "tiempos.json").write_text(json.dumps(tiempos, ensure_ascii=False, indent=1))
    (VO / "tiempos.js").write_text(
        "// Generado por scripts/tiempos.py: no lo edites a mano.\n"
        "window.TIEMPOS = " + json.dumps(tiempos, ensure_ascii=False) + ";\n"
    )
    actualizar_index(tiempos, g)
    print("escrito: assets/vo/tiempos.json, assets/vo/tiempos.js e index.html")


if __name__ == "__main__":
    main()
