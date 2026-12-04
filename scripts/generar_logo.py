"""Genera el logo corporativo usado en los encabezados de los reportes.

Uso: ./.venv/Scripts/python.exe -m scripts.generar_logo
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "app" / "assets" / "logo.png"

ANCHO = 320
ALTO = 120
VERDE = (46, 125, 50)
VERDE_OSCURO = (27, 94, 32)
GRIS = (95, 99, 104)


def _fuente(tamano: int) -> ImageFont.FreeTypeFont:
    candidatas = [
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for ruta in candidatas:
        if ruta.exists():
            try:
                return ImageFont.truetype(str(ruta), tamano)
            except OSError:
                continue
    return ImageFont.load_default()


def generar() -> Path:
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    imagen = Image.new("RGB", (ANCHO, ALTO), "white")
    dibujo = ImageDraw.Draw(imagen)

    # Hoja: dos triangulos que forman una planta estilizada.
    dibujo.polygon(
        [(38, 78), (38, 34), (92, 54)], fill=VERDE, outline=VERDE_OSCURO, width=2
    )
    dibujo.polygon(
        [(38, 78), (92, 54), (92, 88)], fill=(129, 199, 132), outline=VERDE_OSCURO, width=2
    )
    dibujo.line([(38, 86), (38, 96)], fill=VERDE_OSCURO, width=4)

    dibujo.text((110, 32), "GrowApp", font=_fuente(38), fill=VERDE_OSCURO)
    dibujo.text(
        (112, 78),
        "Invernadero Inteligente",
        font=_fuente(16),
        fill=GRIS,
    )

    imagen.save(DESTINO, format="PNG")
    return DESTINO


if __name__ == "__main__":
    print(f"Logo generado en {generar()}")
