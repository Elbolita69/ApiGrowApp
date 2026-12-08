from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Optional

from openpyxl import Workbook
from openpyxl.drawing.image import Image as ImagenExcel
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as canvas_pdf
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core import hora

BASE_DIR = Path(__file__).resolve().parents[2]
RUTA_LOGO = BASE_DIR / "app" / "assets" / "logo.png"

TITULOS = {
    "lecturas": "Reporte de lecturas de sensores",
    "alertas": "Reporte de alertas ambientales",
}

VERDE = colors.HexColor("#2E7D32")
VERDE_CLARO = colors.HexColor("#E8F5E9")
GRIS = colors.HexColor("#5F6368")


def titulo_reporte(tipo: str) -> str:
    return TITULOS.get(tipo, "Reporte")


def _logo() -> Optional[Image]:
    if not RUTA_LOGO.exists():
        return None
    return Image(str(RUTA_LOGO), width=40 * mm, height=15 * mm)


def _estilos() -> dict:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "titulo",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=VERDE,
            alignment=TA_LEFT,
            spaceAfter=2,
        ),
        "subtitulo": ParagraphStyle(
            "subtitulo",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            textColor=GRIS,
            alignment=TA_LEFT,
        ),
        "celda": ParagraphStyle(
            "celda",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            alignment=TA_LEFT,
        ),
        "pie": ParagraphStyle(
            "pie",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=GRIS,
            alignment=TA_LEFT,
        ),
    }


class _CanvasNumerado(canvas_pdf.Canvas):

    def __init__(self, *args, **kwargs):
        self.usuario = kwargs.pop("usuario", "")
        canvas_pdf.Canvas.__init__(self, *args, **kwargs)
        self._estados_pagina: list[dict] = []

    def showPage(self):
        self._estados_pagina.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._estados_pagina)
        for estado in self._estados_pagina:
            self.__dict__.update(estado)
            self._dibujar_pie(total)
            canvas_pdf.Canvas.showPage(self)
        canvas_pdf.Canvas.save(self)

    def _dibujar_pie(self, total: int) -> None:
        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(GRIS)
        ancho, _ = landscape(A4)
        self.drawString(15 * mm, 10 * mm, "GrowApp - Invernadero Inteligente")
        self.drawCentredString(
            ancho / 2, 10 * mm, f"Página {self._pageNumber} de {total}"
        )
        self.drawRightString(
            ancho - 15 * mm,
            10 * mm,
            f"{hora.ahora().strftime('%d/%m/%Y %H:%M')} | {self.usuario}",
        )
        self.restoreState()


def _anchos_columnas(columnas: list[dict], filas: list[dict], ancho_total: float) -> list[float]:
    pesos = []
    for columna in columnas:
        largos = [len(str(columna["etiqueta"]))]
        for fila in filas[:200]:
            valor = fila.get(columna["clave"])
            largos.append(len(str(valor)) if valor is not None else 0)
        pesos.append(max(8, min(max(largos), 42)))
    suma = sum(pesos)
    return [ancho_total * peso / suma for peso in pesos]


def generar_pdf(
    tipo: str,
    columnas: list[dict],
    filas: list[dict],
    rango: str,
    usuario: str,
    generado: Optional[datetime] = None,
) -> bytes:
    generado = generado or hora.ahora()
    estilos = _estilos()
    buffer = io.BytesIO()
    ancho, _ = landscape(A4)
    documento = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=12 * mm,
        bottomMargin=18 * mm,
        title=titulo_reporte(tipo),
        author="GrowApp",
    )

    elementos: list = []
    logo = _logo()
    encabezado = Table(
        [
            [
                logo if logo is not None else "",
                [
                    Paragraph(titulo_reporte(tipo), estilos["titulo"]),
                    Paragraph(
                        f"Periodo: {rango} &nbsp;|&nbsp; Generado: "
                        f"{generado.strftime('%d/%m/%Y %H:%M')} &nbsp;|&nbsp; "
                        f"Solicitante: {usuario}",
                        estilos["subtitulo"],
                    ),
                ],
            ]
        ],
        colWidths=[45 * mm, ancho - 75 * mm],
    )
    encabezado.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elementos.append(encabezado)
    elementos.append(Spacer(1, 4 * mm))

    datos = [[Paragraph(columna["etiqueta"], estilos["celda"]) for columna in columnas]]
    for fila in filas:
        datos.append(
            [
                Paragraph(
                    ""
                    if fila.get(columna["clave"]) is None
                    else hora.valor_texto(fila.get(columna["clave"])),
                    estilos["celda"],
                )
                for columna in columnas
            ]
        )

    tabla = Table(
        datos,
        colWidths=_anchos_columnas(columnas, filas, ancho - 30 * mm),
        repeatRows=1,
    )
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), VERDE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BDBDBD")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, VERDE_CLARO]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    elementos.append(tabla)
    if not filas:
        elementos.append(
            Paragraph(
                "No hay datos para los criterios seleccionados.", estilos["pie"]
            )
        )

    documento.build(
        elementos,
        canvasmaker=lambda *args, **kwargs: _CanvasNumerado(
            *args, usuario=usuario, **kwargs
        ),
    )
    return buffer.getvalue()


