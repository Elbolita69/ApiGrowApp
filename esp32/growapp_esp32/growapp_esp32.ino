// =====================================================================
// GrowApp - firmware del ESP32
//
// Sensores:   DHT22 (temperatura y humedad del aire)
//             sensor de humedad de suelo (resistivo HW-080 + modulo HW-103, salida AO)
// Actuadores: bomba de agua (modulo MOSFET) y tira de luz LED (modulo de rele)
//
// Funcionamiento:
//   1. Envia las lecturas a la API cada "intervalo de lectura" (el que se
//      configura en la web, Parametros del invernadero; si no hay, el de
//      config.h):
//        POST /dispositivos/lecturas   (cabecera X-Device-Key)
//      La API las guarda y crea alertas si pasan los umbrales del invernadero.
//   2. Cada INTERVALO_CONSULTA_S pregunta el estado deseado de los actuadores:
//        GET /dispositivos/estado?greenhouse_id=N
//      Si alguien pulso "Encender" en la pagina web, aqui se activa el rele.
//      Esa consulta tambien le dice a la web que el ESP32 esta "En linea".
//   3. Seguridad de la bomba: se apaga sola al cumplir BOMBA_MAX_ENCENDIDA_S o
//      si se pierde la conexion, y lo informa a la API:
//        POST /dispositivos/actuadores/{id}/estado
//   4. El WiFi se reconecta en segundo plano (el programa nunca se queda
//      trabado esperando la red) y, si pasan REINICIAR_SIN_API_S sin hablar
//      con la API, el ESP32 se reinicia solo.
//
// LED azul de la placa (D2): encendido = conectado con la API;
//                            parpadeando = sin WiFi o sin respuesta de la API.
//
// Librerias (Arduino IDE > Herramientas > Administrar bibliotecas):
//   - "DHT sensor library" de Adafruit (instala tambien "Adafruit Unified Sensor")
//   - "ArduinoJson" de Benoit Blanchon (version 7)
// Placa: "ESP32 Dev Module" (paquete "esp32" de Espressif en el Gestor de placas)
// =====================================================================

#if __has_include("config.h")
#include "config.h"
#else
#error "Falta config.h: copia config.example.h como config.h y completa tus datos."
#endif

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <WiFiUdp.h>
#include <ArduinoJson.h>
#include <DHT.h>

// Valores por defecto por si el config.h es de una version anterior.
#ifndef PIN_LED_ESTADO
#define PIN_LED_ESTADO 2
#endif
#ifndef API_URL_RESPALDO
#define API_URL_RESPALDO ""
#endif
#ifndef PUERTO_DESCUBRIMIENTO
#define PUERTO_DESCUBRIMIENTO 42420
#endif
#ifndef REINICIAR_SIN_API_S
#define REINICIAR_SIN_API_S 600
#endif
// config.h antiguo con un solo RELE_ACTIVO_EN_BAJO para las dos salidas.
#ifndef BOMBA_ACTIVO_EN_BAJO
#define BOMBA_ACTIVO_EN_BAJO RELE_ACTIVO_EN_BAJO
#endif
#ifndef LUZ_ACTIVO_EN_BAJO
#define LUZ_ACTIVO_EN_BAJO RELE_ACTIVO_EN_BAJO
#endif

// Se prueba como DHT22 y, si da valores imposibles, como DHT11 (el azul, que
// se confunde facil con el DHT22 blanco). El que funcione se recuerda.
DHT dht22(PIN_DHT, DHT22);
DHT dht11(PIN_DHT, DHT11);
int tipoDht = 0;  // 0 = sin detectar, 22 o 11

bool dhtValido(float t, float h, bool esDht11) {
  if (isnan(t) || isnan(h)) return false;
  if (esDht11) return t >= 0 && t <= 50 && h >= 5 && h <= 95;
  return t >= -40 && t <= 80 && h >= 0 && h <= 100;
}

