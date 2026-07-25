@echo off
title Reiniciando Sistema de Contratos
color 0E

echo.
echo ========================================
echo    REINICIANDO SISTEMA
echo ========================================
echo.

call stop_contratos.bat
timeout /t 3 /nobreak > nul
call start_contratos.bat