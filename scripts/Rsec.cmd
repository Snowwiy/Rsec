@echo off
powershell.exe -NoProfile -File "%~dp0workstation.ps1" review -Knowledge %*
exit /b %ERRORLEVEL%
