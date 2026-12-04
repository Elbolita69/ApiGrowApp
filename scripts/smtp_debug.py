"""Buzon SMTP local de pruebas.

Levanta un servidor SMTP que acepta cualquier credencial y guarda cada
mensaje recibido en `odd/informe/correos/` (asunto, destinatario y archivos
adjuntos). Sirve para evidenciar el flujo de envio de reportes sin usar una
cuenta externa.

Uso (en una terminal):
    ./.venv/Scripts/python.exe scripts/smtp_debug.py

Con variables SMTP_HOST=127.0.0.1, SMTP_PORT=1025, SMTP_USER=demo y
SMTP_PASSWORD=demo, el endpoint POST /reportes/enviar entrega el correo aqui.
"""

from __future__ import annotations

import asyncio
import email
import sys
from email import policy
from pathlib import Path

from aiosmtpd.controller import Controller

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "odd" / "informe" / "correos"


class Buzon:
    def __init__(self) -> None:
        DESTINO.mkdir(parents=True, exist_ok=True)

    async def handle_DATA(self, server, session, envelope):
        mensaje = email.message_from_bytes(
            envelope.content, policy=policy.default
        )
        asunto = mensaje.get("Subject", "")
        destinatario = envelope.rcpt_tos[0] if envelope.rcpt_tos else ""
        numero = len(list(DESTINO.glob("*.eml"))) + 1
        archivo = DESTINO / f"correo_{numero:02d}.eml"
        archivo.write_bytes(envelope.content)
        resumen = DESTINO / f"correo_{numero:02d}.txt"
        adjuntos = []
        cuerpo = ""
        if mensaje.is_multipart():
            for parte in mensaje.walk():
                nombre = parte.get_filename()
                if nombre:
                    adjuntos.append(
                        f"{nombre} ({len( parte.get_payload(decode=True) or b'')} bytes)"
                    )
                elif parte.get_content_type() == "text/plain":
                    cuerpo = parte.get_content()
        else:
            cuerpo = mensaje.get_content()
        resumen.write_text(
            f"De: {envelope.mail_from}\n"
            f"Para: {destinatario}\n"
            f"Asunto: {asunto}\n"
            f"Adjuntos: {', '.join(adjuntos) if adjuntos else '(ninguno)'}\n"
            f"\n{cuerpo}\n",
            encoding="utf8",
        )
        print(f"[buzon] {destinatario} | {asunto} | adjuntos: {adjuntos}")
        return "250 Message accepted for delivery"


async def main() -> None:
    buzon = Buzon()
    controlador = Controller(
        buzon,
        hostname="127.0.0.1",
        port=1025,
        auth_required=True,
        authenticator=None,
        auth_require_tls=False,
        auth_callback=_autenticar,
    )
    controlador.start()
    print("Buzon SMTP de pruebas escuchando en 127.0.0.1:1025 (Ctrl+C para salir)")
    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, asyncio.CancelledError):
        controlador.stop()


def _autenticar(*args, **kwargs):
    """El buzon de pruebas acepta cualquier credencial."""
    return "235 Authentication successful"


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
