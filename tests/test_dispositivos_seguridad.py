"""Pruebas de seguridad del modulo de dispositivos (ESP32).

Este archivo NO reemplaza `get_current_user`: usa el JWT real para comprobar
que los endpoints del dispositivo y los de la web estan bien separados.

- Los endpoints del ESP32 (`/dispositivos/lecturas`, `/dispositivos/estado`,
  `/dispositivos/actuadores/{id}/estado`) exigen la cabecera `X-Device-Key` y
  no dependen de los permisos de un usuario.
- Los endpoints de la web (`/dispositivos/panel/{id}`, `/dispositivos/conectados`,
  `/dispositivos/actuadores/{id}/accion`) exigen JWT y permiso del modulo
  `actuators`; la clave del dispositivo no sirve para entrar a la web.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.core import auth as auth_module
from app.core.auth import create_access_token

rutas_dispositivos = importlib.import_module("app.api.rutas_dispositivos")

from test_dispositivos import CABECERA, CLAVE, RepoFalso, _DbPermiso  # noqa: E402

# Endpoints del ESP32: metodo, ruta y parametros de la llamada.
ENDPOINTS_DISPOSITIVO = [
    ("post", "/dispositivos/lecturas", {"json": {"lecturas": [{"sensor_id": 21, "valor": 22}]}}),
    ("get", "/dispositivos/estado", {"params": {"greenhouse_id": 1}}),
    ("post", "/dispositivos/actuadores/7/estado", {"json": {"estado": "activo"}}),
]

# Endpoints de la web: exigen JWT y permiso de actuators.
ENDPOINTS_WEB = [
    ("get", "/dispositivos/panel/1", {}),
    ("get", "/dispositivos/conectados", {}),
    ("post", "/dispositivos/actuadores/7/accion", {"json": {"accion": "encender"}}),
]


def _token(rol: str = "administrador") -> dict:
    return {"Authorization": "Bearer " + create_access_token({"sub": "3", "rol": rol})}


@pytest.fixture
def cliente(monkeypatch):
    repo = RepoFalso()
    permisos = _DbPermiso(True)
    monkeypatch.setenv("DEVICE_KEY", CLAVE)
    monkeypatch.setattr(rutas_dispositivos, "repo", repo)
    monkeypatch.setattr(auth_module, "_get_db", lambda: permisos)

    from main import app

    # Sin override de get_current_user: el JWT se valida de verdad.
    app.dependency_overrides.clear()
    test = TestClient(app)
    yield test, repo, permisos
    app.dependency_overrides.clear()


@pytest.mark.parametrize("metodo,ruta,kw", ENDPOINTS_DISPOSITIVO)
def test_dispositivo_sin_clave_responde_401(cliente, metodo, ruta, kw):
    test, repo, _ = cliente
    for cabeceras in ({}, _token(), {"X-Device-Key": CLAVE + " "}, {"X-Device-Key": CLAVE[:-1]}):
        r = getattr(test, metodo)(ruta, headers=cabeceras, **kw)
        assert r.status_code == 401
    # Un rechazo no deja datos: ni lecturas, ni cambios de actuador, ni contacto.
    assert repo.guardadas == []
    assert repo.cambios == []
    assert repo.contactos == {}


@pytest.mark.parametrize("metodo,ruta,kw", ENDPOINTS_DISPOSITIVO)
def test_dispositivo_no_depende_de_permisos_de_usuario(cliente, metodo, ruta, kw):
    test, _, permisos = cliente
    permisos.permitido = False
    r = getattr(test, metodo)(ruta, headers=CABECERA, **kw)
    assert r.status_code == 200


@pytest.mark.parametrize("metodo,ruta,kw", ENDPOINTS_WEB)
def test_web_exige_jwt_y_permiso(cliente, metodo, ruta, kw):
    test, _, permisos = cliente
    for cabeceras in ({}, CABECERA, {"Authorization": "Bearer basura"}):
        r = getattr(test, metodo)(ruta, headers=cabeceras, **kw)
        assert r.status_code == 401
    assert getattr(test, metodo)(ruta, headers=_token(), **kw).status_code == 200
    permisos.permitido = False
    r = getattr(test, metodo)(ruta, headers=_token("invitado"), **kw)
    assert r.status_code == 403


def test_lista_de_sensores_fallo_se_sanea(cliente):
    test, repo, _ = cliente
    test.get(
        "/dispositivos/estado",
        params={"greenhouse_id": 1, "fallos": "21;DROP TABLE x--,abc,-5,0,22"},
        headers=CABECERA,
    )
    assert repo.contactos[1]["sensores_fallo"] == "22"


def test_valor_fuera_del_rango_de_la_columna_se_rechaza(cliente):
    test, repo, _ = cliente
    r = test.post(
        "/dispositivos/lecturas",
        json={"lecturas": [{"sensor_id": 21, "valor": 1_000_000}]},
        headers=CABECERA,
    )
    assert r.status_code == 422
    assert repo.guardadas == []


def test_descubrimiento_por_udp_se_puede_desactivar(monkeypatch):
    from app.core import descubrimiento

    for valor in ("true", "TRUE", "1", "si"):
        monkeypatch.setenv("DISCOVERY_DISABLED", valor)
        descubrimiento._hilo = None
        descubrimiento.iniciar()
        assert descubrimiento._hilo is None


def test_cors_expone_content_disposition(cliente):
    test, _, _ = cliente
    r = test.get("/", headers={"Origin": "http://localhost:5173"})
    assert "Content-Disposition" in r.headers.get("access-control-expose-headers", "")
