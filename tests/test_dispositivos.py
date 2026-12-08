from __future__ import annotations

import importlib
import sys
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.core import auth as auth_module
from app.core.auth import get_current_user
from app.repositories.dispositivo_repo import evaluar_umbral

rutas_dispositivos = importlib.import_module("app.api.rutas_dispositivos")

CLAVE = "clave-de-prueba-del-esp32"
CABECERA = {"X-Device-Key": CLAVE}

CONFIG = {
    "temp_min": 15.0,
    "temp_max": 30.0,
    "humedad_min": 40.0,
    "humedad_max": 80.0,
    "luz_min": 100.0,
    "ph_min": 5.5,
    "ph_max": 7.0,
}


class RepoFalso:
    def __init__(self) -> None:
        self.sensores = {
            21: {"id": 21, "greenhouse_id": 1, "tipo": "temperatura", "nombre": "DHT22 temperatura", "unidad": "C"},
            22: {"id": 22, "greenhouse_id": 1, "tipo": "humedad", "nombre": "DHT22 humedad", "unidad": "%"},
            23: {"id": 23, "greenhouse_id": 1, "tipo": "humedad_suelo", "nombre": "Humedad de suelo", "unidad": "%"},
        }
        self.actuadores = {
            7: {"id": 7, "greenhouse_id": 1, "tipo": "bomba_agua", "nombre": "Bomba", "estado_actuador": "inactivo"},
            8: {"id": 8, "greenhouse_id": 1, "tipo": "luz_artificial", "nombre": "Tira LED", "estado_actuador": "activo"},
        }
        self.guardadas: list = []
        self.alertas: list = []
        self.cambios: list = []
        self.contactos: dict = {}

    def sensores_por_ids(self, ids):
        return {i: self.sensores[i] for i in ids if i in self.sensores}

    def configuraciones(self, greenhouse_ids):
        return {g: CONFIG for g in greenhouse_ids}

    def guardar_lecturas_y_alertas(self, lecturas, alertas):
        self.guardadas.extend(lecturas)
        self.alertas.extend(alertas)
        return alertas

    def actuadores_de(self, greenhouse_id):
        return [a for a in self.actuadores.values() if a["greenhouse_id"] == greenhouse_id]

    def intervalo_lectura(self, greenhouse_id):
        return 15

    def ultimas_lecturas(self, greenhouse_id):
        return [{"sensor_id": 21, "nombre": "DHT22 temperatura", "tipo": "temperatura", "unidad": "C", "valor": 24.1, "timestamp": None}]

    def sensores_con_ultima_lectura(self, greenhouse_id):
        filas = []
        for s in self.sensores.values():
            if s["greenhouse_id"] != greenhouse_id:
                continue
            con_dato = s["id"] != 23  # el sensor de suelo nunca envio
            filas.append({
                "sensor_id": s["id"], "nombre": s["nombre"], "tipo": s["tipo"],
                "unidad": s["unidad"], "timestamp": None,
                "valor": 24.1 if con_dato else None,
                "segundos": 10 if con_dato else None,
            })
        return filas

    # Presencia del ESP32 (en la base real es la tabla dispositivo_estado)
    def registrar_contacto(self, greenhouse_id, sensores_fallo=None):
        previo = self.contactos.get(greenhouse_id, {}).get("sensores_fallo", "")
        self.contactos[greenhouse_id] = {
            "ultimo_contacto": datetime(2026, 1, 1),
            "segundos": 0,
            "sensores_fallo": previo if sensores_fallo is None else sensores_fallo,
        }

    def contacto(self, greenhouse_id):
        return self.contactos.get(greenhouse_id)

    def invernaderos_con_contacto(self, segundos_max):
        return list(self.contactos)

    def actuador(self, actuator_id):
        return self.actuadores.get(actuator_id)

    def cambiar_estado(self, actuator_id, estado, usuario_id, valor_ajuste):
        self.actuadores[actuator_id]["estado_actuador"] = estado
        self.cambios.append((actuator_id, estado, usuario_id, valor_ajuste))
        return True


