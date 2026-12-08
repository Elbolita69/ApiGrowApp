"""Hora de Colombia (America/Bogota) como fuente unica de verdad.

La base de datos guarda los instantes en UTC: las columnas `TIMESTAMP` (sin
zona) se llenan con `CURRENT_TIMESTAMP` en una sesion de Postgres en UTC, y las
columnas `TIMESTAMPTZ` guardan el instante absoluto. La API nunca devuelve la
hora cruda de la base al usuario: todo lo que se ve (pantallas, PDF, Excel) se
muestra en hora de Colombia, que es UTC-5 todo el ano (Colombia no aplica
horario de verano).

Reglas:

- `hoy()`: el dia de Colombia (no el del servidor, que en Render es UTC).
- `limites_utc(desde, hasta)`: un rango de dias de Colombia traducido a los
  limites UTC que se comparan contra las columnas `TIMESTAMP`. El dia `hasta`
  queda incluido: el limite superior es el inicio del dia siguiente.
- `a_zona(valor)`: un instante guardado en UTC (naive o con zona) pasa a hora
  de Colombia, listo para devolverse en JSON con el offset -05:00.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

# Colombia no aplica horario de verano desde 1993: el offset es fijo (UTC-5).
# Se usa un offset fijo y no la base de zonas del sistema para que la API
# funcione igual en Windows (donde no hay base IANA) sin dependencias extra.
ZONA = timezone(timedelta(hours=-5), "America/Bogota")
UTC = timezone.utc


def ahora() -> datetime:
    """Ahora mismo en hora de Colombia (con zona)."""
    return datetime.now(ZONA)


def hoy() -> date:
    """El dia de hoy en Colombia."""
    return ahora().date()


def a_zona(valor: datetime) -> datetime:
    """Instante guardado en UTC -> hora de Colombia (con zona)."""
    if valor.tzinfo is None:
        # Las columnas TIMESTAMP sin zona guardan UTC.
        valor = valor.replace(tzinfo=UTC)
    return valor.astimezone(ZONA)


def limites_utc(desde: date, hasta: date) -> tuple[datetime, datetime]:
    """Rango de dias de Colombia -> (inicio, fin) en UTC naive para SQL.

    El limite superior es exclusivo y corresponde al inicio del dia siguiente
    a `hasta`, de modo que el dia `hasta` queda incluido en el filtro.
    """
    inicio = datetime.combine(desde, time.min, tzinfo=ZONA).astimezone(UTC)
    fin = datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=ZONA).astimezone(UTC)
    # Las columnas TIMESTAMP no llevan zona: se comparan en UTC naive.
    return inicio.replace(tzinfo=None), fin.replace(tzinfo=None)


def valor_texto(valor: object) -> str:
    """Un valor para el PDF o el Excel: los instantes en hora de Colombia."""
    if isinstance(valor, datetime):
        return a_zona(valor).strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    return str(valor)
