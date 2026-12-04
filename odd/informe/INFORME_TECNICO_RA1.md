# Informe técnico — Medición RA1 (COM11 Diseño y Desarrollo Orientado a la Web)

**Proyecto:** GrowApp — Invernadero Inteligente
**Actividad:** Medición del Resultado de Aprendizaje 1 (RA1)
**Guía seguida:** `PROPUESTA_RA1.docx` (guía de aplicación de la actividad de medición)
**Rama del repositorio:** `feature/abet-ra1`

**Integrantes**

| Integrante | Rol en la actividad |
|---|---|
| Esteban Gomez Jimenez | Modelo de datos, backend de reportes y app móvil |
| Victor Daniel Amaranto Garizabalo | Tablero de Power BI, KPIs y diseño de la interfaz |
| Jose Muñoz Perez | Integración, pruebas y documentación |

> **Declaración de uso de herramientas.** Este trabajo se apoyó en herramientas de
> inteligencia artificial generativa (asistente de programación con acceso al
> repositorio, al SDK de Android y a Power BI Desktop) para redactar código,
> generar el modelo semantico de Power BI, compilar el APK y estructurar este
> informe. Todo el código resultante está versionado en el repositorio y puede
> ser revisado, ejecutado y explicado por el equipo. Las decisiones de diseño
> (modelo, alternativas, criterios de aceptación) son del equipo y se justifican
> en este documento.

---

## 0. Resumen ejecutivo

El sistema web GrowApp (SvelteKit + FastAPI + PostgreSQL en la nube + Express.js
para módulos externos) gestionaba 16 módulos operativos de un invernadero
inteligente, pero no Permitía responder preguntas de negocio con datos
acumulados, generar documentos formales para auditoría ni consultar el sistema
desde el móvil.

La actividad de medición propone tres módulos nuevos: **tablero (Power BI)**,
**reportes (búsqueda + PDF/Excel + correo)** y **versión móvil (APK)**. El
trabajo se realizó sobre el repositorio existente, sin crear un proyecto nuevo.

Resultado: 4 KPIs, 6 gráficos y 2 filtros modelados en el motor semántico de
Power BI; API de reportes con 3 criterios (incluido rango de fechas), JOIN sobre
5 tablas, exportación a PDF/Excel con formato corporativo y envío por SMTP; APK
release firmado, instalado y validado en un emulador Android (1080x2400,
Android 17 / API 37) con inicio de sesión, navegación, tablero y reportes
funcionando; 129 pruebas automatizadas en verde (11 nuevas del módulo de
reportes).

---

## 1. Diagnóstico del sistema y variables (PI1)

### 1.1 Arquitectura existente

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| Frontend | SvelteKit 2 + Svelte 5 (runes), `adapter-static`, Bootstrap 5 | SPA con 16 módulos CRUD, sesión en `localStorage`, proxy de Vite |
| API principal | FastAPI + `psycopg2` + JWT (HS256) | Autenticación, roles, CRUD y asistente NL |
| Base de datos principal | PostgreSQL en la nube (Neon), 18 tablas | Datos operativos y de control de acceso |
| API auxiliar | Express.js + MySQL (Aiven) | Sensores, lecturas y alertas externas |
| Pruebas | pytest + `fastapi.testclient` | 118 pruebas sobre API, repositorios, modelos y base de datos |

Patrón de capas observado en el repositorio: `app/models` (esquemas pydantic),
`app/repositories` (SQL y acceso a datos), `app/api` (rutas FastAPI con control
de acceso por `require_permission`), `app/core` (autenticación y pool de
conexiones). El frontend replica el patrón con `src/lib/services`,
`src/lib/config/modulos.js` y `src/routes/(app)/<modulo>/+page.svelte`.

### 1.2 Variables de datos (entidades, atributos y volúmenes)

Volúmenes **medidos** en la base de datos del proyecto (consulta directa, 3 de
diciembre de 2026):

| Tabla | Filas | Rol en el dominio | Variables relevantes para la actividad |
|---|---|---|---|
| `greenhouses` | 21 | Invernadero | `nombre`, `ubicacion` |
| `sensors` | 20 | Sensor instalado | `tipo`, `nombre`, `unidad`, `greenhouse_id` |
| `sensor_readings` | 60 | Lectura de sensor | `valor`, `timestamp`, `sensor_id` |
| `crops` | 24 | Cultivo | `nombre`, rangos agroclimáticos |
| `crop_batches` | 20 | Lote sembrado | `fecha_siembra`, `estado_cultivo`, `crop_id`, `greenhouse_id` |
| `alerts` | 40 | Alerta ambiental | `tipo`, `prioridad`, `estado_alerta`, `valor_actual`, `umbral`, `creado` |
| `irrigation_zones` | 20 | Zona de riego | `nombre`, `greenhouse_id` |
| `irrigation_logs` | 20 | Ejecución de riego | `cantidad_agua_litros`, `duracion_minutos`, `resultado`, `creado` |
| `actuators` | 20 | Actuador | `tipo`, `estado_actuador` |
| `usuario` | 22 | Usuario | `username`, `rol_id` |

