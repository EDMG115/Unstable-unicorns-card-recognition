"use strict";
const $ = (id) => document.getElementById(id);
const COLORS = {
  "Instantáneo": "#ef4a3c", "Mejora": "#f58a2e", "Desventaja": "#f2c62f", "Magia": "#8ccb3a",
  "Unicornio mágico": "#4cb8ea", "Unicornio básico": "#7a74e0", "Unicornio bebé": "#d65fc0",
};
const grab = document.createElement("canvas"); // fotograma que se envía
let ws, config, state, source = null, waiting = false, stream = null, boardImg = null, dragging = -1;

function status(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}
function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
const dot = (type) => { const d = el("span", "", "dot"); d.style.background = COLORS[type]; return d; };
const send = (msg) => { if (ws.readyState === 1) ws.send(JSON.stringify(msg)); };

function connect() {
  ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
  ws.onopen = () => { waiting = false; status("Listo. Inicia la cámara o prueba con una foto."); };
  ws.onclose = () => { status("Sin conexión con el servidor. Reintentando…", true); setTimeout(connect, 2000); };
  ws.onmessage = async (ev) => {
    const m = JSON.parse(ev.data);
    if (m.frame) waiting = false;
    if (m.error) return status(m.error, true);
    if (m.config) { config = m.config; fillForm(); }
    state = m;
    if (m.board) {
      const img = new Image();
      img.src = "data:image/jpeg;base64," + m.board;
      await img.decode();
      boardImg = img;
      status(`${m.cards.length} cartas · ${m.ms} ms por fotograma${m.busy ? " · movimiento detectado" : ""}`);
    }
    drawBoard(); drawScores(); drawLog();
  };
}

/* ---- Fuente de imagen ---- */
function stopCamera() {
  if (stream) stream.getTracks().forEach((t) => t.stop());
  stream = null;
  source = null;
}

const CAMERA_ERRORS = {
  NotAllowedError: "Permite el uso de la cámara en el navegador.",
  NotFoundError: "No se encontró ninguna cámara.",
  NotReadableError: "La cámara está ocupada. Cierra las otras pestañas o aplicaciones que la usen, o elige otra en Ajustes.",
  AbortError: "La cámara está ocupada o no responde. Cierra las otras pestañas o aplicaciones que la usen, o elige otra en Ajustes.",
  OverconstrainedError: "Esa cámara ya no está disponible. Elige otra en Ajustes.",
};

/* Abre la cámara y espera a que llegue el primer fotograma. */
async function openCamera(video) {
  const s = await navigator.mediaDevices.getUserMedia({ video });
  const v = document.createElement("video");
  let timer;
  try {
    v.muted = true; v.playsInline = true; v.srcObject = s;
    await Promise.race([
      v.play(),
      new Promise((_, no) => { timer = setTimeout(() => no(new Error("no envía imagen")), 6000); }),
    ]);
    return { s, v };
  } catch (e) {
    s.getTracks().forEach((t) => t.stop()); // si no, la cámara queda ocupada
    throw e;
  } finally { clearTimeout(timer); }
}

let starting = false;
async function startCamera() {
  if (starting) return;
  if (!navigator.mediaDevices) return listCameras();
  starting = true;
  $("start").disabled = $("device").disabled = true;
  stopCamera();
  status("Abriendo la cámara… Acepta el permiso si el navegador lo pide.");
  const id = $("device").value, device = id ? { deviceId: { exact: id } } : {};
  try {
    let cam;
    try {
      cam = await openCamera({ ...device, width: { ideal: 1280 }, height: { ideal: 720 } });
    } catch (e) {
      if (["NotAllowedError", "NotFoundError", "OverconstrainedError"].includes(e.name)) throw e;
      cam = await openCamera(id ? device : true); // segundo intento, con la resolución por defecto
    }
    stream = cam.s;
    source = { el: cam.v, w: cam.v.videoWidth, h: cam.v.videoHeight };
    const opened = stream;
    stream.getVideoTracks()[0].onended = () => {
      if (stream === opened) { stopCamera(); status("La cámara se desconectó.", true); }
    };
    status("Cámara abierta. Analizando…");
  } catch (e) {
    status(CAMERA_ERRORS[e.name] || `La cámara no funcionó: ${e.message}. Desconéctala y vuelve a conectarla, o elige otra en Ajustes.`, true);
  } finally {
    starting = false;
    $("start").disabled = $("device").disabled = false;
    await listCameras(); // con permiso ya se conocen los nombres
  }
}

