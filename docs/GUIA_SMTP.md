# Guía paso a paso: configurar el envío de reportes por correo (SMTP)

Esta guía es para alguien que nunca configuró un correo saliente desde una
aplicación. La idea es simple: tu programa **no** envía el correo directamente a
internet; usa un **servicio de correo** (Gmail, Brevo, etc.) que ya tienes, con
un usuario y una contraseña.

---

## 1. Qué es SMTP en 30 segundos

- Tu código genera el PDF y el Excel y se los pasa a un servicio de correo.
- Ese servicio se llama **SMTP** (Simple Mail Transfer Protocol).
- Para usarlo necesitás 4 datos: **servidor** (host), **puerto**, **usuario** y
  **contraseña**.
- Esos 4 datos van en variables de entorno, **nunca** en el código ni en Git.

| Dato | Ejemplo (Gmail) | Para qué sirve |
|---|---|---|
| `SMTP_HOST` | `smtp.gmail.com` | La dirección del servicio de correo |
| `SMTP_PORT` | `587` | El "puerto" de la conexión (587 = STARTTLS) |
| `SMTP_USER` | `tu.correo@gmail.com` | Tu usuario del servicio |
| `SMTP_PASSWORD` | contraseña de aplicación | La clave que permite enviar |
| `MAIL_FROM` | `tu.correo@gmail.com` | De quién aparece el correo |

---

## Opción A — Gmail (el que probablemente ya tenés)

Gmail no acepta tu contraseña normal para enviar correos desde programas. Por
eso existe la **contraseña de aplicación** (una clave de 16 letras que genera
Google solo para este uso).

### Paso 1: activar la verificación en dos pasos

1. Entrá a <https://myaccount.google.com/security> con tu cuenta de Gmail.
2. En "Verificación en dos pasos" activá el interruptor y seguí las
   instrucciones (te pide un número de teléfono o una app de códigos).
3. Listo: ya podés crear contraseñas de aplicación.

### Paso 2: crear la contraseña de aplicación

1. En la misma página, bajá hasta **"Contraseñas de aplicación"**.
2. Ponele un nombre (por ejemplo `GrowApp`) y pulsá **Crear**.
3. Google te muestra una clave de 16 caracteres, tipo
   `abcd efgh ijkl mnop`. **Copiala**: no se vuelve a mostrar.
4. Esa es tu `SMTP_PASSWORD`.

### Paso 3: cargar los datos en el proyecto

Abrí el archivo de variables de entorno de la raíz del proyecto
(`.env`) con un editor de texto (Block de notas está bien) y poné:

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=tu.correo@gmail.com
SMTP_PASSWORD=abcd efgh ijkl mnop
SMTP_SECURE=false
MAIL_FROM=tu.correo@gmail.com
MAIL_FROM_NAME=GrowApp
```

> `SMTP_SECURE=false` porque usamos el puerto 587 con STARTTLS (cifrado). Si en
> algún momento usás el puerto 465, ahí va `SMTP_SECURE=true`.

### Paso 4: reiniciar la API

Las variables se leen al arrancar el proceso. Cerrá la terminal donde corre la
API y volvé a levantarla:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --port 8000
```

### Paso 5: probar

Desde la app web: entrá a **Reportes**, aplicá los criterios, completá el
destinatario y pulsá **Enviar**. Te tiene que llegar el correo con el PDF y el
Excel adjuntos.

---

## Opción B — Brevo (recomendada si no querés activar 2 pasos)

Brevo (antes Sendinblue) es un servicio de envío para transactional, con
**300 correos por día gratis** y sin necesidad de verificación en dos pasos.

1. Creá una cuenta en <https://www.brevo.com> (email y contraseña).
2. Entrá al panel y buscá **Transaccional → SMTP & API**.
3. Generá una **clave SMTP nueva** (te la muestra una sola vez).
4. Copiá estos datos:

   ```
   SMTP_HOST=smtp-relay.brevo.com
   SMTP_PORT=587
   SMTP_USER=tu.correo@gmail.com
   SMTP_PASSWORD=la_clave_smtp_que_te_mostraron
   SMTP_SECURE=false
   MAIL_FROM=tu.correo@gmail.com
   MAIL_FROM_NAME=GrowApp
   ```

   En Brevo, el `SMTP_USER` es **tu correo emisor** y la contraseña es la
   clave SMTP generada (no tu contraseña de Brevo). El emisor también tiene
   que estar verificado en Brevo ("Remitentes").
5. Reiniciá la API y probá como en el paso 5 de la opción A.

---

## Opción C — Buzón de pruebas local (ya instalado, sin cuentas)

Si todavía no tenés nada listo, el proyecto trae un buzón SMTP local que
captura los correos en archivos:

```powershell
.\.venv\Scripts\python.exe scripts\smtp_debug.py
```

Con la API configurada así:

```
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_USER=demo
SMTP_PASSWORD=demo
SMTP_SECURE=false
SMTP_STARTTLS=false
MAIL_FROM=demo@growapp.local
```

los correos quedan guardados en `odd/informe/correos/` con el asunto, el
destinatario y el detalle de los adjuntos. Es lo que se usó para la evidencia de
la entrega: sirve para **demostrar que el flujo funciona**, aunque el correo no
sale de la máquina.

---

## Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `503 - El servicio de correo no esta configurado` | Faltan `SMTP_HOST`, `SMTP_USER` o `SMTP_PASSWORD` | Revisá el `.env` y **reiniciá la API** (no alcanza con recargar el navegador) |
| `535 / Authentication failed` | Contraseña normal de Gmail en vez de contraseña de aplicación | Generá una contraseña de aplicación (opción A, paso 2) |
| `535` con Brevo | Se usó la contraseña de la cuenta en vez de la clave SMTP | Usá la clave SMTP generada en el panel |
| `Connection refused` | Host o puerto equivocados | Gmail: `smtp.gmail.com:587`. Brevo: `smtp-relay.brevo.com:587` |
| `SMTPRecipientsRefused` | Destinatario inválido o bloqueado | Verificá la dirección del destinatario |
| El correo sale pero sin adjuntos | Se pidió un formato que no se generó | En la pantalla de Reportes, el botón **Enviar** adjunta PDF y Excel |

---

## Cómo verificar que quedó bien

1. `.\.venv\Scripts\python.exe -m pytest tests\ -q` → todo en verde.
2. Enviar un reporte desde la app.
3. En Gmail (o Brevo) revisar la bandeja de entrada **y** la de spam: los
   correos automáticos a veces caen en spam la primera vez.
