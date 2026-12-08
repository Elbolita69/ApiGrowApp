// =====================================================================
// GrowApp - configuracion del ESP32
// Copia este archivo como "config.h" en la misma carpeta y completa los
// datos. config.h NO se sube al repositorio (tiene la clave WiFi y la
// clave del dispositivo).
// =====================================================================
#pragma once

// ---------------- WiFi (el ESP32 solo usa redes de 2.4 GHz) ----------------
#define WIFI_SSID      "NombreDeTuRed"
#define WIFI_PASSWORD  "ClaveDeTuRed"

// ---------------- API ----------------
// API_URL: la API principal. Con la de Render (internet) el ESP32 funciona
//   solo con alimentacion, sin ninguna PC encendida, y se controla desde
//   cualquier casa.
// API_URL_RESPALDO: si la principal no responde (o es una version vieja),
//   se usa esta. "auto" = busca sola la PC de esta red WiFi donde corre la
//   API. Cada 5 minutos se vuelve a probar la principal.
// Otras opciones: "auto" o una direccion fija como "http://192.168.1.50:8000".
#define API_URL           "https://apigrowapp.onrender.com"
#define API_URL_RESPALDO  "auto"
// Puerto UDP del descubrimiento automatico (igual a DISCOVERY_PORT de la API).
#define PUERTO_DESCUBRIMIENTO 42420
// Debe ser IGUAL a DEVICE_KEY del archivo .env de la API (o de Render).
#define DEVICE_KEY  "pega-aqui-la-clave-del-dispositivo"

// ---------------- IDs en GrowApp ----------------
// Se ven en la pagina web: modulo Sensores y modulo Actuadores (columna #).
#define GREENHOUSE_ID       1   // invernadero donde esta el ESP32
#define SENSOR_TEMP_ID      0   // sensor tipo "temperatura"   (DHT22)
#define SENSOR_HUM_ID       0   // sensor tipo "humedad"       (DHT22)
#define SENSOR_SUELO_ID     0   // sensor tipo "humedad_suelo" (capacitivo)
#define ACTUADOR_BOMBA_ID   0   // actuador tipo "bomba_agua"
#define ACTUADOR_LUZ_ID     0   // actuador tipo "luz_artificial" (tira LED)

// ---------------- Pines ----------------
#define PIN_DHT          4    // DATA del DHT22
#define PIN_SUELO        34   // AO del modulo del sensor de suelo (HW-103). Usar un pin ADC1
                              // (32-39): los ADC2 no funcionan con WiFi activo.
#define PIN_RELE_BOMBA   26
#define PIN_RELE_LUZ     27
// Como se activa cada salida:
//  - Modulo MOSFET (bornes VIN+/VIN-/OUT+/OUT-, pines TRIG/PWM y GND):
//    se activa con HIGH -> false.
//  - Modulo de rele (bornes NO/COM/NC, pines IN/VCC/GND): la mayoria se
//    activa con LOW -> true.
#define BOMBA_ACTIVO_EN_BAJO  false   // bomba con modulo MOSFET
#define LUZ_ACTIVO_EN_BAJO    true    // tira LED con modulo de rele

// ---------------- Calibracion del sensor de suelo ----------------
// Mira el "crudo" en el Monitor Serie: sensor al aire = SECO, sensor dentro
// de un vaso de agua = MOJADO. Copia aqui esos dos numeros.
#define SUELO_CRUDO_SECO    4095
#define SUELO_CRUDO_MOJADO  1400

// ---------------- Tiempos ----------------
#define INTERVALO_LECTURA_S   60    // cada cuanto se envian lecturas
#define INTERVALO_CONSULTA_S  5     // cada cuanto se pregunta por la bomba y la luz
// Seguridad: la bomba se apaga sola si lleva encendida este tiempo, aunque
// nadie la apague desde la web (evita inundar si se pierde la conexion).
#define BOMBA_MAX_ENCENDIDA_S 60
// Si no hay respuesta del servidor durante este tiempo, se apaga la bomba.
#define BOMBA_APAGAR_SIN_RED_S 30
// Si pasa este tiempo sin ninguna respuesta de la API, el ESP32 se reinicia solo.
#define REINICIAR_SIN_API_S   600

// LED azul de la placa: fijo = conectado con la API, parpadea = sin conexion.
#define PIN_LED_ESTADO   2