async function listCameras() {
  if (!navigator.mediaDevices) return status("El navegador solo permite la cámara en localhost o con HTTPS.", true);
  const cams = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "videoinput");
  const current = stream ? stream.getVideoTracks()[0].getSettings().deviceId : $("device").value;
  $("device").replaceChildren(...cams.map((d, i) => new Option(d.label || `Cámara ${i + 1}`, d.deviceId)));
  if (current) $("device").value = current;
}

$("file").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  stopCamera();
  const img = new Image();
  img.src = URL.createObjectURL(f);
  try { await img.decode(); } catch { return status("No se pudo leer la imagen.", true); }
  source = { el: img, w: img.naturalWidth, h: img.naturalHeight };
};

setInterval(() => {
  if (!source || !config) return;
  const k = Math.min(1, 1280 / source.w);
  grab.width = Math.round(source.w * k); grab.height = Math.round(source.h * k);
  const g = grab.getContext("2d");
  if ($("flip").checked) { g.translate(grab.width, 0); g.scale(-1, 1); }
  g.drawImage(source.el, 0, 0, grab.width, grab.height);
  if ($("setup").open) drawCamera();
  if (!waiting && dragging < 0 && ws.readyState === 1) {
    waiting = true;
    grab.toBlob((b) => { if (b && ws.readyState === 1) ws.send(b); else waiting = false; }, "image/jpeg", 0.9);
  }
}, 100);

/* ---- Esquinas ---- */
function drawCamera() {
  const c = $("camera"), g = c.getContext("2d");
  if (c.width !== grab.width || c.height !== grab.height) { c.width = grab.width; c.height = grab.height; }
  g.drawImage(grab, 0, 0);
  const u = c.width / 640, p = config.corners.map(([x, y]) => [x * c.width, y * c.height]);
  g.strokeStyle = g.fillStyle = "#b79cff"; g.lineWidth = 2 * u;
  g.beginPath(); p.forEach((q) => g.lineTo(...q)); g.closePath(); g.stroke();
  g.font = `bold ${13 * u}px system-ui`; g.textAlign = "center"; g.textBaseline = "middle";
  p.forEach(([x, y], i) => {
    g.fillStyle = "#b79cff"; g.beginPath(); g.arc(x, y, 11 * u, 0, 7); g.fill();
    g.fillStyle = "#17151d"; g.fillText(i + 1, x, y);
  });
}
const pos = (e) => {
  const r = e.currentTarget.getBoundingClientRect();
  return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height].map((v) => Math.min(1, Math.max(0, v)));
};
$("camera").onpointerdown = (e) => {
  if (!config) return;
  const [x, y] = pos(e), d = config.corners.map((c) => Math.hypot(c[0] - x, c[1] - y));
  const i = d.indexOf(Math.min(...d));
  if (d[i] < 0.12) { dragging = i; e.currentTarget.setPointerCapture(e.pointerId); }
};
$("camera").onpointermove = (e) => { if (dragging >= 0) config.corners[dragging] = pos(e); };
$("camera").onpointerup = $("camera").onpointercancel = () => {
  if (dragging >= 0) { dragging = -1; send({ config: { corners: config.corners } }); }
};

