// Simulador de la cabeza InMoov (ADR-0013). JavaScript del navegador, sin librerías ni compilación.
// La cámara hace de ojos del robot: manda cuadros JPEG de 320×240 al borde (el mismo programa de la Pi, en el
// servidor), que detecta caras, decide a quién mirar y mueve el gemelo. La voz que suena mueve la boca.
"use strict";

const $ = (s) => document.querySelector(s);
const W = 320, H = 240;
const WS_BASE = `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}`;
const CADA_MS = 100; // ≤ 10 cuadros por segundo: lo que se espera de YuNet en la Pi 3B (RF-05 pide 8)

if (!window.isSecureContext || !navigator.mediaDevices) $("#aviso").hidden = false;

// ------------------------------------------------------------------ visor 3D del gemelo (mismo origen)
$("#visor").src = `/visor/?ds=foxglove-websocket&ds.url=${encodeURIComponent(WS_BASE + "/puente")}`;

// ------------------------------------------------------------------ conexión con el borde
let ws = null;
let enVuelo = false; // ¿hay un cuadro esperando respuesta? (se manda uno a la vez: así no se acumula atraso)
let enviadoEn = 0;
let cuadros = 0;
let ultima = null;

function marcar(sel, ok, texto) {
  const el = $(sel);
  el.textContent = texto;
  el.className = ok ? "ok" : "mal";
}

function conectar() {
  ws = new WebSocket(WS_BASE + "/ws/vision");
  ws.onopen = () => marcar("#con-borde", true, "conectado");
  ws.onclose = (e) => {
    enVuelo = false;
    if (e.code === 4000) {
      marcar("#con-borde", false, e.reason); // otro navegador tomó el control: no se reconecta solo
      return;
    }
    marcar("#con-borde", false, "desconectado; reintento en 2 s");
    setTimeout(conectar, 2000);
  };
  ws.onmessage = (e) => {
    const r = JSON.parse(e.data);
    if (r.tipo !== "vision") return;
    enVuelo = false;
    ultima = r;
    cuadros++;
    // Durante una conversación manda el estado de la voz (escuchando, pensando, hablando); si no, el de la cara.
    const voz = window.simulador && window.simulador.voz;
    $("#estado").textContent = voz && voz !== "atencion" ? voz : r.estado;
    $("#ms").textContent = r.ms.toFixed(0);
  };
}
conectar();
setInterval(() => {
  $("#fps").textContent = cuadros;
  cuadros = 0;
}, 1000);

// ------------------------------------------------------------------ cámara (o un video de prueba)
const video = $("#video");
const vista = $("#vista").getContext("2d");
const lienzo = Object.assign(document.createElement("canvas"), { width: W, height: H });
const lctx = lienzo.getContext("2d");
let camara = null;

function apagar() {
  if (camara) camara.getTracks().forEach((t) => t.stop());
  camara = null;
  video.pause();
  video.removeAttribute("src");
  video.srcObject = null;
  ultima = null;
  $("#btn-camara").textContent = "Encender cámara";
}

$("#btn-camara").onclick = async () => {
  if (camara || video.src) return apagar();
  try {
    camara = await navigator.mediaDevices.getUserMedia({ video: { width: W, height: H, frameRate: 15 }, audio: false });
  } catch (err) {
    alert("No se pudo abrir la cámara: " + err.message);
    return;
  }
  video.srcObject = camara;
  await video.play();
  $("#btn-camara").textContent = "Apagar cámara";
};

$("#archivo").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  apagar();
  video.src = URL.createObjectURL(f);
  video.loop = true;
  await video.play();
  $("#btn-camara").textContent = "Detener video";
};

function dibujarCaras(r) {
  for (const c of r.caras) {
    const lado = c.ancho * W;
    const cx = (1 - (c.x + 1) / 2) * W; // espejado, como la vista
    const cy = (1 - (c.y + 1) / 2) * H; // y crece hacia arriba en el contrato
    vista.strokeStyle = vista.fillStyle = c.track === r.objetivo ? "#2ecc71" : "#f1c40f";
    vista.lineWidth = 2;
    vista.strokeRect(cx - lado / 2, cy - lado * 0.6, lado, lado * 1.2);
    vista.font = "12px system-ui";
    vista.fillText(`${c.dist_m.toFixed(1)} m`, cx - lado / 2, cy - lado * 0.6 - 4);
  }
}

