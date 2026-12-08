"""Integracion con dispositivos fisicos (ESP32).

Dos grupos de endpoints:

- Para el ESP32 (cabecera X-Device-Key): subir lecturas, consultar el estado
  deseado de los actuadores e informar su estado real.
- Para la pagina web y la app (JWT + permisos del modulo 'actuators'): panel
  con las ultimas lecturas y encendido/apagado manual de los actuadores.

El control funciona por "estado deseado": la web cambia actuators.estado_actuador
y el ESP32, que consulta cada pocos segundos, enciende o apaga el rele.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.auth import require_permission
from app.core.dispositivo import verificar_dispositivo
from app.models.dispositivo import AccionManual, EnvioLecturas, ReporteEstadoActuador
from app.repositories.dispositivo_repo import DispositivoRepository, evaluar_umbral

router = APIRouter(prefix="/dispositivos", tags=["Dispositivos (ESP32)"])
repo = DispositivoRepository()

# Presencia del ESP32 por invernadero. Se guarda en la base de datos (tabla
# dispositivo_estado) para que la vea cualquier instancia de la API: el ESP32
# puede hablar con la API de Render o con la de una PC, y quien mira la web
# desde otra PC ve igual si esta "En linea". El ESP32 consulta cada 5 s; si
# pasan mas de SEGUNDOS_EN_LINEA sin contacto, se muestra "Desconectado".
SEGUNDOS_EN_LINEA = 30


def _marcar_contacto(greenhouse_id: int, fallos: str | None = None) -> None:
    try:
        repo.registrar_contacto(greenhouse_id, fallos)
    except Exception:
        # La presencia es informativa: si falla, no se corta el control.
        pass


def _contacto(greenhouse_id: int) -> dict | None:
    try:
        return repo.contacto(greenhouse_id)
    except Exception:
        return None


def _estado_conexion(greenhouse_id: int, contacto: dict | None = None) -> dict:
    contacto = contacto if contacto is not None else _contacto(greenhouse_id)
    if not contacto:
        return {"en_linea": False, "ultimo_contacto": None, "segundos_desde_contacto": None}
    segundos = max(int(contacto["segundos"] or 0), 0)
    return {
        "en_linea": segundos <= SEGUNDOS_EN_LINEA,
        "ultimo_contacto": contacto["ultimo_contacto"].isoformat(),
        "segundos_desde_contacto": segundos,
    }


def _leer_fallos(texto: str) -> set[int]:
    ids = set()
    for parte in (texto or "").split(","):
        parte = parte.strip()
        if parte.isdigit() and int(parte) > 0:
            ids.add(int(parte))
    return ids


def _estado_sensores(
    greenhouse_id: int, intervalo_min: int | None, en_linea: bool, contacto: dict | None
) -> list[dict]:
    """Ultima lectura de cada sensor y su estado:
    ok, sin_senal (el ESP32 dice que no responde), sin_datos (nunca envio)
    o desactualizado (hace mucho que no llega una lectura)."""
    limite = max(3 * 60 * (intervalo_min or 1), 180)
    fallos = _leer_fallos(contacto["sensores_fallo"]) if (en_linea and contacto) else set()
    sensores = []
    for s in repo.sensores_con_ultima_lectura(greenhouse_id):
        if s["sensor_id"] in fallos:
            estado = "sin_senal"
        elif s["valor"] is None:
            estado = "sin_datos"
        elif s["segundos"] is not None and s["segundos"] > limite:
            estado = "desactualizado"
        else:
            estado = "ok"
        s["estado_sensor"] = estado
        sensores.append(s)
    return sensores


# ---------------------------------------------------------------- ESP32 ----


@router.post("/lecturas", dependencies=[Depends(verificar_dispositivo)])
def recibir_lecturas(envio: EnvioLecturas):
    ids = sorted({l.sensor_id for l in envio.lecturas})
    sensores = repo.sensores_por_ids(ids)
    faltantes = [i for i in ids if i not in sensores]
    if faltantes:
        raise HTTPException(
            status_code=404,
            detail=f"Sensores no registrados o inactivos: {faltantes}",
        )

    configuraciones = repo.configuraciones(
        sorted({s["greenhouse_id"] for s in sensores.values()})
    )
    alertas = []
    for lectura in envio.lecturas:
        sensor = sensores[lectura.sensor_id]
        alerta = evaluar_umbral(
            sensor["tipo"], lectura.valor, configuraciones.get(sensor["greenhouse_id"])
        )
        if alerta:
            alerta.update(
                sensor_id=sensor["id"],
                greenhouse_id=sensor["greenhouse_id"],
                valor_actual=lectura.valor,
            )
            alertas.append(alerta)

    for greenhouse_id in {s["greenhouse_id"] for s in sensores.values()}:
        _marcar_contacto(greenhouse_id)
    creadas = repo.guardar_lecturas_y_alertas(
        [(l.sensor_id, l.valor) for l in envio.lecturas], alertas
    )
    return {
        "guardadas": len(envio.lecturas),
        "alertas_creadas": [
            {"tipo": a["tipo"], "mensaje": a["mensaje"]} for a in creadas
        ],
    }


@router.get("/estado", dependencies=[Depends(verificar_dispositivo)])
def estado_deseado(
    greenhouse_id: int = Query(gt=0),
    fallos: str = Query(default="", max_length=200),
):
    _marcar_contacto(greenhouse_id, ",".join(str(i) for i in sorted(_leer_fallos(fallos))))
    actuadores = repo.actuadores_de(greenhouse_id)
    return {
        "actuadores": [
            {
                "id": a["id"],
                "tipo": a["tipo"],
                "estado_actuador": a["estado_actuador"],
            }
            for a in actuadores
        ],
        "intervalo_lectura_minutos": repo.intervalo_lectura(greenhouse_id),
    }


@router.post(
    "/actuadores/{actuator_id}/estado", dependencies=[Depends(verificar_dispositivo)]
)
def informar_estado(actuator_id: int, reporte: ReporteEstadoActuador):
    actual = repo.actuador(actuator_id)
    if not actual:
        raise HTTPException(status_code=404, detail="Actuador no encontrado")
    _marcar_contacto(actual["greenhouse_id"])
    if actual["estado_actuador"] == reporte.estado:
        return {"mensaje": "Sin cambios", "estado_actuador": reporte.estado}
    repo.cambiar_estado(
        actuator_id, reporte.estado, None, f"dispositivo: {reporte.motivo or 'reporte'}"[:50]
    )
    return {"mensaje": "Estado actualizado", "estado_actuador": reporte.estado}


# ------------------------------------------------------ Pagina web / app ----


@router.get(
    "/panel/{greenhouse_id}",
    dependencies=[Depends(require_permission("actuators", "ver"))],
)
def panel(greenhouse_id: int):
    intervalo = repo.intervalo_lectura(greenhouse_id)
    contacto = _contacto(greenhouse_id)
    conexion = _estado_conexion(greenhouse_id, contacto)
    return {
        "lecturas": repo.ultimas_lecturas(greenhouse_id),
        "sensores": _estado_sensores(greenhouse_id, intervalo, conexion["en_linea"], contacto),
        "actuadores": repo.actuadores_de(greenhouse_id),
        "intervalo_lectura_minutos": intervalo,
        "dispositivo": conexion,
    }


@router.get(
    "/conectados",
    dependencies=[Depends(require_permission("actuators", "ver"))],
)
def conectados():
    """Invernaderos con un ESP32 en linea (el panel abre ese por defecto)."""
    try:
        ids = repo.invernaderos_con_contacto(SEGUNDOS_EN_LINEA)
    except Exception:
        ids = []
    return {"greenhouse_ids": ids}


@router.post("/actuadores/{actuator_id}/accion")
def accion_manual(
    actuator_id: int,
    orden: AccionManual,
    usuario: dict = Depends(require_permission("actuators", "editar")),
):
    actuador = repo.actuador(actuator_id)
    if not actuador:
        raise HTTPException(status_code=404, detail="Actuador no encontrado")
    estado = "activo" if orden.accion == "encender" else "inactivo"
    try:
        usuario_id = int(usuario.get("sub"))
    except (TypeError, ValueError):
        usuario_id = None
    repo.cambiar_estado(actuator_id, estado, usuario_id, "manual desde la web")
    conexion = _estado_conexion(actuador["greenhouse_id"])
    if conexion["en_linea"]:
        mensaje = f"Orden enviada: {orden.accion}. El ESP32 la aplicara en unos segundos."
    else:
        mensaje = (
            f"Orden guardada: {orden.accion}. El ESP32 esta desconectado; "
            "la aplicara cuando vuelva a conectarse."
        )
    return {"mensaje": mensaje, "estado_actuador": estado, "en_linea": conexion["en_linea"]}