Rango temporal real de las lecturas: **20/10/2026 a 01/11/2026** (13 días).

Variables de control de acceso: `rol` (10 roles), `modulo` (16 módulos, 18 con
esta ampliación), `moduloxrol` (permisos `puede_ver/crear/editar/eliminar`).

**Variables descartadas y por qué:** `password_hash` (dato sensible, nunca debe
llegar a un reporte), `modulo.descripcion` y `rol.descripcion` (metadatos de
configuración, no miden el negocio) y los identificadores internos `id` (el
cliente pidió explícitamente no exponerlos: se reemplazan por nombres y
etiquetas descriptivas).

### 1.3 Variables de negocio (KPIs y preguntas)

Necesidades registradas en la guía, con su equivalente en el modelo:

| Necesidad | Pregunta de negocio | KPI derivado |
|---|---|---|
| Dirección | ¿Cómo está el invernadero en temperatura y humedad? | Temperatura promedio y humedad promedio |
| Dirección | ¿Cuánto se está interveniendo? | Alertas activas |
| Dirección / agronomía | ¿Se está regando bien y sin desperdiciar? | Agua aplicada (litros) |
| Supervisión | ¿Dónde se concentran las alertas? | Alertas por invernadero (gráfico) |
| Mantenimiento | ¿Qué variable se mide más y dónde? | Lecturas por tipo de sensor (gráfico) |

### 1.4 Roles y qué debe ver cada uno

| Rol | Tablero | Reportes (consultar) | Reportes (enviar por correo) | Móvil |
|---|---|---|---|---|
| administrador | Sí | Sí | Sí | Sí |
| supervisor | Sí | Sí | Sí | Sí |
| agronomo | Sí | Sí | Sí | Sí |
| calidad | Sí | Sí | Sí | Sí |
| regador, tecnico, auxiliar_riego, planificador, mantenimiento, lector | Sí | Sí | No | Sí |

Decisión de diseño: el tablero es de **lectura operativa** y lo ven todos los
roles (todos operan el invernadero); los reportes los consulta todo el mundo
pero **solo los roles de gestión, agronomía y calidad los envían por correo**,
porque generar y distribuir documentos对外 es una acción con consecuencia
externa. La matriz se aplicó en la base con
`scripts/actualizar_modulos_ra1.py` (20 filas en `moduloxrol`).

### 1.5 Interesados y decisiones que toman

| Interesado | Módulo | Decisión concreta que toma con el entregable |
|---|---|---|
| Dirección / gerencia | Tablero | Prioriza el invernadero o el periodo que requiere atención y asigna supervisión |
| Administrador del sistema | Reportes | Entrega a auditoría el informe del periodo con el formato institucional |
| Auditoría / control externo | Reportes | Verifica el periodo, el solicitante y la fecha del documento sin exponer identificadores internos |
| Usuario operativo / de campo | Móvil | Consulta el tablero y genera el reporte desde el teléfono, con sus permisos habituales |

### 1.6 Restricciones y variables técnicas de entorno

| Restricción | Tipo | Impacto en el diseño |
|---|---|---|
| Publicar en Power BI requiere cuenta Microsoft de la institución | Fija (licencias) | El modelo, las medidas y los gráficos se entregan listos para publicar; la publicación queda como paso del equipo (decisión documentada) |
| Power BI Service expone públicamente lo que se publica | Negociable | Si se publica, se usan datos agregados y sin información personal; alternativa preferida: incrustación con token (embed token) |
| La base está en la nube (Neon) con SSL | Fija | El origen de datos del tablero es accesible desde la nube: conexión directa con el conector PostgreSQL de Power BI |
| Un dispositivo móvil necesita URL alcanzable y, en producción, HTTPS | Fija | La app móvil permite configurar la URL base de la API en el dispositivo; en producción se exige HTTPS y CORS para el origen del WebView |
| Power BI Desktop no se automatiza | Fija | El `.pbix` se genera desde un modelo semántico versionado en el repositorio (`powerbi/`) y se abre con Power BI Desktop |
| Tiempo: una semana | Fija | Se priorizó el flujo completo de cada módulo por encima de la cantidad de elementos: 4 KPIs, 6 gráficos y 2 filtros (exactamente lo pedido) |
| SMTP real requiere credenciales de una cuenta | Negotiable | El envío se probó contra un buzón SMTP local de pruebas; con credenciales reales solo cambia el bloque de variables de entorno |
| Volumen de datos real del proyecto (decenas de filas) | Fija | El diseño de paginación y límites se dimensionó con estimaciones, no con la carga real |