// Devuelve true si consiguio una lectura con sentido.
bool leerDht(float& t, float& h) {
  if (tipoDht != 11) {
    t = dht22.readTemperature();
    h = dht22.readHumidity();
    if (dhtValido(t, h, false)) {
      if (tipoDht != 22) Serial.println("[SENSORES] Sensor de temperatura detectado: DHT22");
      tipoDht = 22;
      return true;
    }
    Serial.printf("  -> Lectura DHT22 descartada (T=%.1f H=%.1f)\n", t, h);
  }
  delay(2100);  // el sensor necesita 2 s entre lecturas
  t = dht11.readTemperature(false, true);
  h = dht11.readHumidity();
  if (dhtValido(t, h, true)) {
    if (tipoDht != 11) Serial.println("[SENSORES] Sensor de temperatura detectado: DHT11");
    tipoDht = 11;
    return true;
  }
  if (tipoDht == 11) Serial.printf("  -> Lectura DHT11 descartada (T=%.1f H=%.1f)\n", t, h);
  tipoDht = 0;  // se vuelve a probar todo en la proxima lectura
  t = NAN;
  h = NAN;
  return false;
}

// ---------------------------------------------------------------- estado ----
bool bombaEncendida = false;
bool luzEncendida = false;
unsigned long bombaEncendidaDesde = 0;
// Tras un apagado por seguridad, no se vuelve a encender la bomba hasta que
// la API confirme que quedo "inactivo" (si no, la siguiente consulta la
// volveria a prender).
bool bombaApagadaPorSeguridad = false;
String motivoApagado = "";

unsigned long ultimaLectura = 0;
unsigned long ultimaConsulta = 0;
unsigned long ultimaRespuestaOk = 0;
unsigned long ultimoIntentoWiFi = 0;
bool wifiAvisado = false;
bool primeraPeticion = true;
// IDs de los sensores que no dieron senal en la ultima lectura ("21,22").
// Se mandan en cada consulta para que la web muestre "Sin senal".
String sensoresSinSenal = "";
// Intervalo de lectura en ms; la API lo puede cambiar (intervalo_lectura_minutos).
unsigned long intervaloLecturaMs = (unsigned long)INTERVALO_LECTURA_S * 1000UL;

// --------------------------------------------------------------- salidas ----
// activoEnBajo = true  -> modulo de rele (se activa con LOW). Se alimenta a
//   5 V y los 3,3 V del ESP32 no alcanzan para apagarlo: para APAGAR, el pin
//   queda "desconectado" (INPUT) y la resistencia del modulo sube IN a su VCC.
// activoEnBajo = false -> modulo MOSFET (TRIG/PWM): HIGH enciende, LOW apaga.
void escribirRele(int pin, bool encender, bool activoEnBajo) {
  if (activoEnBajo) {
    if (encender) {
      pinMode(pin, OUTPUT);
      digitalWrite(pin, LOW);
    } else {
      pinMode(pin, INPUT);
    }
  } else {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, encender ? HIGH : LOW);
  }
}

void ponerBomba(bool encender) {
  if (encender == bombaEncendida) return;
  bombaEncendida = encender;
  escribirRele(PIN_RELE_BOMBA, encender, BOMBA_ACTIVO_EN_BAJO);
  if (encender) bombaEncendidaDesde = millis();
  Serial.printf("[BOMBA] %s\n", encender ? "ENCENDIDA" : "APAGADA");
}

void ponerLuz(bool encender) {
  if (encender == luzEncendida) return;
  luzEncendida = encender;
  escribirRele(PIN_RELE_LUZ, encender, LUZ_ACTIVO_EN_BAJO);
  Serial.printf("[LUZ] %s\n", encender ? "ENCENDIDA" : "APAGADA");
}

// ----------------------------------------------------------------- WiFi ----
// No bloquea: lanza la conexion y la revisa en cada vuelta del loop.
void iniciarWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  ultimoIntentoWiFi = millis();
  Serial.printf("[WiFi] Conectando a %s...\n", WIFI_SSID);
}

void mantenerWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    if (!wifiAvisado) {
      wifiAvisado = true;
      Serial.printf("[WiFi] Conectado. IP: %s  Señal: %d dBm\n",
                    WiFi.localIP().toString().c_str(), WiFi.RSSI());
    }
    return;
  }
  if (wifiAvisado) {
    wifiAvisado = false;
    Serial.println("[WiFi] Conexion perdida; reintentando en segundo plano.");
  }
  if (millis() - ultimoIntentoWiFi > 15000UL) {
    ultimoIntentoWiFi = millis();
    Serial.println("[WiFi] Reintentando conexion...");
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  }
}

