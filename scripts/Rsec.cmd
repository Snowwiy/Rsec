@echo off
setlocal
set "RSEC_POWERSHELL="
for /f "delims=" %%P in ('where.exe $PATH:pwsh.exe 2^>nul') do if not defined RSEC_POWERSHELL set "RSEC_POWERSHELL=%%P"
if not defined RSEC_POWERSHELL if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "RSEC_POWERSHELL=%ProgramFiles%\PowerShell\7\pwsh.exe"
if not defined RSEC_POWERSHELL set "RSEC_POWERSHELL=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
"%RSEC_POWERSHELL%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0workstation.ps1" review -Knowledge %*
endlocal & exit /b %ERRORLEVEL%
