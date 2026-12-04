# Medición RA1 — Módulos Dashboard, Reportes y Móvil (GrowApp)

Implementación **exclusivamente** según la guía de actividad de medición `PROPUESTA_RA1.docx`
(módulo COM11 Diseño y Desarrollo Orientado a la Web). No se agrega functionality fuera de este
documento.

## Specs

- **S1** (Módulo 1 – Dashboard, Power BI): "4 indicadores KPI relevantes para el dominio del proyecto, con definición formal (fórmula, fuente, periodo)." / "6 gráficos (barras o circular), cada uno con una pregunta de negocio que responde." / "2 filtros (segmentadores) con efecto sobre los KPIs y gráficos." / "Publicación en la nube e integración mediante iframe dentro de la aplicación Svelte." / "El tablero deberá ser publicado y compartido mediante un `<iframe></iframe>` en el módulo tablero."
- **S2** (Módulo 2 – Reportes): "Búsqueda con al menos 3 criterios, uno de ellos rango de fechas." / "Datos obtenidos de al menos 3 tablas relacionadas." / "Exportación a PDF y Excel, y envío por correo electrónico." / "Formato corporativo; no mostrar identificadores internos (ID): se presentan valores descriptivos (nombres, códigos de negocio, etiquetas)."
- **S3** (Módulo 3 – Versión móvil): "Empaquetado con Capacitor, Tauri o equivalente y generación de APK." / "Instalación y validación funcional en un dispositivo real, incluyendo inicio de sesión, navegación, dashboard y reportes."
- **S4**: "Los reportes deben consultar como mínimo tres tablas relacionadas mediante JOIN."
- **S5**: "Seguridad: respeto de los roles existentes: el dashboard, los reportes y la app móvil deben mantener el control de acceso; no se exponen IDs internos en reportes."
- **S6**: "El envío por correo debe realizarse con un servicio SMTP configurado de forma segura (variables de entorno, sin credenciales en el repositorio)."
- **S7**: "Power BI debe conectarse a una fuente accesible desde la nube (base de datos en la nube, vistas expuestas o exportaciones programadas); el equipo debe justificar la opción elegida."
- **S8**: "Los datos utilizados deben ser reales del proyecto o sintéticos verosímiles. No se deben publicar datos personales reales en servicios públicos de la nube."
- **S9**: "No se crea un proyecto nuevo. Todo el trabajo se realiza sobre el repositorio actual del equipo, en una rama específica (por ejemplo, feature/abet-ra1) con commits frecuentes de ambos integrantes."
- **S10**: "Calidad: manejo de errores, validación de entradas y pruebas mínimas (casos de prueba documentados) de los tres módulos."
- **S11** (E3): "README actualizado con instalación, variables de entorno (archivo .env.example, sin secretos) y pasos para ejecutar dashboard" (+ reportes y app móvil).
- **S12**: "Reportes: generación en servidor (por ejemplo, bibliotecas de PDF y Excel en Python o Node) con formato corporativo (logo, encabezado, pie, paginación, fecha de generación y usuario solicitante)."
- **S13**: "Versión móvil: ... Debe considerarse: URL base de la API accesible desde el dispositivo, HTTPS, CORS, almacenamiento seguro del token, comportamiento del iframe de Power BI en el WebView, descarga y apertura de PDF/Excel en el dispositivo."
- **S14** (PI2/E2): "tabla de KPIs (nombre, fórmula, fuente, periodo, gráfico asociado)" y modelo ER / flujo de datos entre Svelte, FastAPI, Express.js, base de datos, Power BI, correo y app móvil.
- **S15** (E1): informe técnico con 1) diagnóstico del sistema y variables, 2) relaciones entre variables, 3) formulación del problema integrador y por módulo, 4) alternativas evaluadas y diseño elegido con su justificación, 5) implementación, pruebas y resultados, 6) conclusiones, limitaciones y trabajo futuro; declaración de uso de herramientas y referencias. Mínimo 15 páginas más anexos.
- **S16** (E7): "Matriz de pruebas y criterios de aceptación con resultados ... Mínimo 5 pruebas por módulo, incluida al menos una por cada rol del sistema."

