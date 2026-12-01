/*!
 * lowpoly.js — bloques low-poly deterministas para videos con HyperFrames + Three.js (r149, global THREE).
 * Se carga en index.html y queda en window.LowPoly. Licencia MIT.
 *
 * Reglas que respeta todo lo que hay aquí (y que tu escena también debe respetar):
 *  - Determinismo: nada de Math.random() ni Date.now(). Para variación usa LowPoly.semilla(n).
 *  - Todo se calcula en función del tiempo t (segundos): la escena se dibuja en cualquier orden de fotogramas.
 *  - Los tiempos se anclan a palabras de la narración con LowPoly.palabra("e3", "cámara").
 */
(function () {
  "use strict";
  const T = window.THREE;
  if (!T) throw new Error("[lowpoly] falta Three.js: carga assets/lib/three.min.js antes que lowpoly.js");

  // ------------------------------------------------------------------ matemática de animación
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  /** 0 antes de a, 1 después de b, lineal entre medio. */
  const ramp = (t, a, b) => clamp((t - a) / (b - a));
  const lerp = (a, b, f) => a + (b - a) * f;
  /** Curvas de aceleración: entrada y salida suaves (eio), salida suave (eout), rebote al llegar (back). */
  const eio = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const eout = (x) => 1 - Math.pow(1 - x, 3);
  const back = (x) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  /** Aparición con rebote: 0 antes de t0, crece con "back" durante d segundos, luego 1. */
  const pop = (t, t0, d = 0.5) => (t <= t0 ? 0 : t >= t0 + d ? 1 : back((t - t0) / d));
  /** Entra en [a, a+d] y sale en [b, b+d]: útil para algo que aparece y desaparece. */
  const ventana = (t, a, b, d = 0.4) => eio(ramp(t, a, a + d)) * (1 - eio(ramp(t, b, b + d)));
  /** Generador pseudoaleatorio determinista (mulberry32). Uso: const rnd = LowPoly.semilla(42); rnd() → [0,1). */
  function semilla(a) {
    return function () {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  /** Para escalas: Three.js no tolera escala 0 en sombras; usa un mínimo. */
  const esc = (k) => Math.max(0.0001, k);

  // ------------------------------------------------------------------ tiempos de la narración
  // window.TIEMPOS lo escribe scripts/tiempos.py en assets/vo/tiempos.js.
  // sin tildes, mayúsculas ni signos; conserva letras y números de cualquier alfabeto
  const plano = (s) => String(s).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
  function tiempos() {
    if (!window.TIEMPOS) throw new Error("[lowpoly] falta assets/vo/tiempos.js: corre python3 scripts/voces.py y python3 scripts/tiempos.py");
    return window.TIEMPOS;
  }
  function linea(id) {
    const l = tiempos().lineas[id];
    if (!l) throw new Error('[lowpoly] la línea "' + id + '" no está en tiempos.js (líneas: ' + Object.keys(tiempos().lineas).join(", ") + ")");
    return l;
  }
  /** Duración total del video (fin de la última línea + cola). */
  const duracion = () => tiempos().duracion;
  /** Segundo en que empieza / termina de sonar la línea. */
  const inicio = (id) => linea(id).inicio;
  const fin = (id) => linea(id).fin;
  function buscarPalabra(id, buscar, n) {
    const ps = linea(id).palabras;
    if (typeof buscar === "number") {
      const p = ps[buscar < 0 ? ps.length + buscar : buscar];
      if (!p) throw new Error("[lowpoly] la línea " + id + " tiene " + ps.length + " palabras; no existe la " + buscar);
      return p;
    }
    const q = plano(buscar);
    if (!q) throw new Error('[lowpoly] "' + buscar + '" no tiene letras ni números para buscar en ' + id);
    const exactas = ps.filter((p) => plano(p.text) === q);
    const candidatas = exactas.length ? exactas : ps.filter((p) => plano(p.text).startsWith(q));
    const p = candidatas[(n || 1) - 1];
    if (!p) throw new Error('[lowpoly] no encuentro "' + buscar + '" (aparición ' + (n || 1) + ") en " + id + ": " + ps.map((x) => x.text).join(" "));
    return p;
  }
  /**
   * Segundo ABSOLUTO en que empieza una palabra de la línea `id`.
   * `buscar`: la palabra (sin importar tildes, mayúsculas ni signos; también vale el comienzo, "render" → "renderizar")
   *           o su índice (0 = primera, -1 = última). `n`: qué aparición si se repite (1 por defecto).
   */
  const palabra = (id, buscar, n) => buscarPalabra(id, buscar, n).start;
  /** Segundo en que termina esa palabra. */
  const palabraFin = (id, buscar, n) => buscarPalabra(id, buscar, n).end;
  /**
   * Para anclas declarativas (guion.json): `en` puede faltar (→ inicio de la línea), ser un número
   * (→ segundos desde el inicio de la línea) o una palabra (→ LowPoly.palabra).
   */
  function momento(id, en) {
    if (en == null || en === "") return inicio(id);
    if (typeof en === "number") return inicio(id) + en;
    return palabra(id, en);
  }
  /** Aviso para el cierre, armado con las voces de guion.json: "Voces generadas con IA: Sarah y River (ElevenLabs eleven_v4)". */
  function avisoVoces() {
    const voces = tiempos().voces || {};
    const NOMBRE = { elevenlabs: "ElevenLabs", openai: "OpenAI", "openai-realtime": "OpenAI", local: "Kokoro, en local" };
    const grupos = {};
    Object.keys(voces).forEach((k) => {
      const v = voces[k];
      const quien = String(v.nombre || v.voz || k).split(" (")[0];
      const de = (NOMBRE[v.proveedor] || v.proveedor || "") + (v.modelo ? " " + v.modelo : "");
      (grupos[de] = grupos[de] || []).push(quien);
    });
    const y = (xs) => (xs.length > 1 ? xs.slice(0, -1).join(", ") + " y " + xs[xs.length - 1] : xs[0]);
    const partes = Object.keys(grupos).map((de) => y(grupos[de]) + (de ? " (" + de + ")" : ""));
    return partes.length ? "Voces generadas con IA: " + partes.join(" · ") : "";
  }
  /** Escribe texto en un elemento; lo que va entre `comillas invertidas` sale como código (<b class="hud-mono">). Sin innerHTML. */
  function textoConCodigo(el, s) {
    String(s).split("`").forEach((parte, i) => {
      if (!parte) return;
      if (i % 2) { const b = document.createElement("b"); b.className = "hud-mono"; b.textContent = parte; el.appendChild(b); }
      else el.appendChild(document.createTextNode(parte));
    });
    return el;
  }

  /** Intervalos [a, b] en que la voz de la línea suena (une silencios menores a `hueco` s). */
  function intervalosHabla(id, hueco = 0.3) {
    const res = [];
    linea(id).palabras.forEach((p) => {
      const u = res[res.length - 1];
      if (u && p.start - u[1] < hueco) u[1] = p.end;
      else res.push([p.start, p.end]);
    });
    return res;
  }
  /** true mientras suena alguna de las líneas dadas (para que un personaje "hable"). */
  function hablaEn(ids, hueco) {
    const iv = [].concat(ids).flatMap((id) => intervalosHabla(id, hueco));
    return (t) => iv.some(([a, b]) => t >= a && t <= b);
  }

  // ------------------------------------------------------------------ mundo: renderer, escena, cámara
  /**
   * Crea renderer, escena y cámara sobre un <canvas>.
   * Devuelve { renderer, scene, cam, ancho, alto, dibujar() }.
   */
  function crearMundo(lienzo, o = {}) {
    const ancho = o.ancho || 1920, alto = o.alto || 1080;
    const renderer = new T.WebGLRenderer({ canvas: lienzo, antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(1);
    renderer.setSize(ancho, alto, false);
    renderer.outputEncoding = T.sRGBEncoding;
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = o.exposicion != null ? o.exposicion : 0.92;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;
    const scene = new T.Scene();
    scene.background = new T.Color(o.fondo || "#141c33");
    const cam = new T.PerspectiveCamera(o.fov || 40, ancho / alto, 0.05, 80);
    return { renderer, scene, cam, ancho, alto, dibujar: () => renderer.render(scene, cam) };
  }

  // ------------------------------------------------------------------ primitivas facetadas
  /** Material mate con caras planas: el "look" low-poly. `extra` pasa opciones de MeshStandardMaterial (emissive, etc.). */
  const mat = (color, extra) => new T.MeshStandardMaterial(Object.assign({ color, flatShading: true, roughness: 0.85, metalness: 0 }, extra || {}));
  function malla(geo, color, extra) { const m = new T.Mesh(geo, mat(color, extra)); m.castShadow = true; m.receiveShadow = true; return m; }
  const caja = (w, h, d, c, o) => malla(new T.BoxGeometry(w, h, d), c, o);
  const cilindro = (rArriba, rAbajo, h, lados, c, o) => malla(new T.CylinderGeometry(rArriba, rAbajo, h, lados), c, o);
  const icosaedro = (r, detalle, c, o) => malla(new T.IcosahedronGeometry(r, detalle), c, o);
  const cono = (r, h, lados, c, o) => malla(new T.ConeGeometry(r, h, lados), c, o);
  /** Posiciona y devuelve el objeto: scene.add(en(caja(...), x, y, z)). */
  const en = (obj, x, y, z) => { obj.position.set(x, y, z); return obj; };

  // ------------------------------------------------------------------ escenario
  /** Luz cálida de atardecer con sombras suaves + relleno frío. */
  function luces(scene, o = {}) {
    scene.add(new T.HemisphereLight(o.cielo || "#ffd9b8", o.suelo || "#2a3554", 0.5));
    const sol = new T.DirectionalLight(o.sol || "#ffc48a", o.intensidad || 1.75);
    sol.position.set(2.5, 6.5, -6);
    sol.castShadow = true;
    sol.shadow.mapSize.set(2048, 2048);
    Object.assign(sol.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 0.5, far: 25 });
    sol.shadow.bias = -0.0006;
    scene.add(sol);
    const relleno = new T.DirectionalLight(o.relleno || "#8fb0f0", 0.45);
    relleno.position.set(-4, 4, 6);
    scene.add(relleno);
    return { sol, relleno };
  }

  /** Cielo en degradé, sol y una ciudad de bloques (se ve por la ventana). */
  function cieloYCiudad(scene, o = {}) {
    const rnd = semilla(o.semilla || 20261124);
    const cv = document.createElement("canvas");
    cv.width = 8; cv.height = 256;
    const g = cv.getContext("2d");
    const grad = g.createLinearGradient(0, 0, 0, 256);
    const c = o.cielo || ["#22325c", "#6f6f9e", "#f6b37a"];
    grad.addColorStop(0, c[0]); grad.addColorStop(0.55, c[1]); grad.addColorStop(1, c[2]);
    g.fillStyle = grad; g.fillRect(0, 0, 8, 256);
    const cielo = new T.Mesh(new T.PlaneGeometry(60, 16), new T.MeshBasicMaterial({ map: new T.CanvasTexture(cv) }));
    cielo.position.set(0, 5, -16);
    scene.add(cielo);
    const disco = new T.Mesh(new T.IcosahedronGeometry(0.9, 1), new T.MeshBasicMaterial({ color: o.sol || "#ffd38a" }));
    disco.position.set(3.2, 2.6, -15);
    scene.add(disco);
    const tonos = o.edificios || ["#4b5d85", "#5a6d96", "#6b7fa8", "#43537a"];
    for (let i = 0; i < 26; i++) {
      const w = 0.8 + rnd() * 1.4, h = 1.2 + rnd() * 4.8, d = 0.8 + rnd() * 1.2;
      scene.add(en(caja(w, h, d, tonos[i % tonos.length]), -11 + i * 0.85 + rnd() * 0.4, h / 2 - 0.6, -6.5 - rnd() * 5));
    }
  }

  /** Piso y pared del fondo con un ventanal en el centro (pared en z = -2.6). */
  function sala(scene, o = {}) {
    const piso = new T.Mesh(new T.PlaneGeometry(18, 14), mat(o.piso || "#2c3856"));
    piso.rotation.x = -Math.PI / 2;
    piso.receiveShadow = true;
    scene.add(piso);
    const pared = o.pared || "#d6b994", wz = -2.6, marco = o.marco || "#2b2f45";
    scene.add(en(caja(6.2, 4.4, 0.12, pared), -5.1, 2.2, wz));
    scene.add(en(caja(6.2, 4.4, 0.12, pared), 5.1, 2.2, wz));
    scene.add(en(caja(4.0, 1.1, 0.12, pared), 0, 0.55, wz));
    scene.add(en(caja(4.0, 1.0, 0.12, pared), 0, 3.9, wz));
    [[-2.0, 0.08], [2.0, 0.08], [0, 0.06]].forEach(([x, w]) => scene.add(en(caja(w, 2.4, 0.14, marco), x, 2.25, wz)));
    [1.1, 3.4, 2.25].forEach((y) => scene.add(en(caja(4.0, 0.07, 0.14, marco), 0, y, wz)));
    scene.add(en(caja(18, 0.12, 0.2, o.zocalo || "#c9b597"), 0, 0.06, wz + 0.1));
    return { piso };
  }

  /** Escritorio de madera centrado en (x, z). */
  function escritorio(scene, x, z, ancho = 1.8) {
    const d = new T.Group();
    d.add(en(caja(ancho, 0.06, 0.8, "#d9a066"), 0, 0.76, 0));
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([a, b]) => d.add(en(caja(0.06, 0.73, 0.06, "#8a5a3b"), a * (ancho / 2 - 0.08), 0.365, b * 0.32)));
    d.position.set(x, 0, z);
    scene.add(d);
    return d;
  }

  /**
   * Monitor con una "terminal" dibujada en un canvas, sobre un escritorio en (x, z).
   * Devuelve { pantalla, dibujar(lineas) }. Colores automáticos por línea:
   *   "$ …" comando (verde) · "# …" comentario (gris azulado) · "✓ …" éxito (verde claro) · "✗ …" o "¿…" alerta (rojo) · resto blanco.
   */
  function monitor(scene, x = 0, z = -1.2, o = {}) {
    const zm = z - 0.26;
    scene.add(en(caja(0.08, 0.3, 0.08, "#22283a"), x, 0.92, zm - 0.02));
    scene.add(en(caja(0.3, 0.03, 0.2, "#22283a"), x, 0.79, zm - 0.02));
    scene.add(en(caja(0.96, 0.6, 0.05, "#22283a"), x, 1.25, zm));
    const cv = document.createElement("canvas");
    cv.width = 768; cv.height = 448;
    const g = cv.getContext("2d");
    const tex = new T.CanvasTexture(cv);
    tex.encoding = T.sRGBEncoding;
    const pantalla = new T.Mesh(new T.PlaneGeometry(0.88, 0.52), new T.MeshBasicMaterial({ map: tex, toneMapped: false }));
    pantalla.position.set(x, 1.25, zm + 0.03);
    scene.add(pantalla);
    const brillo = new T.PointLight("#8fd0ff", 0.7, 2.6);
    brillo.position.set(x, 1.25, zm + 0.36);
    scene.add(brillo);
    scene.add(en(caja(0.5, 0.025, 0.16, "#3a4160"), x, 0.79, z + 0.22)); // teclado
    if (o.taza !== false) scene.add(en(cilindro(0.045, 0.04, 0.11, 7, "#f4efe6"), x + 0.5, 0.845, z + 0.22));
    if (o.planta !== false) {
      scene.add(en(cilindro(0.09, 0.07, 0.16, 6, "#b5653f"), x + 0.74, 0.87, z - 0.25));
      scene.add(en(icosaedro(0.16, 0, "#4f9a5a"), x + 0.74, 1.06, z - 0.25));
      scene.add(en(icosaedro(0.11, 0, "#5fb36b"), x + 0.8, 1.2, z - 0.21));
    }
    let ultimo = "";
    function dibujar(lineas) {
      const clave = lineas.join("\n");
      if (clave === ultimo) return;
      ultimo = clave;
      g.fillStyle = "#0d1424"; g.fillRect(0, 0, 768, 448);
      g.fillStyle = "#1a2440"; g.fillRect(0, 0, 768, 34);
      ["#ff5f57", "#febc2e", "#28c840"].forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(22 + i * 22, 17, 7, 0, Math.PI * 2); g.fill(); });
      g.font = "bold 23px Menlo, monospace";
      lineas.forEach((s, i) => {
        g.fillStyle = s.startsWith("$") ? "#9be7a6" : s.startsWith("#") ? "#8fa3c8" : s.startsWith("✓") ? "#b8f5c4" : s.startsWith("✗") || s.includes("¿") ? "#ff8a80" : "#e6efff";
        g.fillText(s, 20, 72 + i * 31);
      });
      tex.needsUpdate = true;
    }
    return { pantalla, dibujar, centro: new T.Vector3(x, 1.25, zm + 0.03) };
  }

  // ------------------------------------------------------------------ personajes
  /**
   * Persona sentada en una silla, mirando hacia -z (hacia la pared). Gírala con g.rotation.y = Math.PI para que mire a cámara.
   * o: { piel, pelo, camisa, pantalon, coleta (bool), boca }
   * Devuelve { g, torso, cabeza, ojos, izq, der, credencial } (izq/der: { hombro, codo } para animar brazos).
   */
  function persona(o) {
    const g = new T.Group();
    const silla = new T.Group();
    silla.add(en(caja(0.54, 0.08, 0.5, "#2b2f45"), 0, 0.48, 0));
    silla.add(en(caja(0.5, 0.5, 0.07, "#2b2f45"), 0, 0.82, 0.27));
    g.add(silla);
    g.add(en(cilindro(0.035, 0.035, 0.42, 6, "#1d2030"), 0, 0.23, 0));
    g.add(en(cilindro(0.28, 0.28, 0.04, 5, "#1d2030"), 0, 0.03, 0));
    [-1, 1].forEach((s) => {
      g.add(en(caja(0.14, 0.13, 0.44, o.pantalon), s * 0.11, 0.58, -0.18));
      g.add(en(caja(0.13, 0.46, 0.13, o.pantalon), s * 0.11, 0.33, -0.38));
      g.add(en(caja(0.14, 0.08, 0.22, "#1d1f2b"), s * 0.11, 0.05, -0.44));
    });
    const torso = en(caja(0.44, 0.52, 0.26, o.camisa), 0, 0.86, 0.02);
    g.add(torso);
    g.add(en(cilindro(0.05, 0.06, 0.08, 6, o.piel), 0, 1.15, 0));
    const cabeza = new T.Group();
    cabeza.position.set(0, 1.17, 0);
    g.add(cabeza);
    cabeza.add(en(icosaedro(0.17, 1, o.piel), 0, 0.17, 0));
    const pelo = malla(new T.SphereGeometry(0.188, 7, 5, 0, Math.PI * 2, 0, Math.PI * 0.56), o.pelo);
    pelo.position.set(0, 0.19, 0.02);
    pelo.rotation.x = 0.42;
    cabeza.add(pelo);
    if (o.coleta) {
      [-1, 1].forEach((sx) => { const m = en(caja(0.055, 0.26, 0.17, o.pelo), sx * 0.17, 0.12, 0.02); m.rotation.z = sx * 0.08; cabeza.add(m); });
      const fl = en(caja(0.3, 0.07, 0.09, o.pelo), 0.02, 0.305, -0.12);
      fl.rotation.set(-0.35, 0, -0.18);
      cabeza.add(fl);
      const c = malla(new T.ConeGeometry(0.07, 0.3, 5), o.pelo);
      c.position.set(0, 0.14, 0.2);
      c.rotation.x = -2.5;
      cabeza.add(c);
    }
    const ojos = [-1, 1].map((s) => { const e = en(caja(0.034, 0.046, 0.02, "#1b1b24"), s * 0.062, 0.19, -0.158); cabeza.add(e); return e; });
    cabeza.add(en(caja(0.06, 0.014, 0.012, o.boca || "#7a3b33"), 0, 0.105, -0.162));
    function brazo(s) {
      const hombro = new T.Group();
      hombro.position.set(s * 0.27, 1.06, 0);
      hombro.add(en(caja(0.1, 0.3, 0.1, o.camisa), 0, -0.15, 0));
      const codo = new T.Group();
      codo.position.set(0, -0.3, 0);
      hombro.add(codo);
      codo.add(en(caja(0.085, 0.27, 0.085, o.piel), 0, -0.135, 0));
      codo.add(en(icosaedro(0.05, 0, o.piel), 0, -0.29, 0));
      g.add(hombro);
      return { hombro, codo };
    }
    const credencial = en(caja(0.11, 0.07, 0.02, "#f2b705", { emissive: "#7a5a00", emissiveIntensity: 0.4 }), 0.1, 0.98, -0.14);
    credencial.scale.setScalar(0.0001);
    g.add(credencial);
    return { g, torso, cabeza, ojos, izq: brazo(-1), der: brazo(1), credencial };
  }

  /**
   * Agente de IA: cuerpo facetado y cabeza de estrella con `puntas` puntas. Mira hacia +z (a cámara).
   * o: { cuerpo, cabeza, puntas, escala }. Devuelve { g, cabeza, estrella, ojos, manos, luz }.
   */
  function agente(o = {}) {
    const cuerpoC = o.cuerpo || "#eef2f5", cabezaC = o.cabeza || "#3fb8af", n = o.puntas || 10;
    const g = new T.Group();
    g.add(icosaedro(0.13, 0, cuerpoC));
    const cabeza = new T.Group();
    cabeza.position.set(0, 0.25, 0);
    g.add(cabeza);
    const estrella = new T.Group();
    cabeza.add(estrella);
    estrella.add(icosaedro(0.1, 1, cabezaC, { emissive: cabezaC, emissiveIntensity: 0.25 }));
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const p = cono(0.036, 0.17, 4, cabezaC, { emissive: cabezaC, emissiveIntensity: 0.25 });
      p.position.set(Math.cos(a) * 0.15, Math.sin(a) * 0.15, 0);
      p.rotation.z = a - Math.PI / 2;
      estrella.add(p);
    }
    const ojos = [-1, 1].map((s) => { const e = en(caja(0.026, 0.045, 0.02, "#1b1b24"), s * 0.04, 0.005, 0.1); cabeza.add(e); return e; });
    const manos = [-1, 1].map((s) => { const m = en(icosaedro(0.04, 0, cuerpoC), s * 0.2, 0, 0.02); g.add(m); return m; });
    const luz = new T.PointLight(o.luz || cabezaC, 0, 1.6);
    g.add(luz);
    g.scale.setScalar(o.escala || 1);
    return { g, cabeza, estrella, ojos, manos, luz, escala: o.escala || 1 };
  }

  // ------------------------------------------------------------------ objetos
  /** Pedestal hexagonal con aro luminoso, en (x, z). Empieza hundido (y = -0.4): súbelo con p.position.y. */
  function pedestal(scene, x, z, o = {}) {
    const r = o.radio || 0.34, color = o.color || "#2fbf71";
    const p = new T.Group();
    p.add(en(cilindro(r, r * 1.05, 0.16, 6, "#2c3a5e"), 0, 0.08, 0));
    const aro = en(cilindro(r * 1.02, r * 1.02, 0.03, 6, color, { emissive: color, emissiveIntensity: 0.2 }), 0, 0.175, 0);
    p.add(aro);
    p.position.set(x, -0.4, z);
    scene.add(p);
    return { p, aro };
  }

  /** Hoja con renglones y un sello de color (para documentos, archivos, tareas). */
  function documento(o = {}) {
    const d = new T.Group();
    d.add(caja(0.34, 0.44, 0.02, "#fff8e7", { emissive: "#fff4dc", emissiveIntensity: 0.2 }));
    for (let i = 0; i < 4; i++) d.add(en(caja(0.24, 0.025, 0.024, "#9aa3b8"), -0.02, 0.12 - i * 0.07, 0.006));
    const sello = en(caja(0.12, 0.12, 0.03, o.sello || "#2fbf71", { emissive: o.sello || "#2fbf71", emissiveIntensity: 0.8 }), 0.11, -0.16, 0.012);
    d.add(sello);
    return d;
  }

  /** Tarjeta horizontal con franja de color (para "cartas" que vuelan: mensajes, líneas, tickets). */
  function tarjeta(color) {
    const g = new T.Group();
    g.add(caja(0.42, 0.012, 0.3, "#fff8e7", { emissive: "#fff4dc", emissiveIntensity: 0.25 }));
    g.add(en(caja(0.44, 0.008, 0.32, "#1d2540"), 0, -0.006, 0));
    g.add(en(caja(0.42, 0.02, 0.09, color, { emissive: color, emissiveIntensity: 0.6 }), 0, 0.006, -0.105));
    return g;
  }

  /** Rack de servidores con LEDs, en (x, z). */
  function rack(scene, x, z) {
    const r = new T.Group();
    r.add(en(caja(0.62, 1.7, 0.6, "#2a3048"), 0, 0.85, 0));
    for (let i = 0; i < 7; i++) {
      const c = i % 3 === 0 ? "#f2b705" : "#59e39b";
      r.add(en(caja(0.5, 0.05, 0.02, "#3c4566"), 0, 0.25 + i * 0.2, 0.31));
      r.add(en(caja(0.04, 0.04, 0.02, c, { emissive: c, emissiveIntensity: 1.2 }), 0.2, 0.25 + i * 0.2, 0.32));
    }
    r.position.set(x, 0, z);
    scene.add(r);
    return r;
  }

  /** Escudo translúcido facetado (protección, privacidad, "esto no sale"). Empieza invisible: escálalo con LowPoly.esc(k). */
  function escudo(scene, x, y, z, o = {}) {
    const g = new T.Group();
    const geo = new T.IcosahedronGeometry(o.radio || 1.05, 1);
    g.add(new T.Mesh(geo, new T.MeshStandardMaterial({ color: o.color || "#2f8fff", transparent: true, opacity: 0.3, flatShading: true, depthWrite: false })));
    g.add(new T.LineSegments(new T.EdgesGeometry(geo), new T.LineBasicMaterial({ color: o.borde || "#1f6fe0", transparent: true, opacity: 0.95 })));
    g.position.set(x, y, z);
    g.scale.setScalar(0.0001);
    scene.add(g);
    return g;
  }

  /** Pila de hojas sobre una mesa: devuelve { hojas, mostrar(n) } para que crezca con el tiempo. */
  function pila(scene, x, y, z, cantidad, o = {}) {
    const rnd = semilla(o.semilla || 7);
    const hojas = [];
    for (let i = 0; i < cantidad; i++) {
      const h = en(caja(0.32, 0.012, 0.24, i % 7 === 3 ? "#fde9c7" : "#fff8e7"), x + (rnd() - 0.5) * 0.03, y + i * 0.013, z + (rnd() - 0.5) * 0.03);
      h.rotation.y = (rnd() - 0.5) * 0.25;
      h.visible = false;
      scene.add(h);
      hojas.push(h);
    }
    return { hojas, mostrar: (n) => hojas.forEach((h, i) => (h.visible = i < n)) };
  }

  // ------------------------------------------------------------------ movimiento
  /** Curva de Bézier cuadrática P0→P1→P2 (Vector3). Devuelve (f, salida) => salida en la fracción f ∈ [0,1]. */
  function curva(P0, P1, P2) {
    return (f, out) => {
      const a = (1 - f) * (1 - f), b = 2 * (1 - f) * f, c = f * f;
      return out.set(a * P0.x + b * P1.x + c * P2.x, a * P0.y + b * P1.y + c * P2.y, a * P0.z + b * P1.z + c * P2.z);
    };
  }

  /**
   * Cámara por claves: [[t, [x,y,z] posición, [x,y,z] a dónde mira], ...] con t creciente.
   * Entre claves interpola con entrada y salida suaves; dos claves seguidas iguales = cámara quieta.
   * Devuelve (t) => coloca la cámara. Llama updateMatrixWorld para que las etiquetas HTML proyecten bien.
   */
  function camaraPorClaves(cam, claves) {
    for (let i = 1; i < claves.length; i++) {
      if (!(claves[i][0] > claves[i - 1][0])) throw new Error("[lowpoly] las claves de cámara deben tener tiempos crecientes (clave " + i + ": " + claves[i][0] + " s)");
    }
    const vp = new T.Vector3(), vl = new T.Vector3();
    return function (t) {
      let a = claves[0], b = claves[0];
      for (let i = 0; i < claves.length - 1; i++) if (t >= claves[i][0]) { a = claves[i]; b = claves[i + 1]; }
      if (t >= claves[claves.length - 1][0]) a = b = claves[claves.length - 1];
      const f = a === b ? 0 : eio(clamp((t - a[0]) / (b[0] - a[0])));
      vp.set(lerp(a[1][0], b[1][0], f), lerp(a[1][1], b[1][1], f), lerp(a[1][2], b[1][2], f));
      vl.set(lerp(a[2][0], b[2][0], f), lerp(a[2][1], b[2][1], f), lerp(a[2][2], b[2][2], f));
      cam.position.copy(vp);
      cam.lookAt(vl);
      cam.updateMatrixWorld(true);
    };
  }

  /** Parpadeo cada ~3 s; `fase` (0–1) desfasa a cada personaje. */
  function parpadeo(ojos, t, fase = 0) {
    const s = (t * 0.31 + fase) % 1 < 0.035 ? 0.15 : 1;
    ojos.forEach((o) => (o.scale.y = s));
  }

  /** Brazos tecleando; `k` ∈ [0,1] es la intensidad (0 = brazos sueltos). */
  function tipear(p, t, k = 1) {
    [p.izq, p.der].forEach((b, i) => {
      const fase = i * 1.7;
      b.hombro.rotation.x = lerp(0, 0.55, k) + k * 0.03 * Math.sin(t * 13 + fase);
      b.codo.rotation.x = lerp(0.1, 0.95, k) + k * 0.09 * Math.max(0, Math.sin(t * 17 + fase * 1.3));
      b.hombro.rotation.z = (i === 0 ? -1 : 1) * lerp(0.05, 0.12, k);
    });
  }

  /** Brazo derecho que sella hojas en ciclos de `ciclo` segundos. */
  function sellar(p, t, ciclo = 1.25) {
    const f = (t % ciclo) / ciclo;
    const sube = f < 0.55 ? eout(f / 0.55) : 1 - Math.pow((f - 0.55) / 0.45, 2);
    p.der.hombro.rotation.x = 0.35 + 0.75 * sube;
    p.der.codo.rotation.x = 0.9 - 0.4 * sube;
    p.izq.hombro.rotation.x = 0.45;
    p.izq.codo.rotation.x = 0.85;
  }

  /** Respiración leve del torso. */
  const respirar = (p, t) => (p.torso.scale.y = 1 + 0.012 * Math.sin(t * 2.3));

  // ------------------------------------------------------------------ etiquetas HTML ancladas al 3D
  const _v = new T.Vector3();
  /**
   * Pone un elemento HTML (position:absolute; left:0; top:0) sobre un punto 3D, centrado y apoyado encima.
   * Llamar DESPUÉS de mover la cámara en ese fotograma. `alfa` ∈ [0,1] es la opacidad.
   */
  function etiqueta(mundo, el, ancla, alfa = 1) {
    _v.copy(ancla).project(mundo.cam);
    const x = (_v.x * 0.5 + 0.5) * mundo.ancho, y = (-_v.y * 0.5 + 0.5) * mundo.alto;
    el.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px) translate(-50%,-100%)";
    el.style.opacity = _v.z < 1 ? clamp(alfa).toFixed(3) : "0";
  }

  window.LowPoly = {
    // tiempo y animación
    clamp, ramp, lerp, eio, eout, back, pop, ventana, semilla, esc,
    // narración
    duracion, inicio, fin, palabra, palabraFin, momento, intervalosHabla, hablaEn, avisoVoces, textoConCodigo,
    // mundo y primitivas
    crearMundo, mat, malla, caja, cilindro, icosaedro, cono, en,
    // escenario y objetos
    luces, cieloYCiudad, sala, escritorio, monitor, pedestal, documento, tarjeta, rack, escudo, pila,
    // personajes y actuación
    persona, agente, parpadeo, tipear, sellar, respirar,
    // cámara y etiquetas
    curva, camaraPorClaves, etiqueta,
  };
})();