// ------------------------------------------------------ descubrimiento ----
// "auto" significa: el ESP32 pregunta a toda la red WiFi (difusion UDP)
// "GROWAPP?" y la PC donde corre la API responde con su puerto. Asi funciona
// en cualquier PC sin cambiar la IP en config.h.
//
// API principal y respaldo: se usa API_URL (por ejemplo Render, accesible
// desde internet). Si no responde, o responde con error, se pasa a
// API_URL_RESPALDO (por ejemplo "auto": la API de una PC de la casa). Cada
// REINTENTO_PRINCIPAL_S se vuelve a probar la principal.
#ifndef REINTENTO_PRINCIPAL_S
#define REINTENTO_PRINCIPAL_S 300
#endif
String apiUrl = "";            // URL encontrada por descubrimiento
WiFiUDP udp;
unsigned long ultimoDescubrimiento = 0;
int fallosSeguidos = 0;
bool enRespaldo = false;
int fallosEstado = 0;
unsigned long ultimoIntentoPrincipal = 0;

String destinoActual() {
  return String(enRespaldo ? API_URL_RESPALDO : API_URL);
}

bool usarDescubrimiento() {
  String d = destinoActual();
  return d == "auto" || d.length() == 0;
}

bool hayRespaldo() {
  return String(API_URL_RESPALDO).length() > 0;
}

bool descubrirApi() {
  ultimoDescubrimiento = millis();
  Serial.println("[API] Buscando la API en la red...");
  if (!udp.begin(PUERTO_DESCUBRIMIENTO + 1)) return false;
  bool encontrada = false;
  for (int intento = 0; intento < 3 && !encontrada; intento++) {
    udp.beginPacket(IPAddress(255, 255, 255, 255), PUERTO_DESCUBRIMIENTO);
    udp.print("GROWAPP?");
    udp.endPacket();
    unsigned long inicio = millis();
    while (millis() - inicio < 1500) {
      int n = udp.parsePacket();
      if (n > 0) {
        char buf[128];
        int len = udp.read(buf, sizeof(buf) - 1);
        buf[len > 0 ? len : 0] = 0;
        JsonDocument doc;
        if (!deserializeJson(doc, buf) && String((const char*)(doc["api"] | "")) == "growapp") {
          int puerto = doc["puerto"] | 8000;
          apiUrl = "http://" + udp.remoteIP().toString() + ":" + String(puerto);
          encontrada = true;
          break;
        }
      }
      delay(20);
    }
  }
  udp.stop();
  if (encontrada) {
    Serial.printf("[API] Encontrada en %s\n", apiUrl.c_str());
  } else {
    Serial.println("[API] No respondio ninguna PC. ¿Esta encendida la API en la misma red WiFi y el firewall permite Python?");
  }
  return encontrada;
}

// ----------------------------------------------------------------- HTTP ----
// Un solo cliente de red para todo el programa. Crear y destruir un cliente en
// cada peticion hace que la pila TCP del ESP32 libere dos veces un paquete
// (reinicio con "assert failed: pbuf_free").
WiFiClient clienteSimple;
WiFiClientSecure* clienteSeguro = nullptr;
HTTPClient http;
String baseAnterior = "";

// Cierra la conexion abierta (al cambiar de servidor o tras un error), para
// que la siguiente peticion empiece limpia.
void cerrarConexiones() {
  http.end();
  clienteSimple.stop();
  if (clienteSeguro) clienteSeguro->stop();
}

