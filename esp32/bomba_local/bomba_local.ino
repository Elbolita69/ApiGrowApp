// =====================================================================
// Prueba LOCAL de la bomba (sin WiFi, sin servidor, sin escribir nada)
//
// La bomba se ENCIENDE 3 segundos y se APAGA 5 segundos, para siempre.
// El LED azul "D2" de la placa se prende mientras la bomba DEBERIA estar
// encendida: si la bomba funciona al reves que el LED (anda 5 s y para 3 s),
// cambia RELE_ACTIVO_EN_BAJO de true a false y vuelve a subir.
//
// Conexion: rele IN -> D26, VCC -> 5V, GND -> GND
//           5V -> COM del rele, NO del rele -> rojo de la bomba,
//           negro de la bomba -> GND
// =====================================================================

#define PIN_RELE   26
#define PIN_LED    2      // LED azul "D2" de la placa

#define RELE_ACTIVO_EN_BAJO  true

#define SEGUNDOS_ENCENDIDA   3
#define SEGUNDOS_APAGADA     5

unsigned long ciclo = 0;

// El rele se activa con LOW, pero los 3,3 V del ESP32 no alcanzan para
// apagarlo (el modulo necesita casi 5 V en IN). Por eso, para APAGAR, el pin
// se deja "desconectado" (INPUT): la resistencia del modulo sube IN a su VCC
// y el rele se suelta, igual que al quitar el cable.
void bomba(bool encender) {
  if (RELE_ACTIVO_EN_BAJO) {
    if (encender) {
      pinMode(PIN_RELE, OUTPUT);
      digitalWrite(PIN_RELE, LOW);
    } else {
      pinMode(PIN_RELE, INPUT);
    }
  } else {
    pinMode(PIN_RELE, OUTPUT);
    digitalWrite(PIN_RELE, encender ? HIGH : LOW);
  }
  digitalWrite(PIN_LED, encender ? HIGH : LOW);
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  bomba(false);
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== Prueba local de la bomba ===");
  Serial.printf("Encendida %d s / apagada %d s. LED azul = bomba encendida.\n",
                SEGUNDOS_ENCENDIDA, SEGUNDOS_APAGADA);
}

void loop() {
  ciclo++;
  Serial.printf("Ciclo %lu: bomba ENCENDIDA\n", ciclo);
  bomba(true);
  delay(SEGUNDOS_ENCENDIDA * 1000UL);

  Serial.printf("Ciclo %lu: bomba APAGADA\n", ciclo);
  bomba(false);
  delay(SEGUNDOS_APAGADA * 1000UL);
}
