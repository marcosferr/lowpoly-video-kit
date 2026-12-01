# Verificar y entregar

## 1. Chequeo automático

```bash
npm run check
```

Corre lint, errores de JavaScript, layout, movimiento, contraste, ritmo de lectura y audio. Tiene que dar **0 errores**. Revisa los avisos uno por uno: el ejemplo da 0. Los más comunes:

- `contrast_aa_failure`: un texto no tiene un fondo oscuro propio. Ponlo dentro de `.hud-panel`.
- `line_unread`: una línea queda poco tiempo en pantalla. Que entre antes o sume `cola` en `guion.json`.
- `canvas_content_at_edge`: el lienzo 3D ocupa todo el cuadro. Ya está marcado con `data-layout-allow-overflow`; si aparece en otro canvas, márcalo igual.
- Un error de `[lowpoly]`: falta `tiempos.js`, una línea o una palabra ancla. El mensaje dice cuál.

## 2. Mirar fotogramas (no te saltees este paso)

```bash
npm run snapshot -- --at 2,9,12,18,22,27,30,35
```

Guarda PNG y una hoja de contacto (`contact-sheet*.jpg`) en `.hyperframes/artifacts/snapshots/<id>/`. Ábrelos y mira cada escena:

- ¿Se lee la pantalla del monitor? ¿La tapa la cabeza de alguien?
- ¿Algún rótulo tapa a un personaje o a lo que se está nombrando?
- ¿Las etiquetas ancladas están encima de su objeto?
- ¿Hay paneles con huecos vacíos o texto sobre la pared clara?
- ¿El último plano deja ver a los personajes fuera del degradé del cierre?

Elige los segundos con la tabla de `python3 scripts/tiempos.py --solo-mostrar`: mira justo después de cada palabra ancla.

Vista previa interactiva, si la persona quiere mirar: `npx hyperframes@0.10.4 preview --background` (después, `--stop`). Un agente no debe dejar `npm run dev` corriendo en primer plano.

## 3. Render y entrega

```bash
python3 scripts/entregar.py            # usa "nombre" de guion.json
python3 scripts/entregar.py mi-version # otro nombre
```

Hace tres cosas:
1. `npx hyperframes@0.10.4 render --quality delivery` (la versión de `package.json`): H.264 1920×1080 a 30 fps. Un video de 40 s tarda unos segundos con GPU y un poco más sin ella.
2. Normaliza el audio a **−16 LUFS** con pico de **−1,5 dBTP** (loudnorm en dos pasadas, sin recodificar el video).
3. Escribe `renders/<nombre>.<idioma>.vtt` y `.srt`: hasta 8 palabras por subtítulo, cortes en la puntuación, `<v Agente>` para las voces secundarias.

Para comprobar la sonoridad:

```bash
ffmpeg -nostats -i renders/<nombre>.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
```

## 4. Comparar versiones (opcional)

Para comparar voces o proveedores, cambia la voz en `guion.json` y corre `voces.py --forzar`, `tiempos.py` y `entregar.py <otro-nombre>`. Como la escena se ancla a palabras, cada versión queda sincronizada con su propia voz; no hace falta estirar el audio. Las tomas anteriores quedan en `assets/vo/tomas/`, pero se sobrescriben: copia `assets/vo/` a otra carpeta si quieres volver atrás.

## 5. Qué contarle a la persona

- Ruta del MP4 y de los subtítulos, duración y tiempo de render.
- WER de cada línea y las que tuvieron avisos: **el audio se midió, no se escuchó**.
- Los fotogramas revisados y lo que se corrigió.
- Qué conviene mirar o escuchar antes de publicar.
