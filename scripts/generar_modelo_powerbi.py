"""Genera el modelo semantico de Power BI para el tablero de GrowApp.

Produce tres artefactos a partir de una sola especificacion:

- powerbi/GrowApp.SemanticModel/model.bim  (TMSL / DataModelSchema)
- powerbi/GrowApp.SemanticModel/definition/model.tmdl (TMDL)
- powerbi/KPIS.md (tabla de KPIs: nombre, formula, fuente, periodo, grafico)

Uso: ./.venv/Scripts/python.exe scripts/generar_modelo_powerbi.py

El origen de datos es PostgreSQL en la nube (Neon): la conexion se configura
en Power BI Desktop con los parametros del proyecto, sin credenciales en el
repositorio.
"""

from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "powerbi"
MODELO_BIM = DESTINO / "GrowApp.SemanticModel" / "model.bim"
MODELO_TMDL = DESTINO / "GrowApp.SemanticModel" / "definition" / "model.tmdl"

# --------------------------------------------------------------------------
# Definicion del modelo: tablas, columnas, relaciones y medidas.
# --------------------------------------------------------------------------

TABLAS = [
    {
        "nombre": "greenhouses",
        "columnas": [
            ("id", "int64", "Codigo del invernadero (identificador interno)"),
            ("nombre", "string", "Nombre del invernadero"),
            ("ubicacion", "string", "Municipio y departamento"),
        ],
    },
    {
        "nombre": "sensors",
        "columnas": [
            ("id", "int64", "Codigo del sensor"),
            ("greenhouse_id", "int64", "Invernadero del sensor"),
            ("tipo", "string", "Variable medida (temperatura, humedad, ph, luz, co2)"),
            ("nombre", "string", "Nombre del sensor"),
            ("unidad", "string", "Unidad de medida"),
        ],
    },
    {
        "nombre": "sensor_readings",
        "columnas": [
            ("id", "int64", "Codigo de la lectura"),
            ("sensor_id", "int64", "Sensor que genero la lectura"),
            ("valor", "double", "Valor medido"),
            ("timestamp", "datetime", "Momento de la lectura"),
        ],
    },
    {
        "nombre": "crops",
        "columnas": [
            ("id", "int64", "Codigo del cultivo"),
            ("nombre", "string", "Nombre del cultivo"),
        ],
    },
    {
        "nombre": "crop_batches",
        "columnas": [
            ("id", "int64", "Codigo del lote"),
            ("crop_id", "int64", "Cultivo del lote"),
            ("greenhouse_id", "int64", "Invernadero del lote"),
            ("fecha_siembra", "date", "Fecha de siembra"),
            ("estado_cultivo", "string", "Estado del lote"),
        ],
    },
    {
        "nombre": "alerts",
        "columnas": [
            ("id", "int64", "Codigo de la alerta"),
            ("greenhouse_id", "int64", "Invernadero de la alerta"),
            ("sensor_id", "int64", "Sensor relacionado"),
            ("tipo", "string", "Tipo de alerta"),
            ("prioridad", "string", "Prioridad de la alerta"),
            ("estado_alerta", "string", "Estado de la alerta"),
            ("valor_actual", "double", "Valor medido al dispararse"),
            ("umbral", "double", "Umbral configurado"),
            ("creado", "datetime", "Momento de creacion"),
        ],
    },
    {
        "nombre": "irrigation_zones",
        "columnas": [
            ("id", "int64", "Codigo de la zona"),
            ("greenhouse_id", "int64", "Invernadero de la zona"),
            ("nombre", "string", "Nombre de la zona de riego"),
        ],
    },
    {
        "nombre": "irrigation_logs",
        "columnas": [
            ("id", "int64", "Codigo del registro"),
            ("zone_id", "int64", "Zona de riego"),
            ("duracion_minutos", "int64", "Duracion del riego"),
            ("cantidad_agua_litros", "double", "Litros de agua utilizados"),
            ("resultado", "string", "Resultado de la ejecucion"),
            ("creado", "datetime", "Momento del registro"),
        ],
    },
]

