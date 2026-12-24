@echo off
setlocal DisableDelayedExpansion
title Parry Visualizer for bbport: uninstall
if not exist "%~dp0files\install.py" (
  echo This is still inside the zip. Unpack the whole "Parry Visualizer" folder first, then run Uninstall.cmd from there.
  echo.
  if not defined PT_NOPAUSE pause
  exit /b 1
)
set "BB="
for %%D in ("%~dp0." "%~dp0.." "%~dp0..\..") do if not defined BB if exist "%%~fD\Bloodborne.exe" if exist "%%~fD\run.py" set "BB=%%~fD"
if defined BB goto found

:search
set "FOUND=%TEMP%\parry-trainer-found.txt"
if exist "%FOUND%" del "%FOUND%"
set "ONE="
if defined PT_NOPAUSE if not defined PT_SEARCH goto ask
echo.
echo Looking for bbport on your drives, this can take up to 20 seconds...
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0files\find.ps1" -Out "%FOUND%" <nul
if exist "%FOUND%" for /f "usebackq tokens=1* delims=|" %%N in ("%FOUND%") do if "%%N"=="1" set "ONE=%%O"

:list
if not defined ONE goto ask
echo.
echo Found bbport:
for /f "usebackq tokens=1* delims=|" %%N in ("%FOUND%") do echo   %%N. %%O
echo.
echo Press Enter to use number 1, or type another number and press Enter.
echo Is it a different one? Copy and paste its folder address here, OR drag and drop the folder onto this window. Then press Enter.
goto input

:ask
echo.
echo Where is bbport? It is the folder with Bloodborne.exe and run.py in it.
echo Copy and paste its folder address here, OR drag and drop the folder onto this window. Then press Enter.

:input
echo To stop, close this window.
set "IN="
set /p "IN=> "
if not defined IN if defined ONE set "BB=%ONE%"
if defined BB goto found
if not defined IN if defined PT_NOPAUSE exit /b 1
if not defined IN goto ask
set "IN=%IN:"=%"
if not defined IN goto ask
if defined ONE for /f "usebackq tokens=1* delims=|" %%N in ("%FOUND%") do if "%%N"=="%IN%" set "BB=%%O"
if defined BB goto found
for %%I in ("%IN%") do if /i "%%~nxI"=="Bloodborne.exe" set "IN=%%~dpI"
for %%P in ("%IN%\." "%IN%\bbport-windows" "%IN%\bbport\bbport-windows") do if not defined BB if exist "%%~fP\Bloodborne.exe" if exist "%%~fP\run.py" set "BB=%%~fP"
if defined BB goto found
echo.
echo "%IN%" is not the bbport folder. It has to have Bloodborne.exe and run.py in it.
if defined PT_NOPAUSE exit /b 1
goto list

:found
echo.
echo bbport: "%BB%"
echo Working, this takes a few seconds...
set "LOG=%TEMP%\parry-trainer-uninstall.txt"
if exist "%LOG%" del "%LOG%"
start "" /wait "%BB%\Bloodborne.exe" --script "%~dp0files\install.py" uninstall "%BB%" "%LOG%"
echo.
if exist "%LOG%" (chcp 65001 >nul & type "%LOG%") else echo NOT DONE: Bloodborne.exe did not answer. Is an antivirus blocking it?
echo.
if not defined PT_NOPAUSE pause
