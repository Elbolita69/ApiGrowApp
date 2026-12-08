from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

EstadoActuador = Literal["activo", "inactivo"]
AccionActuador = Literal["encender", "apagar"]

MAXIMO_LECTURAS_POR_ENVIO = 20


class LecturaDispositivo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sensor_id: int = Field(gt=0)
    # Rango amplio pero acotado: descarta valores basura (NaN del DHT22 se
    # filtra en el firmware; aqui se evita guardar lecturas imposibles).
    # El tope es el de la columna sensor_readings.valor (NUMERIC(10,4)).
    valor: float = Field(ge=-1000, le=999_999.9999)


class EnvioLecturas(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lecturas: list[LecturaDispositivo] = Field(
        min_length=1, max_length=MAXIMO_LECTURAS_POR_ENVIO
    )


class ReporteEstadoActuador(BaseModel):
    """Estado real que informa el dispositivo (por ejemplo, la bomba se apago
    sola al cumplir su tiempo maximo de seguridad)."""

    model_config = ConfigDict(extra="forbid")

    estado: EstadoActuador
    motivo: Optional[str] = Field(default=None, max_length=50)


class AccionManual(BaseModel):
    """Orden que da un usuario desde la pagina web o la app."""

    model_config = ConfigDict(extra="forbid")

    accion: AccionActuador
