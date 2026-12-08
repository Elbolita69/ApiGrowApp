from __future__ import annotations

from typing import Optional

from psycopg2.extras import RealDictCursor

from app.core import hora
from app.core.database import Database

# Umbrales de greenhouse_settings que se comparan con cada tipo de sensor.
# (columna_minimo, columna_maximo); None = sin limite en ese sentido.
UMBRALES_POR_TIPO: dict[str, tuple[Optional[str], Optional[str]]] = {
    "temperatura": ("temp_min", "temp_max"),
    "humedad": ("humedad_min", "humedad_max"),
    "luz": ("luz_min", None),
    "ph": ("ph_min", "ph_max"),
}

PRIORIDAD_POR_TIPO = {"temperatura": "alta", "humedad": "media", "luz": "baja", "ph": "media"}

NOMBRES_VARIABLE = {
    "temperatura": "Temperatura",
    "humedad": "Humedad relativa",
    "luz": "Luminosidad",
    "ph": "pH del suelo",
}


def evaluar_umbral(
    tipo: str, valor: float, configuracion: Optional[dict]
) -> Optional[dict]:
    """Devuelve la alerta que corresponde a una lectura, o None si esta en rango.

    Funcion pura (sin base de datos) para poder probarla de forma aislada.
    """
    if not configuracion or tipo not in UMBRALES_POR_TIPO:
        return None
    col_min, col_max = UMBRALES_POR_TIPO[tipo]
    nombre = NOMBRES_VARIABLE.get(tipo, tipo)
    minimo = configuracion.get(col_min) if col_min else None
    maximo = configuracion.get(col_max) if col_max else None
    if minimo is not None and valor < float(minimo):
        return {
            "tipo": f"{tipo}_baja",
            "umbral": float(minimo),
            "mensaje": f"{nombre} por debajo del minimo ({valor} < {float(minimo)})",
            "prioridad": PRIORIDAD_POR_TIPO.get(tipo, "media"),
        }
    if maximo is not None and valor > float(maximo):
        return {
            "tipo": f"{tipo}_alta",
            "umbral": float(maximo),
            "mensaje": f"{nombre} por encima del maximo ({valor} > {float(maximo)})",
            "prioridad": PRIORIDAD_POR_TIPO.get(tipo, "media"),
        }
    return None


