"""Pruebas de la hora de Colombia (America/Bogota, UTC-5).

La base de datos guarda los instantes en UTC; lo que ve el usuario (pantallas,
PDF, Excel) es hora de Colombia.
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app.core import hora  # noqa: E402


def test_zona_es_utc_menos_cinco():
    assert hora.ZONA.utcoffset(None).total_seconds() == -5 * 3600


def test_limites_utc_de_un_dia_de_colombia():
    # El dia 8 de diciembre en Colombia empieza a las 05:00 UTC y termina
    # cuando empieza el 9 (limite exclusivo, asi el dia queda incluido).
    inicio, fin = hora.limites_utc(date(2026, 12, 8), date(2026, 12, 8))
    assert inicio == datetime(2026, 12, 8, 5, 0, 0)
    assert fin == datetime(2026, 12, 9, 5, 0, 0)
    # Se comparan contra columnas TIMESTAMP (sin zona): naive.
    assert inicio.tzinfo is None and fin.tzinfo is None


def test_limites_utc_de_un_rango():
    inicio, fin = hora.limites_utc(date(2026, 12, 1), date(2026, 12, 8))
    assert inicio == datetime(2026, 12, 1, 5, 0, 0)
    assert fin == datetime(2026, 12, 9, 5, 0, 0)


def test_a_zona_convierte_un_instante_utc_naive():
    # Lo que guardo la base (UTC sin zona) se ve cinco horas antes en Colombia.
    momento = hora.a_zona(datetime(2026, 12, 8, 20, 36, 22))
    assert momento.hour == 15 and momento.minute == 36
    assert momento.utcoffset().total_seconds() == -5 * 3600


def test_a_zona_convierte_un_instante_con_zona():
    momento = hora.a_zona(datetime(2026, 12, 8, 23, 11, 29, tzinfo=timezone.utc))
    assert momento.hour == 18 and momento.minute == 11


def test_valor_texto_muestra_la_hora_de_colombia():
    assert hora.valor_texto(datetime(2026, 12, 8, 20, 36, 22)) == "08/12/2026 15:36"
    assert hora.valor_texto(date(2026, 12, 8)) == "08/12/2026"
    assert hora.valor_texto(24.1) == "24.1"


def test_hoy_es_el_dia_de_colombia():
    esperado = datetime.now(hora.ZONA).date()
    assert hora.hoy() == esperado
