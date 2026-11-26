// prueba_cuello: verifica la misión M-01 (cuello en el segundo PCA9685).
// No es el firmware del robot: solo comprueba el cableado, servo por servo.
//
// Uso: carga el sketch en el Uno, abre el monitor serial a 115200 baudios
// (fin de línea: "Nueva línea") y escribe una letra:
//   e        escanea el bus I2C (deben aparecer 0x40, 0x41 y 0x70)
//   0 a 3    mueve el servo de ese canal del PCA 0x41: 90° → 95° → 90°, lento
//   n        deja los 4 servos del cuello en 90°
//
// Al encender no mueve nada. El primer pulso que recibe un servo lo lleva a
// 90° de golpe, así que la primera vez sujeta la cabeza con la mano.
// Licencia: GPL-3.0, como todo firmware/ (ver ADR-0006).

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const uint8_t DIR_CUELLO = 0x41;     // puente A0 soldado
const int US_0_GRADOS = 544;         // mismo rango que la librería Servo del
const int US_180_GRADOS = 2400;      // Arduino, que movía el cuello hasta hoy
const int NEUTRO = 90;
const int PRUEBA = 95;               // solo 5° para no forzar los pistones
const int MS_POR_GRADO = 40;         // lento: 5° en 0,2 s

const char *NOMBRES[4] = {"01 cuello izquierdo", "02 cuello derecho",
                          "03 cuello adelante", "20 giro del cuello"};

Adafruit_PWMServoDriver cuello(DIR_CUELLO);
int posicion[4] = {-1, -1, -1, -1};  // -1: todavía no recibe pulso

int gradosAMicros(int grados) {
  return map(grados, 0, 180, US_0_GRADOS, US_180_GRADOS);
}

void poner(uint8_t canal, int grados) {
  cuello.writeMicroseconds(canal, gradosAMicros(grados));
  posicion[canal] = grados;
}

void moverLento(uint8_t canal, int destino) {
  if (posicion[canal] < 0) {
    poner(canal, NEUTRO);            // primer pulso: salto a 90°
    delay(500);
  }
  while (posicion[canal] != destino) {
    poner(canal, posicion[canal] + (destino > posicion[canal] ? 1 : -1));
    delay(MS_POR_GRADO);
  }
}

void escanear() {
  Serial.println(F("Escaneando el bus I2C..."));
  uint8_t encontrados = 0;
  for (uint8_t dir = 1; dir < 127; dir++) {
    Wire.beginTransmission(dir);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("  responde 0x"));
      if (dir < 16) Serial.print('0');
      Serial.println(dir, HEX);
      encontrados++;
    }
  }
  if (encontrados == 0) Serial.println(F("  nada: revisa SDA (A4), SCL (A5), VCC y GND"));
}

void probar(uint8_t canal) {
  Serial.print(F("Canal "));
  Serial.print(canal);
  Serial.print(F(" = servo "));
  Serial.print(NOMBRES[canal]);
  Serial.println(F(": 90 -> 95 -> 90"));
  moverLento(canal, NEUTRO);
  moverLento(canal, PRUEBA);
  delay(300);
  moverLento(canal, NEUTRO);
  Serial.println(F("  listo. ¿Se movió el servo correcto?"));
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  cuello.begin();
  cuello.setOscillatorFrequency(27000000);
  cuello.setPWMFreq(50);
  Serial.println(F("prueba_cuello (M-01). Escribe e, 0, 1, 2, 3 o n."));
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'e') escanear();
  else if (c >= '0' && c <= '3') probar(c - '0');
  else if (c == 'n') {
    for (uint8_t canal = 0; canal < 4; canal++) moverLento(canal, NEUTRO);
    Serial.println(F("Cuello en 90 grados."));
  }
}
