// Conversación con el robot (ADR-0007, ADR-0013): el micrófono va al servicio de voz y su respuesta suena aquí,
// pasando por la misma cadena que mueve la boca del gemelo (app.js).
"use strict";
(() => {
  const $ = (s) => document.querySelector(s);
  const WS = `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/voz`;
  const SALIDA_HZ = 24000;
  const sim = window.simulador;
  let ws = null, ctxMic = null, nodo = null, flujo = null, siguiente = 0, aviso = null;
  const fuentes = new Set();

  function linea(quien, texto) {
    const p = document.createElement("p");
    p.style.margin = "4px 0";
    p.innerHTML = `<b>${quien}:</b> `;
    p.append(texto);
    $("#dialogo").append(p);
    $("#dialogo").scrollTop = 1e9;
  }

  function robotHablando() {
    const a = sim.cadenaAudio();
    return performance.now() < a.hasta;
  }

  function reproducir(datos) {
    const a = sim.cadenaAudio();
    const pcm = new Int16Array(datos);
    const f = new Float32Array(pcm.length);
    for (let i = 0; i < pcm.length; i++) f[i] = pcm[i] / 32768;
    const b = a.ctx.createBuffer(1, f.length, SALIDA_HZ);
    b.copyToChannel(f, 0);
    const src = a.ctx.createBufferSource();
    src.buffer = b;
    const ahora = a.ctx.currentTime;
    if (siguiente < ahora + 0.02) siguiente = ahora + 0.08; // colchón chico para que no se corte entre trozos
    const adelanto = Number($("#adelanto").value);
    sim.conectarVoz(src, (siguiente - ahora + b.duration) * 1000 + adelanto + 300);
    src.start(siguiente);
    siguiente += b.duration;
    fuentes.add(src);
    src.onended = () => fuentes.delete(src);
  }

  function callar() {
    for (const s of fuentes) s.stop();
    fuentes.clear();
    siguiente = 0;
    sim.cadenaAudio().hasta = 0;
  }

  const NOMBRES = { atencion: "habla cuando quieras", escuchando: "escuchando…", pensando: "pensando…", hablando: "hablando…" };

  function evento(m) {
    if (m.tipo === "estado") {
      sim.voz = m.estado; // app.js lo muestra arriba mientras dura la conversación
      $("#con-voz").textContent = NOMBRES[m.estado] || m.estado;
    } else if (m.tipo === "texto") linea(m.quien === "robot" ? "Robot" : "Tú", m.texto);
    else if (m.tipo === "latencia") $("#latencia").textContent = `respondió en ${(m.ms / 1000).toFixed(1)} s`;
    else if (m.tipo === "interrumpir") callar();
  }

  async function iniciar() {
    flujo = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    ctxMic = new AudioContext(); // a la frecuencia del micrófono; microfono.js la baja a 16 kHz
    await ctxMic.audioWorklet.addModule("microfono.js");
    nodo = new AudioWorkletNode(ctxMic, "microfono");
    const mudo = ctxMic.createGain();
    mudo.gain.value = 0; // se conecta a la salida solo para que el navegador lo procese; no se escucha
    ctxMic.createMediaStreamSource(flujo).connect(nodo).connect(mudo).connect(ctxMic.destination);
    await sim.cadenaAudio().ctx.resume();
    ws = new WebSocket(WS);
    ws.binaryType = "arraybuffer";
    ws.onopen = () => sim.marcar("#con-voz", true, "conectada: habla cuando quieras");
    ws.onmessage = (e) => (typeof e.data === "string" ? evento(JSON.parse(e.data)) : reproducir(e.data));
    ws.onclose = (e) => {
      sim.marcar("#con-voz", false, e.code === 1000 || e.code === 1005 ? "terminada" : `se cortó (${e.code})`);
      colgar();
    };
    nodo.port.onmessage = (e) => {
      if (ws && ws.readyState === 1) ws.send(e.data);
    };
    aviso = setInterval(() => nodo.port.postMessage({ silencio: robotHablando() }), 50);
    $("#btn-voz").textContent = "Terminar conversación";
  }

  function colgar() {
    clearInterval(aviso);
    if (ws && ws.readyState <= 1) ws.close();
    ws = null;
    if (flujo) flujo.getTracks().forEach((t) => t.stop());
    if (ctxMic) ctxMic.close();
    flujo = ctxMic = nodo = null;
    sim.voz = null;
    callar();
    $("#btn-voz").textContent = "Hablar con el robot";
  }

  $("#btn-voz").onclick = async () => {
    if (ws) return colgar();
    try {
      await iniciar();
    } catch (err) {
      alert("No se pudo abrir el micrófono: " + err.message);
      colgar();
    }
  };
})();
