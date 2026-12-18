// AudioWorklet del micrófono: baja el audio a 16 kHz y lo entrega en PCM de 16 bits, en bloques de 20 ms
// (320 muestras). El cambio de frecuencia se hace aquí, y no pidiendo un AudioContext de 16 kHz, porque Firefox no
// deja conectar un micrófono de 48 kHz a un contexto de otra frecuencia.
// Mientras el robot habla manda silencio (half-duplex, como la cabeza real sin el arreglo XVF3800: ADR-0010).
const SALIDA_HZ = 16000;

class Microfono extends AudioWorkletProcessor {
  constructor() {
    super();
    this.paso = sampleRate / SALIDA_HZ; // muestras de entrada por muestra de salida (3 a 48 kHz)
    this.t = 0; // posición de la próxima muestra de salida, en muestras del bloque actual
    this.previa = 0; // última muestra del bloque anterior (para interpolar entre bloques)
    this.bloque = new Int16Array(320);
    this.n = 0;
    this.silencio = false;
    this.port.onmessage = (e) => {
      this.silencio = e.data.silencio;
    };
    // Pasabajos Butterworth de 4.º orden en 6,5 kHz (dos secciones de la receta RBJ): lo que está sobre 8 kHz no se
    // dobla al bajar a 16 kHz. Medido en Node (18 dic): un tono de 12 kHz baja 27 dB y uno de 1 kHz pasa igual.
    this.etapas = [0.5412, 1.3066].map((q) => {
      const w = (2 * Math.PI * 6500) / sampleRate;
      const alfa = Math.sin(w) / (2 * q);
      const c = Math.cos(w);
      const a0 = 1 + alfa;
      return { b0: (1 - c) / 2 / a0, b1: (1 - c) / a0, b2: (1 - c) / 2 / a0, a1: (-2 * c) / a0, a2: (1 - alfa) / a0,
        x1: 0, x2: 0, y1: 0, y2: 0 };
    });
    this.filtrar = sampleRate > SALIDA_HZ;
  }

  emitir(s) {
    const v = this.silencio ? 0 : Math.max(-1, Math.min(1, s));
    this.bloque[this.n++] = v < 0 ? v * 0x8000 : v * 0x7fff;
    if (this.n === this.bloque.length) {
      this.port.postMessage(this.bloque.buffer, [this.bloque.buffer]);
      this.bloque = new Int16Array(320);
      this.n = 0;
    }
  }

  process(entradas) {
    const canal = entradas[0][0];
    if (!canal) return true;
    let x = canal;
    if (this.filtrar) {
      x = Float32Array.from(canal);
      for (const e of this.etapas) {
        for (let i = 0; i < x.length; i++) {
          const y = e.b0 * x[i] + e.b1 * e.x1 + e.b2 * e.x2 - e.a1 * e.y1 - e.a2 * e.y2;
          e.x2 = e.x1;
          e.x1 = x[i];
          e.y2 = e.y1;
          e.y1 = y;
          x[i] = y;
        }
      }
    }
    // Interpolación lineal: la muestra de salida en la posición t mezcla las dos de entrada que la rodean
    // (la posición −1 es la última del bloque anterior).
    const N = x.length;
    while (this.t <= N - 1) {
      const i = Math.floor(this.t);
      const f = this.t - i;
      const a = i < 0 ? this.previa : x[i];
      const b = i + 1 < N ? x[i + 1] : a;
      this.emitir(a + (b - a) * f);
      this.t += this.paso;
    }
    this.t -= N;
    this.previa = x[N - 1];
    return true;
  }
}
registerProcessor("microfono", Microfono);
