@echo off
title Sistema de Contratos Eleitorais
color 0A

echo.
echo ========================================
echo    SISTEMA DE CONTRATOS ELEITORAIS
echo ========================================
echo.

:: Navegar para a pasta do projeto
cd /d C:\Users\PICHAU\Desktop\sistema-contratos-eleitorais

:: Fechar ngrok antigo se estiver rodando
echo 🔄 Fechando ngrok anterior...
taskkill /f /im ngrok.exe > nul 2>&1
timeout /t 2 /nobreak > nul

:: CAMINHO COMPLETO do ngrok (AJUSTE SE NECESSÁRIO)
set NGROK_PATH=C:\Users\PICHAU\Desktop\ngrok\ngrok.exe

:: Verificar se o ngrok existe
if not exist "%NGROK_PATH%" (
    echo ❌ Ngrok nao encontrado em: %NGROK_PATH%
    echo    Por favor, verifique o caminho do ngrok
    pause
    exit /b 1
)

echo 🔄 Abrindo ngrok do caminho: %NGROK_PATH%
start "NGROK" cmd /k "cd /d C:\Users\PICHAU\Desktop\ngrok && ngrok http 80 --domain=unencroached-despina-semitropically.ngrok-free.dev"

echo.
echo ⚠️  Aguardando ngrok conectar...
echo    Observe a janela PRETA que abriu
echo    Aguardando 30 segundos para o ngrok estabilizar...
echo.
timeout /t 30 /nobreak > nul

:: Atualizar o .env com a URL do ngrok
echo 🔄 Configurando URL no sistema...
powershell -Command "(Get-Content .env) -replace '^BASE_URL=.*', 'BASE_URL=https://unencroached-despina-semitropically.ngrok-free.dev' | Set-Content .env"

echo 🐳 Iniciando Docker...
docker compose up -d

echo ⏳ Aguardando sistema iniciar...
timeout /t 15 /nobreak > nul

:: Reiniciar backend para pegar a nova URL
echo 🔄 Ajustando configuracoes finais...
docker compose restart backend
timeout /t 5 /nobreak > nul

echo.
echo ========================================
echo ✅ SISTEMA INICIADO!
echo ========================================
echo.
echo 🌐 https://unencroached-despina-semitropically.ngrok-free.dev/login
echo 📊 Dashboard: https://unencroached-despina-semitropically.ngrok-free.dev/api/dashboard/
echo 📚 API Docs: https://unencroached-despina-semitropically.ngrok-free.dev/docs
echo.
echo ⚠️  Mantenha a janela PRETA do ngrok ABERTA!
echo.

:: Abrir navegador
start https://unencroached-despina-semitropically.ngrok-free.dev/login

pause