## Tasks

| ID | Spec | Task | Route | Commit |
|---|---|---|---|---|
| T1 | S9 | Rama `feature/abet-ra1` + documento de seguimiento | inline | `chore(ra1): inicia medición RA1 en rama feature/abet-ra1` |
| T2 | S1, S7 | Instalar Power BI Desktop y construir `.pbix` (4 KPIs, 6 gráficos barra/circular, 2 segmentadores) contra Postgres en la nube | inline | `feat(dashboard): modelo y reporte Power BI con 4 KPIs, 6 graficos y 2 filtros` |
| T3 | S1, S5, S13 | Módulo tablero en Svelte: iframe del reporte publicado, control por rol, variables de entorno | inline | `feat(dashboard): modulo tablero con iframe de Power BI y control por rol` |
| T4 | S2, S4, S5 | API de reportes: ≥3 criterios (uno rango de fechas), ≥3 tablas por JOIN, roles, paginación/límites, validación de entradas | inline | `feat(reportes): endpoints de busqueda con 3+ criterios y joins de 3+ tablas` |
| T5 | S2, S12 | Generación de PDF y Excel con formato corporativo (logo, encabezado, pie, paginación, fecha, usuario) sin IDs internos | inline | `feat(reportes): exportacion a PDF y Excel con formato corporativo sin IDs` |
| T6 | S2, S6 | Envío por correo SMTP configurable solo por variables de entorno | inline | `feat(reportes): envio por correo SMTP con configuracion por entorno` |
| T7 | S2 | Pantalla de búsqueda de reportes en Svelte: criterios, resultados, descarga y envío por correo | inline | `feat(reportes): pantalla de busqueda, descarga y envio por correo` |
| T8 | S3, S13 | App móvil con Capacitor: URL base de API, token, HTTPS/CORS, descarga de archivos | inline | `feat(movil): app movil Capacitor configurada para la API y el token` |
| T9 | S3 | APK release firmado descargable + validación funcional (login, navegación, dashboard, reportes) | inline | `feat(movil): APK release firmado y validacion funcional` |
| T10 | S10, S16 | Pruebas automatizadas + matriz de pruebas (≥5 por módulo, 1 por rol) | inline | `test(ra1): matriz de pruebas y criterios de aceptacion de los tres modulos` |
| T11 | S11 | README y `.env.example` actualizados (sin secretos) | inline | `docs(ra1): README y .env.example de dashboard, reportes y movil` |
| T12 | S14, S15 | Informe técnico (E1), modelos y diagramas (E2), tabla de KPIs | inline | `docs(ra1): informe tecnico, diagramas y tabla de KPIs` |
| T13 | S3, S13 | App móvil contra Render (API `https://apigrowapp.onrender.com`, Express `https://apigrowappexpress.onrender.com`) por HTTPS, sin pedir servidor; CORS del sitio estático | inline | `a58eaaa` |
| T14 | S13 | Token en almacenamiento seguro nativo (Android Keystore) en la app móvil | inline | `a58eaaa` |
| T15 | S13 | Descarga y apertura de PDF/Excel en el dispositivo (Filesystem + abrir con app nativa) | inline | `a58eaaa` |
| T16 | S11, S13 | README y `.env.example` con las URLs de Render y la configuración móvil; APK recompilado | inline | `0cf8df1 + d5b906d (firma release)` |

## Log