class _CursorPermiso:
    def __init__(self, permitido: bool) -> None:
        self._permitido = permitido

    def execute(self, sql, params=None):
        return self

    def fetchone(self):
        return {"permitido": self._permitido}

    def __enter__(self):
        return self

    def __exit__(self, *a) -> bool:
        return False


class _DbPermiso:
    def __init__(self, permitido: bool = True) -> None:
        self.permitido = permitido

    def get_connection(self):
        db = self

        class _Con:
            def cursor(self, cursor_factory=None):
                return _CursorPermiso(db.permitido)

            def __enter__(self):
                return self

            def __exit__(self, *a) -> bool:
                return False

        return _Con()


@pytest.fixture
def entorno(monkeypatch):
    repo = RepoFalso()
    permisos = _DbPermiso(True)
    monkeypatch.setenv("DEVICE_KEY", CLAVE)
    monkeypatch.setattr(rutas_dispositivos, "repo", repo)
    monkeypatch.setattr(auth_module, "_get_db", lambda: permisos)

    from main import app

    app.dependency_overrides[get_current_user] = lambda: {
        "user_id": "3",
        "sub": "3",
        "username": "admin",
        "rol": "administrador",
    }
    cliente = TestClient(app)
    yield cliente, repo, permisos
    app.dependency_overrides.clear()


# ------------------------------------------------------------ umbrales ----


def test_umbral_temperatura_alta_genera_alerta():
    alerta = evaluar_umbral("temperatura", 33.5, CONFIG)
    assert alerta["tipo"] == "temperatura_alta"
    assert alerta["umbral"] == 30.0
    assert alerta["prioridad"] == "alta"


def test_umbral_humedad_baja_genera_alerta():
    assert evaluar_umbral("humedad", 35.0, CONFIG)["tipo"] == "humedad_baja"


def test_valor_en_rango_y_tipo_sin_umbral_no_generan_alerta():
    assert evaluar_umbral("temperatura", 22.0, CONFIG) is None
    assert evaluar_umbral("humedad_suelo", 5.0, CONFIG) is None
    assert evaluar_umbral("temperatura", 99.0, None) is None


# ----------------------------------------------------- autenticacion ESP32 ----


def test_sin_clave_responde_401(entorno):
    cliente, _, _ = entorno
    r = cliente.post("/dispositivos/lecturas", json={"lecturas": [{"sensor_id": 21, "valor": 22}]})
    assert r.status_code == 401


def test_clave_incorrecta_responde_401(entorno):
    cliente, _, _ = entorno
    r = cliente.get("/dispositivos/estado", params={"greenhouse_id": 1}, headers={"X-Device-Key": "otra"})
    assert r.status_code == 401


def test_sin_device_key_configurada_responde_503(entorno, monkeypatch):
    cliente, _, _ = entorno
    monkeypatch.setenv("DEVICE_KEY", "")
    r = cliente.get("/dispositivos/estado", params={"greenhouse_id": 1}, headers=CABECERA)
    assert r.status_code == 503


# ------------------------------------------------------------ lecturas ----


def test_lecturas_validas_se_guardan_y_crean_alerta(entorno):
    cliente, repo, _ = entorno
    r = cliente.post(
        "/dispositivos/lecturas",
        headers=CABECERA,
        json={"lecturas": [
            {"sensor_id": 21, "valor": 34.2},
            {"sensor_id": 22, "valor": 60.0},
            {"sensor_id": 23, "valor": 18.0},
        ]},
    )
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert cuerpo["guardadas"] == 3
    assert [a["tipo"] for a in cuerpo["alertas_creadas"]] == ["temperatura_alta"]
    assert repo.guardadas == [(21, 34.2), (22, 60.0), (23, 18.0)]


