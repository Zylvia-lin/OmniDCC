@echo off
setlocal
chcp 65001 >nul
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Install-OmniDCC.ps1" %*
set "OMNIDCC_INSTALL_EXIT=%ERRORLEVEL%"
if not "%OMNIDCC_INSTALL_EXIT%"=="0" echo Installation failed. Please read the error above.
echo.
pause
exit /b %OMNIDCC_INSTALL_EXIT%
