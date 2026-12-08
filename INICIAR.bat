@echo off
setlocal
title GrowApp - Iniciar
cd /d "%~dp0"

echo ============================================================
echo   GrowApp - instala lo que falte y enciende todo
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] No se encontro Python. Instala Python 3.12 o superior desde
  echo         https://www.python.org/downloads/  marcando "Add python.exe to PATH".
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] No se encontro Node.js. Instala la version LTS desde https://nodejs.org
  pause
  exit /b 1
)

rem ---------- API principal (Python) ----------
if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Creando el entorno de Python e instalando dependencias...
  python -m venv .venv || goto :error
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
) else (
  echo [1/3] Entorno de Python listo.
)

rem ---------- API auxiliar (Express) ----------
if not exist "express-api\node_modules" (
  echo [2/3] Instalando dependencias de la API Express...
  pushd express-api
  call npm install || (popd & goto :error)
  popd
) else (
  echo [2/3] API Express lista.
)

rem ---------- Frontend ----------
if not exist "frontend\node_modules" (
  echo [3/3] Instalando dependencias de la pagina web...
  pushd frontend
  call npm install || (popd & goto :error)
  popd
) else (
  echo [3/3] Pagina web lista.
)

echo.
echo Encendiendo las 3 piezas (se abren 3 ventanas; NO las cierres)...
start "GrowApp - API principal (8000)" cmd /k ".venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000"
start "GrowApp - API Express (3000)" cmd /k "cd /d express-api && npm start"
start "GrowApp - Pagina web (5173)" cmd /k "cd /d frontend && npm run dev"

echo Esperando a que arranquen...
timeout /t 12 /nobreak >nul
start "" http://localhost:5173

echo.
echo ============================================================
echo   Listo. Pagina: http://localhost:5173
echo   Usuario: admin      Contrasena: Admin123*
echo.
echo   ESP32: Actuadores - Panel de control (ESP32).
echo   Si sale "desconectado", lee LEEME_PRIMERO.txt (parte B).
echo ============================================================
pause
exit /b 0

:error
echo.
echo [ERROR] Algo fallo en la instalacion. Revisa el mensaje de arriba.
pause
exit /b 1