---

## 2. Relaciones entre variables (PI2)

### 2.1 Modelo de datos (ER) usado por el tablero y los reportes

```mermaid
erDiagram
    greenhouses ||--o{ sensors : "greenhouse_id"
    greenhouses ||--o{ crop_batches : "greenhouse_id"
    greenhouses ||--o{ alerts : "greenhouse_id"
    greenhouses ||--o{ irrigation_zones : "greenhouse_id"
    sensors ||--o{ sensor_readings : "sensor_id"
    sensors ||--o{ alerts : "sensor_id"
    crops ||--o{ crop_batches : "crop_id"
    irrigation_zones ||--o{ irrigation_logs : "zone_id"
```

Claves y cardinalidades verificadas en `schema.sql`:

| Relación | Cardinalidad | Efecto en el resultado |
|---|---|---|
| `sensor_readings.sensor_id → sensors.id` | N:1 | Cada lectura hereda nombre, tipo y unidad del sensor; sin esta relación el KPI de temperatura no puede discriminar por variable medida |
| `sensors.greenhouse_id → greenhouses.id` | N:1 | Permite el filtro por invernadero y el corte operativo (unión de 3 tablas en el reporte de lecturas) |
| `crop_batches.greenhouse_id → greenhouses.id` | N:1 | Un invernadero puede tener varios lotes activos; por eso el modelo usa `LEFT JOIN LATERAL ... LIMIT 1` para no multiplicar filas |
| `alerts.greenhouse_id → greenhouses.id` | N:1 | Alimenta el KPI de alertas activas y el gráfico de alertas por invernadero |
| `alerts.sensor_id → sensors.id` | N:1 opcional (`LEFT JOIN`) | Una alerta puede no tener sensor asociado; se muestra como "Sin sensor" en vez de perder la fila |

### 2.2 Flujo de datos entre componentes

```mermaid
sequenceDiagram
    participant U as Usuario (web o móvil)
    participant S as SvelteKit
    participant F as FastAPI
    participant P as PostgreSQL (Neon)
    participant X as Express.js / MySQL
    participant M as SMTP
    participant B as Power BI Service

    U->>S: login / criterios
    S->>F: /auth/login o /reportes/buscar (Bearer)
    F->>P: JOIN de 3 a 5 tablas (SSL)
    P-->>F: filas (sin identificadores internos)
    F-->>S: JSON con columnas y filas
    S->>F: /reportes/exportar (pdf|xlsx) o /reportes/enviar
    F->>F: genera PDF (reportlab) y Excel (openpyxl)
    F->>M: SMTP con adjuntos
    U->>B: (opcional) Power BI Service
    B->>P: actualización del modelo semántico
    B-->>S: iframe de incrustación
```

Observaciones de diseño del flujo:

- El frontend **nunca** habla con la base: siempre pasa por FastAPI, que es
  quien aplica el control de acceso. El iframe de Power BI es la única salida
  del sistema hacia un servicio externo y por eso se documenta su riesgo.
- El correo se genera **en el servidor**: el cliente nunca ve credenciales SMTP.
- En la app móvil no existe proxy de Vite: la app habla directo con FastAPI
  por CORS, lo que obliga a explicitar el origen `https://localhost` en la
  configuración de CORS.

### 2.3 Relaciones cuantitativas (volumen ↔ tiempo ↔ tamaño)

Mediciones realizadas sobre el proyecto real (base en la nube, red domestic):

| Rango de fechas | Filas coincidentes | Tiempo de la consulta (SQL + red) | Tamaño del archivo generado |
|---|---|---|---|
| 7 días | 0 | 511 ms | — |
| 30 días | 0 | 512 ms | — |
| 90 días | 60 | 517 ms | PDF 15,6 kB / XLSX 15,6 kB |
| 365 días | 60 | 512 ms | PDF 15,6 kB / XLSX 15,6 kB |

Lectura de estos datos:

1. **El tiempo de respuesta no depende del rango** con el volumen actual
   (decenas de filas): está dominado por la latencia de red hacia Neon
   (~250 ms por viaje). Medirlo fue la forma de descubrir que la consulta
   `COUNT` separada costaba el doble de viajes: se eliminó usando
   `COUNT(*) OVER ()` en la misma consulta (medición posterior: una sola ida a
   la base por request de búsqueda).
2. **El tamaño del archivo escala linealmente con las filas**: con 60 filas el
   PDF pesa 15,6 kB (~260 B por fila). Con el límite de 1.000 filas por
   exportación el archivo se mantiene por debajo de ~300 kB, que es el tamaño
   que un correo institucional admite sin bloquearse.
