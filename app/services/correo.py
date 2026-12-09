from __future__ import annotations

import base64
import json
import os
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage
from email.utils import formataddr
from typing import Optional

from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

CONFIG_LOCAL = BASE_DIR / "config" / "local.conf"
if CONFIG_LOCAL.exists():
    load_dotenv(CONFIG_LOCAL, override=False)


class CorreoNoConfigurado(Exception):
    pass


class ErrorEnvioCorreo(Exception):
    pass


def configuracion_smtp() -> dict:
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


BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def _enviar_por_brevo(
    clave_api: str,
    destinatario: str,
    asunto: str,
    cuerpo: str,
    adjuntos: list[tuple[str, bytes, str]],
) -> None:
    """Envia por la API HTTPS de Brevo (puerto 443).

    Render, en su plan gratuito, bloquea los puertos SMTP salientes
    (25, 465 y 587), asi que desde la nube el correo debe salir por HTTPS.
    """
    remitente = (os.getenv("MAIL_FROM") or os.getenv("SMTP_USER") or "").strip()
    if not remitente:
        raise CorreoNoConfigurado(
            "El servicio de correo no esta configurado (falta MAIL_FROM)."
        )
    datos = {
        "sender": {
            "name": os.getenv("MAIL_FROM_NAME", "GrowApp").strip() or "GrowApp",
            "email": remitente,
        },
        "to": [{"email": destinatario}],
        "subject": asunto,
        "textContent": cuerpo,
    }
    if adjuntos:
        datos["attachment"] = [
            {"name": nombre, "content": base64.b64encode(contenido).decode("ascii")}
            for nombre, contenido, _ in adjuntos
        ]
    peticion = urllib.request.Request(
        BREVO_URL,
        data=json.dumps(datos).encode("utf-8"),
        headers={
            "api-key": clave_api,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(peticion, timeout=30) as respuesta:
            respuesta.read()
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", "replace")[:300]
        raise ErrorEnvioCorreo(
            f"El servicio de correo (Brevo) rechazo el envio ({exc.code}): {detalle}"
        ) from exc
    except OSError as exc:
        raise ErrorEnvioCorreo(
            f"No se pudo conectar con el servicio de correo (Brevo): {exc}"
        ) from exc


def enviar_correo(
    destinatario: str,
    asunto: str,
    cuerpo: str,
    adjuntos: Optional[list[tuple[str, bytes, str]]] = None,
) -> None:
    clave_brevo = os.getenv("BREVO_API_KEY", "").strip()
    if clave_brevo:
        _enviar_por_brevo(clave_brevo, destinatario, asunto, cuerpo, adjuntos or [])
        return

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