def generar_excel(
    tipo: str,
    columnas: list[dict],
    filas: list[dict],
    rango: str,
    usuario: str,
    generado: Optional[datetime] = None,
) -> bytes:
    generado = generado or hora.ahora()
    libro = Workbook()
    hoja = libro.active
    hoja.title = titulo_reporte(tipo)[:31]

    hoja.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columnas))
    celda_titulo = hoja.cell(row=1, column=1, value=titulo_reporte(tipo))
    celda_titulo.font = Font(name="Calibri", size=14, bold=True, color="FF2E7D32")
    celda_titulo.alignment = Alignment(horizontal="left", vertical="center")
    hoja.row_dimensions[1].height = 24

    if RUTA_LOGO.exists():
        try:
            imagen = ImagenExcel(str(RUTA_LOGO))
            imagen.width = 120
            imagen.height = 45
            hoja.add_image(imagen, "A1")
        except Exception:
            pass

    hoja.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(columnas))
    celda_sub = hoja.cell(
        row=2,
        column=1,
        value=(
            f"Periodo: {rango} | Generado: {generado.strftime('%d/%m/%Y %H:%M')} "
            f"| Solicitante: {usuario}"
        ),
    )
    celda_sub.font = Font(name="Calibri", size=9, color="FF5F6368")

    fila_encabezado = 3
    relleno = PatternFill("solid", fgColor="FF2E7D32")
    borde = Border(bottom=Side(style="thin", color="FFBDBDBD"))
    for indice, columna in enumerate(columnas, start=1):
        celda = hoja.cell(row=fila_encabezado, column=indice, value=columna["etiqueta"])
        celda.font = Font(name="Calibri", size=10, bold=True, color="FFFFFFFF")
        celda.fill = relleno
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celda.border = borde
    hoja.row_dimensions[fila_encabezado].height = 28

    for indice_fila, fila in enumerate(filas, start=fila_encabezado + 1):
        for indice, columna in enumerate(columnas, start=1):
            valor = fila.get(columna["clave"])
            hoja.cell(
                row=indice_fila,
                column=indice,
                value="" if valor is None else hora.valor_texto(valor),
            ).alignment = Alignment(vertical="top", wrap_text=False)

    ultima_fila = fila_encabezado + len(filas)
    if filas:
        hoja.auto_filter.ref = (
            f"A{fila_encabezado}:{get_column_letter(len(columnas))}{ultima_fila}"
        )
    hoja.freeze_panes = f"A{fila_encabezado + 1}"

    for indice, columna in enumerate(columnas, start=1):
        largos = [len(columna["etiqueta"])]
        for fila in filas[:300]:
            valor = fila.get(columna["clave"])
            largos.append(len(str(valor)) if valor is not None else 0)
        ancho = min(max(max(largos) + 2, 12), 46)
        hoja.column_dimensions[get_column_letter(indice)].width = ancho

    fila_pie = ultima_fila + 2
    hoja.cell(
        row=fila_pie,
        column=1,
        value=(
            f"GrowApp - Invernadero Inteligente | Reporte generado el "
            f"{generado.strftime('%d/%m/%Y %H:%M')} por {usuario}"
        ),
    ).font = Font(name="Calibri", size=9, italic=True, color="FF5F6368")

    buffer = io.BytesIO()
    libro.save(buffer)
    return buffer.getvalue()
