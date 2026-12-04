# Power BI Desktop: pasos exactos para el tablero de GrowApp

Versión instalada: **Power BI Desktop 2.160 (noviembre 2026)**. Ya está instalado
en esta PC; lo único que hay que hacer es abrirlo y conectar la base.

---

## Paso 0 — Abrir Power BI Desktop

Te **no** se abre desde Visual Studio Code (VS Code no sabe abrir reportes de
Power BI). Hacé una de estas:

| Opción | Cómo |
|---|---|
| A (rápida) | Presioná la **tecla Windows**, escribí `Power BI` y enter en **"Microsoft Power BI Desktop"** |
| B | En VS Code, abrí la terminal con **Ctrl+Ñ** y ejecutá: `& "C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe"` |
| C | Buscá el acceso directo en el menú Inicio (carpeta **"Microsoft Power BI Desktop"**) y llevalo al Escritorio para tenerlo a mano |

La primera vez tarda **30 a 60 segundos** (prepara librerías). Si no lo ves,
mirá la barra de tareas: a veces queda minimizado al lado del reloj
(`Alt+Tab` también funciona).

---

## Paso 1 — Conectar la base de datos

1. En la pantalla inicial de Power BI Desktop, arriba a la izquierda, pulsá
   **Obtener datos**.
2. En el buscador escribí `PostgreSQL` y elegí **"PostgreSQL"** (el conector
   nativo, no el de ODBC) → **Conectar**.
3. Se abre un recuadro con 5 casillas. Los valores están en el archivo `.env`
   de la raíz del proyecto, que ya tenés abierto en VS Code
   (`Nueva carpeta > ApiGrowApp-main > .env`, unas líneas más abajo de
   `DB_HOST`):

   | Casilla de Power BI | Variable del `.env` |
   |---|---|
   | Servidor | `DB_HOST` (solo el host, sin `jdbc:` ni parámetros) |
   | Puerto | `DB_PORT` (suele ser 5432) |
   | Base de datos | `DB_NAME` |
   | Usuario | `DB_USER` |
   | Contraseña | `DB_PASSWORD` |

4. En **SSL Mode** elegí `Require` (o `preferido`) y pulsá **Conectar**.
5. Te abre el explorador de objetos: marcá estas **8 tablas** y pulsá
   **Cargar**:

   `greenhouses` · `sensors` · `sensor_readings` · `crops` · `crop_batches` ·
   `alerts` · `irrigation_zones` · `irrigation_logs`

   (desmarcá "Cargar" en las demás, si aparecieran). Después pulsá **Cerrar**.

---

## Paso 2 — Crear las relaciones (Vista de modelo)

Cambiá a **Vista de modelo** (ícono del panel izquierdo). Creá estas 8
relaciones arrastrando la columna de origen hasta la de destino. Todas son
**1 a muchos** (1:*) con dirección única:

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

---

## Paso 3 — Crear las 4 medidas KPI

1. Arriba a la derecha, en **Modelado**, pulsá **Nueva tabla** y escribí
   `medidas` → Enter.
2. Con esa tabla creada, pulsá **Nueva medida** 4 veces y pegá una medida en
   cada una (las están en `powerbi/GUIA.md`, sección 2):

   - `KPI Temperatura promedio`
   - `KPI Humedad promedio`
   - `KPI Alertas activas`
   - `KPI Agua aplicada`

---

## Paso 4 — Armar la página del tablero

En **Vista de informe**:

- **4 tarjetas**:.insertá visual "Tarjeta" y llevá una medida a *Valores*.
  Renová cada tarjeta como *KPI 1 … KPI 4*.
- **6 gráficos**: 4 de **Barras apiladas/clustered** y 2 **Circulares**, con los
  campos y la pregunta de negocio de cada uno (tabla en `powerbi/KPIS.md`).
- **2 segmentadores**: uno de `greenhouses[nombre]` y otro de
  `sensor_readings[timestamp]` (los filtros deben llegar también a las
  tarjetas KPI).

---

## Paso 5 — Guardar el .pbix

`Ctrl+S` → en el diálogo, elegí la carpeta **`powerbi`** del proyecto
(`...\Nueva carpeta\ApiGrowApp-main\powerbi`) y nombrá el archivo
**`GrowApp.pbix`**.

Con eso queda el entregable E4 del Módulo 1.

---

## Si en algún momento querés la URL para incrustarlo

El módulo `/tablero` de la app ya está listo para mostrar el reporte por
`<iframe>`. Solo falta la URL de Power BI Service:

1. Con el reporte abierto: **Archivo → Publicar en el web**.
2. Copiá el **embed URL** (la que empieza con
   `https://app.powerbi.com/reportEmbed?reportId=...`).
3. Ponela en `frontend/.env` como `VITE_POWERBI_EMBED_URL=` y reiniciá
   `npm run dev`.

> Ojo: "Publicar en el web" deja el reporte accesible para cualquiera que
> tenga el enlace. Como el equipo decidió no publicar, podés dejar el `.pbix`
> y la URL configurada para más adelante; el módulo avisa si falta la URL.
