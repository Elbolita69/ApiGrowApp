# GrowApp — ESP32

Firmware para un ESP32 con **DHT22** (temperatura y humedad del aire), **sensor
capacitivo de humedad de suelo**, **bomba de agua** y **tira de luz LED**. El
ESP32 envía lecturas a la API y se controla desde la página web (módulo
**Actuadores → Panel de control (ESP32)**).

```
ESP32 ──HTTPS──► POST /dispositivos/lecturas      → sensor_readings (+ alertas automáticas)
      ──HTTPS──► GET  /dispositivos/estado         ← ¿bomba / luz encendidas?
      ──HTTPS──► POST /dispositivos/actuadores/{id}/estado  (apagado por seguridad)

Página web ────► POST /dispositivos/actuadores/{id}/accion  (Encender / Apagar)
```

El control funciona por **estado deseado**: al pulsar «Encender» en la web se
guarda `estado_actuador = activo`; el ESP32 lo consulta cada 5 s y activa el
relé. Todo queda registrado en «Control de actuadores» (quién y cuándo).

## 1. Materiales y conexiones

| Componente | Pin del componente | ESP32 |
|---|---|---|
| DHT22 | VCC / DATA / GND | 3V3 / **GPIO 4** / GND (si es el sensor suelto, resistencia de 10 kΩ entre DATA y VCC; los módulos ya la traen) |
| Sensor de humedad de suelo (sonda HW-080 + módulo HW-103) | VCC / GND / AO / DO | 3V3 / GND / **GPIO 34** / sin conectar (la sonda va a los 2 pines del otro lado del módulo, sin polaridad) |
| Módulo MOSFET (bomba) | TRIG/PWM / GND | **GPIO 26** / GND — se activa con HIGH (`BOMBA_ACTIVO_EN_BAJO false`) |
| Bomba de agua | + / − | **OUT+ / OUT−** del MOSFET; su fuente de 5 V va a **VIN+ / VIN−** |
| Módulo de relé 1 canal (luz) | IN / VCC / GND | **GPIO 27** / 5V (VIN) / GND — se activa con LOW (`LUZ_ACTIVO_EN_BAJO true`) |
| Tira LED | + / − | el **+** pasa por **COM–NO** del relé, con **su propia fuente** (USB 5 V o adaptador 12 V) |

**Importante:**

- La bomba y la tira LED **nunca** se alimentan desde el ESP32: cada una usa su
  fuente y el relé solo abre o cierra el circuito.
- Une la **tierra (GND)** de la fuente de los relés con la del ESP32.
- El sensor de suelo va en un pin **ADC1 (GPIO 32 a 39)**: los ADC2 dejan de
  funcionar cuando el WiFi está activo.
- El ESP32 solo se conecta a redes WiFi de **2,4 GHz**.
- Si tu relé se activa con HIGH (o usas un MOSFET para la tira), pon
  `RELE_ACTIVO_EN_BAJO false` en `config.h`.

## 2. Registrar el dispositivo en GrowApp (una sola vez)

Desde la página web, con un usuario administrador:

1. **Sensores** → crear 3 sensores en el invernadero donde está el ESP32:
   - tipo `temperatura`, unidad `C` (DHT22)
   - tipo `humedad`, unidad `%` (DHT22)
   - tipo `humedad_suelo`, unidad `%` (sensor de suelo)
2. **Actuadores** → crear 2 actuadores en el mismo invernadero:
   - tipo `bomba_agua` (Bomba de riego)
   - tipo `luz_artificial` (Tira LED)
3. Anota el **#** (ID) de cada uno y el del invernadero.
4. (Opcional) **Parámetros del invernadero** → ajusta los umbrales de
   temperatura y humedad: si una lectura los supera, la API crea la alerta sola.

## 3. Clave del dispositivo

Genera una clave larga:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Ponla como `DEVICE_KEY=...` en el `.env` de la raíz (API local) **y** en las
variables de entorno de Render (API en la nube). Es la misma que irá en
`config.h`. Sin ella, la API responde 503 a los endpoints del ESP32.

## 4. Cargar el firmware (Arduino IDE)

1. **Placa**: Archivo → Preferencias → «URLs adicionales» →
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`;
   luego Herramientas → Placa → Gestor de placas → instalar **esp32** (Espressif).
2. **Librerías** (Herramientas → Administrar bibliotecas):
   - **DHT sensor library** (Adafruit) — acepta instalar *Adafruit Unified Sensor*
   - **ArduinoJson** (Benoit Blanchon), versión 7
3. Abre `esp32/growapp_esp32/growapp_esp32.ino`.
4. Copia `config.example.h` como **`config.h`** en la misma carpeta y completa:
   WiFi, `DEVICE_KEY` y los IDs del paso 2. Deja `API_URL "auto"`: el ESP32 busca
   solo la PC donde corre la API en la misma red WiFi (difusión UDP al puerto
   42420), así funciona en cualquier PC sin cambiar la IP.
5. Placa **ESP32 Dev Module**, elige el puerto COM y pulsa **Subir**.
6. Abre el **Monitor Serie a 115200** para ver lo que hace.

### Calibrar el sensor de suelo

En el Monitor Serie aparece `Suelo=..% (crudo NNNN)`. Anota el crudo con el
sensor **al aire** (`SUELO_CRUDO_SECO`) y **dentro de un vaso de agua**
(`SUELO_CRUDO_MOJADO`), cópialos en `config.h` y vuelve a subir el firmware.

## 5. Usarlo

- **Página web → Actuadores**: arriba aparece el **Panel de control (ESP32)**
  con la última lectura de cada sensor (se refresca cada 10 s) y los botones
  **Encender / Apagar** de la bomba y la luz. Solo los roles con permiso de
  edición en «actuators» ven los botones.
- Las lecturas aparecen también en **Lecturas de sensores**, en **Reportes**
  (PDF/Excel) y en el **tablero de Power BI** al actualizarlo.
- **Seguridad de la bomba**: se apaga sola a los `BOMBA_MAX_ENCENDIDA_S`
  segundos (60 por defecto) o si pasa `BOMBA_APAGAR_SIN_RED_S` sin respuesta de
  la API, y lo informa para que la web muestre «Apagado».

## 6. Probar sin el ESP32 (simulador)

```powershell
python esp32\simulador_esp32.py --url http://localhost:8000 --clave TU_DEVICE_KEY `
  --invernadero 1 --temp 61 --hum 62 --suelo 63 --bomba 21 --luz 22 --cada 15
```

Envía lecturas como el ESP32 y muestra cuándo la web enciende o apaga la bomba
y la luz.

## 7. Problemas comunes (Monitor Serie)

| Mensaje | Causa |
|---|---|
| `DEVICE_KEY no coincide` (401) | La clave de `config.h` no es igual a la de la API |
| `La API no tiene DEVICE_KEY` (503) | Falta `DEVICE_KEY` en `.env` o en Render |
| `Revisa los IDs` (404) | Algún `SENSOR_*_ID` no existe o está eliminado |
| `Sin conexion con la API` | WiFi caído, URL mal escrita o, en local, falta `--host 0.0.0.0` en uvicorn o el firewall bloquea el puerto 8000 |
| `T=nan` | DHT22 mal conectado o sin resistencia de 10 kΩ |
| La primera petición tarda ~1 min | Render (plan gratuito) estaba dormido; es normal |