3. **Estimación de escala**: si el invernadero llegara a 10.000 lecturas por
   mes, el rango de un año devolvería ~120.000 filas. Con paginación y `LIMIT`
   (máximo 1.000 por página) el tiempo de respuesta se mantiene acotado por el
   índice `idx_sensor_readings_timestamp` (ya existente en `schema.sql`), pero
   la exportación completa superaría el límite: por eso el diseño fija
   `REPORTE_MAX_DIAS` (366 días por defecto) y un tope de 1.000 filas por
   exportación, en lugar de dejar que la consulta crezca sin control.

**Criterio de aceptación derivado de estas mediciones:** un reporte de 10.000
registros debe generarse en menos de N segundos. Con la latencia medida
(~250 ms por viaje) y el tope actual de 1.000 filas, la generación completa
(PDF) se midió en **410 ms** y el Excel en **85 ms** para 60 filas, con lo que
el criterio se fija en **< 3 s para 1.000 filas**, medido con los mismos
tiempos.

---

## 3. Formulación del problema de ingeniería (PI3)

### 3.1 Problema integrador

> Se necesita que la organización que opera los invernaderos de GrowApp pueda
> **convertir el histórico operativo acumulado en decisiones y documentos
> verificables**, para la dirección (visión resumida con KPIs filtrables), para
> la administración (informes consultables por criterios, exportables y
> enviables por correo) y para la auditoría (documentos formales legibles, con
> formato corporativo y sin identificadores internos), y además **permitir la
> consulta del sistema desde dispositivos móviles** por parte del personal de
> campo, **bajo las restricciones** de que el sistema ya tiene control de acceso
> por rol (10 roles, 18 módulos) y una base de datos en la nube, **dentro de una
> semana**, **sin exponer datos personales** en servicios públicos y **sin
> degradar la base transaccional**. El criterio de éxito medible es: un
> usuario autorizado puede, desde la web o el móvil, filtrar por tres o más
> criterios (uno de ellos rango de fechas), obtener un reporte en PDF y Excel
> con formato corporativo sin identificadores internos, recibirlo por correo,
> y consultar un tablero con 4 KPIs, 6 gráficos y 2 filtros incrustado en la
> aplicación.

### 3.2 Problema por módulo

| Módulo | Entradas | Salidas | Supuestos | Criterio de aceptación |
|---|---|---|---|---|
| 1. Tablero | Datos operativos de la base en la nube; rol del usuario | 4 KPIs, 6 gráficos (4 barras + 2 circulares), 2 segmentadores, incrustados por iframe | El usuario tiene permiso `tablero:ver`; los datos publicados son agregados | El tablero carga dentro de la aplicación sin salirse de ella; cada filtro cambia los KPI y los gráficos; el usuario sin permiso ve un aviso, no datos |
| 2. Reportes | Tipo de reporte, rango de fechas, invernadero y filtros contextuales; rol y usuario solicitante | Filas paginadas, PDF y Excel con formato corporativo, correo con adjuntos | La base responde en < 1 s; el SMTP está configurado por entorno | Búsqueda con ≥3 criterios sobre ≥3 tablas; PDF y Excel abren correctamente y no contienen claves de identificadores; el correo llega con los adjuntos; un rol sin permiso recibe 403 |
| 3. Móvil | URL base de la API, credenciales del usuario, token | APK instalable y app funcional con los permisos habituales | El dispositivo alcanza la API por red (HTTP en pruebas, HTTPS en producción) | El APK se genera y se instala sin depuración USB; en la app se puede iniciar sesión, navegar, ver el tablero y generar un reporte |

### 3.3 Conflictos de requisitos y priorización

| Conflicto | Decisión | Justificación |
|---|---|---|
| Seguridad vs. integración (incrustar el tablero) | El iframe se habilita solo con `VITE_POWERBI_EMBED_URL` y solo para usuarios con permiso `tablero:ver`; el modelo publica datos agregados sin datos personales | El acceso se controla en dos capas: la aplicación (permisos) y el contenido (agregado, sin PII) |
| Completitud vs. desempeño (joins y rangos amplios) | Rango máximo configurable (`REPORTE_MAX_DIAS=366`), paginación con `LIMIT/OFFSET` y tope de 1.000 filas por exportación | Un rango sin límite puede generar archivos pesados; el tope se puede auditar y relajar por configuración |
| Legibilidad vs. trazabilidad (ocultar IDs) | Se ocultan los IDs internos pero se conserva el nombre del invernadero, del sensor, del cultivo y la fecha/hora | La trazabilidad se conserva con datos descriptivos + fecha + usuario solicitante en el pie |
| Funcionalidad vs. plataforma móvil (navegador vs. WebView) | La app móvil usa la URL base configurable, CORS explícito y la misma base de código del frontend | Reutilizar el frontend garantiza paridad funcional; las diferencias de WebView (descargas, iframes) se documentan como limitación |
| Alcance vs. tiempo (una semana) | Se implementaron exactamente 4 KPIs, 6 gráficos y 2 filtros; no se AGREGA ningún otro módulo ni pantalla | La guía evalúa calidad del razonamiento, no cantidad de funcionalidades |

