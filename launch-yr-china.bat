@echo off
chcp 65001 >nul
set "VERADIR=%~dp0.."
start "" "%VERADIR%\vera20k.exe" --mod "yr-china"
