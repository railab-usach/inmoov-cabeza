// Mide cuánto tarda el robot en responder, con preguntas grabadas en vez del micrófono. Así se midieron los turnos
// del 18 dic (docs/bitacora/2026-12-18-simulador.md); sirve para comparar, por ejemplo, la CPU del servidor con la GPU
// de norea-node (LLM_BASE_URL).
//
// 1. En el servidor, graba las preguntas y déjalas junto a la página (no se suben a git):
//      cd /srv/inmoov-cabeza/servidor/simulador
//      sudo docker exec -i inmoov-simulador-voz-1 python - < herramientas/voces_de_prueba.py
//      for i in 1 2 3; do sudo docker cp inmoov-simulador-voz-1:/tmp/pregunta$i.wav web/; done
// 2. Con el túnel abierto, entra a http://localhost:8092, abre la consola del navegador (F12) y pega este archivo.
//    Usa tu cámara; para usar una foto, déjala como web/prueba-cara.jpg y cambia CARA (solo fotos con permiso).
// 3. Al final imprime una tabla con lo que midió el servidor en cada turno (desde que la persona calla hasta que el
//    robot habla) y el diálogo, para ver si entendió y qué respondió.
// 4. Borra de web/ los wav (y la foto): no son parte del repo.
(async () => {
  const CARA = null; // o "prueba-cara.jpg"
  const RONDAS = 3;
  const espera = (ms) => new Promise((r) => setTimeout(r, ms));
  const hasta = async (condicion, ms = 30000) => {
    const t = performance.now();
    while (!condicion() && performance.now() - t < ms) await espera(100);
  };
  const $ = (s) => document.querySelector(s);
  const sim = window.simulador;

  // Las preguntas entran por un micrófono falso; la cámara es la real o una foto.
  const ctx = new AudioContext();
  const microfono = ctx.createMediaStreamDestination();
  const preguntas = [];
  for (const n of [1, 2, 3]) {
    const r = await fetch(`pregunta${n}.wav`);
    if (!r.ok) throw new Error(`Falta web/pregunta${n}.wav (paso 1 de arriba)`);
    preguntas.push(await ctx.decodeAudioData(await r.arrayBuffer()));
  }
  let foto = null;
  if (CARA) {
    const img = new Image();
    img.src = CARA;
    await img.decode();
    const lienzo = Object.assign(document.createElement("canvas"), { width: 320, height: 240 });
    const pincel = lienzo.getContext("2d");
    setInterval(() => pincel.drawImage(img, 0, 0, 320, 240), 50);
    foto = lienzo.captureStream(15);
  }
  const pedir = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  navigator.mediaDevices.getUserMedia = async (c) => (c.video ? (foto ?? pedir(c)) : microfono.stream);

  // Libre: la conversación dice «habla cuando quieras» y ya no suena la voz del robot (el micrófono vuelve a oír).
  const libre = () =>
    $("#con-voz").textContent.includes("habla cuando quieras") && performance.now() > sim.cadenaAudio().hasta + 500;
  $("#btn-camara").click();
  await espera(2500);
  $("#btn-voz").click();
  await espera(2500);

  const turnos = [];
  for (let ronda = 1; ronda <= RONDAS; ronda++) {
    for (const [i, audio] of preguntas.entries()) {
      await hasta(libre);
      $("#latencia").textContent = "";
      await ctx.resume();
      const fuente = ctx.createBufferSource();
      fuente.buffer = audio;
      fuente.connect(microfono);
      fuente.start();
      await hasta(() => $("#latencia").textContent);
      turnos.push({ ronda, pregunta: i + 1, servidor: $("#latencia").textContent || "no respondió en 30 s" });
      await espera(1000);
      await hasta(libre);
      await espera(2000);
    }
  }
  console.table(turnos);
  console.log($("#dialogo").innerText);
  return turnos;
})();
