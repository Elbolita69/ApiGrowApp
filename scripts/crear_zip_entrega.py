import os
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
RAIZ = BASE / "ApiGrowApp-main"
DESTINO = BASE / "entregables" / "GrowApp-RA1.zip"
DESTINO.parent.mkdir(parents=True, exist_ok=True)

EXCLUIDOS_DIR = {
    ".venv", "venv", "node_modules", ".git", ".pi", "__pycache__", ".pytest_cache",
    ".svelte-kit", ".vite", "build", ".gradle", "dist", ".idea",
}
EXCLUIDOS_NOMBRE = {
    "local.conf", "local.properties", "keystore.properties",
    "pbi.exe", "pbiSetup.exe", "pbi-tools.exe", "pantalla.png",
}
EXCLUIDOS_SUFIJO = {".keystore", ".jks", ".pyc", ".log"}
SECRETOS_ENTORNO = {"env", "env.local", "env.production"}


def incluir(ruta: Path) -> bool:
    partes = ruta.relative_to(RAIZ).parts
    if any(parte in EXCLUIDOS_DIR for parte in partes):
        return False
    if ruta.name in EXCLUIDOS_NOMBRE or ruta.suffix in EXCLUIDOS_SUFIJO:
        return False
    if ruta.name.lower() in SECRETOS_ENTORNO:
        return False
    if ruta.name.startswith(".env") and ruta.name != ".env.example":
        return False
    return True


archivos = [ruta for ruta in RAIZ.rglob("*") if ruta.is_file() and incluir(ruta)]
adicionales = [BASE / "entregables" / "GrowApp-1.0.apk"]

with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as zip:
    for ruta in archivos:
        zip.write(ruta, Path("GrowApp") / ruta.relative_to(RAIZ))
    for ruta in adicionales:
        if ruta.exists():
            zip.write(ruta, Path("GrowApp/entregables") / ruta.name)

with zipfile.ZipFile(DESTINO) as zip:
    nombres = zip.namelist()
    riesgos = [
        nombre
        for nombre in nombres
        if nombre.endswith(".keystore")
        or nombre.endswith("local.conf")
        or Path(nombre).name.lower() in SECRETOS_ENTORNO
    ]

print("archivos:", len(archivos))
print("tamano MB:", round(DESTINO.stat().st_size / 1024 / 1024, 2))
print("sensibles dentro:", riesgos or "ninguno")
print("incluye apk:", any(nombre.endswith(".apk") for nombre in nombres))
print("destino:", DESTINO)