// Devuelve el codigo HTTP (o un numero negativo si no hubo conexion).
int peticion(const char* metodo, const String& ruta, const String& cuerpo, String& respuesta) {
  if (WiFi.status() != WL_CONNECTED) return -1;

  if (usarDescubrimiento() && apiUrl.length() == 0) {
    // Se reintenta la busqueda cada 10 s como maximo.
    if (ultimoDescubrimiento != 0 && millis() - ultimoDescubrimiento < 10000UL) return -3;
    if (!descubrirApi()) return -3;
  }
  String base = usarDescubrimiento() ? apiUrl : destinoActual();
  if (base != baseAnterior) {
    cerrarConexiones();
    baseAnterior = base;
  }
  String url = base + ruta;
  bool seguro = url.startsWith("https://");

  bool ok;
  if (seguro) {
    if (!clienteSeguro) {
      clienteSeguro = new WiFiClientSecure();
      // Prototipo: no se valida el certificado del servidor. Para produccion,
      // cargar el certificado raiz con clienteSeguro->setCACert(...).
      clienteSeguro->setInsecure();
    }
    ok = http.begin(*clienteSeguro, url);
  } else {
    ok = http.begin(clienteSimple, url);
  }
  if (!ok) return -2;
  // Sin keep-alive: reutilizar la conexion mezclaba respuestas entre peticiones.
  http.setReuse(false);

  // El plan gratuito de Render "duerme": la primera peticion puede tardar.
  // En la red local se usa un tiempo corto para no dejar trabado el loop.
  http.setConnectTimeout(5000);
  http.setTimeout(seguro && primeraPeticion ? 60000 : (seguro ? 15000 : 10000));
  http.addHeader("X-Device-Key", DEVICE_KEY);
  http.addHeader("Content-Type", "application/json");

  int codigo = String(metodo) == "POST" ? http.POST(cuerpo) : http.GET();
  if (codigo > 0) respuesta = http.getString();
  http.end();
  if (codigo >= 200 && codigo < 300) {
    ultimaRespuestaOk = millis();
    primeraPeticion = false;
  }
  // Varias peticiones seguidas sin conexion: la API pudo cambiar de PC.
  if (codigo < 0) {
    cerrarConexiones();
    if (++fallosSeguidos >= 3 && usarDescubrimiento()) {
      Serial.println("[API] Se perdio la API; se buscara de nuevo en la red.");
      apiUrl = "";
      ultimoDescubrimiento = 0;
      fallosSeguidos = 0;
    }
  } else {
    fallosSeguidos = 0;
  }
  return codigo;
}

void explicarError(int codigo, const String& respuesta) {
  if (codigo == 401) Serial.println("  -> DEVICE_KEY no coincide con la de la API.");
  else if (codigo == 503) Serial.println("  -> La API no tiene DEVICE_KEY configurada.");
  else if (codigo == 404) Serial.printf("  -> Revisa los IDs de config.h: %s\n", respuesta.c_str());
  else if (codigo == -1) Serial.println("  -> Sin WiFi.");
  else if (codigo == -3) Serial.println("  -> Todavia no se encontro la API en la red.");
  else if (codigo < 0) Serial.printf("  -> Sin conexion con la API (%s). ¿Esta encendida y el firewall abierto?\n",
                                     usarDescubrimiento() ? apiUrl.c_str() : destinoActual().c_str());
  else Serial.printf("  -> %s\n", respuesta.c_str());
}

// ------------------------------------------------------------- sensores ----
float leerSueloPorcentaje(int& crudo) {
  long suma = 0;
  for (int i = 0; i < 10; i++) {
    suma += analogRead(PIN_SUELO);
    delay(5);
  }
  crudo = suma / 10;
  // Mas agua = menor voltaje (vale para sensores resistivos y capacitivos).
  float pct = (float)(SUELO_CRUDO_SECO - crudo) * 100.0 / (SUELO_CRUDO_SECO - SUELO_CRUDO_MOJADO);
  return constrain(pct, 0.0, 100.0);
}

void enviarLecturas() {
  float temperatura, humedad;
  leerDht(temperatura, humedad);
  int crudoSuelo = 0;
  float suelo = leerSueloPorcentaje(crudoSuelo);

  Serial.printf("[SENSORES] T=%.1f C  H=%.1f %%  Suelo=%.0f %% (crudo %d)\n",
                temperatura, humedad, suelo, crudoSuelo);
  if (isnan(temperatura) || isnan(humedad)) {
    Serial.println("  -> El DHT no dio una lectura valida: revisa + (3V3), OUT (GPIO 4) y - (GND).");
  }
  // Con el cable AO suelto, el pin 34 lee casi 0: ese valor no es real y no
  // se envia. (Al aire, el sensor resistivo marca casi 4095 = suelo seco.)
  bool sueloConectado = crudoSuelo > 100;
  if (!sueloConectado) {
    Serial.println("  -> Sensor de suelo sin señal: revisa VCC (3V3), AO (GPIO 34) y GND. No se envia.");
  }

  sensoresSinSenal = "";
  auto agregarFallo = [](int id) {
    if (id <= 0) return;
    if (sensoresSinSenal.length()) sensoresSinSenal += ",";
    sensoresSinSenal += String(id);
  };
  if (isnan(temperatura)) agregarFallo(SENSOR_TEMP_ID);
  if (isnan(humedad)) agregarFallo(SENSOR_HUM_ID);
  if (!sueloConectado) agregarFallo(SENSOR_SUELO_ID);

  JsonDocument doc;
  JsonArray lecturas = doc["lecturas"].to<JsonArray>();
  // El DHT22 devuelve NaN si falla la lectura: esos valores no se envian.
  if (!isnan(temperatura) && SENSOR_TEMP_ID > 0) {
    JsonObject l = lecturas.add<JsonObject>();
    l["sensor_id"] = SENSOR_TEMP_ID;
    l["valor"] = round(temperatura * 10) / 10.0;
  }
  if (!isnan(humedad) && SENSOR_HUM_ID > 0) {
    JsonObject l = lecturas.add<JsonObject>();
    l["sensor_id"] = SENSOR_HUM_ID;
    l["valor"] = round(humedad * 10) / 10.0;
  }
  if (SENSOR_SUELO_ID > 0 && sueloConectado) {
    JsonObject l = lecturas.add<JsonObject>();
    l["sensor_id"] = SENSOR_SUELO_ID;
    l["valor"] = round(suelo);
  }
  if (lecturas.size() == 0) {
    Serial.println("[API] Nada que enviar (revisa el DHT22 y los IDs de config.h).");
    return;
  }

  String cuerpo, respuesta;
  serializeJson(doc, cuerpo);
  int codigo = peticion("POST", "/dispositivos/lecturas", cuerpo, respuesta);
  if (codigo == 200) {
    Serial.printf("[API] Lecturas guardadas: %s\n", respuesta.c_str());
  } else {
    Serial.printf("[API] Error al enviar lecturas (%d)\n", codigo);
    explicarError(codigo, respuesta);
  }
}

