# Tablero de Power BI (GrowApp) — guía de construcción

Este folder contiene el modelo semantico generado para el Módulo 1 de la
actividad de medición (`PROPUESTA_RA1.docx`).

| Archivo | Qué es |
|---|---|
| `GrowApp.SemanticModel/model.bim` | Modelo en formato TMSL (DataModelSchema) con las 8 tablas, las relaciones y las 4 medidas KPI. |
| `GrowApp.SemanticModel/definition/model.tmdl` | El mismo modelo en formato TMDL. |
| `KPIS.md` | Tabla de KPIs (nombre, fórmula, fuente, periodo, gráfico asociado) y definición de los 6 gráficos y los 2 filtros. |

Los archivos se regeneran con:

```powershell
.\.venv\Scripts\python.exe scripts\generar_modelo_powerbi.py
```

## 1. Abrir el modelo en Power BI Desktop

Power BI Desktop ya está instalado en esta máquina
(`C:\Program Files\Microsoft Power BI Desktop`).

**Opción A (recomendada): proyecto PBIP**

1. Crear una carpeta `GrowApp-PBIP` con esta estructura:

   ```
   GrowApp-PBIP/
   ├── GrowApp.pbip
   ├── GrowApp.SemanticModel/
   │   ├── model.bim            (o definition/model.tmdl)
   └── GrowApp.Report/          (se crea al guardar el .pbix)
   ```

2. `GrowApp.pbip` (contenido JSON):

   ```json
   { "version": "1.0", "datasetReference": { "byPath": { "path": "GrowApp.SemanticModel" } } }
   ```

3. Abrir `GrowApp.pbip` con Power BI Desktop. El modelo aparece con las tablas
   y las 4 medidas ya creadas.

**Opción B (si el PBIP no abre): modelo manual**

1. Power BI Desktop → *Obtener datos* → **PostgreSQL** (conector nativo, no ODBC).
2. Servidor, base y usuario: los del proyecto (`DB_HOST`, `DB_NAME`, `DB_USER`
   de `.env.example`). La contraseña se escribe en el diálogo de Power BI y
   **no** se versiona.
3. Seleccionar las 8 tablas: `greenhouses`, `sensors`, `sensor_readings`,
   `crops`, `crop_batches`, `alerts`, `irrigation_zones`, `irrigation_logs`.
4. Crear las relaciones 1:* (Cardinalidad *1 a muchos*, dirección única):

   | Origen | Destino |
   |---|---|
   | `sensors[greenhouse_id]` | `greenhouses[id]` |
   | `sensor_readings[sensor_id]` | `sensors[id]` |
   | `crop_batches[greenhouse_id]` | `greenhouses[id]` |
   | `crop_batches[crop_id]` | `crops[id]` |
   | `alerts[greenhouse_id]` | `greenhouses[id]` |
   | `alerts[sensor_id]` | `sensors[id]` |
   | `irrigation_zones[greenhouse_id]` | `greenhouses[id]` |
   | `irrigation_logs[zone_id]` | `irrigation_zones[id]` |

5. Crear una tabla de medidas llamada `medidas` y pegar las 4 medidas DAX de
   `scripts/generar_modelo_powerbi.py` (o del bloque siguiente).

## 2. Medidas DAX (los 4 KPIs)

```DAX
KPI Temperatura promedio =
VAR Resultado =
    CALCULATE(
        AVERAGE('sensor_readings'[valor]),
        'sensors'[tipo] = "temperatura"
    )
RETURN
    DIVIDE(Resultado, 1)
```

```DAX
KPI Humedad promedio =
VAR Resultado =
    CALCULATE(
        AVERAGE('sensor_readings'[valor]),
        'sensors'[tipo] = "humedad"
    )
RETURN
    DIVIDE(Resultado, 1)
```

> Si al importar desde PostgreSQL las tablas quedaron con el esquema en el
> nombre (`public sensors`, `public sensor_readings`, ...), reescribí los
> nombres de tabla en las medidas con el prefijo que muestre tu reporte.
>
> Nota sobre `AVERAGE`: acepta **solo una referencia de columna**, no una tabla
> variable. Por eso el filtro se aplica con `CALCULATE` (que propaga el filtro
> por la relacion `sensor_readings[sensor_id] -> sensors[id]`) en lugar de
> `AVERAGE(VALUES(...))`.

```DAX
KPI Alertas activas =
CALCULATE(
    COUNTROWS('alerts'),
    'alerts'[estado_alerta] = "activa"
)
```

```DAX
KPI Agua aplicada =
CALCULATE(
    SUM('irrigation_logs'[cantidad_agua_litros]),
    'irrigation_logs'[resultado] = "exitoso"
)
```

## 3. Página "Tablero": 4 tarjetas KPI, 6 gráficos y 2 filtros

La definición completa (pregunta de negocio, campos y tipo) está en `KPIS.md`.
Resumen:

- 4 tarjetas: KPI Temperatura promedio, KPI Humedad promedio, KPI Alertas
  activas, KPI Agua aplicada.
- 6 gráficos: 4 de barras y 2 circulares (barras: lecturas por tipo de sensor,
  alertas por invernadero, temperatura promedio por invernadero, agua por zona
  de riego; circulares: alertas por prioridad, alertas por estado).
- 2 segmentadores: invernadero (`greenhouses[nombre]`) y periodo
  (`sensor_readings[timestamp]`).

## 4. Publicación e incrustación (iframe)

El módulo `/tablero` de la aplicación Svelte incrusta el reporte mediante un
`<iframe>` con la URL definida en `VITE_POWERBI_EMBED_URL` (ver
`frontend/.env.example`).

En esta entrega **no se publica en Power BI Service** (decisión del equipo,
justificada en el informe técnico). Cuando se publique:

1. *Archivo → Publicar en web* (o *Publicar* en el servicio de la institución).
2. Copiar la URL de incrustación (*Publicar en web → Incorporar*).
3. Cargarla en `frontend/.env` como `VITE_POWERBI_EMBED_URL=...` y reiniciar
   `npm run dev`.

Para consultas internas conviene usar *Publicar en web* con **datos
agregados y sin información personal** (el modelo ya expone nombre de
invernadero y nombre de sensor, no datos de personas), o mejor aún la
incrustación segura con token de Power BI (embed token) si la institución
tiene licencias que lo permitan.
