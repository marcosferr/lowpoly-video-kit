# Escena 3D y rótulos (camino B: a medida)

Si solo necesitas planos, rótulos, terminal y cierre, usa la plantilla declarativa (`python3 scripts/nuevo.py --si` y los campos de `guion.json`, ver [guion.md](guion.md)). Este documento es para escenas a medida, como el ejemplo del repo. La plantilla (`plantilla/mundo.html`) también sirve como ejemplo corto de cómo usar `LowPoly`.

La escena (`compositions/mundo.html`) dibuja con Three.js r149 en un `<canvas>` en cada fotograma. Los rótulos (`compositions/hud.html`) son HTML animado con GSAP. Los dos leen los tiempos de la narración de `window.TIEMPOS` mediante `window.LowPoly` (`assets/lib/lowpoly.js`).

## Cómo está armada `mundo.html`

1. **Tiempos:** `const P = L.palabra, I = L.inicio, F = L.fin, D = L.duracion();`
2. **Mundo:** `L.crearMundo(canvas)` → `L.luces`, `L.cieloYCiudad`, `L.sala`.
3. **Objetos y personajes:** se crean una vez, arriba.
4. **`lineasPantalla(t)`:** qué muestra la terminal del monitor en cada momento.
5. **Cámara:** poses con nombre y `L.camaraPorClaves(cam, [[t, pos, mira], …])`.
6. **`renderAt(t)`:** pone cada cosa en su lugar para el segundo `t` y dibuja. Lo llama el evento `hf-seek`.
7. **Timeline:** uno de GSAP, pausado, de duración `D`, registrado en `window.__timelines["mundo"]`.

`renderAt(t)` tiene que ser una **función pura del tiempo**: el render pide fotogramas en cualquier orden y en paralelo. Nada de estado que dependa del fotograma anterior.

## Mapa de la sala de ejemplo (metros; +z apunta hacia la cámara)

| Qué | Dónde |
|---|---|
| Piso | y = 0 |
| Pared del fondo con ventanal | z = −2.6 (ventana en x ∈ [−2, 2], y ∈ [1.1, 3.4]) |
| Escritorio principal y monitor | centro (0, −1.2); centro de la pantalla (0, 1.25, −1.43) |
| Protagonista (`dev`) | (0, 0, −0.32), mira hacia −z (al monitor) |
| Escritorio de la colega | (−3.0, 0.25); colega en (−3.0, 0, −0.55), mira a cámara |
| Pila de hojas | (−3.4, 0.83, 0.3) |
| Rack y escudo | (3.0, −1.7); escudo centrado en (3.0, 0.9, −1.7) |
| Pedestales | x = 1.0, 2.0, 3.15; z = 0.55 |
| Agente | junto al monitor (0.78, 1.48, −1.05); al final, (0.62, 1.48, 0.05) |

## API de `LowPoly`

**Narración**

| Función | Devuelve |
|---|---|
| `palabra(id, buscar, n?)` | segundo absoluto en que **empieza** la palabra. `buscar`: texto (sin importar tildes, mayúsculas ni signos; vale el comienzo: `"render"` encuentra «renderizar») o índice (`0` = primera, `-1` = última). `n`: aparición, si se repite. Error claro si no existe. |
| `palabraFin(id, buscar, n?)` | segundo en que termina esa palabra |
| `inicio(id)`, `fin(id)` | cuándo empieza y termina de sonar la línea |
| `duracion()` | duración total del video |
| `intervalosHabla(id, hueco?)` | `[[a, b], …]` en que la voz suena |
| `hablaEn(ids)` | función `t => bool`: para que un personaje «hable» (pulso, boca) |

**Animación** (todas puras)

`clamp(x, a, b)` · `ramp(t, a, b)` (0→1 entre a y b) · `lerp(a, b, f)` · `eio(x)` (entrada y salida suaves) · `eout(x)` · `back(x)` · `pop(t, t0, d)` (aparición con rebote) · `ventana(t, a, b, d)` (entra en a, sale en b) · `semilla(n)` (aleatorio determinista) · `esc(k)` (escala mínima segura, nunca 0).

