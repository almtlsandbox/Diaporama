@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Désinstallation de Diaporama

set "DEST=%LOCALAPPDATA%\Diaporama"
set "UNAME=Désinstaller Diaporama"

echo.
choice /c ON /m " Désinstaller Diaporama de ce PC"
if errorlevel 2 exit /b 0

powershell -NoProfile -ExecutionPolicy Bypass -Command "foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('SendTo'))) { foreach ($n in @('Diaporama', $env:UNAME)) { Remove-Item -LiteralPath (Join-Path $d ($n + '.lnk')) -ErrorAction SilentlyContinue } }"
echo  [OK] Raccourcis supprimés.

rem Python n'est pas désinstallé : il peut servir à d'autres programmes.
if /i "%~dp0"=="%DEST%\" goto selfdelete
rd /s /q "%DEST%" 2>nul
echo  [OK] Diaporama est désinstallé.
echo.
pause
exit /b 0

:selfdelete
echo  [OK] Diaporama est désinstallé.
echo.
pause
cd /d "%TEMP%"
(goto) 2>nul & rd /s /q "%DEST%"