RELACIONES = [
    ("sensor_readings_sensor", "sensor_readings", "sensor_id", "sensors", "id"),
    ("sensors_greenhouse", "sensors", "greenhouse_id", "greenhouses", "id"),
    ("crop_batches_greenhouse", "crop_batches", "greenhouse_id", "greenhouses", "id"),
    ("crop_batches_crop", "crop_batches", "crop_id", "crops", "id"),
    ("alerts_greenhouse", "alerts", "greenhouse_id", "greenhouses", "id"),
    ("alerts_sensor", "alerts", "sensor_id", "sensors", "id"),
    ("irrigation_zones_greenhouse", "irrigation_zones", "greenhouse_id", "greenhouses", "id"),
    ("irrigation_logs_zone", "irrigation_logs", "zone_id", "irrigation_zones", "id"),
]

MEDIDAS = [
    {
        "nombre": "KPI Temperatura promedio",
        "dax": (
            "VAR Temperaturas =\n"
            "    FILTER(\n"
            "        VALUES('sensor_readings'[valor]),\n"
            "        'sensors'[tipo] = \"temperatura\"\n"
            "    )\n"
            "RETURN\n"
            "    DIVIDE(AVERAGE(Temperaturas), 1)"
        ),
        "formato": "0.0",
        "descripcion": "Promedio de las lecturas de temperatura de los sensores.",
    },
    {
        "nombre": "KPI Humedad promedio",
        "dax": (
            "VAR Humedades =\n"
            "    FILTER(\n"
            "        VALUES('sensor_readings'[valor]),\n"
            "        'sensors'[tipo] = \"humedad\"\n"
            "    )\n"
            "RETURN\n"
            "    DIVIDE(AVERAGE(Humedades), 1)"
        ),
        "formato": "0.0",
        "descripcion": "Promedio de las lecturas de humedad de los sensores.",
    },
    {
        "nombre": "KPI Alertas activas",
        "dax": (
            "CALCULATE(\n"
            "    COUNTROWS('alerts'),\n"
            "    'alerts'[estado_alerta] = \"activa\"\n"
            ")"
        ),
        "formato": "0",
        "descripcion": "Cantidad de alertas que siguen abiertas.",
    },
    {
        "nombre": "KPI Agua aplicada",
        "dax": (
            "CALCULATE(\n"
            "    SUM('irrigation_logs'[cantidad_agua_litros]),\n"
            "    'irrigation_logs'[resultado] = \"exitoso\"\n"
            ")"
        ),
        "formato": "#,0.0",
        "descripcion": "Litros de agua aplicados en riegos exitosos.",
    },
]

# KPIs del tablero: nombre, formula, fuente, periodo y grafico asociado.
KPIS = [
    (
        "KPI 1. Temperatura promedio",
        "Promedio de 'sensor_readings'[valor] donde 'sensors'[tipo] = \"temperatura\".",
        "sensor_readings + sensors (PostgreSQL en la nube)",
        "Rango de fechas del segmentador (por defecto, ultimos 30 dias).",
        "Tarjeta (KPI).",
    ),
    (
        "KPI 2. Humedad promedio",
        "Promedio de 'sensor_readings'[valor] donde 'sensors'[tipo] = \"humedad\".",
        "sensor_readings + sensors (PostgreSQL en la nube)",
        "Rango de fechas del segmentador.",
        "Tarjeta (KPI).",
    ),
    (
        "KPI 3. Alertas activas",
        "Conteo de filas de 'alerts' donde 'alerts'[estado_alerta] = \"activa\".",
        "alerts (PostgreSQL en la nube)",
        "Rango de fechas del segmentador (sobre 'alerts'[creado]).",
        "Tarjeta (KPI).",
    ),
    (
        "KPI 4. Agua aplicada",
        "Suma de 'irrigation_logs'[cantidad_agua_litros] donde 'resultado' = \"exitoso\".",
        "irrigation_logs + irrigation_zones (PostgreSQL en la nube)",
        "Rango de fechas del segmentador (sobre 'irrigation_logs'[creado]).",
        "Tarjeta (KPI).",
    ),
]