// ----------------------------------------------------------- actuadores ----
bool informarEstadoBomba(const char* estado, const String& motivo) {
  JsonDocument doc;
  doc["estado"] = estado;
  doc["motivo"] = motivo;
  String cuerpo, respuesta;
  serializeJson(doc, cuerpo);
  int codigo = peticion("POST", "/dispositivos/actuadores/" + String(ACTUADOR_BOMBA_ID) + "/estado",
                        cuerpo, respuesta);
  if (codigo == 200) Serial.printf("[API] Apagado de la bomba informado (%s)\n", motivo.c_str());
  return codigo == 200;
}

void consultarEstado() {
  String respuesta;
  String ruta = "/dispositivos/estado?greenhouse_id=" + String(GREENHOUSE_ID);
  if (sensoresSinSenal.length()) ruta += "&fallos=" + sensoresSinSenal;

  // En respaldo: cada cierto tiempo se vuelve a probar la API principal.
  if (enRespaldo && millis() - ultimoIntentoPrincipal > (unsigned long)REINTENTO_PRINCIPAL_S * 1000UL) {
    ultimoIntentoPrincipal = millis();
    enRespaldo = false;
    Serial.printf("[API] Probando de nuevo la API principal (%s)...\n", API_URL);
    int c = peticion("GET", ruta, "", respuesta);
    if (c == 200) {
      Serial.println("[API] La API principal volvio a responder: se usa de nuevo.");
      fallosEstado = 0;
    } else {
      Serial.printf("[API] La principal sigue sin responder (%d); sigo con el respaldo.\n", c);
      enRespaldo = true;
      respuesta = "";
    }
  }

  int codigo = respuesta.length() ? 200 : peticion("GET", ruta, "", respuesta);
  if (codigo != 200) {
    Serial.printf("[API] Error al consultar estado (%d) en %s\n", codigo,
                  enRespaldo ? "el respaldo" : "la API principal");
    explicarError(codigo, respuesta);
    // Si la principal falla dos veces seguidas (sin conexion, version vieja
    // sin estas rutas, clave distinta...), se pasa al respaldo.
    if (!enRespaldo && hayRespaldo() && ++fallosEstado >= 2) {
      enRespaldo = true;
      fallosEstado = 0;
      ultimoIntentoPrincipal = millis();
      Serial.printf("[API] Paso a la API de respaldo (%s).\n", API_URL_RESPALDO);
    }
    return;
  }
  fallosEstado = 0;

  JsonDocument doc;
  if (deserializeJson(doc, respuesta)) {
    Serial.println("[API] Respuesta de estado no valida.");
    return;
  }

  // Intervalo de lectura configurado en la web (1 a 60 minutos).
  if (!doc["intervalo_lectura_minutos"].isNull()) {
    int minutos = constrain((int)doc["intervalo_lectura_minutos"], 1, 60);
    unsigned long nuevo = (unsigned long)minutos * 60000UL;
    if (nuevo != intervaloLecturaMs) {
      intervaloLecturaMs = nuevo;
      Serial.printf("[API] Intervalo de lectura: %d min\n", minutos);
    }
  }

  for (JsonObject a : doc["actuadores"].as<JsonArray>()) {
    int id = a["id"];
    bool activo = String((const char*)a["estado_actuador"]) == "activo";

    if (id == ACTUADOR_BOMBA_ID) {
      if (bombaApagadaPorSeguridad) {
        // Reintenta informar el apagado; mientras la API diga "activo", no se enciende.
        if (!activo || informarEstadoBomba("inactivo", motivoApagado)) {
          bombaApagadaPorSeguridad = false;
        }
        continue;
      }
      ponerBomba(activo);
    } else if (id == ACTUADOR_LUZ_ID) {
      ponerLuz(activo);
    }
  }
}

