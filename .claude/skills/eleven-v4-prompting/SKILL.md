---
name: eleven-v4-prompting
description: Cómo escribir y dirigir guiones para ElevenLabs Eleven v4 (eleven_v4), también con voces clonadas, cuando el video necesita tiempos por palabra sincronizados. Usar al generar o regenerar narraciones con ElevenLabs, al agregar etiquetas de audio, o cuando una toma suena apurada o plana, o lee una etiqueta en voz alta.
---

# Dirigir Eleven v4

Las reglas sirven en cualquier proyecto. Los nombres de archivo (`scripts/voces.py`, `guion.json` con `texto` y `tts`) son los del kit lowpoly-video-kit.

Fuentes:
- la guía oficial «Prompting Eleven v4» (elevenlabs.io/docs → Text to Speech → Best practices);
- la página del modelo en la documentación;
- la skill oficial `text-to-speech` de `elevenlabs/skills` (MIT): `npx skills add https://github.com/elevenlabs/skills --skill text-to-speech`.

Comprueba que `eleven_v4` sigue siendo el modelo más nuevo con `python3 scripts/listar.py modelos`. Si salió otro, revisa su guía antes de aplicar estas reglas.

## Qué cambia respecto de multilingual v2

- **Ajustes de voz:** solo `stability` y `similarity_boost`. **No hay `speed` ni `style`**, y tampoco SSML (`<break>` no funciona). `scripts/voces.py` ya manda solo esos dos.
- **Ritmo y emoción** se dirigen con **etiquetas entre corchetes**, **puntuación** (… agrega pausa y peso; MAYÚSCULAS, énfasis) y la forma del texto.
- **Acento de los clones:** si el guion está en el idioma de la muestra, v4 conserva el acento. En otro idioma, habla como nativo de ese idioma.
- **Fidelidad del clon:** un clon instantáneo es mucho más fiel que en v2, también en los defectos de la grabación (ruido, plosivas, volumen). La calidad de la muestra importa más.
- **No es determinista:** genera 2–3 tomas y elige una. `voces.py` lo hace solo, con control de WER.

## Reglas para el campo `tts`

1. **No cambies las palabras de `texto`.** Solo agrega etiquetas y ajusta la puntuación. Así los subtítulos y la animación siguen al guion.
2. **Una etiqueta de dirección al principio de cada línea**, que describa *la voz*: `[Warm, measured narration]`, `[Serious, calm, firm voice]`, `[Lower voice, cautionary]`. Evita etiquetas ambiguas que puedan sonar como efecto (`[door]`, `[music]`).
3. **Etiquetas en inglés**, aunque el texto esté en español: es el idioma de la documentación y de los ejemplos.
4. **Pocas etiquetas**: una por cambio de intención, justo antes de las palabras que modifica.
5. **Ritmo sin `speed`:**
   - más lento: `[Clear, deliberate pace]`, `[slowly]` o puntos suspensivos;
   - más rápido: `[brisk]`, `[Practical, brisk]`;
   - pausa: `…`, salto de línea o `[pause]`.
6. **Énfasis**: una palabra en MAYÚSCULAS (`JUSTO`, `NUNCA`), no frases enteras.
7. **Que el tono combine con la voz**: una voz sobria no responde bien a `[giggles]` ni a `[mischievously]`.
8. **Números y siglas escritos como se dicen**: `texto` «USD 3.000», `tts` «tres mil dólares»; `texto` «3D», `tts` «tres D». La alineación por caracteres de `scripts/comun.py` reparte el tiempo de esas palabras entre sus vecinas.

## Tiempos y control de calidad

- `POST /v1/text-to-speech/{voice_id}/with-timestamps` funciona con `eleven_v4`. La alineación **incluye los caracteres de las etiquetas**, con duración casi nula. `scripts/voces.py` descarta lo que va entre `[` y `]` antes de armar las palabras.
- Para saber si el modelo leyó una etiqueta en voz alta, se transcribe la toma y se compara con `texto`: un WER alto (más de 0,12) la descarta.
- Si una toma suena bien pero el WER es alto por nombres propios o cifras, sube el umbral de esa línea: `"umbral": 0.25`.

## Ejemplos

```
[Warm, curious narration] Este video no se filmó: es una escena tres D hecha con código, que se renderiza fotograma a fotograma en el navegador.

[Friendly, precise voice] Yo genero las voces y anoto cuándo empieza cada palabra. Así la cámara y los rótulos llegan JUSTO a tiempo.

[Serious, calm, firm voice] La copia de seguridad corre todas las noches. [Lower voice, cautionary] Pero nadie probó NUNCA restaurarla… hasta hoy.
```
