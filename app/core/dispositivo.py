from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import Header, HTTPException, status

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def clave_configurada() -> str:
    return os.getenv("DEVICE_KEY", "").strip()


def verificar_dispositivo(
    x_device_key: Optional[str] = Header(default=None, alias="X-Device-Key"),
) -> None:
    """Autentica a un dispositivo (ESP32) por la cabecera X-Device-Key.

    El dispositivo no usa usuario y contrasena: el JWT vence a las 24 horas y
    guardar la contrasena de un usuario en el firmware es inseguro. La clave
    solo permite subir lecturas y consultar/reportar el estado de los
    actuadores; no da acceso al resto de la API.
    """
    esperada = clave_configurada()
    if not esperada:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La integracion de dispositivos no esta configurada (falta DEVICE_KEY).",
        )
    if not x_device_key or not secrets.compare_digest(
        x_device_key.encode("utf-8"), esperada.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clave de dispositivo invalida.",
        )
