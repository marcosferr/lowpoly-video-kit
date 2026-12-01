# Instrucciones para agentes de IA

Este repositorio produce **videos 3D low-poly narrados**: una escena Three.js y rótulos HTML que [HyperFrames](https://hyperframes.heygen.com) renderiza a MP4 fotograma a fotograma, con voces generadas por IA y la animación anclada a las palabras de la narración.

## Lee primero

1. `.claude/skills/video-lowpoly/SKILL.md`: el flujo completo y las reglas. Sus referencias:
   - `references/guion.md`: cómo escribir `guion.json`;
   - `references/voces.md`: proveedores de voz, tomas y tiempos;
   - `references/escena-3d.md`: la API de `LowPoly`, el mapa de la sala y recetas;
   - `references/verificacion-y-entrega.md`: el chequeo, los fotogramas y el render.
2. `.claude/skills/eleven-v4-prompting/SKILL.md`: solo si usas ElevenLabs.
3. La skill `hyperframes` (contrato de render). No viene en este repo: se instala con `npx hyperframes skills`. Si falta, pídele a la persona que la instale; no la instales por tu cuenta.

En Claude Code, las skills de `.claude/skills/` se cargan solas. En otros agentes, lee los archivos.

## Un video nuevo

`python3 scripts/nuevo.py --si` reemplaza el ejemplo por la **plantilla declarativa**: la escena, los rótulos, la terminal y el cierre salen de los campos `plano`, `rotulo`, `pantalla` y `cierre` de `guion.json` (ver `references/guion.md`), sin tocar JavaScript. Para efectos a medida, edita `compositions/` (ver `references/escena-3d.md`). El ejemplo que trae el repo está anclado a sus propias palabras: con otro guion, sus anclas fallan a propósito.

## El flujo

```bash
python3 scripts/voces.py          # 1. voz de cada línea de guion.json → assets/vo/
python3 scripts/tiempos.py        # 2. línea de tiempo → assets/vo/tiempos.js + index.html
npm run check                     # 3. tiene que dar 0 errores
npm run snapshot -- --at 2,9,18,27,35   # 4. mira los PNG antes de seguir
python3 scripts/entregar.py       # 5. renders/<nombre>.mp4 + .vtt + .srt
```

## Qué se edita y qué no

| Archivo | |
|---|---|
| `guion.json` | se edita: líneas, voces, pausas |
| `compositions/mundo.html` | se edita: escena 3D, cámara, terminal del monitor |
| `compositions/hud.html` | se edita: rótulos |
| `assets/lib/lowpoly.js` | se extiende con bloques nuevos; mantén las firmas existentes |
| `plantilla/` | la plantilla declarativa que copia `nuevo.py` |
| `scripts/*.py` | librería estándar de Python más ffmpeg (los proveedores `local` y `openai-realtime` usan paquetes opcionales en `.venv`) |
| `assets/vo/*.mp3`, `*.words.json` | **generados** por `voces.py` |
| `assets/vo/tiempos.js`, `tiempos.json` | **generados** por `tiempos.py` |
| bloque `<!-- voces:inicio -->…<!-- voces:fin -->` y `data-duration` en `index.html` | **generados** por `tiempos.py` |
| `.env` | claves; nunca las leas en voz alta, las imprimas ni las subas |

## Reglas

- **Ancla los tiempos a palabras**: `LowPoly.palabra("e3", "cámara")`, nunca segundos fijos. Así, si cambia una voz, la escena se reacomoda sola.
- **Determinismo**: nada de `Math.random()`, `Date.now()` ni `fetch` en las composiciones. `renderAt(t)` depende solo de `t`.
- **No cambies las palabras de `texto`** para dirigir la voz: usa el campo `tts`.
- **Modelos**: usa el más nuevo de cada proveedor; compruébalo con `python3 scripts/listar.py modelos`.
- **Rótulos** dentro de `.hud-panel`, con letra de 28 px como mínimo; las filas que llegan después van con `hud-pendiente` y `activa`.
- **Verifica mirando**: un `check` aprobado no muestra cómo se ve. Abre los fotogramas.
- **Sé honesto con el audio**: dilo si lo mediste (WER, LUFS) pero no lo escuchaste.
- **Divulga** las voces sintéticas o clonadas en pantalla.

## Reglas de HyperFrames que aplican aquí

1. Todo elemento con tiempo lleva `data-start` y una duración; los visibles, `class="clip"`. Excepción: los contenedores de sub-composición (`#mundo`, `#hud` en `index.html`) no la llevan, y está bien así.
2. Cada composición registra un único timeline de GSAP **pausado** en `window.__timelines["<id>"]`.
3. El audio va en `<audio>` aparte; lo escribe `tiempos.py`.
4. Las sub-composiciones se cargan con `data-composition-src`.
5. Usa la versión fijada: `npm run check`, `npm run snapshot`, `npm run render` o `npx hyperframes@0.10.4 …`.
6. Documentación: `npx hyperframes@0.10.4 docs <tema>` y https://hyperframes.heygen.com/llms.txt (no adivines URLs).

## Requisitos

Node ≥ 22.19 (HyperFrames 0.10.4, fijado en `package.json`), Python ≥ 3.9 (≥ 3.10 para la voz local), ffmpeg y ffprobe, Chrome (`npx hyperframes@0.10.4 doctor` dice si falta) e internet para el render (GSAP se carga desde un CDN). Las claves van en `.env` (ver `.env.example`). El proveedor `local` no necesita claves: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
