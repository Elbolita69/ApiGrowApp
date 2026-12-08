@echo off
title GrowApp - Abrir firewall para el ESP32
rem Permite que el ESP32 (en la misma red WiFi) llegue a la API de esta PC:
rem   TCP 8000  -> API principal
rem   UDP 42420 -> descubrimiento automatico (el ESP32 busca la PC)
rem Hay que ejecutarlo como administrador (clic derecho - Ejecutar como administrador).

net session >nul 2>nul
if errorlevel 1 (
  echo Este archivo necesita permisos de administrador.
  echo Haz clic derecho sobre ABRIR_FIREWALL.bat y elige "Ejecutar como administrador".
  pause
  exit /b 1
)

netsh advfirewall firewall delete rule name="GrowApp API (TCP 8000)" >nul 2>nul
netsh advfirewall firewall delete rule name="GrowApp descubrimiento ESP32 (UDP 42420)" >nul 2>nul
netsh advfirewall firewall add rule name="GrowApp API (TCP 8000)" dir=in action=allow protocol=TCP localport=8000 profile=any
netsh advfirewall firewall add rule name="GrowApp descubrimiento ESP32 (UDP 42420)" dir=in action=allow protocol=UDP localport=42420 profile=any

echo.
echo Listo: el firewall ya permite al ESP32 conectarse a esta PC.
pause