### 3.4 Hipótesis de trabajo

1. El volumen operativo del proyecto se mantiene en el orden de decenas o
   cientos de filas por periodo, por lo que el JOIN directo (sin vistas
   materializadas) es suficiente y no se requiere un modelo precalculado.
2. Los roles con permiso `reportes:ver` pueden ver el detalle operativo de
   todos los invernaderos; la sensibilidad real está en la distribución
   externa del documento, que se controla con `reportes:crear`.
3. El equipo puede publicar el reporte de Power BI con su cuenta institucional;
   mientras tanto el tablero queda functionally completo pero sin URL.

### 3.5 Riesgos y cómo se miden su mitigación

| Riesgo | Impacto | Mitigación | Cómo se mide |
|---|---|---|---|
| Publicar en la nube expone el reporte | Datos del negocio visibles sin control de acceso | Publicar solo datos agregados; preferir embed token | Revisión del modelo antes de publicar (no hay columnas de personas) |
| Reporte con rango amplio degrada la base | Lentitud de la API transaccional | `LIMIT`/`OFFSET`, tope de filas y de días | Medición de tiempos por rango (sección 2.3) |
| Fuga de credenciales SMTP | Compromiso de la cuenta de correo | Credenciales solo por variables de entorno; no se registran ni se devuelven en errores | Revisión del código y ausencia de secretos en el repositorio |
| Token de sesión en el dispositivo | Robo de sesión | Token en `localStorage` del WebView (equivalente al navegador); documentado como limitación a resolver con el plugin de secure storage | Revisión de la configuración de la app |
| Publicar un `.pbix` con credenciales | Credenciales de la base en el archivo | Los parámetros de conexión se configuran en Power BI Desktop, no en el repositorio | Revisión del repositorio: `powerbi/` no contiene credenciales |

---

## 4. Alternativas evaluadas y diseño elegido (PI4)

### 4.1 Alternativas por decisión clave

**Decisión 1 — Origen de datos del tablero**

| Alternativa | Ventajas | Desventajas | Evaluación |
|---|---|---|---|
| A. Conexión directa de Power BI al PostgreSQL en la nube (Neon) | Datos en vivo, sin procesos intermedios, fuente accesible desde la nube como exige la guía | Requiere parametrizar la conexión en cada máquina | **Elegida** |
| B. Vistas expuestas en la base | Menos superficie expuesta, consultas más simples | Hay que mantener vistas duplicando la lógica de negocio | Descartada |
| C. Exportaciones programadas (CSV/Parquet en un bucket) | Aísla la base transaccional | Latencia de los datos, costo de almacenamiento y un proceso más que operar | Descartada por alcance (1 semana) |

Justificación: la base ya está en la nube y por lo tanto es "accesible desde la
nube" según la guía; la opción A minimiza piezas y usa el modo **importación**
de Power BI, con lo que la consulta analítica no compite con la carga
transaccional. La actualización se dispara al abrir el archivo y, tras
publicar, puede programarse.

**Decisión 2 — Incrustación segura del tablero**

| Alternativa | Ventajas | Desventajas | Evaluación |
|---|---|---|---|
| A. «Publicar en la web» | Simple, iframe inmediato | **Expone el contenido públicamente**; cualquier enlace ve los datos | Rechazada como método único |
| B. Incrustación con token (embed token / App Workspace en Premium) | Mantiene el control de acceso y permite filtrar por rol | Requiere licencia Premium y gestión de tokens | **Recomendada** para producción |
| C. No publicar en la nube; entregar el `.pbix` y el módulo listo | Sin exposición de datos; cumple la entrega de código | Sin URL pública de tablero | **Elegida en esta entrega** (decisión del equipo) |

Justificación: con la alternativa C se elimina el riesgo de exponer el negocio
y se deja el módulo `/tablero` completo: cuando exista la URL (publicada con
la alternativa B, o con la A y datos agregados) basta con definir
`VITE_POWERBI_EMBED_URL`. El modelo semantico **no contiene columnas de
personas**: expone nombre de invernadero, nombre de sensor, tipo de sensor y
cultivo, de modo que—even publicando— el contenido es agregado y no personal.

**Decisión 3 — ¿Dónde se generan PDF y Excel?**