setInterval(() => {
  const hay = video.readyState >= 2 && !video.paused;
  vista.fillStyle = "#333";
  vista.fillRect(0, 0, W, H);
  if (!hay) {
    vista.fillStyle = "#bbb";
    vista.font = "14px system-ui";
    vista.fillText("Cámara apagada", 110, 125);
    return;
  }
  vista.save();
  vista.translate(W, 0);
  vista.scale(-1, 1); // espejo: más natural para quien se mira
  vista.drawImage(video, 0, 0, W, H);
  vista.restore();
  if (ultima) dibujarCaras(ultima);
  const ahora = performance.now();
  if (enVuelo && ahora - enviadoEn > 2000) enVuelo = false; // se perdió una respuesta: sigue igual
  if (!enVuelo && ws && ws.readyState === 1 && ahora - enviadoEn >= CADA_MS) {
    lctx.drawImage(video, 0, 0, W, H); // sin espejar: así ve una cámara de verdad
    enVuelo = true;
    enviadoEn = ahora;
    lienzo.toBlob(
      (b) => {
        if (b && ws.readyState === 1) ws.send(b);
        else enVuelo = false;
      },
      "image/jpeg",
      0.8,
    );
  }
}, 33);

// ------------------------------------------------------------------ boca: la voz que suena mueve la mandíbula
// Cada voz (la del robot o la de prueba) se mide ANTES de un retardo y se escucha DESPUÉS. Así la boca del gemelo,
// que tarda en llegar al visor, parte antes que el sonido: es mejor la boca adelantada que atrasada
// (ITU-R BT.1359: un atraso del sonido se nota desde ~125 ms; un adelanto, desde ~45 ms).
let audio = null;

function cadenaAudio() {
  if (audio) return audio;
  const ctx = new AudioContext();
  const analizador = ctx.createAnalyser();
  analizador.fftSize = 1024; // ventana de ≈ 21 ms a 48 kHz (Ishi et al. 2012 usan 32 ms)
  const retardo = ctx.createDelay(1.0);
  retardo.delayTime.value = Number($("#adelanto").value) / 1000;
  retardo.connect(ctx.destination);
  audio = { ctx, analizador, retardo, buf: new Float32Array(analizador.fftSize), hasta: 0 };
  return audio;
}

function conectarVoz(nodo, duracionMs) {
  const a = cadenaAudio();
  nodo.connect(a.analizador);
  nodo.connect(a.retardo);
  a.hasta = Math.max(a.hasta, performance.now() + duracionMs);
}

$("#adelanto").oninput = (e) => {
  $("#adelanto-ms").textContent = e.target.value;
  if (audio) audio.retardo.delayTime.value = Number(e.target.value) / 1000;
};

$("#btn-boca").onclick = async () => {
  const a = cadenaAudio();
  await a.ctx.resume();
  const t = a.ctx.currentTime + 0.05;
  // 3 s de «sílabas» a 4 por segundo, el ritmo típico del habla: la mandíbula debe abrir y cerrar a ese ritmo.
  const voz = a.ctx.createOscillator();
  voz.type = "sawtooth";
  voz.frequency.value = 140;
  const silabas = a.ctx.createGain();
  silabas.gain.setValueAtTime(0, t);
  for (let i = 0; i < 12; i++) {
    const t0 = t + i * 0.25;
    silabas.gain.setValueAtTime(0, t0);
    silabas.gain.linearRampToValueAtTime(0.3, t0 + 0.05);
    silabas.gain.linearRampToValueAtTime(0, t0 + 0.2);
  }
  voz.connect(silabas);
  conectarVoz(silabas, 3500);
  voz.start(t);
  voz.stop(t + 3.05);
};

setInterval(() => {
  if (!audio || performance.now() > audio.hasta || !ws || ws.readyState !== 1) return;
  audio.analizador.getFloatTimeDomainData(audio.buf);
  let s = 0;
  for (const x of audio.buf) s += x * x;
  const db = 10 * Math.log10(s / audio.buf.length + 1e-12);
  const nivel = Math.min(1, Math.max(0, (db + 50) / 35)); // −50 dBFS: cerrada; −15 dBFS: abierta del todo
  ws.send(JSON.stringify({ tipo: "boca", nivel: Math.round(nivel * 100) / 100 }));
  $("#nivel").value = nivel;
}, 33);

// ------------------------------------------------------------------ conversación (servicio de voz)
// Se completa en voz.js cuando el servicio de voz está encendido (ADR-0013).
window.simulador = { conectarVoz, cadenaAudio, marcar, voz: null };
