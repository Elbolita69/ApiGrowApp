from __future__ import annotations

import io
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import importlib

from app.core import auth as auth_module
from app.core.auth import get_current_user
from app.models.reporte import FiltrosReporte
rutas_reportes = importlib.import_module("app.api.rutas_reportes")

from app.repositories.reporte_repo import (
    COLUMNAS_ALERTAS,
    COLUMNAS_LECTURAS,
    ReporteRepository,
)

FILAS_LECTURAS = [
    {
        "invernadero": "Invernadero Tomate Chonto Cajica",
        "sensor": "Sensor Temperatura 01",
        "tipo_sensor": "temperatura",
        "unidad": "C",
        "valor": 22.5,
        "fecha_lectura": "2026-11-01 08:00:00",
        "cultivo": "Tomate chonto",
    }
]

FILAS_ALERTAS = [
    {
        "invernadero": "Invernadero Tomate Chonto Cajica",
        "sensor": "Sensor Temperatura 01",
        "tipo_alerta": "temperatura_alta",
        "mensaje": "Temperatura por encima del umbral",
        "prioridad": "alta",
        "estado_alerta": "activa",
        "valor_actual": 31.2,
        "umbral": 30.0,
        "fecha_alerta": "2026-11-01 08:00:00",
    }
]


class _CursorFalso:
    def __init__(self) -> None:
        self._fila = {"permitido": True}

    def execute(self, sql, params=None):
        return self

    def fetchone(self):
        return self._fila

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class _ConexionFalsa:
    def cursor(self, cursor_factory=None):
        return _CursorFalso()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class _DbFalsa:
    def get_connection(self):
        return _ConexionFalsa()


class RepoFalso:

    def __init__(self) -> None:
        self.filtros: FiltrosReporte | None = None

    def consultar(self, filtros, con_total=False):
        self.filtros = filtros
        return FILAS_ALERTAS if filtros.tipo == "alertas" else FILAS_LECTURAS

    def total_de(self, filas=None):
        return len(FILAS_ALERTAS if self.filtros.tipo == "alertas" else FILAS_LECTURAS)

    def columnas(self, filtros):
        return COLUMNAS_ALERTAS if filtros.tipo == "alertas" else COLUMNAS_LECTURAS

    def opciones(self):
        return {
            "invernaderos": [{"id": 1, "nombre": "Invernadero Tomate Chonto Cajica"}],
            "tipos_sensor": ["temperatura"],
            "estados_alerta": ["activa"],
            "prioridades": ["alta"],
            "cultivos": ["Tomate chonto"],
        }


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setattr(auth_module, "_get_db", lambda: _DbFalsa())
    monkeypatch.setattr(rutas_reportes, "repo", RepoFalso())

    from main import app

    app.dependency_overrides[get_current_user] = lambda: {
        "user_id": 1,
        "sub": "1",
        "username": "admin",
        "rol": "administrador",
    }
    with TestClient(app) as _:
        pass
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


def test_buscar_devuelve_estructura_y_sin_identificadores(cliente):
    respuesta = cliente.get("/reportes/buscar", params={"tipo": "lecturas"})
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["tipo"] == "lecturas"
    assert cuerpo["total"] == 1
    assert cuerpo["columnas"] == COLUMNAS_LECTURAS
    fila = cuerpo["filas"][0]
    assert fila["invernadero"] == "Invernadero Tomate Chonto Cajica"
    for clave in fila:
        assert clave != "id"
        assert not clave.endswith("_id")


def test_columnas_definidas_no_exponen_identificadores():
    for columnas in (COLUMNAS_LECTURAS, COLUMNAS_ALERTAS):
        for columna in columnas:
            assert columna["clave"] != "id"
            assert not columna["clave"].endswith("_id")


def test_buscar_rechaza_rango_de_fechas_invertido(cliente):
    respuesta = cliente.get(
        "/reportes/buscar",
        params={
            "tipo": "lecturas",
            "fecha_desde": "2026-11-10",
            "fecha_hasta": "2026-11-01",
        },
    )
    assert respuesta.status_code == 400
    assert "posterior" in respuesta.json()["detail"]


def test_buscar_rechaza_rango_mayor_al_maximo(cliente, monkeypatch):
    monkeypatch.setenv("REPORTE_MAX_DIAS", "10")
    respuesta = cliente.get(
        "/reportes/buscar",
        params={
            "tipo": "lecturas",
            "fecha_desde": (date.today() - timedelta(days=60)).isoformat(),
            "fecha_hasta": date.today().isoformat(),
        },
    )
    assert respuesta.status_code == 400
    assert "maximo" in respuesta.json()["detail"]


