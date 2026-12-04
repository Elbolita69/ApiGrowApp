from __future__ import annotations

"""Capa de servicios del proyecto: generacion de archivos y envio de correo.

Se separa de la capa de API para que la generacion de PDF/Excel y el envio
SMTP puedan probarse de forma aislada, sin base de datos ni red.
"""
