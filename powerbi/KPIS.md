# Tabla de KPIs del tablero (GrowApp)

Modulo 1 de la actividad de medicion (PROPUESTA_RA1).

## Indicadores

| KPI | Formula | Fuente | Periodo | Grafico asociado |
| --- | --- | --- | --- | --- |
| KPI 1. Temperatura promedio | Promedio de 'sensor_readings'[valor] donde 'sensors'[tipo] = "temperatura". | sensor_readings + sensors (PostgreSQL en la nube) | Rango de fechas del segmentador (por defecto, ultimos 30 dias). | Tarjeta (KPI). |
| KPI 2. Humedad promedio | Promedio de 'sensor_readings'[valor] donde 'sensors'[tipo] = "humedad". | sensor_readings + sensors (PostgreSQL en la nube) | Rango de fechas del segmentador. | Tarjeta (KPI). |
| KPI 3. Alertas activas | Conteo de filas de 'alerts' donde 'alerts'[estado_alerta] = "activa". | alerts (PostgreSQL en la nube) | Rango de fechas del segmentador (sobre 'alerts'[creado]). | Tarjeta (KPI). |
| KPI 4. Agua aplicada | Suma de 'irrigation_logs'[cantidad_agua_litros] donde 'resultado' = "exitoso". | irrigation_logs + irrigation_zones (PostgreSQL en la nube) | Rango de fechas del segmentador (sobre 'irrigation_logs'[creado]). | Tarjeta (KPI). |

## Graficos (6)

| Grafico | Tipo | Pregunta de negocio | Campos |
| --- | --- | --- | --- |
| G1. Lecturas por tipo de sensor | Barras | Que variable ambiental se mide con mas frecuencia y donde conviene concentrar sensores? | Eje: 'sensors'[tipo]. Valor: conteo de 'sensor_readings'. |
| G2. Distribucion de alertas por prioridad | Circular | Que proportion de las alertas abiertas exige atencion inmediata? | Leyenda: 'alerts'[prioridad]. Valor: conteo de 'alerts'. |
| G3. Alertas por invernadero | Barras | Que invernadero concentra mas alertas y requiere supervision? | Eje: 'greenhouses'[nombre]. Valor: conteo de 'alerts'. |
| G4. Estado de las alertas | Circular | Que parte de las alertas ya fue atendida por el equipo? | Leyenda: 'alerts'[estado_alerta]. Valor: conteo de 'alerts'. |
| G5. Temperatura promedio por invernadero | Barras | Que invernadero opera fuera del rango recomendado para el cultivo? | Eje: 'greenhouses'[nombre]. Valor: KPI Temperatura promedio. |
| G6. Agua aplicada por zona de riego | Barras | Como se distribuyo el consumo de agua entre las zonas de riego? | Eje: 'irrigation_zones'[nombre]. Valor: KPI Agua aplicada. |

## Filtros (2)

| Filtro | Campo | Efecto |
| --- | --- | --- |
| F1. Invernadero | 'greenhouses'[nombre] | Filtra KPIs y graficos por invernadero (relacion 1:* con sensores, alertas, zonas y lotes). |
| F2. Periodo | 'sensor_readings'[timestamp] | Filtra KPIs y graficos por rango de fechas (tambien 'alerts'[creado] e 'irrigation_logs'[creado]). |

## Origen de datos

PostgreSQL en la nube (Neon), conector nativo de Power BI, modo importacion.
La actualizacion se dispara al abrir el archivo (o de forma programada si se
publica en Power BI Service). Los parametros de conexion se configuran en el
archivo .pbix y **no** se versionan en el repositorio.
