
from __future__ import annotations

import ast
import io
import tokenize
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

ARCHIVOS_PY = [
    "app/models/reporte.py",
    "app/repositories/reporte_repo.py",
    "app/services/__init__.py",
    "app/services/correo.py",
    "app/services/reporte_service.py",
    "app/api/rutas_reportes.py",
    "scripts/generar_logo.py",
    "scripts/generar_modelo_powerbi.py",
    "scripts/md_a_docx.py",
    "scripts/smtp_debug.py",
    "scripts/actualizar_modulos_ra1.py",
    "scripts/limpiar_comentarios.py",
    "tests/test_reportes_api.py",
]

ARCHIVOS_JS = [
    "frontend/src/lib/config.js",
    "frontend/src/lib/services/reportes.js",
    "frontend/src/lib/services/tablero.js",
    "frontend/src/routes/(app)/reportes/+page.svelte",
    "frontend/src/routes/(app)/tablero/+page.svelte",
]


def _lineas_docstring(ruta: Path) -> set[int]:
    fuente = ruta.read_text(encoding="utf8")
    arbol = ast.parse(fuente)
    lineas_docstring = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            cuerpo = getattr(nodo, "body", [])
            if cuerpo and isinstance(cuerpo[0], ast.Expr) and isinstance(cuerpo[0].value, ast.Constant):
                if isinstance(cuerpo[0].value.value, str):
                    expr = cuerpo[0]
                    for numero in range(expr.lineno, (expr.end_lineno or expr.lineno) + 1):
                        lineas_docstring.add(numero)
    return lineas_docstring


def limpiar_py(ruta: Path) -> bool:
    fuente = ruta.read_text(encoding="utf8")
    docstrings = _lineas_docstring(ruta)
    lineas = fuente.split("\n")

    comentarios_comentario = set()
    try:
        for token in tokenize.generate_tokens(io.StringIO(fuente).readline):
            if token.type == tokenize.COMMENT:
                linea = token.start[0]
                if lineas[linea - 1].strip() == token.string.strip():
                    comentarios_comentario.add(linea)
    except tokenize.TokenError:
        pass

    salida = []
    for indice, linea in enumerate(lineas, start=1):
        if indice in docstrings or indice in comentarios_comentario:
            continue
        salida.append(linea)

    nuevo = "\n".join(salida)
    if nuevo != fuente:
        ruta.write_text(nuevo, encoding="utf8")
        return True
    return False


def limpiar_js(ruta: Path) -> bool:
    fuente = ruta.read_text(encoding="utf8")
    lineas = fuente.split("\n")
    salida = []
    en_bloque = False
    cambio = False
    for linea in lineas:
        limpia = linea.strip()
        if en_bloque:
            cambio = True
            if "*/" in limpia:
                en_bloque = False
            continue
        if limpia.startswith("/*"):
            cambio = True
            if "*/" not in limpia:
                en_bloque = True
            continue
        if limpia.startswith("//"):
            cambio = True
            continue
        salida.append(linea)
    if cambio:
        ruta.write_text("\n".join(salida), encoding="utf8")
    return cambio


def main() -> None:
    for relativa in ARCHIVOS_PY:
        ruta = RAIZ / relativa
        if ruta.exists():
            print(f"{relativa}: {'limpio' if limpiar_py(ruta) else 'sin cambios'}")
    for relativa in ARCHIVOS_JS:
        ruta = RAIZ / relativa
        if ruta.exists():
            print(f"{relativa}: {'limpio' if limpiar_js(ruta) else 'sin cambios'}")


if __name__ == "__main__":
    main()
