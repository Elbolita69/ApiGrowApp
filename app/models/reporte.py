from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.core import hora

TipoReporte = Literal["lecturas", "alertas"]

LIMITE_MAXIMO = 1000
LIMITE_POR_DEFECTO = 100
DIAS_POR_DEFECTO = 90


def rango_maximo_dias() -> int:
    try:
        return max(1, int(os.getenv("REPORTE_MAX_DIAS", "366") or 366))
    except ValueError:
        return 366


class FiltrosReporte(BaseModel):

    tipo: TipoReporte = "lecturas"
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    invernadero_id: Optional[int] = None
    tipo_sensor: Optional[str] = None
    estado_alerta: Optional[str] = None
    prioridad: Optional[str] = None
    limite: int = Field(default=LIMITE_POR_DEFECTO)
    offset: int = Field(default=0)

    @field_validator("limite")
    @classmethod
    def _validar_limite(cls, valor: int) -> int:
        if valor < 1 or valor > LIMITE_MAXIMO:
            raise ValueError(
                f"El limite debe estar entre 1 y {LIMITE_MAXIMO} filas por pagina."
            )
        return valor

    @field_validator("offset")
    @classmethod
    def _validar_offset(cls, valor: int) -> int:
        if valor < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")
        return valor

    @field_validator("tipo_sensor", "estado_alerta", "prioridad")
    @classmethod
    def _validar_texto(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return None
        limpio = valor.strip()
        return limpio or None

    def fechas_resueltas(self) -> tuple[date, date]:
        # El dia de referencia es el de Colombia, no el del servidor (Render corre en UTC).
        hoy = hora.hoy()
        if self.fecha_desde is None and self.fecha_hasta is None:
            return hoy - timedelta(days=DIAS_POR_DEFECTO), hoy
        desde = self.fecha_desde or (self.fecha_hasta - timedelta(days=DIAS_POR_DEFECTO))
        hasta = self.fecha_hasta or hoy
        if desde > hasta:
            raise ValueError(
                "La fecha inicial del rango no puede ser posterior a la fecha final."
            )
        maximo = rango_maximo_dias()
        if (hasta - desde).days > maximo:
            raise ValueError(
                f"El rango de fechas supera el maximo permitido de {maximo} dias."
            )
        return desde, hasta

    def descripcion_rango(self) -> str:
        desde, hasta = self.fechas_resueltas()
        return f"{desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}"


class EnvioReporte(BaseModel):

    tipo: TipoReporte = "lecturas"
    destinatario: EmailStr
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    invernadero_id: Optional[int] = None
    tipo_sensor: Optional[str] = None
    estado_alerta: Optional[str] = None
    prioridad: Optional[str] = None
    adjuntos: list[Literal["pdf", "xlsx"]] = Field(default_factory=lambda: ["pdf"])

    @model_validator(mode="before")
    @classmethod
    def _vacios_como_nulos(cls, datos):
        # La pantalla envia "" cuando un filtro esta en "Todos": significa sin filtro.
        if isinstance(datos, dict):
            return {
                clave: (None if isinstance(valor, str) and not valor.strip() else valor)
                for clave, valor in datos.items()
            }
        return datos
