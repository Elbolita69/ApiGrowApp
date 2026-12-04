from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Optional

from app.core.database import Database
from app.models.reporte import FiltrosReporte

COLUMNAS_LECTURAS = [
    {"clave": "invernadero", "etiqueta": "Invernadero"},
    {"clave": "sensor", "etiqueta": "Sensor"},
    {"clave": "tipo_sensor", "etiqueta": "Tipo de sensor"},
    {"clave": "unidad", "etiqueta": "Unidad"},
    {"clave": "valor", "etiqueta": "Valor"},
    {"clave": "fecha_lectura", "etiqueta": "Fecha de la lectura"},
    {"clave": "cultivo", "etiqueta": "Cultivo"},
]

COLUMNAS_ALERTAS = [
    {"clave": "invernadero", "etiqueta": "Invernadero"},
    {"clave": "sensor", "etiqueta": "Sensor"},
    {"clave": "tipo_alerta", "etiqueta": "Tipo de alerta"},
    {"clave": "mensaje", "etiqueta": "Mensaje"},
    {"clave": "prioridad", "etiqueta": "Prioridad"},
    {"clave": "estado_alerta", "etiqueta": "Estado"},
    {"clave": "valor_actual", "etiqueta": "Valor actual"},
    {"clave": "umbral", "etiqueta": "Umbral"},
    {"clave": "fecha_alerta", "etiqueta": "Fecha de la alerta"},
]

# Lecturas: sensor_readings + sensors + greenhouses + crop_batches + crops (5 tablas).
# El LATERAL evita multiplicar filas cuando un invernadero tiene varios lotes.
SQL_LECTURAS = """
    SELECT g.nombre AS invernadero,
           s.nombre AS sensor,
           s.tipo AS tipo_sensor,
           s.unidad AS unidad,
           sr.valor AS valor,
           sr.timestamp AS fecha_lectura,
           c.nombre AS cultivo
    FROM sensor_readings sr
    JOIN sensors s ON s.id = sr.sensor_id
    JOIN greenhouses g ON g.id = s.greenhouse_id
    LEFT JOIN LATERAL (
        SELECT cb.crop_id
        FROM crop_batches cb
        WHERE cb.greenhouse_id = g.id AND cb.estado = TRUE
        ORDER BY cb.fecha_siembra DESC
        LIMIT 1
    ) ult ON TRUE
    LEFT JOIN crops c ON c.id = ult.crop_id
    WHERE sr.estado = TRUE AND s.estado = TRUE AND g.estado = TRUE
"""

# Alertas: alerts + greenhouses + sensors (3 tablas).
SQL_ALERTAS = """
    SELECT g.nombre AS invernadero,
           COALESCE(s.nombre, 'Sin sensor') AS sensor,
           a.tipo AS tipo_alerta,
           a.mensaje AS mensaje,
           a.prioridad AS prioridad,
           a.estado_alerta AS estado_alerta,
           a.valor_actual AS valor_actual,
           a.umbral AS umbral,
           a.creado AS fecha_alerta
    FROM alerts a
    JOIN greenhouses g ON g.id = a.greenhouse_id
    LEFT JOIN sensors s ON s.id = a.sensor_id
    WHERE a.estado = TRUE AND g.estado = TRUE
"""


def _normalizar(valor: Any) -> Any:
    """Convierte tipos de Postgres a tipos serializables en JSON."""
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, (date,)):
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    return valor


