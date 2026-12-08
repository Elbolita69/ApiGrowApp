// =====================================================================
// GrowApp - prueba de la bomba (sin WiFi ni API)
//
// Sirve para comprobar el cableado del rele y saber si se activa con
// HIGH o con LOW. Abre el Monitor Serie a 115200 y escribe:
//   1  -> encender la bomba
//   0  -> apagar la bomba
//   h  -> poner el pin en HIGH (prueba manual)
//   l  -> poner el pin en LOW  (prueba manual)
//   a  -> modo automatico: 3 s encendida / 5 s apagada, 3 veces
// =====================================================================

#define PIN_RELE_BOMBA 26

// Cambia a false si al escribir "h" el rele hace clic y la bomba arranca
// (rele que se activa con HIGH). Usa el mismo valor en config.h.
#define RELE_ACTIVO_EN_BAJO true

// Con rele activo en LOW alimentado a 5 V, los 3,3 V del ESP32 no lo sueltan:
// para APAGAR se deja el pin "desconectado" (INPUT), igual que el firmware.
void bomba(bool encender) {
  if (RELE_ACTIVO_EN_BAJO) {
    if (encender) {
      pinMode(PIN_RELE_BOMBA, OUTPUT);
      digitalWrite(PIN_RELE_BOMBA, LOW);
    } else {
      pinMode(PIN_RELE_BOMBA, INPUT);
    }
  } else {
    pinMode(PIN_RELE_BOMBA, OUTPUT);
    digitalWrite(PIN_RELE_BOMBA, encender ? HIGH : LOW);
  }
  Serial.printf("Bomba %s\n", encender ? "ENCENDIDA" : "APAGADA");
}

void setup() {
  Serial.begin(115200);
  bomba(false);
  delay(300);
  Serial.println("\n=== Prueba de bomba ===");
  Serial.println("Escribe 1 (encender), 0 (apagar), h (pin HIGH), l (pin LOW), a (automatico)");
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  switch (c) {
    case '1': bomba(true); break;
    case '0': bomba(false); break;
    case 'h': pinMode(PIN_RELE_BOMBA, OUTPUT); digitalWrite(PIN_RELE_BOMBA, HIGH); Serial.println("Pin en HIGH: ¿hizo clic el rele?"); break;
    case 'l': pinMode(PIN_RELE_BOMBA, OUTPUT); digitalWrite(PIN_RELE_BOMBA, LOW);  Serial.println("Pin en LOW: ¿hizo clic el rele?"); break;
    case 'a':
      for (int i = 1; i <= 3; i++) {
        Serial.printf("Ciclo %d de 3\n", i);
        bomba(true);  delay(3000);
        bomba(false); delay(5000);
      }
      Serial.println("Fin del modo automatico.");
      break;
  }
}
