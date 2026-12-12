@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno virtual...
  python -m venv .venv
  if errorlevel 1 goto :error
  echo Instalando dependencias...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto :error
)

if not exist "db.sqlite3" (
  echo Preparando base de datos y datos de demostracion...
  ".venv\Scripts\python.exe" manage.py migrate --noinput
  ".venv\Scripts\python.exe" manage.py seed_demo
  if errorlevel 1 goto :error
)

echo.
echo  AireVigia se abrira en http://127.0.0.1:8000
echo  Usuario demo: admin / admin123
echo  Cierra esta ventana para detener el servidor.
echo.

start "" /b powershell -NoProfile -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:8000'"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
goto :eof

:error
echo.
echo Ocurrio un error al preparar el entorno.
pause
exit /b 1
