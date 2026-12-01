# Voces: proveedores, tomas y tiempos

`scripts/voces.py` lee `guion.json`, genera cada línea con el proveedor de su voz y guarda `assets/vo/<id>.mp3` y `assets/vo/<id>.words.json` (`[{text, start, end}]`, segundos desde el inicio de la línea, con la ortografía de `texto`).

```bash
python3 scripts/voces.py                  # solo las líneas sin audio
python3 scripts/voces.py --solo e2,e4     # rehace esas
python3 scripts/voces.py --forzar         # rehace todas
python3 scripts/voces.py --tomas 1 --sin-control   # rápido, sin transcribir
python3 scripts/listar.py modelos         # modelos disponibles hoy
python3 scripts/listar.py voces español   # voces de tu cuenta de ElevenLabs
python3 scripts/listar.py voces-locales   # voces de Kokoro
```

## Proveedores

| `proveedor` | Modelo por defecto | Clave | Tiempos por palabra | Dirección | Notas |
|---|---|---|---|---|---|
| `elevenlabs` | `eleven_v4` | `ELEVENLABS_API_KEY` | de la API (por carácter) | etiquetas `[…]`, puntuación, MAYÚSCULAS | La mejor calidad y clones de voz. Ver la skill `eleven-v4-prompting`. |
| `openai` | `gpt-4o-mini-tts` | `OPENAI_API_KEY` | transcripción whisper-1 | `instrucciones` en lenguaje natural, `velocidad` | Barato y simple. |
| `openai-realtime` | `gpt-realtime-2.1` | `OPENAI_API_KEY` | transcripción whisper-1 | `instrucciones` | El modelo de voz más nuevo de OpenAI. Va por WebSocket y necesita `websockets` en `.venv`: `voces.py` se relanza solo con `.venv/bin/python`. |
| `local` | Kokoro-82M (`ef_dora`) | ninguna | transcripción local (whisper.cpp) | `velocidad` | Gratis y sin conexión después de la primera descarga. Necesita `kokoro-onnx` y `soundfile` en un `.venv` con **Python 3.10 o más nuevo**. |

Campos de cada voz en `guion.json`:

- `elevenlabs`: `voice_id`, `modelo`, `stability` (0.5), `similarity_boost` (0.75). En v3/v4 no hay `speed` ni `style`: el ritmo se dirige con etiquetas y puntuación.
- `openai`: `voz` (p. ej. `marin`, `cedar`, `coral`), `modelo`, `instrucciones`, `velocidad`.
- `openai-realtime`: `voz`, `modelo`, `instrucciones`.
- `local`: `voz` (en español: `ef_dora`, femenina; `em_alex` y `em_santa`, masculinas), `velocidad` e `idioma` (opcional). Si no pones `idioma`, HyperFrames lo deduce del prefijo de la voz (`ef_`/`em_` → español, `af_`/`am_` → inglés). Valores válidos: `en-us`, `en-gb`, `es`, `fr-fr`, `hi`, `it`, `pt-br`, `ja`, `zh`.

El ejemplo usa dos voces prediseñadas de ElevenLabs, probadas en español con v4: Sarah `EXAVITQu4vr4xnSDxMaL` (narración) y River `SAz9YHcvj6GT2YYXdXww` (neutra, para un agente). Hay otras en `python3 scripts/listar.py voces`; prueba cualquier voz nueva con una sola línea (`--solo e1 --tomas 1`) antes de generar todo. Para tu propia voz, crea un clon en ElevenLabs y usa su `voice_id`. Clona solo voces con permiso de su dueño.

**Modelos:** usa siempre el más nuevo de cada proveedor. Los nombres de esta tabla eran los vigentes al publicar el kit. Antes de generar, comprueba con `python3 scripts/listar.py modelos` y cambia `modelo` si apareció uno nuevo.

## Control de tomas (WER)

Cada toma se transcribe y se compara con `texto`. El WER (proporción de palabras distintas) sube cuando el motor lee una etiqueta en voz alta, cambia o se come palabras, o se corta. El script genera hasta `--tomas` (3) y se queda con la primera que no supere `--umbral` (0.12). Si ninguna pasa, usa la de menor WER y avisa: **escucha esa línea**.

- La transcripción usa whisper-1 si hay `OPENAI_API_KEY`; si no, la local de HyperFrames (la primera vez instala el motor y baja el modelo: unos 2 minutos).
- Nombres propios, siglas y cifras suben el WER aunque el audio esté bien (Whisper escribe «2025» donde el guion dice «dos mil veinticinco»). Para esa línea pon `"umbral": 0.25`.
- Las tomas quedan en `assets/vo/tomas/` (ignorado por git) para comparar a oído.

## Cómo se obtienen los tiempos

- **ElevenLabs** devuelve el tiempo de cada carácter (`/with-timestamps`). El script descarta lo que está entre `[` y `]` (las etiquetas no se dicen).
- **Los demás** se transcriben con tiempos por palabra.
- En todos los casos, las palabras oídas se **alinean carácter por carácter** con las de `texto`, así no importa que el motor parta «low-poly» en dos o lea «3D» como «tres D». Las palabras sin coincidencia toman el hueco entre sus vecinas.

## Costos y límites (orientativos)

- Un video de 40 s son unos 600 caracteres: pocos créditos de ElevenLabs y centavos en OpenAI. Las tomas extra multiplican el costo.
- El proveedor `local` no cuesta nada. La calidad es menor y en español hay tres voces (`ef_dora`, `em_alex`, `em_santa`).
- Si una API responde 429 o 5xx, el script reintenta 3 veces con espera.
