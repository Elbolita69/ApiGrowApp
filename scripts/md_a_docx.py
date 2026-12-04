"""Convierte el informe técnico (Markdown) a Word (.docx).

Uso:
    ./.venv/Scripts/python.exe scripts/md_a_docx.py odd/informe/INFORME_TECNICO_RA1.md odd/informe/INFORME_TECNICO_RA1.docx

Soporta: títulos (#..######), párrafos, listas (- y 1.), tablas de Markdown,
bloques de código y líneas de separación. El texto en negrita (**x**) y en
código (`x`) se conserva con formato.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

VERDE = RGBColor(0x1B, 0x5E, 0x20)
GRIS = RGBColor(0x5F, 0x63, 0x68)


def _partes(texto: str) -> list[tuple[str, bool, bool]]:
    """Divide el texto en (fragmento, en_negrita, en_codigo)."""
    partes: list[tuple[str, bool, bool]] = []
    posicion = 0
    patron = re.compile(r"(\*\*.+?\*\*|`.+?`)")
    for coincidencia in patron.finditer(texto):
        if coincidencia.start() > posicion:
            partes.append((texto[posicion : coincidencia.start()], False, False))
        token = coincidencia.group(0)
        if token.startswith("**"):
            partes.append((token[2:-2], True, False))
        else:
            partes.append((token[1:-1], False, True))
        posicion = coincidencia.end()
    if posicion < len(texto):
        partes.append((texto[posicion:], False, False))
    return partes or [(texto, False, False)]


def _escribir(parrafo, texto: str, size: float = 11.0) -> None:
    for fragmento, negrita, codigo in _partes(texto):
        run = parrafo.add_run(fragmento)
        run.bold = negrita
        run.font.size = Pt(size)
        if codigo:
            run.font.name = "Consolas"


def convertir(md: Path, docx: Path) -> None:
    documento = Document()
    estilo = documento.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)

    lineas = md.read_text(encoding="utf8").split("\n")
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        stripped = linea.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            i += 1
            codigo = []
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                codigo.append(lineas[i])
                i += 1
            i += 1
            for linea_codigo in codigo:
                parrafo = documento.add_paragraph()
                run = parrafo.add_run(linea_codigo.rstrip())
                run.font.name = "Consolas"
                run.font.size = Pt(9)
                run.font.color.rgb = GRIS
            continue

        if stripped.startswith("|") and i + 1 < len(lineas):
            filas = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                celdas = [c.strip() for c in lineas[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in celdas):
                    filas.append(celdas)
                i += 1
            if filas:
                columnas = max(len(f) for f in filas)
                tabla = documento.add_table(rows=len(filas), cols=columnas)
                tabla.style = "Light Grid Accent 1"
                for indice_fila, fila in enumerate(filas):
                    for indice_celda in range(columnas):
                        valor = fila[indice_celda] if indice_celda < len(fila) else ""
                        celda = tabla.cell(indice_fila, indice_celda)
                        celda.text = ""
                        _escribir(celda.paragraphs[0], valor, size=9)
                documento.add_paragraph()
            continue

        if stripped.startswith("#"):
            nivel = len(stripped) - len(stripped.lstrip("#"))
            texto = stripped.lstrip("#").strip()
            titulo = documento.add_heading(level=min(nivel, 4))
            run = titulo.add_run(texto)
            run.font.color.rgb = VERDE
            if nivel == 1:
                titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue

        if stripped.startswith("---"):
            documento.add_paragraph("─" * 60)
            i += 1
            continue

        if re.match(r"^\d+\.\s", stripped):
            texto = re.sub(r"^\d+\.\s", "", stripped)
            parrafo = documento.add_paragraph(style="List Number")
            _escribir(parrafo, texto)
            i += 1
            continue

        if stripped.startswith("- "):
            parrafo = documento.add_paragraph(style="List Bullet")
            _escribir(parrafo, stripped[2:])
            i += 1
            continue

        if stripped.startswith(">"):
            parrafo = documento.add_paragraph()
            _escribir(parrafo, stripped.lstrip("> ").strip())
            parrafo.paragraph_format.left_indent = Pt(24)
            i += 1
            continue

        parrafo = documento.add_paragraph()
        _escribir(parrafo, stripped)
        i += 1

    documento.save(docx)


if __name__ == "__main__":
    origen = Path(sys.argv[1] if len(sys.argv) > 1 else "odd/informe/INFORME_TECNICO_RA1.md")
    destino = Path(
        sys.argv[2] if len(sys.argv) > 2 else "odd/informe/INFORME_TECNICO_RA1.docx"
    )
    convertir(origen, destino)
    print(f"Documento generado: {destino}")