/* ---- Tablero, marcador e historial ---- */
function drawBoard() {
  const c = $("board"), g = c.getContext("2d");
  if (!boardImg) return;
  if (c.width !== boardImg.width || c.height !== boardImg.height) { c.width = boardImg.width; c.height = boardImg.height; }
  g.drawImage(boardImg, 0, 0);
  g.setLineDash([10, 8]); g.strokeStyle = "#fff"; g.lineWidth = 2;
  for (const d of config.dividers) { g.beginPath(); g.moveTo(d * c.width, 0); g.lineTo(d * c.width, c.height); g.stroke(); }
  g.strokeStyle = "#ffffff70"; g.lineWidth = 1; // separación entre las dos filas de cada jugador
  for (const d of [config.dividers[0] / 2, (1 + config.dividers[1]) / 2]) { g.beginPath(); g.moveTo(d * c.width, 0); g.lineTo(d * c.width, c.height); g.stroke(); }
  g.font = "600 15px system-ui"; g.textAlign = "center"; g.textBaseline = "middle";
  for (const k of state.cards) {
    const p = k.quad.map(([x, y]) => [x * c.width, y * c.height]);
    g.setLineDash(k.seen ? [] : [5, 5]); g.strokeStyle = COLORS[k.type]; g.lineWidth = 4;
    g.beginPath(); p.forEach((q) => g.lineTo(...q)); g.closePath(); g.stroke();
    const w = g.measureText(k.type).width + 12;
    const x = Math.min(c.width - w / 2, Math.max(w / 2, p.reduce((s, q) => s + q[0], 0) / 4));
    const y = p.reduce((s, q) => s + q[1], 0) / 4;
    g.fillStyle = "#17151de6"; g.fillRect(x - w / 2, y - 12, w, 24);
    g.fillStyle = "#fff"; g.fillText(k.type, x, y);
  }
  g.setLineDash([]);
}
function drawScores() {
  $("scores").replaceChildren(...Object.entries(state.zones).map(([name, z]) => {
    const box = el("div", undefined, "zone" + (state.winner === name ? " winner" : ""));
    box.append(el("h2", name + (state.winner === name ? " · ¡Meta alcanzada!" : "")));
    if (name !== "Descarte") {
      const n = el("div", String(z.unicorns), "big");
      n.append(el("small", ` / ${config.goal} unicornios`));
      box.append(n, el("div", `Fila 1: ${z.rows[0]} · Fila 2: ${z.rows[1]}`, "rows"));
    }
    const ul = el("ul");
    for (const [t, n] of Object.entries(z.types)) { const li = el("li"); li.append(dot(t), `${t}: ${n}`); ul.append(li); }
    if (!ul.children.length) ul.append(el("li", name === "Descarte" ? "Pila vacía" : "Sin cartas"));
    box.append(ul);
    return box;
  }));
}
function drawLog() {
  $("log").replaceChildren(...state.events.slice().reverse().map((e) => {
    const li = el("li");
    li.append(el("time", new Date(e.t * 1000).toLocaleTimeString()), e.text);
    return li;
  }));
}

/* ---- Corregir una carta ---- */
$("board").onclick = (e) => {
  if (!state) return;
  const [x, y] = pos(e);
  const inside = (q) => q.reduce((r, [xi, yi], i) => {
    const [xj, yj] = q[(i + 3) % 4];
    return (yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi ? !r : r;
  }, false);
  const card = state.cards.find((k) => inside(k.quad));
  if (!card) return;
  $("types").replaceChildren(...Object.keys(COLORS).map((t) => {
    const b = el("button"); b.value = t; b.append(dot(t), t); return b;
  }));
  $("fix").onclose = () => { if ($("fix").returnValue) send({ correct: { id: card.id, type: $("fix").returnValue } }); };
  $("fix").returnValue = "";
  $("fix").showModal();
};

/* ---- Ajustes ---- */
function fillForm() {
  [$("bw").value, $("bh").value] = config.board_cm;
  [$("d1").value, $("d2").value] = config.dividers;
  $("goal").value = config.goal;
}
for (const id of ["bw", "bh", "d1", "d2", "goal"]) {
  $(id).onchange = () => {
    if (!$(id).checkValidity()) return $(id).reportValidity();
    send({ config: { board_cm: [+$("bw").value, +$("bh").value], dividers: [+$("d1").value, +$("d2").value], goal: +$("goal").value } });
  };
}
$("start").onclick = startCamera;
$("device").onchange = startCamera;
$("reset").onclick = () => { if (confirm("¿Borrar el historial y empezar de nuevo?")) send({ reset: true }); };
$("rotate").onclick = () => {
  const c = config.corners;
  send({ config: { corners: [c[2], c[3], c[0], c[1]] } });
  send({ reset: true });
};
$("colors").onclick = () => send({ reset_colors: true });

$("flip").checked = localStorage.getItem("flip") === "1";
$("flip").onchange = () => localStorage.setItem("flip", $("flip").checked ? "1" : "0");

connect();
listCameras();
