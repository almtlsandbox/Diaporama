@echo off
setlocal EnableExtensions
rem Double-cliquez pour choisir un dossier, ou glissez un dossier sur ce fichier.
call :findpython
if not defined PY goto nopython
"%PY%" "%~dp0slideshow.py" %*
if errorlevel 1 pause
exit /b

:nopython
echo Python 3 n est pas installe sur ce PC.
echo Lancez Install.bat, ou installez "Python 3" depuis le Microsoft Store.
pause
exit /b 1

:findpython
set "PY="
for %%C in (py python python3) do (
  if not defined PY (
    %%C -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul && set "PY=%%C"
  )
)
if defined PY exit /b 0
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
  if exist "%%D\python.exe" set "PY=%%D\python.exe"
)
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
exit /b 0
