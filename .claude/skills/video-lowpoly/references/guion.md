# Escribir el guion (`guion.json`)

## Formato mínimo

```json
{
  "nombre": "mi-video",
  "titulo": "Para qué sirve el video",
  "idioma": "es",
  "inicio": 0.6,
  "pausa": 0.6,
  "cola": 3.0,
  "voces": {
    "narrador": { "proveedor": "elevenlabs", "voice_id": "EXAVITQu4vr4xnSDxMaL", "modelo": "eleven_v4" },
    "agente": { "proveedor": "elevenlabs", "voice_id": "SAz9YHcvj6GT2YYXdXww", "modelo": "eleven_v4", "etiqueta": "Agente" }
  },
  "lineas": [
    {
      "id": "e1",
      "voz": "narrador",
      "texto": "Lo que se dice, con su ortografía normal.",
      "tts": "[Warm, measured narration] Lo que se dice, con su ortografía normal."
    }
  ]
}
```

JSON no admite comentarios ni comas al final. Si te equivocas, los scripts dicen en qué línea y columna.

| Campo | Para qué |
|---|---|
| `nombre` | nombre de los archivos en `renders/` |
| `titulo` | encabezado de la terminal en la plantilla |
| `idioma` | idioma de la transcripción y de los subtítulos (`es`, `en`, `pt`…) |
| `inicio` | segundo en que empieza la primera línea (0.6 por defecto) |
| `pausa` | silencio entre líneas (0.6 por defecto) |
| `cola` | segundos después de la última línea, para el cierre (2.5 por defecto) |
| `voces` | una entrada por personaje; la **primera** es la principal (va sin etiqueta en los subtítulos) |
| `voces.*.etiqueta` | cómo aparece esa voz en los subtítulos (`<v Agente>`) |
| `voces.*.nombre` | nombre para el aviso de voces sintéticas del cierre |
| `lineas[].id` | corto y empieza con letra (`e1`, `intro`). Es el nombre del mp3 y lo que usas en `LowPoly.palabra("e1", …)` |
| `lineas[].texto` | lo que se dice. De acá salen los subtítulos y las palabras ancla |
| `lineas[].tts` | opcional: lo que recibe el motor de voz. Mismas palabras que `texto` más puntuación y, solo para ElevenLabs v3/v4, etiquetas `[…]`. Si tiene etiquetas y el proveedor no es ElevenLabs, se usa `texto` |
| `lineas[].pausa_despues` | opcional: silencio después de esta línea |
| `lineas[].inicio` | opcional: segundo absoluto fijo en que empieza |
| `lineas[].umbral` | opcional: WER máximo aceptado para esta línea (0.12 por defecto) |

Números y siglas, escritos como se dicen en `tts`: «3D» → «tres D», «3-2-1» → «tres, dos, uno», «USD 3.000» → «tres mil dólares». En esas líneas, sube el `umbral` (la transcripción escribe dígitos donde el guion dice palabras, o al revés).

## Campos de la plantilla declarativa

Con `python3 scripts/nuevo.py --si`, la escena y los rótulos se arman solos a partir de estos campos, sin tocar JavaScript. Mira `plantilla/guion.json` completo.

```json
{
  "id": "e2",
  "voz": "narradora",
  "texto": "El disco externo te salva si falla la computadora. La copia en la nube, si hay un robo o un incendio.",
  "plano": "pantalla",
  "rotulo": {
    "kicker": "Por qué dos lugares",
    "titulo": "Cada copia cubre un riesgo",
    "lado": "derecha",
    "filas": [
      { "texto": "`disco externo` → falla del equipo", "en": "disco" },
      { "texto": "`nube` → robo o incendio", "en": "nube" }
    ]
  },
  "pantalla": [
    "$ ls /Volumes/disco/fotos | wc -l",
    { "texto": "✓ sin diferencias", "en": "robo" }
  ]
}
```

- **`plano`**: pose de cámara para la línea: `ancho`, `pantalla`, `medio`, `agente`, `lateral` o `frente`. Si falta, se elige sola: la primera línea va en `ancho`, las del agente en `agente`, la última en `frente` (si hay cierre) y el resto rota entre `pantalla`, `medio` y `lateral`.
- **`rotulo`**: un panel mientras suena la línea. `lado`: `izquierda`, `derecha` o `abajo`; si falta, alterna entre izquierda y derecha, y las líneas del agente van abajo. `en` (opcional): cuándo entra el panel.
- **`filas`** de un rótulo o del cierre: texto suelto (aparece con el panel) o `{ "texto", "en" }`: se ve atenuada y se enciende cuando se dice esa palabra.
- **`pantalla`**: líneas de la terminal del monitor, con el mismo formato. Unas 12 líneas de unos 50 caracteres como máximo. Colores: `$` comando, `#` comentario, `✓` éxito, `✗` alerta.
- **`en`**: una palabra de la línea (sin importar tildes ni mayúsculas; vale el comienzo), un número (segundos desde que empieza la línea) o nada (el inicio de la línea).
- Entre `comillas invertidas` va el texto que sale como código.

Arriba del todo, opcional:

```json
"cierre": {
  "kicker": "Antes de irte",
  "titulo": "Prueba restaurar un archivo hoy",
  "filas": [{ "texto": "1. Elige un archivo cualquiera", "en": "probaste" }],
  "pie": "opcional: si falta, se arma el aviso de voces sintéticas con las voces del guion"
}
```

El cierre cubre la izquierda desde que empieza la última línea (o desde su `en`, que es una palabra de esa última línea) hasta el final, y la protagonista gira hacia la cámara.

## Largo y ritmo

- De 30 a 90 s en total; de 4 a 7 líneas de 12 a 22 palabras. En español, una voz natural dice entre 2,5 y 3 palabras por segundo.
- Una idea por línea. Si una línea necesita dos rótulos distintos, son dos líneas.
- Termina cada línea en una palabra fuerte: ahí suele caer un cambio de plano.

## Estructura que funciona

Para un explicador:
1. Gancho concreto: un hecho, una escena o una pregunta.
2. Qué es o qué pasa, en una frase.
3. Cómo funciona, en 2 o 3 pasos con nombre. Cada paso es una palabra que la escena puede «agarrar».
4. Cierre con una acción o una pregunta.

Para una misión o un juego de rol (*goal-based scenario*, útil en cursos):
1. Gancho con un caso concreto.
2. El rol de quien mira («tu rol: …»).
3. La misión y sus restricciones: presupuesto, plazo, reglas.
4. El criterio de éxito.
5. Una pregunta guía al final, que se queda en pantalla.

## Escribir para la pantalla

- Pon en el guion las **palabras ancla** que va a usar la escena: «revisar, mirar y renderizar» da tres marcas limpias para tres objetos.
- Los rótulos no repiten la narración: muestran palabras clave, cifras o el comando.
- No inventes datos. Si una cifra no está en la fuente, sácala o márcala como ejemplo.
- Un segundo personaje (un agente, una clienta) le da vida a la escena: dale su propia voz y una o dos líneas.
- Si usas voces sintéticas o clonadas, dilo en pantalla al cierre. La plantilla lo hace sola.

## Después de cambiar el guion

```bash
python3 scripts/voces.py --solo e3   # solo las líneas que cambiaste
python3 scripts/tiempos.py
npm run check
```

Si una palabra ancla ya no está en el texto, `LowPoly.palabra` lanza un error con las palabras que sí tiene la línea, y `npm run check` lo muestra.