def test_sensor_inexistente_responde_404(entorno):
    cliente, repo, _ = entorno
    r = cliente.post("/dispositivos/lecturas", headers=CABECERA, json={"lecturas": [{"sensor_id": 999, "valor": 1}]})
    assert r.status_code == 404
    assert repo.guardadas == []


def test_envio_vacio_o_demasiado_grande_responde_422(entorno):
    cliente, _, _ = entorno
    assert cliente.post("/dispositivos/lecturas", headers=CABECERA, json={"lecturas": []}).status_code == 422
    muchas = [{"sensor_id": 21, "valor": 20}] * 21
    assert cliente.post("/dispositivos/lecturas", headers=CABECERA, json={"lecturas": muchas}).status_code == 422


# ---------------------------------------------------- estado / control ----


def test_estado_devuelve_actuadores_del_invernadero(entorno):
    cliente, _, _ = entorno
    r = cliente.get("/dispositivos/estado", params={"greenhouse_id": 1}, headers=CABECERA)
    assert r.status_code == 200
    estados = {a["id"]: a["estado_actuador"] for a in r.json()["actuadores"]}
    assert estados == {7: "inactivo", 8: "activo"}


def test_accion_manual_desde_la_web_cambia_estado_y_registra_usuario(entorno):
    cliente, repo, _ = entorno
    r = cliente.post("/dispositivos/actuadores/7/accion", json={"accion": "encender"})
    assert r.status_code == 200, r.text
    assert repo.actuadores[7]["estado_actuador"] == "activo"
    assert repo.cambios[-1][:3] == (7, "activo", 3)
    # El ESP32 ve la orden en su siguiente consulta
    r = cliente.get("/dispositivos/estado", params={"greenhouse_id": 1}, headers=CABECERA)
    assert {a["id"]: a["estado_actuador"] for a in r.json()["actuadores"]}[7] == "activo"


def test_accion_manual_sin_permiso_responde_403(entorno):
    cliente, repo, permisos = entorno
    permisos.permitido = False
    r = cliente.post("/dispositivos/actuadores/7/accion", json={"accion": "encender"})
    assert r.status_code == 403
    assert repo.cambios == []


def test_dispositivo_informa_apagado_por_seguridad(entorno):
    cliente, repo, _ = entorno
    repo.actuadores[7]["estado_actuador"] = "activo"
    r = cliente.post(
        "/dispositivos/actuadores/7/estado",
        headers=CABECERA,
        json={"estado": "inactivo", "motivo": "tiempo maximo de riego"},
    )
    assert r.status_code == 200
    assert repo.actuadores[7]["estado_actuador"] == "inactivo"
    assert repo.cambios[-1][2] is None  # lo hizo el dispositivo, no un usuario


def test_panel_web_devuelve_lecturas_y_actuadores(entorno):
    cliente, _, _ = entorno
    r = cliente.get("/dispositivos/panel/1")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["lecturas"][0]["sensor_id"] == 21
    assert len(cuerpo["actuadores"]) == 2
    assert cuerpo["dispositivo"]["en_linea"] is False


def test_panel_muestra_estado_de_cada_sensor_aunque_este_desconectado(entorno):
    cliente, _, _ = entorno
    # El ESP32 consulta e informa que el DHT (21 y 22) no responde
    r = cliente.get(
        "/dispositivos/estado", params={"greenhouse_id": 1, "fallos": "21,22"}, headers=CABECERA
    )
    assert r.status_code == 200
    cuerpo = cliente.get("/dispositivos/panel/1").json()
    assert cuerpo["dispositivo"]["en_linea"] is True
    estados = {s["sensor_id"]: s["estado_sensor"] for s in cuerpo["sensores"]}
    assert estados == {21: "sin_senal", 22: "sin_senal", 23: "sin_datos"}
    # Y la web lo ofrece como invernadero conectado
    assert 1 in cliente.get("/dispositivos/conectados").json()["greenhouse_ids"]