GRAFICOS = [
    (
        "G1. Lecturas por tipo de sensor",
        "Barras",
        "Que variable ambiental se mide con mas frecuencia y donde conviene concentrar sensores?",
        "Eje: 'sensors'[tipo]. Valor: conteo de 'sensor_readings'.",
    ),
    (
        "G2. Distribucion de alertas por prioridad",
        "Circular",
        "Que proportion de las alertas abiertas exige atencion inmediata?",
        "Leyenda: 'alerts'[prioridad]. Valor: conteo de 'alerts'.",
    ),
    (
        "G3. Alertas por invernadero",
        "Barras",
        "Que invernadero concentra mas alertas y requiere supervision?",
        "Eje: 'greenhouses'[nombre]. Valor: conteo de 'alerts'.",
    ),
    (
        "G4. Estado de las alertas",
        "Circular",
        "Que parte de las alertas ya fue atendida por el equipo?",
        "Leyenda: 'alerts'[estado_alerta]. Valor: conteo de 'alerts'.",
    ),
    (
        "G5. Temperatura promedio por invernadero",
        "Barras",
        "Que invernadero opera fuera del rango recomendado para el cultivo?",
        "Eje: 'greenhouses'[nombre]. Valor: KPI Temperatura promedio.",
    ),
    (
        "G6. Agua aplicada por zona de riego",
        "Barras",
        "Como se distribuyo el consumo de agua entre las zonas de riego?",
        "Eje: 'irrigation_zones'[nombre]. Valor: KPI Agua aplicada.",
    ),
]

FILTROS = [
    (
        "F1. Invernadero",
        "'greenhouses'[nombre]",
        "Filtra KPIs y graficos por invernadero (relacion 1:* con sensores, alertas, zonas y lotes).",
    ),
    (
        "F2. Periodo",
        "'sensor_readings'[timestamp]",
        "Filtra KPIs y graficos por rango de fechas (tambien 'alerts'[creado] e 'irrigation_logs'[creado]).",
    ),
]


def _m_consulta(nombre_tabla: str) -> str:
    return (
        'let\n'
        '    Origen = PostgreSQL.Database("HOST_NEON", "BASE_NEON"),\n'
        f'    Navegacion = Origen{{[Schema="public", Item="{nombre_tabla}"]}}[Data],\n'
        '    Promovido = Table.PromoteHeaders(Navegacion, [PromoteAllScalars=true]),\n'
        '    Tipos = Table.TransformColumnTypes(Promovido, {\n'
        '        {"id", Int64.Type},\n'
        '        {"greenhouse_id", Int64.Type},\n'
        '        {"sensor_id", Int64.Type},\n'
        '        {"crop_id", Int64.Type},\n'
        '        {"zone_id", Int64.Type},\n'
        '        {"valor", Double.Type},\n'
        '        {"valor_actual", Double.Type},\n'
        '        {"umbral", Double.Type},\n'
        '        {"cantidad_agua_litros", Double.Type},\n'
        '        {"duracion_minutos", Int64.Type},\n'
        '        {"timestamp", DateTime.Type},\n'
        '        {"creado", DateTime.Type},\n'
        '        {"fecha_siembra", Date.Type}\n'
        '    })\n'
        'in\n'
        '    Tipos'
    )


def _particiones() -> dict:
    """Particiones (consultas M) por tabla, indexadas por tabla."""
    tablas = {}
    for tabla in TABLAS:
        tablas[tabla["nombre"]] = {
            "mode": "import",
            "source": {
                "type": "m",
                "expression": _m_consulta(tabla["nombre"]),
            },
        }
    return tablas


def generar_tmsl() -> dict:
    tablas = []
    for tabla in TABLAS:
        columnas = []
        for nombre, tipo, descripcion in tabla["columnas"]:
            columnas.append(
                {
                    "name": nombre,
                    "dataType": tipo,
                    "sourceColumn": nombre,
                    "summarizeBy": "none",
                    "description": descripcion,
                }
            )
        tablas.append(
            {
                "name": tabla["nombre"],
                "columns": columnas,
                "partitions": [
                    {
                        "name": tabla["nombre"],
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": _m_consulta(tabla["nombre"]),
                        },
                    }
                ],
            }
        )

    for medida in MEDIDAS:
        tablas.append(
            {
                "name": "medidas",
                "measures": [
                    {
                        "name": medida["nombre"],
                        "expression": medida["dax"],
                        "formatString": medida["formato"],
                        "description": medida["descripcion"],
                    }
                ],
            }
        )

    relaciones = [
        {
            "name": nombre,
            "fromTable": origen,
            "fromColumn": columna_origen,
            "toTable": destino,
            "toColumn": columna_destino,
        }
        for nombre, origen, columna_origen, destino, columna_destino in RELACIONES
    ]

    return {
        "name": "GrowApp",
        "compatibilityLevel": 1600,
        "model": {
            "culture": "es-CO",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "es-CO",
            "annotations": [
                {
                    "name": "PBI_QueryOrder",
                    "value": "[Timestamp, fecha_siembra, creado, valor]",
                }
            ],
            "tables": tablas,
            "relationships": relaciones,
        },
        "dataAccessOptions": {
            "legacyRedirects": [],
            "returnErrorValuesAsNull": True,
        },
        "culture": "es-CO",
    }