**Mundo y primitivas**

- `crearMundo(canvas, { ancho, alto, fondo, exposicion, fov })` → `{ renderer, scene, cam, ancho, alto, dibujar() }`.
- `mat(color, extra)`, `malla(geo, color, extra)`, `caja(w, h, d, color, extra)`, `cilindro(rArriba, rAbajo, h, lados, color, extra)`, `icosaedro(r, detalle, color, extra)`, `cono(r, h, lados, color, extra)`.
- `en(obj, x, y, z)` posiciona y devuelve el objeto: `scene.add(L.en(L.caja(1, 1, 1, "#f2b705"), 0, 0.5, 0))`.
- `extra` pasa opciones de `MeshStandardMaterial`; para que algo brille: `{ emissive: color, emissiveIntensity: 0.6 }`.

**Escenario y objetos**

`luces(scene, o)` · `cieloYCiudad(scene, { semilla, cielo: [3 colores], edificios })` · `sala(scene, { piso, pared, marco, zocalo })` · `escritorio(scene, x, z, ancho)` · `monitor(scene, x, z, { taza, planta })` → `{ dibujar(lineas), centro }` · `pedestal(scene, x, z, { radio, color })` → `{ p, aro }` (empieza hundido en y = −0.4) · `documento({ sello })` · `tarjeta(color)` · `rack(scene, x, z)` · `escudo(scene, x, y, z, { radio, color, borde })` (empieza invisible) · `pila(scene, x, y, z, cantidad)` → `{ mostrar(n) }`.

La terminal colorea cada línea por su comienzo: `$` comando (verde), `#` comentario (gris azulado), `✓` éxito (verde claro), `✗` o `¿` alerta (rojo); el resto va en blanco. Caben unas 12 líneas de unos 50 caracteres.

**Personajes y actuación**

- `persona({ piel, pelo, camisa, pantalon, coleta, boca })` → `{ g, torso, cabeza, ojos, izq, der, credencial }`. Está sentada y mira hacia −z; para que mire a cámara, `g.rotation.y = Math.PI`. Brazos: `izq.hombro`, `izq.codo`, `der.hombro`, `der.codo` (rotaciones en x).
- `agente({ cuerpo, cabeza, puntas, escala })` → `{ g, cabeza, estrella, ojos, manos, luz }`. Mira hacia +z.
- `tipear(p, t, k)` · `sellar(p, t, ciclo)` · `respirar(p, t)` · `parpadeo(ojos, t, fase)`.

**Cámara y etiquetas**

- `camaraPorClaves(cam, [[t, [x,y,z], [mx,my,mz]], …])` → `t => …`. Los tiempos deben crecer. Entre dos claves interpola con aceleración suave. Dos claves seguidas con la misma pose dejan la cámara quieta. Para un corte rápido, separa dos claves por 0,4–0,6 s.
- `curva(P0, P1, P2)` → `(f, salida)`: Bézier para que algo vuele.
- `etiqueta(mundo, elemento, punto3D, alfa)`: pega un elemento HTML a un punto 3D. Llámala **después** de mover la cámara en ese fotograma.

## Recetas

**Que algo aparezca cuando se nombra**

```js
const t0 = P("e4", "revisar");
objeto.scale.setScalar(L.esc(L.pop(t, t0, 0.5)));
```

**Un plano nuevo en una palabra**

```js
const DETALLE = [[0.9, 1.6, 0.4], [0.1, 1.2, -1.4]];  // posición, a dónde mira
// dentro de la lista de claves, en orden de tiempo:
[P("e3", "cámara"), ...AGENTE2],
[P("e3", "cámara") + 0.5, ...DETALLE],
```

Para encontrar una pose, prueba valores y mira un fotograma: `npm run snapshot -- --at <segundo>`. Altura de ojos de una persona sentada: y ≈ 1.3.