void revisarSeguridadBomba() {
  if (!bombaEncendida) return;
  String motivo = "";
  if (millis() - bombaEncendidaDesde > (unsigned long)BOMBA_MAX_ENCENDIDA_S * 1000UL) {
    motivo = "tiempo maximo de riego";
  } else if (millis() - ultimaRespuestaOk > (unsigned long)BOMBA_APAGAR_SIN_RED_S * 1000UL) {
    motivo = "sin conexion con la API";
  }
  if (motivo.length() == 0) return;

  Serial.printf("[SEGURIDAD] Apagando bomba: %s\n", motivo.c_str());
  ponerBomba(false);
  motivoApagado = motivo;
  bombaApagadaPorSeguridad = !informarEstadoBomba("inactivo", motivo);
}

// ------------------------------------------------------------- LED/reset ----
void actualizarLed() {
  bool conectado = WiFi.status() == WL_CONNECTED &&
                   millis() - ultimaRespuestaOk < (unsigned long)INTERVALO_CONSULTA_S * 3000UL;
  if (conectado) digitalWrite(PIN_LED_ESTADO, HIGH);
  else digitalWrite(PIN_LED_ESTADO, (millis() / 500) % 2 ? HIGH : LOW);
}

void revisarReinicio() {
  if (millis() - ultimaRespuestaOk > (unsigned long)REINICIAR_SIN_API_S * 1000UL) {
    Serial.println("[SISTEMA] Mucho tiempo sin respuesta de la API: reiniciando el ESP32.");
    ponerBomba(false);
    ponerLuz(false);
    delay(200);
    ESP.restart();
  }
}

// ------------------------------------------------------------ setup/loop ----
void setup() {
  // Reles apagados antes de cualquier otra cosa.
  escribirRele(PIN_RELE_BOMBA, false, BOMBA_ACTIVO_EN_BAJO);
  escribirRele(PIN_RELE_LUZ, false, LUZ_ACTIVO_EN_BAJO);
  pinMode(PIN_LED_ESTADO, OUTPUT);
  digitalWrite(PIN_LED_ESTADO, LOW);

  Serial.begin(115200);
  delay(300);
  Serial.println("\n=== GrowApp ESP32 ===");
  Serial.printf("API principal: %s  Respaldo: %s  Invernadero: %d\n", API_URL,
                hayRespaldo() ? API_URL_RESPALDO : "(ninguno)", GREENHOUSE_ID);

  analogReadResolution(12);
  analogSetPinAttenuation(PIN_SUELO, ADC_11db);  // rango 0-3.3 V
  dht22.begin();
  dht11.begin();

  iniciarWiFi();
  ultimaRespuestaOk = millis();
  // Primera lectura y consulta en cuanto haya WiFi.
  ultimaLectura = millis() - intervaloLecturaMs;
  ultimaConsulta = millis() - (unsigned long)INTERVALO_CONSULTA_S * 1000UL;
}

void loop() {
  mantenerWiFi();
  revisarSeguridadBomba();

  if (WiFi.status() == WL_CONNECTED) {
    if (millis() - ultimaLectura >= intervaloLecturaMs) {
      ultimaLectura = millis();
      enviarLecturas();
      revisarSeguridadBomba();
    }
    if (millis() - ultimaConsulta >= (unsigned long)INTERVALO_CONSULTA_S * 1000UL) {
      ultimaConsulta = millis();
      consultarEstado();
      revisarSeguridadBomba();
    }
  }

  actualizarLed();
  revisarReinicio();
  delay(50);
}