def test_buscar_rechaza_limite_fuera_de_rango(cliente):
    respuesta = cliente.get("/reportes/buscar", params={"tipo": "lecturas", "limite": 5000})
    assert respuesta.status_code == 400
    assert "limite" in respuesta.json()["detail"].lower()


def test_buscar_rechaza_tipo_invalido(cliente):
    respuesta = cliente.get("/reportes/buscar", params={"tipo": "inventado"})
    assert respuesta.status_code == 422


def test_opciones_devuelve_listas_de_filtro(cliente):
    respuesta = cliente.get("/reportes/opciones")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["invernaderos"][0]["nombre"]
    assert "temperatura" in cuerpo["tipos_sensor"]


def test_exportar_pdf_devuelve_archivo_pdf(cliente):
    respuesta = cliente.get("/reportes/exportar", params={"formato": "pdf"})
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"] == "application/pdf"
    assert "attachment" in respuesta.headers["content-disposition"]
    assert respuesta.content.startswith(b"%PDF")


def test_exportar_excel_es_legible_y_no_expone_identificadores(cliente):
    respuesta = cliente.get("/reportes/exportar", params={"formato": "xlsx"})
    assert respuesta.status_code == 200
    libro = load_workbook(io.BytesIO(respuesta.content))
    hoja = libro.active
    encabezados = [hoja.cell(row=3, column=indice + 1).value for indice in range(len(COLUMNAS_LECTURAS))]
    assert encabezados == [columna["etiqueta"] for columna in COLUMNAS_LECTURAS]
    assert "id" not in [str(valor).lower() for valor in encabezados]
    valores = [
        hoja.cell(row=fila, column=columna).value
        for fila in range(4, 5)
        for columna in range(1, len(COLUMNAS_LECTURAS) + 1)
    ]
    assert "Invernadero Tomate Chonto Cajica" in valores
    pie = " ".join(
        str(hoja.cell(row=fila, column=1).value)
        for fila in range(hoja.max_row - 2, hoja.max_row + 1)
    )
    assert "admin" in pie


def test_enviar_503_cuando_smtp_no_esta_configurado(cliente, monkeypatch):
    for variable in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"):
        monkeypatch.delenv(variable, raising=False)
    respuesta = cliente.post(
        "/reportes/enviar",
        json={
            "tipo": "lecturas",
            "destinatario": "control@ejemplo.com",
            "adjuntos": ["pdf"],
        },
    )
    assert respuesta.status_code == 503
    assert "correo" in respuesta.json()["detail"].lower()


def test_enviar_rechaza_destinatario_invalido(cliente):
    respuesta = cliente.post(
        "/reportes/enviar",
        json={"tipo": "lecturas", "destinatario": "no-es-un-correo", "adjuntos": ["pdf"]},
    )
    assert respuesta.status_code == 422


def test_repositorio_consulta_multiplas_tablas_con_join(patch_db):
    fake = patch_db(sys.modules["app.repositories.reporte_repo"])
    repo = ReporteRepository()

    repo.consultar(FiltrosReporte(tipo="lecturas"))
    sql = fake.consultas[-1][0].lower()
    for tabla in (
        "sensor_readings",
        "sensors",
        "greenhouses",
        "crop_batches",
        "crops",
    ):
        assert tabla in sql, sql

    repo.consultar(FiltrosReporte(tipo="alertas"))
    sql = fake.consultas[-1][0].lower()
    for tabla in ("alerts", "greenhouses", "sensors"):
        assert tabla in sql, sql


def test_repositorio_filtra_por_dias_de_colombia(patch_db):
    """El rango son dias de Colombia y el ultimo dia queda incluido."""
    fake = patch_db(sys.modules["app.repositories.reporte_repo"])
    repo = ReporteRepository()

    repo.consultar(FiltrosReporte(tipo="lecturas", fecha_desde=date(2026, 12, 8), fecha_hasta=date(2026, 12, 8)))
    params = fake.consultas[-1][1]
    # 8 de diciembre en Colombia: de 05:00 UTC hasta el inicio del 9 (excluido).
    assert datetime(2026, 12, 8, 5, 0, 0) in params
    assert datetime(2026, 12, 9, 5, 0, 0) in params
    # No se filtran las fechas crudas (que el servidor leeria en UTC).
    assert date(2026, 12, 8) not in params


def test_normalizar_devuelve_la_hora_de_colombia():
    from app.repositories.reporte_repo import _normalizar

    # La base guarda 20:36 UTC; en Colombia son las 15:36.
    assert _normalizar(datetime(2026, 12, 8, 20, 36, 22)) == "2026-12-08 15:36:22"
    assert _normalizar(date(2026, 12, 8)) == "2026-12-08"