class DispositivoRepository:
    def __init__(self) -> None:
        self.db = Database()

    def sensores_por_ids(self, ids: list[int]) -> dict[int, dict]:
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, greenhouse_id, tipo, nombre, unidad FROM sensors "
                    "WHERE estado = TRUE AND id = ANY(%s);",
                    (list(ids),),
                )
                return {fila["id"]: dict(fila) for fila in cur.fetchall()}

    def configuraciones(self, greenhouse_ids: list[int]) -> dict[int, dict]:
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT * FROM greenhouse_settings "
                    "WHERE estado = TRUE AND greenhouse_id = ANY(%s);",
                    (list(greenhouse_ids),),
                )
                return {fila["greenhouse_id"]: dict(fila) for fila in cur.fetchall()}

    def guardar_lecturas_y_alertas(
        self, lecturas: list[tuple[int, float]], alertas: list[dict]
    ) -> list[dict]:
        """Inserta las lecturas y las alertas nuevas en una sola transaccion.

        No duplica alertas: si ya hay una alerta 'activa' del mismo sensor y
        tipo, no se crea otra (el ESP32 envia cada pocos minutos y la misma
        condicion generaria decenas de alertas iguales).
        """
        creadas: list[dict] = []
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                for sensor_id, valor in lecturas:
                    cur.execute(
                        "INSERT INTO sensor_readings (sensor_id, valor, estado) "
                        "VALUES (%s, %s, TRUE);",
                        (sensor_id, valor),
                    )
                for alerta in alertas:
                    cur.execute(
                        "SELECT id FROM alerts WHERE estado = TRUE "
                        "AND estado_alerta = 'activa' AND sensor_id = %s AND tipo = %s "
                        "LIMIT 1;",
                        (alerta["sensor_id"], alerta["tipo"]),
                    )
                    if cur.fetchone():
                        continue
                    cur.execute(
                        "INSERT INTO alerts (greenhouse_id, sensor_id, tipo, mensaje, "
                        "valor_actual, umbral, prioridad, estado_alerta) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, 'activa');",
                        (
                            alerta["greenhouse_id"],
                            alerta["sensor_id"],
                            alerta["tipo"],
                            alerta["mensaje"],
                            alerta["valor_actual"],
                            alerta["umbral"],
                            alerta["prioridad"],
                        ),
                    )
                    creadas.append(alerta)
        return creadas

    def actuadores_de(self, greenhouse_id: int) -> list[dict]:
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, tipo, nombre, estado_actuador, actualizado FROM actuators "
                    "WHERE estado = TRUE AND greenhouse_id = %s ORDER BY id ASC;",
                    (greenhouse_id,),
                )
                filas = [dict(fila) for fila in cur.fetchall()]
                for fila in filas:
                    # La base guarda en UTC; la API responde en hora de Colombia.
                    if fila.get("actualizado") is not None:
                        fila["actualizado"] = hora.a_zona(fila["actualizado"])
                return filas

    def intervalo_lectura(self, greenhouse_id: int) -> Optional[int]:
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT intervalo_lectura_minutos FROM greenhouse_settings "
                    "WHERE estado = TRUE AND greenhouse_id = %s;",
                    (greenhouse_id,),
                )
                fila = cur.fetchone()
                return fila["intervalo_lectura_minutos"] if fila else None

    def ultimas_lecturas(self, greenhouse_id: int) -> list[dict]:
        """Ultima lectura de cada sensor del invernadero (panel de control)."""
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT DISTINCT ON (s.id) s.id AS sensor_id, s.nombre, s.tipo, "
                    "s.unidad, sr.valor, sr.timestamp "
                    "FROM sensors s "
                    "JOIN sensor_readings sr ON sr.sensor_id = s.id AND sr.estado = TRUE "
                    "WHERE s.estado = TRUE AND s.greenhouse_id = %s "
                    "ORDER BY s.id, sr.timestamp DESC;",
                    (greenhouse_id,),
                )
                filas = [dict(fila) for fila in cur.fetchall()]
                for fila in filas:
                    if fila.get("timestamp") is not None:
                        fila["timestamp"] = hora.a_zona(fila["timestamp"])
                return filas

    # --- Presencia del dispositivo -------------------------------------
    # Se guarda en la base (no en memoria) para que cualquier instancia de la
    # API la vea: el ESP32 puede hablar con Render y el usuario mirar la web
    # desde la API de su PC, y las dos leen la misma tabla.
    _tabla_lista = False

    def _asegurar_tabla(self, cur) -> None:
        if DispositivoRepository._tabla_lista:
            return
        cur.execute(
            "CREATE TABLE IF NOT EXISTS dispositivo_estado ("
            " greenhouse_id INTEGER PRIMARY KEY,"
            " ultimo_contacto TIMESTAMPTZ NOT NULL DEFAULT now(),"
            " sensores_fallo TEXT NOT NULL DEFAULT '');"
        )
        # El indicador se activa recien despues del commit (ver _marcar_tabla_lista):
        # si la transaccion falla, la tabla se vuelve a crear en el siguiente intento.

    @staticmethod
    def _marcar_tabla_lista() -> None:
        DispositivoRepository._tabla_lista = True

    def registrar_contacto(self, greenhouse_id: int, sensores_fallo: Optional[str] = None) -> None:
        with self.db.get_connection() as conn:
            with conn.cursor() as cur:
                self._asegurar_tabla(cur)
                if sensores_fallo is None:
                    cur.execute(
                        "INSERT INTO dispositivo_estado (greenhouse_id, ultimo_contacto) "
                        "VALUES (%s, now()) ON CONFLICT (greenhouse_id) "
                        "DO UPDATE SET ultimo_contacto = now();",
                        (greenhouse_id,),
                    )
                else:
                    cur.execute(
                        "INSERT INTO dispositivo_estado (greenhouse_id, ultimo_contacto, sensores_fallo) "
                        "VALUES (%s, now(), %s) ON CONFLICT (greenhouse_id) "
                        "DO UPDATE SET ultimo_contacto = now(), sensores_fallo = EXCLUDED.sensores_fallo;",
                        (greenhouse_id, sensores_fallo),
                    )
        self._marcar_tabla_lista()

    def contacto(self, greenhouse_id: int) -> Optional[dict]:
        """Ultimo contacto del ESP32: fecha, segundos transcurridos y sensores con fallo."""
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                self._asegurar_tabla(cur)
                cur.execute(
                    "SELECT ultimo_contacto, sensores_fallo, "
                    "EXTRACT(EPOCH FROM (now() - ultimo_contacto))::int AS segundos "
                    "FROM dispositivo_estado WHERE greenhouse_id = %s;",
                    (greenhouse_id,),
                )
                fila = cur.fetchone()
                if not fila:
                    return None
                datos = dict(fila)
                datos["ultimo_contacto"] = hora.a_zona(datos["ultimo_contacto"])
                return datos
        self._marcar_tabla_lista()

    def invernaderos_con_contacto(self, segundos_max: int) -> list[int]:
        with self.db.get_connection() as conn:
            with conn.cursor() as cur:
                self._asegurar_tabla(cur)
                cur.execute(
                    "SELECT greenhouse_id FROM dispositivo_estado "
                    "WHERE ultimo_contacto > now() - make_interval(secs => %s) "
                    "ORDER BY ultimo_contacto DESC;",
                    (segundos_max,),
                )
                return [f[0] for f in cur.fetchall()]
        self._marcar_tabla_lista()

    def sensores_con_ultima_lectura(self, greenhouse_id: int) -> list[dict]:
        """Todos los sensores activos del invernadero, tengan lecturas o no,
        con su ultima lectura y cuantos segundos han pasado desde ella."""
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT s.id AS sensor_id, s.nombre, s.tipo, s.unidad, "
                    "u.valor, u.timestamp, "
                    "EXTRACT(EPOCH FROM (LOCALTIMESTAMP - u.timestamp))::int AS segundos "
                    "FROM sensors s "
                    "LEFT JOIN LATERAL ("
                    "  SELECT sr.valor, sr.timestamp FROM sensor_readings sr "
                    "  WHERE sr.sensor_id = s.id AND sr.estado = TRUE "
                    "  ORDER BY sr.timestamp DESC LIMIT 1"
                    ") u ON TRUE "
                    "WHERE s.estado = TRUE AND s.greenhouse_id = %s "
                    "ORDER BY s.id;",
                    (greenhouse_id,),
                )
                filas = [dict(fila) for fila in cur.fetchall()]
                for fila in filas:
                    if fila.get("timestamp") is not None:
                        fila["timestamp"] = hora.a_zona(fila["timestamp"])
                return filas

    def actuador(self, actuator_id: int) -> Optional[dict]:
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, greenhouse_id, tipo, nombre, estado_actuador FROM actuators "
                    "WHERE estado = TRUE AND id = %s;",
                    (actuator_id,),
                )
                fila = cur.fetchone()
                return dict(fila) if fila else None

    def cambiar_estado(
        self,
        actuator_id: int,
        estado: str,
        usuario_id: Optional[int],
        valor_ajuste: Optional[str],
    ) -> bool:
        """Actualiza el estado deseado del actuador y deja la traza en
        actuator_controls (quien lo hizo: un usuario o el propio dispositivo)."""
        accion = "encender" if estado == "activo" else "apagar"
        with self.db.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "UPDATE actuators SET estado_actuador = %s, "
                    "actualizado = CURRENT_TIMESTAMP "
                    "WHERE estado = TRUE AND id = %s RETURNING id;",
                    (estado, actuator_id),
                )
                if not cur.fetchone():
                    return False
                cur.execute(
                    "INSERT INTO actuator_controls (actuator_id, usuario_id, accion, "
                    "valor_ajuste, resultado) VALUES (%s, %s, %s, %s, 'exitoso');",
                    (actuator_id, usuario_id, accion, valor_ajuste),
                )
        return True
