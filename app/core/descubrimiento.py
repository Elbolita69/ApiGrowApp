"""Descubrimiento automatico de la API en la red local (para el ESP32).

El ESP32 no sabe la IP de la PC donde corre la API (cambia de una PC a otra).
Por eso, al arrancar, envia un mensaje UDP de difusion (broadcast) a toda la
red WiFi: "GROWAPP?". Este hilo escucha ese mensaje y responde con el puerto
de la API; el ESP32 toma la IP de quien respondio y arma la URL.

Puertos (configurables en .env):
  DISCOVERY_PORT  puerto UDP donde se escucha   (por defecto 42420)
  API_PORT        puerto HTTP de la API          (por defecto 8000)
"""

from __future__ import annotations

import json
import logging
import os
import socket
import threading

log = logging.getLogger("uvicorn.error")

PREGUNTA = b"GROWAPP?"

_hilo: threading.Thread | None = None
_detener = threading.Event()


def _escuchar(puerto_udp: int, puerto_api: int) -> None:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("0.0.0.0", puerto_udp))
        sock.settimeout(1.0)
    except OSError as e:
        log.warning("Descubrimiento ESP32 desactivado (puerto UDP %s): %s", puerto_udp, e)
        return

    respuesta = json.dumps({"api": "growapp", "puerto": puerto_api}).encode()
    log.info("Descubrimiento ESP32 escuchando en UDP %s (API en puerto %s)", puerto_udp, puerto_api)
    with sock:
        while not _detener.is_set():
            try:
                datos, origen = sock.recvfrom(256)
            except socket.timeout:
                continue
            except OSError:
                break
            if datos.strip() == PREGUNTA:
                try:
                    sock.sendto(respuesta, origen)
                except OSError:
                    pass


def iniciar() -> None:
    global _hilo
    if os.getenv("DISCOVERY_DISABLED", "").lower() in ("1", "true", "si"):
        return
    if _hilo and _hilo.is_alive():
        return
    puerto_udp = int(os.getenv("DISCOVERY_PORT", "42420"))
    puerto_api = int(os.getenv("API_PORT", "8000"))
    _detener.clear()
    _hilo = threading.Thread(
        target=_escuchar, args=(puerto_udp, puerto_api), name="descubrimiento-esp32", daemon=True
    )
    _hilo.start()


def detener() -> None:
    _detener.set()
