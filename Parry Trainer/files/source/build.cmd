@echo off
rem Builds ..\parry_trainer\parry_trainer.addon64 (put the ReShade 6.8 add-on headers, the folder "include" of github.com/crosire/reshade, beside this file) with MSVC x64.
call "vcvars64.bat"
cd /d "%~dp0"
cl /nologo /LD /O2 /EHsc /std:c++17 /MT /W3 /Brepro /Iinclude parry_trainer.cpp /Fe:parry_trainer.addon64 /link /NOIMPLIB /NOEXP /Brepro /PDBALTPATH:none || exit /b 1
copy /y parry_trainer.addon64 ..\parry_trainer\ >nul