class ReporteRepository:
    """Consultas del modulo de reportes.

    Las filas devueltas solo contienen valores descriptivos: ningun
    identificador interno de las tablas-base se expone en la salida.
    """

    def __init__(self) -> None:
        self.db = Database()
        self.ultimo_total = 0

    def _condiciones(self, filtros: FiltrosReporte) -> tuple[str, list[Any]]:
        desde, hasta = filtros.fechas_resueltas()
        condiciones: list[str] = []
        params: list[Any] = []

        if filtros.tipo == "lecturas":
            condiciones.append("sr.timestamp >= %s")
            params.append(desde)
            condiciones.append("sr.timestamp < %s")
            params.append(hasta)
            if filtros.invernadero_id is not None:
                condiciones.append("s.greenhouse_id = %s")
                params.append(filtros.invernadero_id)
            if filtros.tipo_sensor:
                condiciones.append("s.tipo = %s")
                params.append(filtros.tipo_sensor)
        else:
            condiciones.append("a.creado >= %s")
            params.append(desde)
            condiciones.append("a.creado < %s")
            params.append(hasta)
            if filtros.invernadero_id is not None:
                condiciones.append("a.greenhouse_id = %s")
                params.append(filtros.invernadero_id)
            if filtros.estado_alerta:
                condiciones.append("a.estado_alerta = %s")
                params.append(filtros.estado_alerta)
            if filtros.prioridad:
                condiciones.append("a.prioridad = %s")
                params.append(filtros.prioridad)

        return " AND ".join(condiciones), params

    def _sql_base(self, filtros: FiltrosReporte) -> tuple[str, list[Any]]:
        where, params = self._condiciones(filtros)
        base = SQL_LECTURAS if filtros.tipo == "lecturas" else SQL_ALERTAS
        return base + " AND " + where, params

    def contar(self, filtros: FiltrosReporte) -> int:
        sql, params = self._sql_base(filtros)
        conteo = f"SELECT COUNT(*) AS total FROM ({sql}) AS sub"
        filas = self.db.consultar(conteo, params)
        if not filas:
            return 0
        return int(filas[0].get("total") or 0)

    def consultar(self, filtros: FiltrosReporte, con_total: bool = False) -> list[dict]:
        """Devuelve las filas del reporte.

        con_total=True agrega el total de filas coincidentes en la misma
        consulta (COUNT(*) OVER ()), evitando un segundo viaje a la base.
        """
        sql, params = self._sql_base(filtros)
        if con_total:
            sql = f"SELECT sub.*, COUNT(*) OVER () AS _total FROM ({sql}) AS sub"
        orden = (
            " ORDER BY fecha_lectura DESC, sensor ASC"
            if filtros.tipo == "lecturas"
            else " ORDER BY fecha_alerta DESC, invernadero ASC"
        )
        paginacion = f" LIMIT {filtros.limite} OFFSET {filtros.offset};"
        filas = self.db.consultar(sql + orden + paginacion, params)
        resultado = []
        total = 0
        for indice, fila in enumerate(filas):
            limpia = {clave: _normalizar(valor) for clave, valor in fila.items()}
            if indice == 0 and "_total" in limpia:
                total = int(limpia.get("_total") or 0)
            limpia.pop("_total", None)
            resultado.append(limpia)
        self.ultimo_total = total
        return resultado

    def total_de(self, filas: Optional[list[dict]] = None) -> int:
        """Total de filas coincidentes de la ultima consulta con con_total=True."""
        return int(self.ultimo_total or 0)

    def columnas(self, filtros: FiltrosReporte) -> list[dict]:
        return COLUMNAS_LECTURAS if filtros.tipo == "lecturas" else COLUMNAS_ALERTAS

    def opciones(self) -> dict:
        invernaderos = self.db.consultar(
            "SELECT id, nombre FROM greenhouses WHERE estado = TRUE ORDER BY nombre;"
        )
        tipos_sensor = [
            fila["tipo"]
            for fila in self.db.consultar(
                "SELECT DISTINCT tipo FROM sensors WHERE estado = TRUE ORDER BY tipo;"
            )
        ]
        estados_alerta = [
            fila["estado_alerta"]
            for fila in self.db.consultar(
                "SELECT DISTINCT estado_alerta FROM alerts "
                "WHERE estado = TRUE ORDER BY estado_alerta;"
            )
        ]
        prioridades = [
            fila["prioridad"]
            for fila in self.db.consultar(
                "SELECT DISTINCT prioridad FROM alerts "
                "WHERE estado = TRUE ORDER BY prioridad;"
            )
        ]
        cultivos = [
            fila["nombre"]
            for fila in self.db.consultar(
                "SELECT nombre FROM crops WHERE estado = TRUE ORDER BY nombre;"
            )
        ]
        return {
            "invernaderos": [
                {"id": fila["id"], "nombre": fila["nombre"]} for fila in invernaderos
            ],
            "tipos_sensor": tipos_sensor,
            "estados_alerta": estados_alerta,
            "prioridades": prioridades,
            "cultivos": cultivos,
        }
