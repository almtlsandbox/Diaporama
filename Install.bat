@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Installation de Diaporama

rem Installe Diaporama pour l'utilisateur courant (aucun droit administrateur requis) :
rem   - installe Python 3 s'il manque (avec votre accord) ;
rem   - copie les fichiers dans %LOCALAPPDATA%\Diaporama ;
rem   - crée les raccourcis Bureau, menu Démarrer et « Envoyer vers ».
rem Les fichiers sont pris à côté de ce script, ou téléchargés depuis GitHub s'ils n'y sont pas.

set "DEST=%LOCALAPPDATA%\Diaporama"
set "SRC=%~dp0"
set "REPO=https://raw.githubusercontent.com/almtlsandbox/Diaporama/main"
set "UNAME=Désinstaller Diaporama"

echo.
echo  Installation de Diaporama
echo  =========================
echo.

rem ---------- 1. Python ----------
call :findpython
if defined PY goto python_ok
echo  Python 3 n'est pas installé sur ce PC.
where winget >nul 2>nul
if errorlevel 1 goto python_manual
choice /c ON /m " Voulez-vous l'installer maintenant"
if errorlevel 2 goto python_manual
echo.
echo  Installation de Python 3, patientez...
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
call :findpython
if defined PY goto python_ok

:python_manual
echo.
echo  Installez « Python 3.12 » depuis le Microsoft Store (la page va s'ouvrir),
echo  puis relancez Install.bat.
start "" "ms-windows-store://pdp/?productid=9NCVDN91XZQP"
echo.
pause
exit /b 1

:python_ok
echo  [OK] Python trouvé.

rem ---------- 2. Fichiers ----------
if not exist "%DEST%" mkdir "%DEST%"
if not exist "%DEST%" (
  echo  [ERREUR] Impossible de créer le dossier %DEST%
  goto fail
)
call :getfile slideshow.py
if errorlevel 1 goto fail
call :getfile Diaporama.bat
if errorlevel 1 goto fail
call :getfile Desinstaller.bat
if errorlevel 1 goto fail
call :getfile diaporama.ico
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath $env:DEST -File | Unblock-File" >nul 2>nul
echo  [OK] Fichiers copiés dans %DEST%

rem ---------- 3. Raccourcis ----------
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w = New-Object -ComObject WScript.Shell; $ico = Join-Path $env:DEST 'diaporama.ico'; function L($dir, $name, $target, $desc) { $s = $w.CreateShortcut((Join-Path $dir ($name + '.lnk'))); $s.TargetPath = (Join-Path $env:DEST $target); $s.WorkingDirectory = $env:DEST; $s.Description = $desc; if (Test-Path $ico) { $s.IconLocation = $ico }; $s.Save() }; $desc = 'Diaporama plein ecran de photos et videos'; L ([Environment]::GetFolderPath('Desktop')) 'Diaporama' 'Diaporama.bat' $desc; L ([Environment]::GetFolderPath('Programs')) 'Diaporama' 'Diaporama.bat' $desc; L ([Environment]::GetFolderPath('SendTo')) 'Diaporama' 'Diaporama.bat' $desc; L ([Environment]::GetFolderPath('Programs')) $env:UNAME 'Desinstaller.bat' 'Desinstaller Diaporama'"
if errorlevel 1 (
  echo  [ATTENTION] Les raccourcis n'ont pas pu être créés.
  echo  Vous pouvez lancer directement %DEST%\Diaporama.bat
) else (
  echo  [OK] Raccourcis créés : Bureau, menu Démarrer, Envoyer vers.
)

echo.
echo  Diaporama est installé. Pour lancer un diaporama :
echo    - double-cliquez sur l'icône Diaporama du Bureau et choisissez un dossier ;
echo    - ou glissez un dossier de photos sur cette icône ;
echo    - ou clic droit sur un dossier, Envoyer vers, Diaporama
echo      (sous Windows 11 : « Afficher plus d'options » d'abord).
echo.
echo  Pour désinstaller : menu Démarrer, %UNAME%.
echo.
pause
exit /b 0

:fail
echo.
echo  L'installation n'a pas abouti.
echo  Téléchargez le projet complet (bouton Code, puis Download ZIP) sur
echo  https://github.com/almtlsandbox/Diaporama, décompressez-le et relancez Install.bat.
echo.
pause
exit /b 1

rem ---------- Sous-programmes ----------

:findpython
rem Cherche un Python 3.8+ : dans le PATH, puis aux emplacements d'installation habituels.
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

:getfile
rem Copie %1 depuis le dossier de ce script, sinon le télécharge depuis GitHub.
set "F=%~1"
if /i "%SRC%"=="%DEST%\" if exist "%DEST%\%F%" exit /b 0
if exist "%SRC%%F%" (
  copy /y "%SRC%%F%" "%DEST%\%F%" >nul
  if not errorlevel 1 exit /b 0
)
echo  Téléchargement de %F%...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri ($env:REPO + '/' + $env:F) -OutFile (Join-Path $env:DEST $env:F); exit 0 } catch { exit 1 }"
if errorlevel 1 (
  echo  [ERREUR] Impossible d'obtenir %F%.
  exit /b 1
)
exit /b 0
