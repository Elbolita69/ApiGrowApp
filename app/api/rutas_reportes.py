from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import ValidationError

from app.core.auth import require_permission
from app.models.reporte import EnvioReporte, FiltrosReporte
from app.repositories.reporte_repo import ReporteRepository
from app.services import correo as servicio_correo
from app.services.reporte_service import generar_excel, generar_pdf, titulo_reporte

router = APIRouter(prefix="/reportes", tags=["Reportes"])
repo = ReporteRepository()

MIME_PDF = "application/pdf"
MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _error_400(mensaje: str) -> HTTPException:
    return HTTPException(status_code=400, detail=mensaje)


def _construir_filtros(
    tipo: str,
    fecha_desde: Optional[date],
    fecha_hasta: Optional[date],
    invernadero_id: Optional[int],
    tipo_sensor: Optional[str],
    estado_alerta: Optional[str],
    prioridad: Optional[str],
    limite: int,
    offset: int,
) -> FiltrosReporte:
    try:
        filtros = FiltrosReporte(
            tipo=tipo,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            invernadero_id=invernadero_id,
            tipo_sensor=tipo_sensor,
            estado_alerta=estado_alerta,
            prioridad=prioridad,
            limite=limite,
            offset=offset,
        )
    except ValidationError as exc:
        raise _error_400(str(exc.errors()[0].get("msg", "Parametros invalidos")))
    try:
        filtros.fechas_resueltas()
    except ValueError as exc:
        raise _error_400(str(exc))
    return filtros


def _nombre_usuario(usuario: dict) -> str:
    return usuario.get("nombre") or usuario.get("username") or "Usuario del sistema"


@router.get("/buscar", dependencies=[Depends(require_permission("reportes", "ver"))])
def buscar_reportes(
    tipo: str = Query("lecturas", pattern="^(lecturas|alertas)$"),
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    invernadero_id: Optional[int] = Query(None),
    tipo_sensor: Optional[str] = Query(None),
    estado_alerta: Optional[str] = Query(None),
    prioridad: Optional[str] = Query(None),
    limite: int = Query(100),
    offset: int = Query(0),
):
    filtros = _construir_filtros(
        tipo,
        fecha_desde,
        fecha_hasta,
        invernadero_id,
        tipo_sensor,
        estado_alerta,
        prioridad,
        limite,
        offset,
    )
    filas = repo.consultar(filtros, con_total=True)
    total = repo.total_de(filas)
    return {
        "tipo": filtros.tipo,
        "total": total,
        "limite": filtros.limite,
        "offset": filtros.offset,
        "columnas": repo.columnas(filtros),
        "filas": filas,
    }


@router.get("/opciones", dependencies=[Depends(require_permission("reportes", "ver"))])
def opciones_reportes():
    return repo.opciones()


@router.get("/exportar", dependencies=[Depends(require_permission("reportes", "ver"))])
def exportar_reporte(
    formato: str = Query("pdf", pattern="^(pdf|xlsx)$"),
    tipo: str = Query("lecturas", pattern="^(lecturas|alertas)$"),
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    invernadero_id: Optional[int] = Query(None),
    tipo_sensor: Optional[str] = Query(None),
    estado_alerta: Optional[str] = Query(None),
    prioridad: Optional[str] = Query(None),
    usuario: dict = Depends(require_permission("reportes", "ver")),
):
    filtros = _construir_filtros(
        tipo,
        fecha_desde,
        fecha_hasta,
        invernadero_id,
        tipo_sensor,
        estado_alerta,
        prioridad,
        1000,
        0,
    )
    columnas = repo.columnas(filtros)
    filas = repo.consultar(filtros)
    rango = filtros.descripcion_rango()
    solicitante = _nombre_usuario(usuario)

    if formato == "pdf":
        contenido = generar_pdf(filtros.tipo, columnas, filas, rango, solicitante)
        mime = MIME_PDF
        extension = "pdf"
    else:
        contenido = generar_excel(filtros.tipo, columnas, filas, rango, solicitante)
        mime = MIME_XLSX
        extension = "xlsx"

    nombre = f"reporte_{filtros.tipo}.{extension}"
    return Response(
        content=contenido,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@router.post("/enviar", dependencies=[Depends(require_permission("reportes", "crear"))])
def enviar_reporte(
    solicitud: EnvioReporte,
    usuario: dict = Depends(require_permission("reportes", "crear")),
):
    filtros = _construir_filtros(
        solicitud.tipo,
        solicitud.fecha_desde,
        solicitud.fecha_hasta,
        solicitud.invernadero_id,
        solicitud.tipo_sensor,
        solicitud.estado_alerta,
        solicitud.prioridad,
        1000,
        0,
    )
    columnas = repo.columnas(filtros)
    filas = repo.consultar(filtros)
    rango = filtros.descripcion_rango()
    solicitante = _nombre_usuario(usuario)

    adjuntos: list[tuple[str, bytes, str]] = []
    if "pdf" in solicitud.adjuntos:
        adjuntos.append(
            (
                f"reporte_{filtros.tipo}.pdf",
                generar_pdf(filtros.tipo, columnas, filas, rango, solicitante),
                MIME_PDF,
            )
        )
    if "xlsx" in solicitud.adjuntos:
        adjuntos.append(
            (
                f"reporte_{filtros.tipo}.xlsx",
                generar_excel(filtros.tipo, columnas, filas, rango, solicitante),
                MIME_XLSX,
            )
        )
    if not adjuntos:
        raise _error_400("Debe seleccionar al menos un adjunto (pdf o xlsx).")

    asunto = f"GrowApp - {titulo_reporte(filtros.tipo)} ({rango})"
    cuerpo = (
        f"Sequela el reporte '{titulo_reporte(filtros.tipo)}' del periodo {rango}, "
        f"generado a solicitud de {solicitante}. Se adjunta el archivo en formato "
        f"{', '.join(solicitud.adjuntos).upper()}."
    )
    try:
        servicio_correo.enviar_correo(
            solicitud.destinatario, asunto, cuerpo, adjuntos
        )
    except servicio_correo.CorreoNoConfigurado as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except servicio_correo.ErrorEnvioCorreo as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return {
        "mensaje": (
            f"Reporte enviado a {solicitud.destinatario} "
            f"con {len(adjuntos)} adjunto(s)."
        )
    }