def generar_tmdl() -> str:
    lineas = [
        "/// Modelo semantico de GrowApp ( medicion RA1 ).",
        "/// Generado por scripts/generar_modelo_powerbi.py - no editar a mano.",
        "model GrowApp",
        "",
        "\tcultureInfo es-CO",
        "",
    ]
    for tabla in TABLAS:
        lineas.append(f"\ttable {tabla['nombre']}")
        for nombre, tipo, descripcion in tabla["columnas"]:
            tipo_tmdl = {
                "int64": "int64",
                "double": "double",
                "string": "string",
                "date": "dateTime",
                "datetime": "dateTime",
            }[tipo]
            lineas.append(f"\t\tcolumn {nombre} = {tipo_tmdl}")
        lineas.append("")
        expresion = "\n".join(
            f"\t\t\t{linea}" for linea in _m_consulta(tabla["nombre"]).split("\n")
        )
        lineas.append("\t\tsource = \"\"\"")
        lineas.append(expresion)
        lineas.append("\t\t\"\"\"")
        lineas.append("")

    lineas.append("\ttable medidas")
    for medida in MEDIDAS:
        lineas.append(f"\t\tmeasure '{medida['nombre']}' = {medida['dax']}")
        lineas.append(f"\t\t\tformatString: {medida['formato']}")
    lineas.append("")

    for nombre, origen, columna_origen, destino, columna_destino in RELACIONES:
        lineas.append(
            f"\tref {nombre} = {origen}[{columna_origen}] --> {destino}[{columna_destino}]"
        )
    lineas.append("")
    return "\n".join(lineas)


def generar_kpis_md() -> str:
    lineas = [
        "# Tabla de KPIs del tablero (GrowApp)",
        "",
        "Modulo 1 de la actividad de medicion (PROPUESTA_RA1).",
        "",
        "## Indicadores",
        "",
        "| KPI | Formula | Fuente | Periodo | Grafico asociado |",
        "| --- | --- | --- | --- | --- |",
    ]
    for kpi in KPIS:
        lineas.append("| " + " | ".join(kpi) + " |")
    lineas += [
        "",
        "## Graficos (6)",
        "",
        "| Grafico | Tipo | Pregunta de negocio | Campos |",
        "| --- | --- | --- | --- |",
    ]
    for grafico in GRAFICOS:
        lineas.append("| " + " | ".join(grafico) + " |")
    lineas += [
        "",
        "## Filtros (2)",
        "",
        "| Filtro | Campo | Efecto |",
        "| --- | --- | --- |",
    ]
    for filtro in FILTROS:
        lineas.append("| " + " | ".join(filtro) + " |")
    lineas += [
        "",
        "## Origen de datos",
        "",
        "PostgreSQL en la nube (Neon), conector nativo de Power BI, modo importacion.",
        "La actualizacion se dispara al abrir el archivo (o de forma programada si se",
        "publica en Power BI Service). Los parametros de conexion se configuran en el",
        "archivo .pbix y **no** se versionan en el repositorio.",
        "",
    ]
    return "\n".join(lineas)


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    MODELO_BIM.parent.mkdir(parents=True, exist_ok=True)
    MODELO_TMDL.parent.mkdir(parents=True, exist_ok=True)

    MODELO_BIM.write_text(
        json.dumps(generar_tmsl(), ensure_ascii=False, indent=2), encoding="utf8"
    )
    MODELO_TMDL.write_text(generar_tmdl(), encoding="utf8")
    (DESTINO / "KPIS.md").write_text(generar_kpis_md(), encoding="utf8")

    print(f"Modelo TMSL:  {MODELO_BIM}")
    print(f"Modelo TMDL:  {MODELO_TMDL}")
    print(f"Tabla de KPIs: {DESTINO / 'KPIS.md'}")


if __name__ == "__main__":
    main()
