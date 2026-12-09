# GrowApp - Invernadero Inteligente

API REST y panel web para la gestion de invernaderos inteligentes (cultivos, sensores, riego, actuadores y alertas) con **FastAPI + PostgreSQL (Neon)** y **SvelteKit**.

> Este proyecto fue migrado desde macOS y esta verificado para ejecutarse en **Windows 10/11**. No hay scripts de bash ni rutas tipo `/Users/...`: todos los comandos son multiplataforma y se ejecutan con `python -m ...` y `npm run ...`.

## Descargar la app movil

[**Descargar GrowApp-1.2.apk**](https://github.com/Elbolita69/ApiGrowApp/raw/main/apk/GrowApp-1.2.apk)
(Android 8 o superior). Abrir el archivo en el celular y permitir *Instalar
apps desconocidas*. La 1.2 tiene la misma firma de release que la 1.0 y la 1.1,
asi que **se instala encima** de la version anterior (no hay que desinstalarla).
La app se conecta sola a la API publicada en Render.

## Tabla de Contenidos

1. [Autores](#autores)
2. [Requisitos previos](#requisitos-previos)
3. [Instalacion paso a paso en Windows](#instalacion-paso-a-paso-en-windows)
4. [Estructura del proyecto](#estructura-del-proyecto)
5. [Arquitectura](#arquitectura)
6. [Base de datos principal (PostgreSQL - Neon)](#base-de-datos-principal-postgresql---neon)
7. [Base de datos auxiliar (MySQL - Aiven)](#base-de-datos-auxiliar-mysql---aiven)
8. [Autenticacion, JWT y permisos por rol](#autenticacion-jwt-y-permisos-por-rol)
9. [Endpoints de la API](#endpoints-de-la-api)
10. [Asistente de consultas en lenguaje natural](#asistente-de-consultas-en-lenguaje-natural)
11. [Frontend SvelteKit](#frontend-sveltekit)
12. [Integracion con dispositivos fisicos (ESP32)](#integracion-con-dispositivos-fisicos-esp32)
13. [Zona horaria (hora de Colombia)](#zona-horaria-hora-de-colombia)
14. [Pruebas](#pruebas)
15. [Despliegue](#despliegue)
16. [Reglas de negocio implementadas](#reglas-de-negocio-implementadas)
17. [Modulos de la medicion RA1 (tablero, reportes y movil)](#modulos-de-la-medicion-ra1-tablero-reportes-y-movil)

---

## Autores

- Esteban Gomez Jimenez
- Victor Daniel Amaranto Garizabalo
- Jose Muñoz Perez

---

## Requisitos previos

| Herramienta | Version | Nota |
|---|---|---|
| Python | 3.11 o superior | `python --version`. En Windows marca "Add python.exe to PATH" al instalar. |
| Node.js | 20 o superior | `node --version`. |
| PostgreSQL | 15 o superior | Solo si usas una base local; en la nube usas Neon. |
| MySQL / MariaDB | 8 o superior | Solo para la API auxiliar. |

---

## Instalacion paso a paso en Windows

### 1. Obtener el proyecto

Clona el repositorio y abre **PowerShell** en su carpeta:

```powershell
git clone https://github.com/Elbolita69/ApiGrowApp.git
cd ApiGrowApp
```

### 2. Crear el entorno virtual de Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si PowerShell bloquea la activacion por politica de ejecucion:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Alternativa sin activar el entorno, usando el ejecutable directamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

> **No uses `python3`**: en Windows el comando es `python`. Y no uses `source .venv/bin/activate` (eso es de macOS/Linux); en Windows es `.\.venv\Scripts\Activate.ps1`.

### 3. Configurar las variables de entorno

```powershell
copy .env.example .env
```

Edita `.env` con tus credenciales de Neon:

```
DB_HOST=ep-xxxxxxxx.us-east-2.aws.neon.tech
DB_PORT=5432
DB_NAME=growapp
DB_USER=tu_usuario
DB_PASSWORD=tu_password
DB_SSL=true
SECRET_KEY=una-clave-larga-y-aleatoria
CORS_ORIGINS=http://localhost:5173
```

Si vas a conectar un ESP32 (ver [Integracion con dispositivos fisicos](#integracion-con-dispositivos-fisicos-esp32)), agrega ademas:

```
DEVICE_KEY=una-clave-larga-y-aleatoria-del-dispositivo
DISCOVERY_DISABLED=false
```

Y en `frontend/`:

```powershell
cd frontend
copy .env.example .env
cd ..
```

### 4. Instalar las dependencias del frontend

```powershell
cd frontend
npm install
cd ..
```

> El proyecto no incluye `node_modules`: se instala en tu equipo para que los binarios nativos correspondan a tu sistema (Windows), no a macOS.

### 5. Cargar la base de datos

Ejecuta `schema.sql` completo en tu base de datos (Neon o local). El archivo es idempotente: empieza con `DROP TABLE IF EXISTS ... CASCADE` y recrea todo con datos de prueba.

En Neon, abre el **SQL Editor**, pega el contenido de `schema.sql` y ejecuta.

En una base local con `psql` en el PATH:

```powershell
psql -h localhost -U postgres -d growapp -f schema.sql
```

### 6. Levantar la API

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Verifica en el navegador: <http://localhost:8000/docs> (documentacion interactiva) y <http://localhost:8000/health>.

### 7. Levantar el frontend

En otra terminal:

```powershell
cd frontend
npm run dev
```

Abre <http://localhost:5173>.

### 8. (Opcional) Levantar la API auxiliar

```powershell
cd express-api
copy .env.example .env
npm install
npm start
```

---

## Estructura del proyecto

```
ApiGrowApp/
├── app/                          # API principal (FastAPI)
│   ├── api/                      # Routers (uno por modulo)
│   │   ├── rutas_auth.py
│   │   ├── rutas_greenhouse.py
│   │   ├── rutas_sensor.py
│   │   ├── rutas_sensor_reading.py
│   │   ├── rutas_crop.py
│   │   ├── rutas_crop_batch.py
│   │   ├── alertas / riego / actuadores ...
│   │   ├── rutas_user.py
│   │   ├── rutas_rol.py
│   │   ├── rutas_estudiante.py
│   │   └── rutas_asistente.py
│   ├── core/
│   │   ├── auth.py               # JWT + permisos por rol (moduloxrol)
│   │   ├── database.py           # Pool de conexiones psycopg2
│   │   ├── asistente.py          # get_schema() / run_sql_query() / lenguaje natural
│   │   ├── dispositivo.py        # Autenticacion del ESP32 (cabecera X-Device-Key)
│   │   └── descubrimiento.py     # Descubrimiento de la API por UDP (red local)
│   ├── models/                   # Modelos Pydantic v2
│   └── repositories/             # SQL puro con psycopg2 (sin ORM)
├── esp32/                        # Firmware del ESP32, simulador y guia de montaje
│   ├── growapp_esp32/            # Firmware (config.h es local, no se versiona)
│   ├── simulador_esp32.py        # Simulador del dispositivo sin hardware
│   └── README.md                 # Materiales, conexiones y registro en GrowApp
├── express-api/                  # API auxiliar (Express + MySQL)
├── frontend/                     # Frontend SvelteKit
│   ├── svelte.config.js
│   ├── vite.config.js            # Proxy /api -> http://localhost:8000
│   └── src/
│       ├── lib/
│       │   ├── components/       # 17 componentes reutilizables
│       │   ├── services/         # UNICA capa que hace fetch
│       │   ├── config/modulos.js
│       │   └── stores/
│       └── routes/               # +layout.svelte / +page.svelte
├── tests/                        # Pruebas con base de datos simulada
├── main.py                       # Punto de entrada de FastAPI
├── requirements.txt
├── render.yaml                   # Blueprint de despliegue en Render
└── schema.sql                    # Esquema PostgreSQL + semillas
```

---

## Arquitectura

### API principal (FastAPI + PostgreSQL)

**Tecnologias:** FastAPI, Python 3.11+, psycopg2 (SQL puro, sin ORM), Pydantic v2, python-jose (JWT), bcrypt, Uvicorn.

Reglas de la estructura:

- `app/api/` contiene solo los routers (HTTP).
- `app/core/` contiene la infraestructura: pool de base de datos, autenticacion y el asistente.
- `app/models/` contiene los schemas de Pydantic: los de escritura **no aceptan `id`** porque el identificador lo asigna la base de datos.
- `app/repositories/` contiene el SQL. Cada metodo es una consulta parametrizada (`%s`), nunca concatenacion de cadenas.

Como `psycopg2` es sincrono, los handlers se declaran con `def` (no `async def`): FastAPI los ejecuta en su threadpool y no bloquea el event loop.

### API auxiliar (Express + MySQL)

Express.js con `mysql2` para los datos meteorologicos externos (sensores, lecturas y alertas externas). Es independiente de la API principal y opcional.

### Frontend (SvelteKit)

Svelte 5 en modo runes, `adapter-static` con `fallback: 'index.html'` (SPA), Bootstrap 5 por CDN, Bootstrap Icons y DataTables para todas las tablas.

---

## Base de datos principal (PostgreSQL - Neon)

16 tablas. Todas incluyen los tres campos de auditoria:

| Campo | Tipo | Proposito |
|---|---|---|
| `creado` | `TIMESTAMP` | Fecha y hora de creacion. |
| `actualizado` | `TIMESTAMP` | Fecha y hora de la ultima modificacion (un trigger lo refresca en cada `UPDATE`). |
| `estado` | `BOOLEAN` | Borrado **logico**: `TRUE` activo, `FALSE` eliminado. |

**El borrado fisico esta prohibido**: la API nunca ejecuta `DELETE`; el "eliminar" hace `UPDATE ... SET estado = FALSE`.

### Tablas de negocio (12)

| Tabla | Descripcion |
|---|---|
| `greenhouses` | Invernaderos (areas de cultivo) |
| `sensors` | Sensores de monitoreo |
| `sensor_readings` | Lecturas de sensores |
| `crops` | Catalogo de cultivos |
| `crop_batches` | Lotes de cultivo |
| `alerts` | Alertas del sistema |
| `irrigation_zones` | Zonas de riego |
| `irrigation_logs` | Historial de riego |
| `actuators` | Actuadores (ventanas, ventiladores, bombas, luces) |
| `actuator_controls` | Ordenes de control de actuadores |
| `greenhouse_settings` | Parametros agronomicos por invernadero |
| `estudiantes` | Estudiantes del programa (modulo CRUD del taller) |

### Tablas de control de acceso (4)

| Tabla | Descripcion |
|---|---|
| `rol` | Roles del sistema |
| `modulo` | Modulos de la aplicacion |
| `moduloxrol` | Permisos (ver/crear/editar/eliminar) por rol y modulo |
| `usuario` | Usuarios con su rol |

### Datos iniciales

- 20 registros en cada tabla de negocio.
- 10 estudiantes, 10 roles, 16 modulos y la matriz completa de `moduloxrol`.
- Los usuarios de prueba son:

| Rol | Usuario | Contrasena |
|---|---|---|
| administrador | `admin` | `Admin123*` |
| supervisor | `supervisor1`, `supervisor2` | `Supervisor123*` |
| agronomo | `agronomo1` ... `agronomo4` | `Agronomo123*` |
| regador | `regador1` ... `regador4` | `Regador123*` |
| tecnico | `tecnico1` ... `tecnico3` | `Tecnico123*` |
| lector | `lector1` ... `lector3` | `Lector123*` |
| auxiliar_riego | `auxiliar_riego1` | `AuxiliarRiego123*` |
| planificador | `planificador1` | `Planificador123*` |
| calidad | `calidad1` | `Calidad123*` |
| mantenimiento | `mantenimiento1` | `Mantenimiento123*` |

> Cambia estas contrasenas antes de entregar el proyecto.

---

## Base de datos auxiliar (MySQL - Aiven)

3 tablas: `sensores_externos`, `lecturas_externas`, `alertas_externas`, con los mismos campos de auditoria y borrado logico. Se cargan con `express-api/schema.sql`.

La base vive en el plan gratuito de MySQL de [Aiven](https://aiven.io). Su Service URI trae `?ssl-mode=REQUIRED`; `express-api/src/config/opciones.js` lo traduce a TLS para `mysql2`. Para cargar el esquema sin instalar MySQL: `cd express-api && npm run db:init` (no duplica datos si ya existen).

---

## Autenticacion, JWT y permisos por rol

### JWT

- Algoritmo `HS256`, expiracion de 24 horas, clave en `SECRET_KEY`.
- El token viaja en `Authorization: Bearer <token>` y se guarda en `localStorage`.
- Claims: `sub` (id del usuario), `username`, `rol` (nombre del rol) y `exp`.

### Permisos por rol

Cada endpoint declara el permiso que exige:

```python
@router.get("/", dependencies=[Depends(require_permission("crops", "ver"))])
```

`require_permission` consulta `moduloxrol` uneindo `rol` y `modulo` **por nombre**, y exige que la columna `puede_ver` / `puede_crear` / `puede_editar` / `puede_eliminar` sea `TRUE` y que las tres tablas esten activas.

Consecuencias:

- El menu lateral del frontend se arma con `GET /auth/modulos`, asi que **cada rol ve solo los modulos permitidos**.
- Un rol que intente saltarse el menu recibe igual `403` desde la API.
- **Reflejo de procesos**: los modulos de negocio son visibles para varios roles, de modo que lo que registra un rol lo ven los demas (por ejemplo, el agronomo registra un cultivo y el regador lo consulta).

---

## Endpoints de la API

Documentacion completa e interactiva en <http://localhost:8000/docs>.

### Auth

| Metodo | Ruta | Descripcion |
|---|---|---|
| POST | `/auth/login` | Iniciar sesion (devuelve el token) |
| POST | `/auth/register` | Registrar usuario (siempre con rol `lector`) |
| GET | `/auth/me` | Usuario autenticado |
| GET | `/auth/modulos` | Modulos y permisos del rol |

### CRUD de negocio

Todos siguen el mismo patron y filtran por `estado = TRUE`:

| Metodo | Ruta | Modulo |
|---|---|---|
| GET/POST | `/greenhouses` | Invernaderos |
| GET/PUT/DELETE | `/greenhouses/{id}` | |
| GET/POST | `/sensors` | Sensores |
| GET/PUT/DELETE | `/sensors/{id}` | |
| GET/POST | `/sensor-readings` | Lecturas |
| GET/POST | `/crops` | Cultivos |
| GET/PUT/DELETE | `/crops/{id}` | |
| GET/POST | `/crop-batches` | Lotes de cultivo |
| GET/PUT/DELETE | `/crop-batches/{id}` | |
| GET/POST | `/alerts` | Alertas |
| PATCH | `/alerts/{id}/resolver` | Resolver alerta |
| GET/POST | `/irrigation-zones` | Zonas de riego |
| GET/PUT/DELETE | `/irrigation-zones/{id}` | |
| GET/POST | `/irrigation-logs` | Historial de riego |
| GET/POST | `/actuators` | Actuadores |
| GET/PUT/DELETE | `/actuators/{id}` | |
| GET/POST | `/actuator-controls` | Control de actuadores |
| GET/POST | `/greenhouse-settings` | Parametros por invernadero |
| GET/POST | `/users` | Usuarios (CRUD completo solo para administrador) |
| GET | `/roles` | Roles activos (desplegables) |
| GET/POST | `/estudiantes` | Estudiantes del programa |

### API auxiliar (Express)

`/sensores-externos`, `/lecturas-externas`, `/alertas-externas` en `http://localhost:3000`.

### Dispositivos (ESP32)

| Metodo | Ruta | Autenticacion | Descripcion |
|---|---|---|---|
| POST | `/dispositivos/lecturas` | `X-Device-Key` | El ESP32 envia lecturas; la API las guarda y crea las alertas que superen los umbrales |
| GET | `/dispositivos/estado?greenhouse_id=N` | `X-Device-Key` | El ESP32 consulta el estado deseado de los actuadores |
| POST | `/dispositivos/actuadores/{id}/estado` | `X-Device-Key` | El ESP32 informa el estado real (por ejemplo, la bomba se apago por seguridad) |
| GET | `/dispositivos/panel/{greenhouse_id}` | JWT + permiso `actuators:ver` | Panel web: ultimas lecturas, estado de sensores y actuadores |
| GET | `/dispositivos/conectados` | JWT + permiso `actuators:ver` | Invernaderos con un ESP32 en linea |
| POST | `/dispositivos/actuadores/{id}/accion` | JWT + permiso `actuators:editar` | Encender o apagar un actuador desde la web |

---

## Asistente de consultas en lenguaje natural

`app/core/asistente.py` implementa el asistente con dos funciones internas:

- `get_schema()`: lee `information_schema.columns` para conocer la estructura de la base de datos.
- `run_sql_query(sql, params)`: ejecuta **solo** consultas `SELECT`, con validacion previa que rechaza cualquier sentencia con `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `GRANT`, `COPY` o `;` seguido de otra sentencia, y bloquea el acceso a `pg_catalog` y `pg_*`.

El endpoint es `POST /asistente/preguntar` con `{"pregunta": "..."}` y devuelve `{"respuesta": "..."}`.

**El asistente nunca muestra SQL.** La respuesta se arma a partir del resultado de la consulta con plantillas en espanol: el usuario lee "Hay 20 invernaderos registrados: Invernadero Tomate Chonto Cajica, ..." y nunca ve una sentencia `SELECT`.

El frontend lo consume en la ruta `/asistente`.

---

## Frontend SvelteKit

### Estructura

- `src/lib/components/` - 17 componentes reutilizables en subcarpetas: `AlertBox`, `Badge`, `Card`, `ConfirmDialog`, `CrudPage`, `DataTable`, `Footer`, `FormField`, `Header`, `LoadingSpinner`, `Modal`, `Navbar`, `PageHeader`, `PanelDispositivo`, `Sidebar`, `StatCard`, `Toast`.
- `src/lib/services/` - **la unica capa que hace `fetch`**: un nucleo (`api.js`) mas un archivo por dominio (`auth.js`, `crops.js`, `sensors.js`, ...). Las rutas y los componentes nunca llaman `fetch` directamente.
- `src/routes/` - `+layout.svelte` y `+page.svelte` unicamente. El grupo `(app)/` aporta el esqueleto con Navbar, Sidebar y Footer.

### Proxy

`vite.config.js` redirige las llamadas al backend sin CORS y sin URLs absolutas en el codigo:

```js
server: {
  proxy: {
    '/api': {
      target: process.env.VITE_API_TARGET || 'http://localhost:8000',
      changeOrigin: true,
      rewrite: (path) => path.replace(/^\/api/, '')
    },
    '/api-express': {
      target: process.env.VITE_EXPRESS_TARGET || 'http://localhost:3000',
      changeOrigin: true,
      rewrite: (path) => path.replace(/^\/api-express/, '')
    }
  }
}
```

### Formularios

`bind:value` para capturar datos, `preventDefault()` en cada envio y `onMount()` para la carga inicial.

### Los IDs no se ven

En ningun modulo se muestra un identificador de base de datos, y no existe ningun campo para escribirlo. Las llaves foraneas se eligen **por nombre** en un desplegable (el backend resuelve el alias `greenhouse_nombre`, `sensor_nombre`, `zone_nombre`, `rol_nombre`, ...). El `id` solo se usa internamente para construir la URL de edicion o borrado.

### DataTables

Todas las tablas del sitio usan `datatables.net-bs5` a traves del componente `DataTable`, con busqueda, orden y paginacion en espanol.

---

## Integracion con dispositivos fisicos (ESP32)

El firmware, el simulador y la guia de montaje estan en `esp32/`. La guia completa (materiales,
conexiones, pines y calibracion) es `esp32/README.md`.

**Como funciona el control:** la web no le habla al ESP32, escribe el *estado deseado* del
actuador (`actuators.estado_actuador`) y el ESP32 lo consulta cada 5 s. Asi el control funciona
aunque el ESP32 este en otra red (por ejemplo, en la casa de otra persona): el estado vive en la
base de datos, que es la misma para la API de Render y para la API local.

**Piezas del lado del servidor:**

- `app/core/dispositivo.py`: autentica el dispositivo con la cabecera `X-Device-Key` (compara con
  `DEVICE_KEY`). Si la clave no esta configurada, responde `503`.
- `app/core/descubrimiento.py`: responde por UDP al mensaje `GROWAPP?` que manda el ESP32 para
  descubrir la IP de la API de la red local. En Render no sirve y se desactiva con
  `DISCOVERY_DISABLED=true`.
- `app/repositories/dispositivo_repo.py`: lecturas, alertas automaticas por umbral y presencia del
  dispositivo (tabla `dispositivo_estado`, que la API crea sola si falta).
- `frontend/src/lib/components/PanelDispositivo/`: panel web (lecturas, estado de cada sensor y
  encendido/apagado de los actuadores), visible en **Actuadores -> Panel de control (ESP32)**.

**Variables de entorno:**

| Variable | Donde | Descripcion |
|---|---|---|
| `DEVICE_KEY` | API (local y Render) | Clave que el ESP32 envia en `X-Device-Key`. Igual a la de `esp32/growapp_esp32/config.h` |
| `DISCOVERY_DISABLED` | API | `true` en Render (el descubrimiento UDP solo sirve en la red local) |
| `DISCOVERY_PORT` | API | Puerto UDP del descubrimiento (por defecto `42420`) |
| `API_PORT` | API | Puerto HTTP que se anuncia en el descubrimiento (por defecto `8000`) |

> `esp32/growapp_esp32/config.h` tiene el WiFi y la clave del dispositivo: **no se versiona**
> (esta en `.gitignore`). Se versiona `config.example.h` como plantilla.

**Probarlo sin hardware:** el simulador hace lo mismo que el firmware.

```powershell
python esp32/simulador_esp32.py --url http://localhost:8000 --clave TU_DEVICE_KEY --invernadero 1
```

---

## Zona horaria (hora de Colombia)

La base de datos guarda los instantes en **UTC** (las columnas `TIMESTAMP` se
llenan con `CURRENT_TIMESTAMP` en una sesion de Postgres en UTC) y todo lo que
ve el usuario se muestra en **hora de Colombia (UTC-5)**:

- **Pantallas**: `fechaHora()` (en `frontend/src/lib/utils/formato.js`) interpreta
  los valores sin zona como UTC y los muestra con `timeZone: 'America/Bogota'`.
  Sirve para lecturas, alertas, panel del ESP32 y cualquier otra tabla.
- **API**: `app/core/hora.py` es la fuente unica de verdad. El panel de
  dispositivos devuelve las fechas ya convertidas a hora de Colombia (con el
  offset `-05:00`).
- **Filtros de reportes**: el rango son **dias de Colombia**. Se traducen a los
  limites UTC correspondientes (`hora.limites_utc()`) y el dia final queda
  **incluido** (antes el ultimo dia del rango quedaba fuera).
- **PDF y Excel**: muestran la hora de Colombia en el encabezado ("Generado") y
  en las celdas (`hora.valor_texto()`).

El servidor de Render corre en UTC, por eso el dia de referencia de los
reportes se calcula con `hora.hoy()` y no con `date.today()`.

---

## Pruebas

Las pruebas no requieren una base de datos real: la capa de conexion se simula y se verifica el SQL generado.

```powershell
.\.venv\Scripts\python.exe -m pytest tests\ -q
```

Cubren:

- Que todo listado filtre por `estado = TRUE`.
- Que el borrado genere `UPDATE ... SET estado = FALSE` y **nunca** `DELETE FROM`.
- Que `require_permission` consulte `moduloxrol` por nombre de rol y rechace con 403.
- Que el asistente rechace sentencias destructivas y que su respuesta no contenga SQL.
- Que los modelos de escritura no acepten `id`.

---

## Despliegue

El proyecto tiene dos piezas que se despliegan por separado en Render:

- **La API** (FastAPI + PostgreSQL en Neon) -> Web Service
- **El frontend** (SvelteKit) -> Static Site
- **La API auxiliar** (Express + MySQL en Aiven) -> Web Service

La base de datos ya esta en Neon, asi que solo se despliega el codigo.

### URLs publicadas

| Pieza | URL |
|---|---|
| Frontend (Static Site) | <https://apiweb-26r1.onrender.com/login> |
| API principal (FastAPI) | <https://apigrowapp.onrender.com> (`/health`, `/docs`) |
| API auxiliar (Express) | <https://apigrowappexpress.onrender.com> (`/health`) |

La app movil usa las dos APIs de esta tabla (ver *Modulo 3 - App movil*).

### 1. La API en Render (Web Service)

En <https://dashboard.render.com> → **New → Web Service** → conecta el repositorio.

| Campo | Valor |
|---|---|
| Name | `apigrowapp` (o el que quieras) |
| Root Directory | *(vacio)* |
| Runtime | Python |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Instance Type | Free (o Starter) |

> **Nunca pongas `--reload` en el Start Command de Render**: es solo para desarrollo local. Con `--reload` Render reinicia el proceso en cada cambio y el servicio se cae.

#### Variables de entorno de la API

En *Environment* del servicio, agrega estas variables (los valores de Neon los copias de *Neon → Dashboard → Connection Details*):

| Variable | Valor | Nota |
|---|---|---|
| `DB_HOST` | `ep-xxxxxxxx-pooler.c-9.us-east-2.aws.neon.tech` | **Usa el host con `-pooler`**: es el que aguanta muchas conexiones |
| `DB_PORT` | `5432` | |
| `DB_NAME` | `neondb` | |
| `DB_USER` | `neondb_owner` | |
| `DB_PASSWORD` | *(la de Neon)* | |
| `DB_SSL` | `true` | Obligatorio en Neon |
| `SECRET_KEY` | *(clave larga y aleatoria)* | Genera una con `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | `https://tu-frontend.onrender.com` | Se agrega despues de crear el frontend |
| `DB_POOL_MIN` | `10` | Conexiones precreadas (opcional, valor por defecto 5) |
| `DB_POOL_MAX` | `15` | Conexiones maximas simultaneas (opcional) |
| `DEVICE_KEY` | *(clave larga y aleatoria)* | Solo si hay ESP32: la clave que el dispositivo envia en `X-Device-Key`. Debe ser **igual** a la de `esp32/growapp_esp32/config.h` |
| `DISCOVERY_DISABLED` | `true` | En Render el descubrimiento por UDP no sirve (solo hay redes locales): dejalo en `true` |

Render lee esas variables desde su panel: **no hace falta el archivo `.env`** en el servidor.

> `render.yaml` declara `DEVICE_KEY` como `sync: false` y `DISCOVERY_DISABLED` con valor `true`: si Render creas el servicio desde el Blueprint te las pide una sola vez.

#### Comprobar que la API quedo viva

Abre `https://tu-api.onrender.com/health` → debe responder `{"status":"healthy"}`.
Y `https://tu-api.onrender.com/docs` → la documentacion interactiva.

> **Primer arranque**: Render hace el build la primera vez y tarda unos minutos. Ademas, el plan gratuito se duerme tras 15 minutos sin uso: la primera peticion despues de dormir tarda un poco mas (arranque en frio). El pool de conexiones ya se precalienta al arrancar para que las peticiones siguientes sean rapidas.

### 2. El frontend en Render (Static Site)

En <https://dashboard.render.com> → **New → Static Site** → conecta el mismo repositorio.

| Campo | Valor |
|---|---|
| Name | `growapp` |
| Root Directory | `frontend` |
| Build Command | `npm install && npm run build` |
| Publish Path | `build` |

Agrega en *Environment*:

| Variable | Valor |
|---|---|
| `VITE_API_URL` | `https://tu-api.onrender.com` |

Y en *Settings → Redirects/Headers* agrega la regla de reescritura:

| Source | Destination | Status |
|---|---|---|
| `/*` | `/index.html` | 200 (Rewrite) |

> **Las variables `VITE_*` se leen al compilar**, no al servir. Si cambias `VITE_API_URL`, tienes que guardar y volver a compilar el sitio para que el cambio tome efecto.

La URL publica del frontend te sirve para completar `CORS_ORIGINS` en la API (y volver a desplegar la API si la cambias).

### 3. La API auxiliar (modulos externos)

En Render como otro Web Service con Root Directory `express-api`, Build `npm install`, Start `npm start`, Health Check `/health` y la variable `MYSQL_URL` con el Service URI de Aiven. Despues agrega su URL publica como `VITE_EXPRESS_URL` en el frontend y vuelve a compilarlo.

> **Atajo:** el archivo `render.yaml` de la raiz es un *Blueprint* con las tres piezas. En Render → **New → Blueprint** → elige el repositorio y completa las variables que pide (las de Neon, `MYSQL_URL`, `CORS_ORIGINS`, `VITE_API_URL` y `VITE_EXPRESS_URL`).

### 4. Orden recomendado

1. Despliega la API → anota `https://tu-api.onrender.com`.
2. Despliega el frontend con `VITE_API_URL` = esa URL → anota `https://tu-frontend.onrender.com`.
3. Vuelve a la API y pon `CORS_ORIGINS=https://tu-frontend.onrender.com` → Render la reinicia sola.
4. Abre el frontend, entra con `admin` / `Admin123*` y prueba el Asistente.

### Comprobacion final en produccion

```powershell
curl.exe https://apigrowapp.onrender.com/health
curl.exe -X POST -d "username=admin&password=Admin123*" https://apigrowapp.onrender.com/auth/login
curl.exe https://apigrowappexpress.onrender.com/health
curl.exe https://apiweb-26r1.onrender.com/login
```

---

## Reglas de negocio implementadas

| Regla | Donde se cumple |
|---|---|
| Windows: sin scripts bash, sin rutas macOS, `python -m ...` | `requirements.txt`, `app/core/database.py` |
| Minimo 10 componentes reutilizables | `frontend/src/lib/components/` (16) |
| Todas las llamadas a la API centralizadas | `frontend/src/lib/services/` |
| `fetch` prohibido fuera de services | verificacion por grep en `frontend/src/` |
| Proxy `/api` al backend | `frontend/vite.config.js` |
| `bind:value`, `preventDefault()`, `onMount()` | componentes y rutas del frontend |
| Menu funcional y responsive con DataTables | `(app)/+layout.svelte`, `DataTable.svelte` |
| Nunca mostrar IDs | `frontend/src/lib/config/modulos.js` + alias del backend |
| SQL puro con psycopg2, sin ORM | `app/repositories/` |
| Minimo 12 tablas con auditoria y borrado logico | `schema.sql` (16 tablas) |
| JWT y redireccion por rol | `app/core/auth.py`, `moduloxrol` |
| Reflejo de procesos entre roles | matriz de permisos en `moduloxrol` |
| El asistente nunca muestra SQL | `app/core/asistente.py` |

---

## Modulos de la medicion RA1 (tablero, reportes y movil)

Ampliacion del sistema exigida por la guia de actividad de medicion
(`PROPUESTA_RA1.docx`). Todo el trabajo esta en la rama `feature/abet-ra1` del
repositorio actual: no se creo un proyecto nuevo.

| Modulo | Donde vive | Como se ejecuta |
|---|---|---|
| 1. Tablero (Power BI) | `powerbi/` (modelo semantico y tabla de KPIs) + pagina `/tablero` del frontend | Reporte de Power BI incrustado por iframe |
| 2. Reportes | `app/api/rutas_reportes.py`, `app/services/`, `app/repositories/reporte_repo.py` + pagina `/reportes` | Endpoints de FastAPI + pantalla SvelteKit |
| 3. Movil (APK) | `frontend/android/` (Capacitor) | `gradlew.bat assembleRelease` |

### Variables de entorno nuevas

No hay credenciales en el repositorio: todo se configura por variables de
entorno. Ademas de las de `.env.example`, la API usa estas variables en el
archivo `.env` de la raiz:

| Variable | Donde | Para que sirve |
|---|---|---|
| `REPORTE_MAX_DIAS` | raiz | Rango maximo de dias consultable en un reporte (por defecto 366). |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | raiz | Servidor SMTP para el envio de reportes. |
| `SMTP_SECURE` | raiz | `true` usa SMTPS (465); por defecto `false` (STARTTLS en 587). |
| `MAIL_FROM`, `MAIL_FROM_NAME` | raiz | Remitente de los reportes por correo. |
| `VITE_POWERBI_EMBED_URL` | frontend | URL de incrustacion del reporte de Power BI publicado. Por defecto ya viene la de GrowApp (ver `frontend/vite.config.js`). |
| `VITE_API_URL`, `VITE_EXPRESS_URL` | frontend | URL base de las APIs cuando la app corre fuera del navegador (movil). |

### Modulo 2 - Reportes: endpoints

| Metodo | Ruta | Permiso | Que hace |
|---|---|---|---|
| GET | `/reportes/buscar` | `reportes:ver` | Busca con 3 o mas criterios (tipo, rango de fechas, invernadero y filtros contextuales) sobre 3 o mas tablas con `JOIN`, con paginacion (`limite`, `offset`). |
| GET | `/reportes/opciones` | `reportes:ver` | Listas para los filtros (invernaderos, tipos de sensor, estados, prioridades, cultivos). |
| GET | `/reportes/exportar?formato=pdf\|xlsx` | `reportes:ver` | Descarga el reporte en PDF o Excel con formato corporativo (logo, encabezado, pie con paginacion, fecha de generacion y usuario solicitante) y sin identificadores internos. |
| POST | `/reportes/enviar` | `reportes:crear` | Genera los adjuntos y los envia por correo (SMTP). |

Consultas SQL del modulo de reportes:

```sql
-- Lecturas (5 tablas)
SELECT g.nombre, s.nombre, s.tipo, s.unidad, sr.valor, sr.timestamp, c.nombre
FROM sensor_readings sr
JOIN sensors s ON s.id = sr.sensor_id
JOIN greenhouses g ON g.id = s.greenhouse_id
LEFT JOIN LATERAL (
    SELECT cb.crop_id FROM crop_batches cb
    WHERE cb.greenhouse_id = g.id AND cb.estado = TRUE
    ORDER BY cb.fecha_siembra DESC LIMIT 1
) ult ON TRUE
LEFT JOIN crops c ON c.id = ult.crop_id
WHERE sr.estado = TRUE AND s.estado = TRUE AND g.estado = TRUE;

-- Alertas (3 tablas)
SELECT g.nombre, COALESCE(s.nombre, 'Sin sensor'), a.tipo, a.mensaje,
       a.prioridad, a.estado_alerta, a.valor_actual, a.umbral, a.creado
FROM alerts a
JOIN greenhouses g ON g.id = a.greenhouse_id
LEFT JOIN sensors s ON s.id = a.sensor_id
WHERE a.estado = TRUE AND g.estado = TRUE;
```

Los dos modulos nuevos (`tablero` y `reportes`) y sus permisos por rol ya
vienen en `schema.sql`.

### Modulo 1 - Tablero (Power BI)

1. Construir el reporte con el modelo semantico de `powerbi/` (8 tablas, 8
   relaciones y las 4 medidas KPI).
2. Publicar el reporte y copiar la URL de incrustacion.
3. Cargarla en el archivo de variables de entorno del frontend:

   ```
   VITE_POWERBI_EMBED_URL=https://app.powerbi.com/reportEmbed?reportId=...
   ```

   Si no se define, se usa la URL del reporte de GrowApp que ya esta
   publicado en Power BI Service (valor por defecto en
   `frontend/vite.config.js`).

4. Reiniciar `npm run dev`. La pagina `/tablero` valida el permiso del rol y
   muestra el reporte incrustado.

El reporte de GrowApp esta publicado en Power BI Service y se incrusta con
`autoAuth=true` (mismo `ctid` de la sesion): se abre sin pedir un token de
incrustacion, siempre que el navegador tenga iniciada la sesion de Power BI o
que el reporte tenga acceso publico habilitado. El modelo, las medidas, la
tabla de KPIs y los graficos quedan en `powerbi/` para republicarlos.

### Modulo 3 - App movil (Capacitor)

La app movil consume las APIs publicadas en Render por **HTTPS**, asi que
funciona en cualquier red (Wi-Fi o datos moviles) sin la PC encendida y sin
configurar nada en el telefono:

| Pieza | URL compilada en el APK |
|---|---|
| API principal | `https://apigrowapp.onrender.com` |
| API auxiliar | `https://apigrowappexpress.onrender.com` |

Las URLs estan en `frontend/vite.config.js` (`SERVIDORES_MOVIL`) y se usan con
el modo `movil` de Vite. Para apuntar a otro servidor sin tocar el codigo,
definir `VITE_API_URL` / `VITE_EXPRESS_URL` como variables de la terminal
(`$env:VITE_API_URL="https://..."`) antes de compilar; las de los archivos
`.env` no reemplazan a las de Render en este modo.

```powershell
cd frontend
npm install

# Compilar la web con las URLs de Render y sincronizarla con el proyecto nativo
npm run build:movil
npx cap sync android

# Firmar y compilar el APK
cd android
.\gradlew.bat assembleRelease
```

> **Requisito de Java:** los modulos nativos de Capacitor piden un *toolchain*
> de **Java 21**. Con solo Java 8 (el que venia instalado) la compilacion
> falla con `Cannot find a Java installation ... matching: {languageVersion=21}`.
> Se puede usar Java 17 o superior: en la compilacion de la 1.1 se uso el
> Temurin 21 portable en `~/.jdks/jdk-21.0.13.1+2` (WSL) y en Windows sirve el
> JDK que Gradle ya tiene en cache (`%USERPROFILE%\.gradle\jdks`).

El APK queda en `android\app\build\outputs\apk\release\app-release.apk` y la
copia publicada en `apk\GrowApp-1.2.apk`. Verificar la firma:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\build-tools\36.0.0\apksigner.bat" verify --print-certs `
  android\app\build\outputs\apk\release\app-release.apk
```

Debe decir `CN=GrowApp Mobile`, no `Android Debug`.

**Instalar en el telefono:** copiar el APK al celular (cable, Drive o
WhatsApp), abrirlo y permitir *Instalar apps desconocidas* para esa aplicacion.

Como resuelve la app las diferencias entre navegador y WebView:

| Tema | Solucion |
|---|---|
| HTTPS | La app se sirve como `https://localhost` (`androidScheme: 'https'`) y `network_security_config.xml` prohibe el trafico http en claro. |
| CORS | `main.py` autoriza el origen del WebView (`https://localhost`) y el del sitio estatico. |
| Token | En el celular el JWT se guarda cifrado con el Android Keystore (`capacitor-secure-storage-plugin`), no en `localStorage`. Al actualizar desde un APK anterior, el token viejo se migra y se borra. |
| PDF y Excel | El WebView no descarga archivos: se guardan en *Documentos* (`@capacitor/filesystem`) y se abren con la app instalada para ese tipo (`@capacitor-community/file-opener`). Si no hay ninguna, se ofrece compartir el archivo (`@capacitor/share`). |
| Servidor dormido | El plan gratuito de Render apaga el servicio tras 15 minutos sin uso; el login avisa que el primer ingreso puede tardar hasta un minuto. |
| Otro servidor | Si la app no logra conectarse, el login muestra *Configurar servidor* para escribir otra URL **https** sin recompilar. |

- La firma usa `android\keystore.properties` y `android\growapp-release.keystore`,
  dos archivos **ignorados por git**. Para publicar en Play Store hay que
  regenerar el keystore con la clave de la institucion. Comprobar la firma con
  `apksigner verify --print-certs app-release.apk` (debe decir
  `CN=GrowApp Mobile`, no `Android Debug`).
- Si el proyecto esta dentro de **OneDrive** y Gradle falla con
  `AccessDeniedException` o `Unable to delete directory`, es OneDrive
  sincronizando la carpeta `build`. Pausar la sincronizacion durante la
  compilacion o mover el proyecto fuera de OneDrive.

#### Publicar los modulos RA1 en Render

La app movil necesita que la API de Render tenga el codigo de la rama
`feature/abet-ra1` (endpoints `/reportes` y CORS del WebView):

1. Subir la rama: `git push -u origin feature/abet-ra1`.
2. En Render → servicio `apigrowapp` → *Settings → Branch*: elegir
   `feature/abet-ra1` (o fusionar la rama en la que despliega el servicio).
3. En *Environment* del mismo servicio, agregar las variables `SMTP_*` y
   `MAIL_FROM*` (ver *Variables de entorno nuevas*) para que funcione el
   envio por correo.
4. Registrar los modulos `tablero` y `reportes` en la base de Neon (una sola
   vez) con las sentencias de `schema.sql` que los insertan en `modulo` y
   `moduloxrol`.
5. Comprobar: `https://apigrowapp.onrender.com/docs` debe listar `/reportes`.

### Correr el proyecto en otra PC

1. Descomprimir el paquete y entrar en la carpeta `GrowApp`.
2. Copiar `.env.example` como `.env` en la raiz y completar los datos de la
   base de datos y del correo.
3. Crear el entorno virtual e instalar las dependencias de Python y de Node
   (ver *Instalacion paso a paso en Windows*).
4. Cargar `schema.sql` en la base de datos (incluye los modulos `tablero` y
   `reportes`).
5. Levantar las tres piezas: la API en el puerto 8000, la API auxiliar en el
   3000 y el frontend en el 5173.

### Pruebas de los modulos nuevos

```powershell
.\.venv\Scripts\python.exe -m pytest tests\ -q
```

La matriz de pruebas con criterios de aceptacion y resultados esta en el
informe tecnico.


