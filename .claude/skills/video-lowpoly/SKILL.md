---
name: video-lowpoly
description: Hacer videos 3D low-poly narrados con IA (Three.js + HyperFrames) a partir de un guion, con voces de ElevenLabs, OpenAI o un modelo local, rótulos sincronizados por palabra y subtítulos. Usar cuando pidan un video o animación low-poly, un explicador o intro con personajes 3D y voz, cambiar la escena, los personajes, la cámara o los rótulos, regenerar voces o renderizar y entregar el video en este repositorio.
---

# Video low-poly narrado

Todo pasa en este repositorio:
- `guion.json`: el guion;
- `compositions/mundo.html`: la escena 3D;
- `compositions/hud.html`: los rótulos;
- `assets/lib/lowpoly.js`: los bloques 3D (global `LowPoly`);
- `scripts/`: voces, tiempos y entrega;
- `plantilla/`: la escena declarativa.

Antes de tocar HTML, lee también la skill `/hyperframes` (contrato de render). Si no está instalada, pídele a la persona que corra `npx hyperframes skills`.

## Dos caminos

**A. Plantilla declarativa (recomendado para un video nuevo).** Con `python3 scripts/nuevo.py --si`, la escena y los rótulos salen de `guion.json`: `plano`, `rotulo`, `pantalla` y `cierre` en cada línea. No hace falta tocar JavaScript y funciona con cualquier guion. Formato: [references/guion.md](references/guion.md).

**B. Escena a medida.** Edita `compositions/mundo.html` y `hud.html` en JavaScript, como el ejemplo que trae el repo: objetos que aparecen en una palabra, pedestales, etiquetas ancladas al 3D, cortes de cámara. API y recetas: [references/escena-3d.md](references/escena-3d.md). El ejemplo tiene anclas a sus propias palabras (`e1`…`e5`): con otro guion, reemplázalas todas o empieza por el camino A.

Se pueden combinar: empieza con la plantilla y agrega a mano lo que haga falta en `compositions/`.

## El flujo, en orden

1. **Guion** → `guion.json` ([references/guion.md](references/guion.md)).
2. **Voces** → `python3 scripts/voces.py`. Escribe `assets/vo/<id>.mp3` y `<id>.words.json`, con hasta 3 tomas por línea y control de WER. Proveedores: [references/voces.md](references/voces.md). Con ElevenLabs v4, carga también la skill `eleven-v4-prompting`.
3. **Tiempos** → `python3 scripts/tiempos.py`. Escribe `assets/vo/tiempos.js` (`window.TIEMPOS`) y reescribe los `<audio>` y las duraciones de `index.html`. Imprime cada palabra con su segundo absoluto.
4. **Escena y rótulos** → camino A (campos del guion) o camino B (JS). **Ancla todo a palabras** (`LowPoly.palabra("e3", "cámara")` o `"en": "cámara"`); nunca escribas segundos fijos.
5. **Revisar** → `npm run check` tiene que dar 0 errores. Después corre `npm run snapshot -- --at <segundos>` en cada momento que cambiaste y **abre los PNG** ([references/verificacion-y-entrega.md](references/verificacion-y-entrega.md)).
6. **Entregar** → `python3 scripts/entregar.py [nombre]`: MP4 en `renders/`, audio a −16 LUFS y subtítulos `.vtt` y `.srt`.

Si cambias una voz, repite 2 → 3 → 5 → 6. La escena se resincroniza sola porque sus marcas son palabras.

## Reglas que no se negocian

- **Determinismo.** En las composiciones no van `Math.random()`, `Date.now()` ni `fetch`. Para variación usa `LowPoly.semilla(n)`. Todo es función del tiempo `t`.
- **No edites lo generado**: `assets/vo/tiempos.js`, `tiempos.json`, el bloque `<!-- voces:inicio -->…<!-- voces:fin -->` de `index.html` y los `data-duration` del video. Los escribe `tiempos.py`.
- **El texto del guion manda.** Para dirigir la voz, cambia solo `tts` (etiquetas y puntuación), nunca las palabras de `texto`: de ahí salen los subtítulos y las marcas.
- **Versión fijada:** usa `npm run check`, `npm run snapshot` y `npm run render`, o `npx hyperframes@0.10.4 …`. Un `npx hyperframes` sin versión baja otra.
- **Rótulos** sobre `.hud-panel` (fondo con ≥ 0.9 de opacidad) y letra de 28 px como mínimo. Las filas que llegan después van con `hud-pendiente` y se encienden con `activa`.
- **Claves de API:** solo en `.env`. Nunca las imprimas ni las subas.
- **Modelos:** usa el más nuevo de cada proveedor. Compruébalo antes de generar con `python3 scripts/listar.py modelos`.
- **Divulgación:** si hay voces sintéticas o clonadas, dilo en pantalla. `LowPoly.avisoVoces()` arma el texto con las voces del guion.

## Pedidos típicos y qué tocar

| Pedido | Dónde |
|---|---|
| «Hazme un video sobre X» | `nuevo.py --si` → guion con `rotulo`/`pantalla`/`cierre` → voces → tiempos → revisar → entregar |
| «Cambia lo que dice la línea 3» | `texto` y `tts` de esa línea → `voces.py --solo e3` → `tiempos.py` → revisar (y anclas si cambió una palabra ancla) |
| «Otra voz u otro proveedor» | `voces` en `guion.json` → `voces.py --forzar` → `tiempos.py` |
| «Agrega un personaje u objeto» | `compositions/mundo.html`: créalo con `LowPoly.persona`, `LowPoly.agente`… y anímalo en `renderAt(t)` |
| «Mueve la cámara cuando dice Y» | A: `plano` de esa línea. B: una clave con `P("eN", "Y")` en `camaraPorClaves` |
| «Que aparezca un rótulo en Z» | A: `rotulo` con `"en"`. B: un grupo en `hud.html` con `entra`/`activa`/`sale` |
| «Vertical 1080×1920» | «Formato vertical» en [references/escena-3d.md](references/escena-3d.md) |

## Entrega a la persona

Di qué hiciste, dónde está el MP4 y qué conviene mirar o escuchar. Aclara que el audio fue **medido** (WER, LUFS) y **no escuchado**, y nombra las líneas con WER alto o con avisos.
