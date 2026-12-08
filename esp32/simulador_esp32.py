"""Simulador del ESP32 de GrowApp (sin hardware).

Hace exactamente lo mismo que el firmware: envia lecturas de temperatura,
humedad y humedad de suelo, consulta el estado deseado de la bomba y la luz,
y apaga la bomba por seguridad al cumplir el tiempo maximo.

Solo usa la libreria estandar de Python. Ejemplo:

    python esp32/simulador_esp32.py --url http://localhost:8000 --clave TU_DEVICE_KEY \
        --invernadero 1 --temp 61 --hum 62 --suelo 63 --bomba 21 --luz 22

Se detiene con Ctrl+C.
"""

from __future__ import annotations

import argparse
import json
import random
import time
import urllib.error
import urllib.request


def peticion(base: str, clave: str, metodo: str, ruta: str, cuerpo: dict | None = None):
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    req = urllib.request.Request(
        base.rstrip("/") + ruta,
        data=datos,
        method=metodo,
        headers={"X-Device-Key": clave, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except ValueError:
            return e.code, None
    except (urllib.error.URLError, TimeoutError) as e:
        return -1, str(e)


def main() -> None:
    p = argparse.ArgumentParser(description="Simulador del ESP32 de GrowApp")
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--clave", required=True, help="DEVICE_KEY de la API")
    p.add_argument("--invernadero", type=int, required=True)
    p.add_argument("--temp", type=int, required=True, help="ID del sensor de temperatura")
    p.add_argument("--hum", type=int, required=True, help="ID del sensor de humedad")
    p.add_argument("--suelo", type=int, required=True, help="ID del sensor de humedad de suelo")
    p.add_argument("--bomba", type=int, default=0, help="ID del actuador bomba_agua")
    p.add_argument("--luz", type=int, default=0, help="ID del actuador luz_artificial")
    p.add_argument("--cada", type=int, default=30, help="segundos entre lecturas")
    p.add_argument("--consulta", type=int, default=5, help="segundos entre consultas de estado")
    p.add_argument("--bomba-max", type=int, default=60, help="segundos maximos de bomba encendida")
    p.add_argument("--ciclos", type=int, default=0, help="0 = infinito")
    a = p.parse_args()

    temperatura, humedad, suelo = 24.0, 65.0, 45.0
    bomba = luz = False
    bomba_desde = 0.0
    ultima_lectura = 0.0
    ciclos = 0

    print(f"Simulador ESP32 -> {a.url} (invernadero {a.invernadero}). Ctrl+C para salir.")
    try:
        while True:
            ahora = time.time()

            # --- consulta del estado deseado ---
            codigo, r = peticion(a.url, a.clave, "GET", f"/dispositivos/estado?greenhouse_id={a.invernadero}")
            if codigo == 200:
                for act in r["actuadores"]:
                    activo = act["estado_actuador"] == "activo"
                    if act["id"] == a.bomba and activo != bomba:
                        bomba = activo
                        bomba_desde = ahora
                        print(f"[BOMBA] {'ENCENDIDA' if bomba else 'APAGADA'} (orden de la web)")
                    elif act["id"] == a.luz and activo != luz:
                        luz = activo
                        print(f"[LUZ] {'ENCENDIDA' if luz else 'APAGADA'} (orden de la web)")
            else:
                print(f"[API] Error al consultar estado ({codigo}): {r}")

            # --- seguridad de la bomba ---
            if bomba and ahora - bomba_desde > a.bomba_max:
                bomba = False
                print("[SEGURIDAD] Bomba apagada por tiempo maximo de riego")
                peticion(a.url, a.clave, "POST", f"/dispositivos/actuadores/{a.bomba}/estado",
                         {"estado": "inactivo", "motivo": "tiempo maximo de riego"})

            # --- lecturas ---
            if ahora - ultima_lectura >= a.cada:
                ultima_lectura = ahora
                temperatura += random.uniform(-0.6, 0.6)
                humedad += random.uniform(-1.5, 1.5)
                # El suelo se seca poco a poco y se moja cuando la bomba esta encendida.
                suelo += 6.0 if bomba else -random.uniform(0.3, 1.2)
                suelo = max(0.0, min(100.0, suelo))
                humedad = max(0.0, min(100.0, humedad))
                cuerpo = {"lecturas": [
                    {"sensor_id": a.temp, "valor": round(temperatura, 1)},
                    {"sensor_id": a.hum, "valor": round(humedad, 1)},
                    {"sensor_id": a.suelo, "valor": round(suelo)},
                ]}
                codigo, r = peticion(a.url, a.clave, "POST", "/dispositivos/lecturas", cuerpo)
                print(f"[SENSORES] T={temperatura:.1f} C  H={humedad:.1f} %  Suelo={suelo:.0f} %  -> {codigo} {r}")
                ciclos += 1
                if a.ciclos and ciclos >= a.ciclos:
                    break

            time.sleep(a.consulta)
    except KeyboardInterrupt:
        print("\nSimulador detenido.")


if __name__ == "__main__":
    main()