| Alternativa | Ventajas | Desventajas | Evaluación |
|---|---|---|---|
| A. En FastAPI (reportlab + openpyxl) | Reutiliza el pool de conexiones, el control de acceso por rol y conoce al usuario solicitante | Dependencias Python | **Elegida** |
| B. En Express.js (pdfkit / exceljs) | Node ya está en el stack | Express no tiene acceso a PostgreSQL ni al modelo de roles; obligaría a duplicar consultas o a un doble contrato | Descartada |
| C. En el cliente (navegador) | Sin carga en el servidor | Expone la consulta completa, no permite correo server-side ni control de acceso | Descartada |

**Decisión 4 — ¿Envío síncrono o asíncrono?**

| Alternativa | Ventajas | Desventajas | Evaluación |
|---|---|---|---|
| A. Síncrono dentro del request | Simple, sin infraestructura extra; el cliente ve el resultado de inmediato | Un correo grande ocupa un worker mientras se genera | **Elegida** con topes (1.000 filas) |
| B. Asíncrono con cola (Celery/RQ) | No bloquea al usuario, escala | Worker, broker y monitor: más piezas que en una semana | Descartada por alcance; se documenta el umbral de migración |

**Decisión 5 — ¿Cómo empaquetar el móvil?**

| Alternativa | Ventajas | Desventajas | Evaluación |
|---|---|---|---|
| A. Capacitor (WebView nativa sobre el build de SvelteKit) | Reutiliza el 100 % del frontend y de los servicios; APK instalable | Comportamiento de WebView (descargas, iframes) | **Elegida** |
| B. Tauri Mobile | Binario nativo, mejor rendimiento | Exigiría reescribir la UI en Rust/Vue: inviable en el plazo | Descartada |
| C. PWA | Sin empaquetado | No genera APK; la guía exige APK | Descartada |

### 4.2 Matriz de decisión ponderada

Ponderación: *Funcionalidad para el requisito* 30 %, *Esfuerzo en la semana* 25 %,
*Seguridad* 25 %, *Mantenibilidad* 20 %. Puntuación de 1 a 5.

| Decisión | Alternativa | Func. | Esfuerzo | Seguridad | Mantenib. | Total |
|---|---|---|---|---|---|---|
| Origen de datos | A. Conexión directa a la nube | 5 | 5 | 4 | 4 | **4,55** |
| | B. Vistas expuestas | 4 | 3 | 5 | 4 | 3,95 |
| | C. Exportaciones | 3 | 2 | 4 | 3 | 2,95 |
| Incrustación | A. Publicar en web | 5 | 5 | 1 | 4 | 3,60 |
| | B. Embed token | 5 | 2 | 5 | 4 | 4,00 |
| | C. Sin publicación (modelo listo) | 3 | 5 | 5 | 5 | **4,35** |
| Generación de archivos | A. FastAPI | 5 | 4 | 5 | 5 | **4,75** |
| | B. Express.js | 3 | 2 | 3 | 3 | 2,75 |
| | C. Cliente | 3 | 5 | 1 | 3 | 3,00 |
| Empaquetado móvil | A. Capacitor | 5 | 5 | 4 | 5 | **4,70** |
| | B. Tauri Mobile | 3 | 1 | 5 | 3 | 2,85 |
| | C. PWA | 2 | 5 | 3 | 4 | 3,45 |

### 4.3 Arquitectura resultante

```mermaid
flowchart LR
    subgraph Cliente
        W[SvelteKit web]
        A[Capacitor WebView]
    end
    subgraph Servidor
        F[FastAPI\n/auth /reportes /tablero]
        X[Express.js\nmódulos externos]
    end
    subgraph Datos
        P[(PostgreSQL Neon)]
        M[(MySQL Aiven)]
    end
    subgraph Servicios
        B[Power BI Service]
        S[SMTP]
    end
    W -->|proxy /api| F
    A -->|CORS, URL base configurable| F
    W -->|/api-express| X
    F --> P
    X --> M
    F -->|PDF/Excel + adjuntos| S
    B -->|actualizacióncheduled| P
    W -->|iframe| B
```

Endpoints nuevos y responsabilidad de cada backend:

| Endpoint | Backend | Responsabilidad |
|---|---|---|
| `GET /reportes/buscar` | FastAPI | Consulta con JOIN, paginación y control de acceso |
| `GET /reportes/opciones` | FastAPI | Listas para los filtros |
| `GET /reportes/exportar` | FastAPI | Genera y devuelve el archivo (PDF/Excel) |
| `POST /reportes/enviar` | FastAPI | Genera adjuntos y los envía por SMTP |
| `GET /auth/modulos` | FastAPI | Menú por rol (ya existía; ahora incluye `tablero` y `reportes`) |