**Un personaje nuevo**

```js
const cliente = L.persona({ piel: "#c68e6b", pelo: "#1d1d1d", camisa: "#4f7cd6", pantalon: "#2b2f45" });
cliente.g.position.set(2.2, 0, -0.6);
cliente.g.rotation.y = Math.PI;  // mira a cámara
scene.add(cliente.g);
// en renderAt(t):
L.parpadeo(cliente.ojos, t, 0.9);
L.respirar(cliente, t);
```

**Que un personaje «hable»**

```js
const habla = L.hablaEn(["e3", "e6"]);
// en renderAt(t):
agente.cabeza.scale.setScalar(habla(t) ? 1 + 0.07 * Math.abs(Math.sin(t * 12.5)) : 1);
```

**Un rótulo en `hud.html`**

```html
<div id="h-dato" class="hud-grupo" style="left: 120px; top: 100px; width: 760px">
  <div class="hud-panel">
    <span class="hud-kicker">Dato</span>
    <div class="hud-titulo">Título corto</div>
    <span id="h-dato-1" class="hud-fila hud-pendiente">fila que se enciende con su palabra</span>
  </div>
</div>
```

```js
entra("#h-dato", P("e2", "guion"));
activa("#h-dato-1", P("e2", "texto"));
sale("#h-dato", F("e2") + 0.2);
```

Zonas libres en 1920×1080 que no tapan a los personajes del ejemplo: arriba a la izquierda (`left: 120px; top: 100px`), arriba a la derecha (`left: 1130px; top: 120px`) y abajo a la izquierda (`left: 120px; top: 660px`). El cierre usa un degradé oscuro a la izquierda y deja la escena a la derecha.

**Texto calculado de los tiempos reales**

```js
document.getElementById("h-valor").textContent = P("e3", "cámara").toFixed(2) + " s";
```

## Formato vertical (1080×1920)

Cambia el tamaño en todos estos lugares:

1. `index.html`: `<meta name="viewport" content="width=1080, height=1920">`, el `width` y `height` de `html, body`, y `data-width="1080" data-height="1920"` en `#root`, `#mundo` y `#hud`.
2. `compositions/mundo.html`: `#mundo-lienzo` (CSS y atributos `width`/`height`), `data-width`/`data-height` de su `#root`, y `L.crearMundo(canvas, { ancho: 1080, alto: 1920, fov: 62 })`.
3. `compositions/hud.html`: `data-width`/`data-height` de su `#root`.

Después hay que **rediseñar las poses de cámara y la posición de los rótulos**. Con las poses horizontales, en vertical la mitad inferior es piso y los personajes quedan abajo. Acerca la cámara y baja el punto al que mira. Pon los rótulos dentro de la zona segura de Reels, Shorts y TikTok: `npm run check` avisa con `outside_safe_zone`.

## Errores típicos

| Síntoma | Causa y arreglo |
|---|---|
| Una etiqueta HTML queda en el lugar del fotograma anterior | se proyectó antes de mover la cámara: llama `etiqueta` después de `camara(t)` (`camaraPorClaves` ya llama `updateMatrixWorld`) |
| El render no coincide con la vista previa | hay estado entre fotogramas o algo aleatorio: todo debe salir de `t` y de `L.semilla` |
| `no encuentro "X" en e3` | la palabra ya no está en `texto`: cambia el ancla o el guion |
| Aviso de contraste en un rótulo | el texto no está dentro de un elemento con fondo oscuro propio: usa `.hud-panel` (≥ 0.9 de opacidad) |
| Panel con hueco vacío | filas con opacidad 0 hasta su palabra: usa `hud-pendiente` + `activa` |
| Objeto que «parpadea» o sombras raras al aparecer | escala exactamente 0: usa `L.esc(k)` |
| La cámara salta | dos claves con el mismo tiempo, o tiempos fuera de orden (`camaraPorClaves` lanza un error) |
