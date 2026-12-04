"""Registra en la base de datos los modulos nuevos de la medicion RA1.

Ejecutar con: ./.venv/Scripts/python.exe scripts/actualizar_modulos_ra1.py

Es idempotente: se puede volver a ejecutar sin duplicar filas.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.core.database import Database  # noqa: E402

MODULOS = [
    ("tablero", "Tablero de indicadores y graficos (dashboard)"),
    ("reportes", "Busqueda, exportacion y envio de reportes"),
]

TODOS = [
    "administrador",
    "supervisor",
    "agronomo",
    "regador",
    "tecnico",
    "auxiliar_riego",
    "planificador",
    "calidad",
    "mantenimiento",
    "lector",
]

ENVIAN = ["administrador", "supervisor", "agronomo", "calidad"]
EDITAN = ["administrador", "supervisor", "agronomo"]


def ejecutar(db: Database, sql: str, params=None) -> None:
    """Ejecuta una sentencia de escritura (Database.consultar es solo lectura)."""
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)


def aplicar() -> None:
    db = Database()
    for nombre, descripcion in MODULOS:
        ejecutar(
            db,
            "INSERT INTO modulo (nombre, descripcion) VALUES (%s, %s) "
            "ON CONFLICT (nombre) DO UPDATE SET descripcion = EXCLUDED.descripcion;",
            (nombre, descripcion),
        )

    for modulo in ("tablero", "reportes"):
        ejecutar(
            db,
            """
            INSERT INTO moduloxrol
                (rol_id, modulo_id, puede_ver, puede_crear, puede_editar, puede_eliminar)
            SELECT r.id, m.id, TRUE, FALSE, FALSE, FALSE
            FROM rol r, modulo m
            WHERE r.nombre = ANY(%s) AND m.nombre = %s
            ON CONFLICT (rol_id, modulo_id) DO NOTHING;
            """,
            (TODOS, modulo),
        )

    ejecutar(
        db,
        """
        INSERT INTO moduloxrol
            (rol_id, modulo_id, puede_ver, puede_crear, puede_editar, puede_eliminar)
        SELECT r.id, m.id, TRUE, TRUE, FALSE, FALSE
        FROM rol r, modulo m
        WHERE r.nombre = ANY(%s) AND m.nombre = 'reportes'
        ON CONFLICT (rol_id, modulo_id)
        DO UPDATE SET puede_crear = TRUE;
        """,
        (ENVIAN,),
    )
    ejecutar(
        db,
        """
        INSERT INTO moduloxrol
            (rol_id, modulo_id, puede_ver, puede_crear, puede_editar, puede_eliminar)
        SELECT r.id, m.id, TRUE, TRUE, TRUE, FALSE
        FROM rol r, modulo m
        WHERE r.nombre = ANY(%s) AND m.nombre = 'reportes'
        ON CONFLICT (rol_id, modulo_id)
        DO UPDATE SET puede_editar = TRUE;
        """,
        (EDITAN,),
    )
    ejecutar(
        db,
        """
        INSERT INTO moduloxrol
            (rol_id, modulo_id, puede_ver, puede_crear, puede_editar, puede_eliminar)
        SELECT r.id, m.id, TRUE, TRUE, TRUE, TRUE
        FROM rol r, modulo m
        WHERE r.nombre = 'administrador' AND m.nombre = 'reportes'
        ON CONFLICT (rol_id, modulo_id)
        DO UPDATE SET puede_eliminar = TRUE;
        """
    )

    filas = db.consultar(
        """
        SELECT r.nombre AS rol, m.nombre AS modulo, mr.puede_ver, mr.puede_crear,
               mr.puede_editar, mr.puede_eliminar
        FROM moduloxrol mr
        JOIN rol r ON r.id = mr.rol_id
        JOIN modulo m ON m.id = mr.modulo_id
        WHERE m.nombre IN ('tablero', 'reportes')
        ORDER BY r.nombre, m.nombre;
        """
    )
    print(f"Permisos registrados: {len(filas)} filas")
    for fila in filas:
        print(
            f"  {fila['rol']:<14} {fila['modulo']:<10} ver={fila['puede_ver']} "
            f"crear={fila['puede_crear']} editar={fila['puede_editar']} "
            f"eliminar={fila['puede_eliminar']}"
        )


if __name__ == "__main__":
    aplicar()