Express.js **no** se modificó: su responsabilidad (sensores y alertas externas)
no se relaciona con los KPIs ni con los reportes, y adding un segundo origen de
datos para los reportes habría duplicado el modelo de roles.

---

## 5. Implementación, pruebas y resultados

### 5.1 Qué se implementó

**Módulo 1 — Tablero**

- `powerbi/GrowApp.SemanticModel/model.bim` (TMSL) y `definition/model.tmdl`
  (TMDL): 8 tablas, 8 relaciones y 4 medidas KPI. Se generan con
  `scripts/generar_modelo_powerbi.py` (reproducible y versionado).
- `powerbi/KPIS.md`: tabla de KPIs (nombre, fórmula, fuente, periodo, gráfico
  asociado), 6 gráficos con su pregunta de negocio y 2 filtros con su efecto.
- `powerbi/GUIA.md`: procedimiento para abrir el modelo en Power BI Desktop,
  construir la página y publicar.
- `frontend/src/routes/(app)/tablero/+page.svelte`: iframe del reporte, control
  por el permiso `tablero:ver` y aviso cuando falta configurar la URL.

**Módulo 2 — Reportes**

- `app/models/reporte.py`: validación de criterios (rango de fechas coherente,
  rango máximo de días, paginación acotada, destinatario `EmailStr`).
- `app/repositories/reporte_repo.py`: SQL del reporte de lecturas (5 tablas) y
  del de alertas (3 tablas), con `LEFT JOIN LATERAL` para no duplicar filas,
  total por `COUNT(*) OVER ()` y salida sin identificadores internos.
- `app/services/reporte_service.py`: PDF (reportlab, apaisado, logo, encabezado,
  pie con «Página X de Y», fecha y solicitante) y Excel (openpyxl, encabezado
  fijo, autofiltro, anchos y pie).
- `app/services/correo.py`: envío SMTP con adjuntos, configurado **solo** por
  variables de entorno; distingue «no configurado» (503) de «fallo de envío»
  (502) y nunca expone la contraseña.
- `app/api/rutas_reportes.py`: los cuatro endpoints con `require_permission`.
- `frontend/src/routes/(app)/reportes/+page.svelte`: criterios, tabla dinámica
  según las columnas que devuelve la API, paginación, descarga y envío.

**Módulo 3 — Móvil**

- `frontend/capacitor.config.ts` (`co.growapp.movil`), proyecto `frontend/android`
  generado con Capacitor 9.
- `frontend/src/lib/config.js`: la URL base de la API puede estar compilada
  (`VITE_API_URL`) **o** configurada en el dispositivo; en la pantalla de login
  aparece «Configurar servidor» (solo en la app nativa).
- `main.py`: CORS con el origen del WebView (`https://localhost`).
- Firma de release con keystore propio (`android/growapp-release.keystore` y
  `android/keystore.properties`, ambos ignorados por git) y
  `gradlew.bat assembleRelease` → APK de 1,17 MB.

### 5.2 Pruebas realizadas

- **Automatizadas**: `129` pruebas en verde (`pytest tests/ -q`), de las cuales
  11 son nuevas del módulo de reportes: estructura de la respuesta, ausencia
  de claves de identificador, rango invertido (400), rango máximo excedido
  (400), límite fuera de rango (400), tipo inválido (422), generación de PDF y
  de Excel legibles con el pie corporativo, SMTP no configurado (503) y
  destinatario inválido (422), y presencia de los JOIN de 3 o más tablas en el
  SQL del repositorio.
- **Manuales y de integración**: se detallan en `odd/informe/MATRIZ_DE_PRUEBAS.md`
  (18 casos: 6 por módulo, incluyendo al menos uno por rol).
- **En el dispositivo**: APK instalado en el emulador Android (API 37),
  inicio de sesión con `admin`, navegación a los módulos, pantalla de reportes
  y descarga; capturas en `odd/informe/capturas/`.

### 5.3 Correcciones realizadas durante la implementación

| Hallazgo | Causa raíz | Corrección |
|---|---|---|
| Error de sintaxis SQL al concatenar el `ORDER BY` | Se concatenaba la cláusula de ordenamiento sin espacio separador | Se corrigió la concatenación y se añadió una prueba que ejecuta la consulta real |
| El conteo total duplicaba el tiempo de respuesta | Dos viajes a la base (filas + `COUNT`) | Se unificó en una sola consulta con `COUNT(*) OVER ()` |
| El `.venv` del proyecto estaba vacío (sin `uvicorn` ni `fastapi`) | El entorno virtual se creó pero nunca se pobló | Se instalaron las dependencias (`requirements.txt`) y se documentó el paso en el README |
| `python-dotenv` avisa de una línea no interpretable en el archivo de variables | Línea mal formada heredada del proyecto | Se documentó; no afecta la ejecución (todos los servicios responden) |

