@echo off
title Parando Sistema de Contratos
color 0C

echo.
echo ========================================
echo    PARANDO SISTEMA DE CONTRATOS
echo ========================================
echo.

echo 🛑 Parando containers Docker...
docker compose down

echo 🛑 Parando ngrok...
taskkill /f /im ngrok.exe > nul 2>&1

echo.
echo ========================================
echo ✅ SISTEMA PARADO COM SUCESSO!
echo ========================================
echo.
pause