- L1 (2026-12-03, verbatim): "ten en cuenta lo que esta en el documento PROPUESTA_RA1 ahi esta todo lo que debes de hacer ademas dque lo debes de desarrollar en base a lo que dice el documento exclusivamente no quiero que agregues nada mas entonces ves haciendolo y me vas diciendo cualquier cos"
- L2 (2026-12-03, verbatim): "C:\Users\duvan\OneDrive\Escritorio\Nueva carpeta puedes entrar en esa carpeta para darte las indicaciones en base a ellas porfavor?"
- L3 (2026-12-03, decisiones humanas): Power BI Desktop se instala en esta máquina y el `.pbix` se construye acá; la publicación en la nube la realiza el equipo con su cuenta Microsoft (requiere su login) y se configura la URL de embed por variable de entorno. El correo se prueba con credenciales SMTP reales provistas por el equipo (variables de entorno, sin credenciales en el repo). El APK: el agente lo valida (emulador disponible) y además genera un APK release firmado, descargable, instalable en un teléfono real sin depuración USB.
- L4 (2026-12-03, pendiente del equipo): credenciales SMTP y autorización explícita para leer valores del `.env` de la raíz (conexión Postgres y SMTP) y, al final, la URL de embed publicada de Power BI.
- L5 (2026-12-03, decisiones): el `.env` queda bajo control de la política de seguridad del asistente: el equipo lee y edita ese archivo y el asistente recibe solo la autorización humana. La plantilla de variables queda en `docs/env.example.plantilla`. Para el SMTP se optó por un buzón de pruebas local (`scripts/smtp_debug.py`) porque el equipo todavía no tenía credenciales SMTP; con credenciales reales solo cambian las variables de entorno.
- L6 (2026-12-03, decisiones): no se publica el reporte en Power BI Service (decisión del equipo). El entregable del módulo 1 es el modelo semántico versionado (`powerbi/`), la tabla de KPIs y la guía de construcción; el `.pbix` se obtiene abriendo el modelo en Power BI Desktop y guardándolo.
- L7 (2026-12-03, evidencia): APK release firmado (1,17 MB) instalado y ejecutado en emulador Android (API 37, 1080x2400); envío de reporte por correo verificado contra el buzón local (asunto, destinatario y dos adjuntos: PDF 15,6 kB y XLSX 15,6 kB); 129 pruebas automatizadas en verde.
- L8 (2026-12-03, límites de las unidades de trabajo): los commits de esta actividad superan el tamaño recomendado de ~400 líneas por unidad (el módulo de reportes, el proyecto Android y la documentación se agruparon por comportamiento). El corte de unidades queda así: `feat(reportes)` (backend + pruebas), `feat(tablero,reportes)` (frontend), `feat(movil)` (Capacitor + APK) y `docs(ra1)` (informe, matriz de pruebas, README y modelo de Power BI). El equipo debe completar la trazabilidad de autoría con commits propios de los dos integrantes.
- L9 (2026-12-03, correcciones): se corrigió un error de sintaxis SQL en el repositorio de reportes (faltaba el espacio antes de `ORDER BY`) y se unificó el conteo de filas en una sola consulta con `COUNT(*) OVER ()` (la medición mostró que el doble viaje a la base dominaba el tiempo de respuesta).
- L10 (2026-12-04, verbatim): "Hago entrega del link del la static publicada en render 
https://apiweb-26r1.onrender.com/login
Ademas de la api de python en render 
https://apigrowapp.onrender.com
Y la api de express 
https://apigrowappexpress.onrender.com ahi estarian ademas de eso implementa que quede bien en el celular y te pregunro que es feature/abet-ra1? ademas para lo de iframe lo hago despues y ya lo demas lo verificamos despues"
- L11 (2026-12-04, evidencia): la API desplegada en Render no expone `/reportes` y su CORS rechaza `https://localhost` (preflight 400): corre código anterior a la rama `feature/abet-ra1`, que no está publicada en GitHub. El iframe de Power BI queda para el equipo.
- L12 (2026-12-04, evidencia y corrección): el APK de ayer salía firmado con el certificado de debug (build.gradle buscaba `keystore.properties` en `android/app`). Corregido en `d5b906d`; el APK nuevo (1,28 MB) verifica `CN=GrowApp Mobile` con apksigner, `androidScheme: https`, 4 plugins nativos y URLs de Render. svelte-check 0 errores, pytest 129 OK. Pendiente: validar en teléfono físico tras publicar la rama en Render.