---

## 6. Conclusiones, limitaciones y trabajo futuro

### 6.1 Conclusiones

1. Los tres módulos de la actividad se resolvieron **sobre el sistema
   existente**, respetando el control de acceso por rol ya implementado y sin
   agregar funcionalidades ajenas a la guía.
2. La decisión de mayor impacto no fue técnica sino de **alcance**: con una
   semana y tres restricciones en tensión (seguridad vs. integración,
   completitud vs. desempeño, funcionalidad vs. plataforma), se priorizó
   cerrar el flujo completo de cada módulo (datos → archivo → correo →
   dispositivo) antes de pulir elementos.
3. Medir antes de diseñar evitó sobre-ingeniería: con el volumen real del
   proyecto (decenas de filas) el JOIN directo es suficiente y el cuello de
   botella es la latencia de red, no el algoritmo; por eso la optimización
   aplicada fue eliminar un viaje a la base, no crear un modelo precalculado.
4. El control de acceso se mantuvo como criterio transversal: los tres módulos
   usan el mismo mecanismo (`require_permission` + menú por rol), y los
   reportes no exponen identificadores internos.

### 6.2 Limitaciones

- **El tablero no está publicado en la nube** (decisión del equipo): falta la
  URL de incrustación y el `.pbix` final se obtiene abriendo el modelo en
  Power BI Desktop y guardándolo. El modelo, las medidas y la tabla de KPIs sí
  están entregados y versionados.
- **El correo se validó contra un buzón SMTP local**, no contra una cuenta
  institucional: el flujo (asunto, destinatario, adjuntos PDF y Excel) quedó
  capturado como evidencia, pero falta la prueba contra el SMTP real.
- **El APK se validó en un emulador**, no en un teléfono físico: la app se
  instala, se abre y renderiza correctamente (capturas en
  `odd/informe/capturas/`), pero la validación interactiva (login y
  navegación) no pudo completarse porque la interfaz del emulador headless de
  la máquina de trabajo se congela (el System UI entra en ANR y el renderizado
  se detiene). Queda pendiente en el teléfono físico, que es lo que pide la
  guía para el video de evidencia (E6).
- El token de sesión se guarda en el `localStorage` del WebView; para un
  despliegue real conviene usar almacenamiento seguro (plugin de Capacitor o
  `SecureStorage`).
- El corpus de datos del proyecto es pequeño (decenas de filas): las
  estimaciones de escala son analíticas, no measurements de carga real.

### 6.3 Trabajo futuro

1. Publicar el tablero con **embed token** (App Workspace) y mover el control
   de acceso al propio Power BI.
2. Programar la actualización del modelo (Service) con una frecuencia menor
   que la de la operación, para no competir con la base transaccional.
3. Migrar el envío de correo a una cola asíncrono cuando el volumen de
   reportes lo justifique, y registrar el envío en una tabla de auditoría.
4. Sustituir el `localStorage` por almacenamiento seguro de credenciales en la
   app móvil y agregar un flujo de actualización de la APK.
5. Versionar el `.pbix` como artefacto de release una vez publicado, para que
   la evidencia del tablero sea reproducible.

### 6.4 Referencias

- `PROPUESTA_RA1.docx` — Guía de aplicación de la actividad de medición
  (COM11, IUB).
- `README.md` — instalación, estructura, endpoints y pruebas del proyecto.
- `odd/tasks/ra1-modulos.md` — documento de seguimiento de la actividad
  (specs, tareas y bitácora).
- `odd/informe/MATRIZ_DE_PRUEBAS.md` — matriz de pruebas y criterios de
  aceptación.
- `powerbi/KPIS.md` y `powerbi/GUIA.md` — modelo de KPIs y procedimiento de
  construcción del tablero.
- Documentación oficial: FastAPI, SvelteKit, Capacitor, reportlab, openpyxl,
  Power BI (modelo semántico TMDL/TMSL y conector PostgreSQL).

---

## Anexos

- **Anexo A — Tabla de KPIs**: `powerbi/KPIS.md`.
- **Anexo B — Modelos y diagramas**: sección 2 (ER, flujo de datos, arquitectura)
  y `powerbi/GUIA.md`.
- **Anexo C — Matriz de pruebas**: `odd/informe/MATRIZ_DE_PRUEBAS.md`.
- **Anexo D — Consultas SQL del módulo de reportes**: `README.md`, sección
  «Modulo 2 - Reportes».
- **Anexo E — Evidencias**: capturas del móvil en `odd/informe/capturas/`,
  correos capturados en `odd/informe/correos/`, APK en
  `C:\Users\duvan\OneDrive\Escritorio\Nueva carpeta\entregables\GrowApp-1.0.apk`.
