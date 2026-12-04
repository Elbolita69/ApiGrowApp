# GrowApp — Instrucciones para correr el proyecto en otra PC

Guía paso a paso para dejar el proyecto funcionando en una PC nueva (Windows).
Son **tres piezas** que corren a la vez, cada una en su propia terminal:

| Pieza | Carpeta | Puerto | Qué es |
|---|---|---|---|
| API principal | raíz (`.`) | 8000 | FastAPI + PostgreSQL |
| API auxiliar | `express-api/` | 3000 | Express + MySQL (módulos externos) |
| Frontend | `frontend/` | 5173 | SvelteKit (la página web) |

El navegador siempre se abre en el **frontend** (`http://localhost:5173`). El frontend
habla con las dos APIs por un proxy interno, así que hay que tener las tres prendidas.

---

## 0. Requisitos (instalar una sola vez)

| Programa | Versión | Dónde |
|---|---|---|
| Python | 3.12 o superior | https://www.python.org/downloads/ — al instalar, marcá **"Add python.exe to PATH"** |
| Node.js | 20 o superior | https://nodejs.org (versión LTS) |

Para comprobar que quedaron bien, abrí **PowerShell** y escribí:

```powershell
python --version
node --version
```

Las dos tienen que responder con un número de versión.

> **Nota:** las bases de datos ya están en la nube (PostgreSQL en Neon y MySQL en Aiven).
> Con los archivos `.env` que vienen en el proyecto, NO hace falta instalar ninguna base
> de datos: el proyecto se conecta solo. Si querés usar bases locales, mirá la sección 6.

---

## 1. Abrir el proyecto

Descomprimí el RAR donde quieras y abrí **PowerShell** dentro de la carpeta `ApiGrowApp-main`.
Un atajo: abrí la carpeta en el Explorador, escribí `powershell` en la barra de direcciones y Enter.

También podés abrirla en VS Code:

```powershell
code .
```

En VS Code, cada terminal nueva se abre con **Terminal → New Terminal** (o `Ctrl+Ñ`).

---

## 2. Preparar la API principal (FastAPI)

En la **raíz** del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si PowerShell bloquea la activación con un error de "ejecución de scripts deshabilitada",
corré esto una vez y volvé a intentar:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## 3. Instalar las dependencias de las otras dos piezas

El RAR trae `node_modules` compilado en otra máquina; **hay que reinstalarlo** en la PC nueva.

Frontend:

```powershell
cd frontend
npm install
cd ..
```

API auxiliar Express:

```powershell
cd express-api
npm install
cd ..
```

---

## 4. Revisar las variables de entorno (`.env`)

El proyecto ya trae sus tres archivos `.env` apuntando a las bases en la nube:

- `.env` (raíz) → PostgreSQL en Neon
- `express-api\.env` → MySQL en Aiven
- `frontend\.env` → destinos del proxy

Si por lo que sea faltara alguno, se crea copiando la plantilla:

```powershell
copy .env.example .env
copy express-api\.env.example express-api\.env
copy frontend\.env.example frontend\.env
```

...y después se editan con las credenciales correctas.

---

## 5. Levantar las tres piezas

Abrí **tres terminales de PowerShell** en la carpeta del proyecto, una por pieza.

**Terminal 1 — API principal:**

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Comprobá que anda: abrí http://localhost:8000/health (debe decir `healthy`) y
http://localhost:8000/docs (la documentación interactiva).

**Terminal 2 — API auxiliar Express:**

```powershell
cd express-api
npm start
```

Comprobá: http://localhost:3000/health debe responder.

**Terminal 3 — Frontend:**

```powershell
cd frontend
npm run dev
```

Abrí la página en **http://localhost:5173**.

### Entrar

Usuario **`admin`**, contraseña **`Admin123*`** (con A mayúscula y el asterisco al final).
Con ese usuario ves los 16 módulos. En el `README.md` están los otros roles de prueba.

---

## 6. (Opcional) Usar bases de datos locales en vez de la nube

Solo si no querés depender de Neon/Aiven. Necesitás instalar PostgreSQL y MySQL en la PC.

1. **PostgreSQL:** creá una base y cargale el archivo `schema.sql` (trae las 16 tablas y
   los datos de prueba). Después editá el `.env` de la raíz con tus datos locales y poné
   `DB_SSL=false`.
2. **MySQL:** con el `express-api\.env` apuntando a tu MySQL local, cargá el esquema con:

   ```powershell
   cd express-api
   npm run db:init
   ```

---

## 7. Si algo falla

| Problema | Solución |
|---|---|
| `python` no se reconoce | No marcaste "Add to PATH" al instalar. Reinstalá Python marcándolo, o reiniciá la PC. |
| El puerto 8000 / 3000 / 5173 está ocupado | Cerrá la otra app que lo usa, o cambiá el puerto (`--port 8010` en uvicorn). |
| `npm run dev` falla con un error de `@rolldown` o un binario nativo | Borrá `frontend\node_modules` y corré `npm install` de nuevo. |
| La página carga pero dice "No se pudo conectar con el servidor" | Faltó prender la API (Terminal 1) o la Express (Terminal 2). Las tres tienen que estar corriendo. |
| Login dice "Credenciales incorrectas" | La base no tiene cargado el `schema.sql`, o el `.env` apunta a otra base. |
| Activar el `.venv` da error de permisos | Corré el `Set-ExecutionPolicy` de la sección 2. |

---

## Resumen rápido (cuando ya instalaste todo)

Tres terminales, una por línea:

```powershell
# 1
.\.venv\Scripts\python.exe -m uvicorn main:app --port 8000 --reload
# 2
cd express-api ; npm start
# 3
cd frontend ; npm run dev
```

Y abrís http://localhost:5173.
