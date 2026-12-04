from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from typing import Optional

from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

# Configuracion local opcional (ignorada por git) con formato KEY=VALUE.
# Permite cargar credenciales de SMTP sin tocar el archivo de variables
# de entorno del proyecto. Las variables ya presentes en el entorno tienen
# prioridad: este archivo solo completa las que falten.
CONFIG_LOCAL = BASE_DIR / "config" / "local.conf"
if CONFIG_LOCAL.exists():
    load_dotenv(CONFIG_LOCAL, override=False)


class CorreoNoConfigurado(Exception):
    """El servicio SMTP no tiene credenciales completas en el entorno."""


class ErrorEnvioCorreo(Exception):
    """Fallo al entregar el correo al servidor SMTP."""


def configuracion_smtp() -> dict:
    """Lee la configuracion SMTP exclusivamente de variables de entorno.

    Nunca se registran ni devuelven las credenciales en los mensajes de error.
    """
    host = os.getenv("SMTP_HOST", "").strip()
    usuario = os.getenv("SMTP_USER", "").strip()
    clave = os.getenv("SMTP_PASSWORD", "")
    if not host or not usuario or not clave:
        raise CorreoNoConfigurado(
            "El servicio de correo no esta configurado (faltan SMTP_HOST, "
            "SMTP_USER o SMTP_PASSWORD)."
        )
    try:
        puerto = int(os.getenv("SMTP_PORT", "587") or 587)
    except ValueError:
        puerto = 587
    seguro = os.getenv("SMTP_SECURE", "false").strip().lower() == "true"
    iniciar_tls = os.getenv("SMTP_STARTTLS", "true").strip().lower() != "false"
    remitente = os.getenv("MAIL_FROM", usuario).strip()
    nombre_remitente = os.getenv("MAIL_FROM_NAME", "GrowApp").strip()
    return {
        "host": host,
        "puerto": puerto,
        "usuario": usuario,
        "clave": clave,
        "seguro": seguro,
        "iniciar_tls": iniciar_tls,
        "remitente": remitente,
        "nombre_remitente": nombre_remitente,
    }


def enviar_correo(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    adjuntos: Optional[list[tuple[str, bytes, str]]] = None,
) -> None:
    """Envia un correo con adjuntos usando el SMTP configurado en el entorno.

    adjuntos: lista de tuplas (nombre_archivo, contenido_bytes, content_type).
    """
    config = configuracion_smtp()
    mensaje = EmailMessage()
    mensaje["Subject"] = asunto
    mensaje["From"] = formataddr(
        (config["nombre_remitente"], config["remitente"])
    )
    mensaje["To"] = destinatario
    mensaje.set_content(cuerpo)
    for nombre, contenido, content_type in adjuntos or []:
        principal, _, sub = content_type.partition("/")
        mensaje.add_attachment(
            contenido, maintype=principal, subtype=sub or "octet-stream", filename=nombre
        )

    try:
        if config["seguro"]:
            servidor = smtplib.SMTP_SSL(config["host"], config["puerto"], timeout=30)
        else:
            servidor = smtplib.SMTP(config["host"], config["puerto"], timeout=30)
        with servidor:
            servidor.ehlo()
            if not config["seguro"] and config["iniciar_tls"]:
                servidor.starttls()
                servidor.ehlo()
            servidor.login(config["usuario"], config["clave"])
            servidor.send_message(mensaje)
    except smtplib.SMTPException as exc:
        raise ErrorEnvioCorreo(f"El servidor SMTP rechazo el envio: {exc}") from exc
    except OSError as exc:
        raise ErrorEnvioCorreo(
            f"No se pudo conectar con el servidor SMTP: {exc}"
        ) from exc
