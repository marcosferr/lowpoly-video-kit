# lowpoly-video-kit

**Videos 3D low-poly narrados con IA, hechos con código.** Escribes un guion. El kit genera las voces, sabe en qué segundo se dice cada palabra y sincroniza con esas palabras la escena 3D (Three.js), los rótulos y la cámara. [HyperFrames](https://hyperframes.heygen.com) lo renderiza a MP4 en segundos. Está pensado para usarlo a mano o pidiéndoselo a un agente de IA (Claude Code, Codex, Cursor…).

*English: a template + AI-agent skills to make narrated low-poly 3D explainer videos (Three.js + HyperFrames) with word-synced animation. Docs are in Spanish.*

![Cuatro momentos del video de ejemplo](docs/img/demo-grilla.jpg)

▶️ **Video de ejemplo (40 s, con subtítulos):** [descárgalo de la última release](https://github.com/marcosferr/lowpoly-video-kit/releases/latest). El video explica el propio kit.

## Qué trae

- **Una escena low-poly lista**: oficina al atardecer, una protagonista que teclea, una colega de fondo, un agente de IA con cabeza de estrella, monitor con terminal, pedestales, documentos, rack de servidores y escudo. Cada pieza es un bloque reutilizable de [`assets/lib/lowpoly.js`](assets/lib/lowpoly.js).
- **Sincronía por palabra**: `LowPoly.palabra("e3", "cámara")` devuelve el segundo exacto en que se dice «cámara». Si cambias una voz, la animación se reacomoda sola.
- **Cuatro proveedores de voz**: ElevenLabs v4, OpenAI (`gpt-4o-mini-tts` y `gpt-realtime-2.1`) y **una voz local y gratuita** (Kokoro), sin claves.
- **Control de calidad del audio**: cada toma se transcribe y se compara con el guion (WER). Si el motor leyó una etiqueta en voz alta o cambió palabras, se repite.
- **Entrega completa**: MP4 1080p, audio normalizado a −16 LUFS, subtítulos `.vtt` y `.srt`.
- **Skills para agentes**: [`.claude/skills/`](.claude/skills/) y [`AGENTS.md`](AGENTS.md). Un agente puede hacer un video nuevo de punta a punta.

## Requisitos

- **Node ≥ 22.19** y **npm** (HyperFrames corre con `npx`; no hay que instalar nada global).
- **Python ≥ 3.9** (los scripts usan solo la librería estándar). Para la voz local, **≥ 3.10**.
- **ffmpeg** y **ffprobe** (`brew install ffmpeg` o `sudo apt install ffmpeg`).
- Chrome: HyperFrames lo usa para renderizar. Si falta, `npx hyperframes@0.10.4 doctor` te dice qué hacer.
- Internet para renderizar: GSAP se carga desde un CDN.
- Opcional: claves de **ElevenLabs** u **OpenAI**. Sin claves, usa el proveedor `local`.

Probado en macOS con Apple Silicon. En Linux debería funcionar igual. En Windows, usa WSL.

## Inicio rápido

```bash
git clone https://github.com/marcosferr/lowpoly-video-kit.git
cd lowpoly-video-kit

# 1. El ejemplo ya trae sus voces: compruébalo y renderízalo
npm run check
python3 scripts/entregar.py          # → renders/demo-lowpoly.mp4 (+ .vtt y .srt)
```

### Tu propio video (sin tocar código)

```bash
# 1. Reemplaza el ejemplo por la plantilla declarativa (el ejemplo vuelve con git checkout)
python3 scripts/nuevo.py --si

# 2. Escribe tu guion en guion.json: qué se dice, con qué voz, y por línea
#    "plano" (cámara), "rotulo" (panel), "pantalla" (terminal), más un "cierre"

# 3. Genera las voces y la línea de tiempo
python3 scripts/voces.py
python3 scripts/tiempos.py           # imprime cada palabra con su segundo

# 4. Revisa, mira fotogramas y entrega
npm run check
npm run snapshot -- --at 2,8,14,20
python3 scripts/entregar.py
```

La plantilla trae un guion de ejemplo sobre copias de seguridad, con voces locales y gratuitas. Así se ve una línea:

```json
{
  "id": "e2", "voz": "narradora",
  "texto": "El disco externo te salva si falla la computadora. La copia en la nube, si hay un robo o un incendio.",
  "plano": "pantalla",
  "rotulo": { "kicker": "Por qué dos lugares", "titulo": "Cada copia cubre un riesgo",
              "filas": [{ "texto": "`disco externo` → falla del equipo", "en": "disco" },
                        { "texto": "`nube` → robo o incendio", "en": "nube" }] }
}
```

Cada fila con `"en"` se enciende cuando la voz dice esa palabra. Todos los campos están en [`references/guion.md`](.claude/skills/video-lowpoly/references/guion.md).

**¿Necesitas más que planos y rótulos?** Objetos que aparecen en una palabra, cortes de cámara, etiquetas pegadas al 3D: edita `compositions/mundo.html` y `hud.html` en JavaScript, como en el ejemplo. API y recetas en [`references/escena-3d.md`](.claude/skills/video-lowpoly/references/escena-3d.md).

### Sin claves de API (voz local)

```bash
python3 -m venv .venv                # Python 3.10 o más nuevo (si no, python3.12 -m venv .venv)
.venv/bin/pip install -r requirements.txt
```

En `guion.json`, cada voz va así: `{ "proveedor": "local", "voz": "ef_dora" }`. En español hay tres voces: `ef_dora` (femenina), `em_alex` y `em_santa` (masculinas). La plantilla ya viene así. Los scripts encuentran `.venv` solos. La primera vez se descargan el modelo de voz y el de transcripción, lo que lleva unos minutos. Después, cinco líneas tardan unos 20 s.

## Con un agente de IA

**Claude Code**: abre el repo y pide el video. Las skills de `.claude/skills/` se cargan solas. Instala también las skills de HyperFrames, una sola vez:

```bash
npx hyperframes skills
```

**Otros agentes** (Codex, Cursor, Gemini CLI, Copilot…): leen [`AGENTS.md`](AGENTS.md), que los lleva a las skills.

Las skills también se pueden instalar en otros proyectos con `npx skills add marcosferr/lowpoly-video-kit`. `eleven-v4-prompting` sirve en cualquier proyecto que use ElevenLabs. `video-lowpoly` necesita los archivos de este kit: para un video nuevo, lo más simple es clonar o copiar el repo.

Pedidos que funcionan bien:

> Hazme un video low-poly de 45 segundos que explique qué es una contraseña segura. Narradora y un agente que interviene una vez. Usa la plantilla y la voz local.

> Cambia la línea e2 para que diga «…» y regenera solo esa voz. Después revisa que la cámara siga cayendo en «guion».

> Agrega un cliente sentado a la derecha que aparece cuando el agente dice «cliente», y un rótulo con el plazo de entrega.

## Cómo funciona

```
guion.json ──voces.py──▶ assets/vo/e1.mp3 + e1.words.json   (voz + tiempo de cada palabra)
           ──tiempos.py─▶ assets/vo/tiempos.js               (window.TIEMPOS: todo en segundos absolutos)
                          index.html                          (<audio> de cada línea y duración total)
index.html ─┬─ compositions/mundo.html   escena Three.js: renderAt(t) en cada fotograma
            └─ compositions/hud.html     rótulos GSAP
                  ▲ ambos anclan sus marcas con LowPoly.palabra("eN", "palabra")
npx hyperframes render ──entregar.py──▶ renders/<nombre>.mp4 (−16 LUFS) + .vtt + .srt
```

Ejemplo real de [`compositions/mundo.html`](compositions/mundo.html): la cámara cambia de plano justo cuando el agente dice «cámara».

```js
const camara = L.camaraPorClaves(mundo.cam, [
  [0, ...ANCHO],
  [P("e2", "guion"), ...PANTALLA],      // llega a la pantalla cuando se dice «guion»
  [P("e3", "cámara"), ...AGENTE2],
  [P("e3", "cámara") + 0.6, ...LATERAL], // cambio rápido de plano en «cámara»
  // …
]);
```

## Estructura

```
guion.json                  el guion: líneas, voces, pausas (y planos, rótulos y cierre con la plantilla)
index.html                  composición raíz (escena + rótulos + audio)
compositions/mundo.html     escena 3D del ejemplo (a medida, en JS)
compositions/hud.html       rótulos del ejemplo
plantilla/                  escena, rótulos y guion declarativos para videos nuevos
assets/lib/lowpoly.js       bloques low-poly y tiempos (global LowPoly)
assets/lib/three.min.js     Three.js r149 (MIT)
assets/vo/                  voces, tiempos por palabra y tiempos.js (generados)
scripts/nuevo.py            empieza un video nuevo desde la plantilla
scripts/voces.py            genera las voces (elevenlabs · openai · openai-realtime · local)
scripts/tiempos.py          arma la línea de tiempo y actualiza index.html
scripts/entregar.py         render + normalización + subtítulos
scripts/subtitulos.py       .vtt y .srt
scripts/listar.py           modelos y voces disponibles
.claude/skills/             skills: video-lowpoly, eleven-v4-prompting
AGENTS.md / CLAUDE.md       instrucciones para agentes
```

## Problemas frecuentes

| Problema | Solución |
|---|---|
| `Falta ELEVENLABS_API_KEY` | Completa `.env` o cambia el proveedor a `local`. |
| `The kokoro-onnx package is not installed` | Crea `.venv` con Python ≥ 3.10 e instala `requirements.txt` (ver arriba). |
| `[lowpoly] no encuentro "X" en e3` | Esa palabra ya no está en el texto: cambia el ancla (`"en"` en `guion.json`, o `mundo.html`/`hud.html`). |
| `[lowpoly] la línea "e1" no está…` con un guion nuevo | La escena del ejemplo está anclada a sus propias líneas. Corre `python3 scripts/nuevo.py --si` para usar la plantilla. |
| `[lowpoly] falta assets/vo/tiempos.js` | Corre `python3 scripts/tiempos.py`. |
| Una toma con WER alto | Escúchala. Si suena bien (nombres propios, cifras), sube `"umbral"` en esa línea. |
| Avisos de contraste | Pon el texto dentro de `.hud-panel`. |
| El render no coincide con la vista previa | Hay algo no determinista (`Math.random`, estado entre fotogramas). |

Más detalle en [`.claude/skills/video-lowpoly/references/`](.claude/skills/video-lowpoly/references/).

## ¿Y Blender?

Blender en modo headless da mejor iluminación, pero hay que instalarlo, la escena es un binario difícil de editar para un agente y renderizar un minuto con EEVEE lleva varios minutos. Aquí todo es texto (HTML y JS) que un agente puede leer y cambiar. El render es determinista y, con GPU, un video de 40 s tarda unos 15 s. Si necesitas modelos complejos o personajes con esqueleto, Blender (o un `.glb` exportado de Blender y cargado en Three.js) es mejor opción.

## Licencias y créditos

- Código del kit: [MIT](LICENSE).
- [Three.js](https://threejs.org) r149: MIT (incluido en `assets/lib/`).
- [HyperFrames](https://github.com/heygen-com/hyperframes): Apache-2.0. Se usa con `npx` y no se incluye.
- [GSAP](https://gsap.com): se carga desde CDN, con su propia licencia sin costo.
- Voces del ejemplo: generadas con IA con las voces prediseñadas Sarah y River de ElevenLabs (Eleven v4). Si reutilizas esos audios, revisa los términos de tu plan de ElevenLabs.
- Si tu video usa voces sintéticas o clonadas, dilo en pantalla, como hace el ejemplo. Clona solo voces con permiso de su dueño.
