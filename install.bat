@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (echo Python 3.10+ bulunamadi. https://www.python.org/downloads/ adresinden kur ve "Add to PATH" secenegini isaretle. & pause & exit /b 1)
if not exist .venv (
  echo Sanal ortam olusturuluyor...
  %PY% -m venv .venv || (pause & exit /b 1)
)
echo Paketler kuruluyor...
.venv\Scripts\python -m pip install --upgrade pip >nul
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-extra.txt || (pause & exit /b 1)
echo.
.venv\Scripts\python -m jarvis shortcut && (
  echo Kurulum tamam. Masaustundeki Jarvis kisayolunu ya da start.bat dosyasini kullanabilirsin.
) || (
  echo Kurulum tamam ama kisayol olusturulamadi. Jarvis'i start.bat ile acabilirsin.
)
pause
