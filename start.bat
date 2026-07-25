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

:: Verificar se o Docker está rodando
echo [1/5] Verificando Docker...
docker ps > nul 2>&1
if errorlevel 1 (
    echo    ❌ Docker nao esta rodando!
    echo    Inicie o Docker Desktop e tente novamente.
    pause
    exit /b 1
)
echo    ✅ Docker OK

:: Fechar ngrok antigo
echo [2/5] Fechando ngrok anterior...
taskkill /f /im ngrok.exe > nul 2>&1
timeout /t 2 /nobreak > nul

:: Verificar se ngrok existe
set NGROK_PATH=C:\Users\PICHAU\Desktop\ngrok\ngrok.exe
if not exist "%NGROK_PATH%" (
    echo    ❌ Ngrok nao encontrado em: %NGROK_PATH%
    pause
    exit /b 1
)

:: Iniciar ngrok
echo [3/5] Iniciando ngrok...
start "NGROK" cmd /k "cd /d C:\Users\PICHAU\Desktop\ngrok && ngrok http 80 --domain=unencroached-despina-semitropically.ngrok-free.dev"

echo    Aguardando ngrok conectar (30 segundos)...
timeout /t 30 /nobreak > nul

:: Atualizar .env com a URL correta
echo [4/5] Configurando URL no sistema...
powershell -Command "(Get-Content .env) -replace '^BASE_URL=.*', 'BASE_URL=https://unencroached-despina-semitropically.ngrok-free.dev' | Set-Content .env"
echo    ✅ URL configurada

:: Subir containers
echo [5/5] Iniciando containers Docker...
docker compose up -d

echo    Aguardando sistema iniciar...
timeout /t 10 /nobreak > nul

:: Verificar se o backend está respondendo
echo Verificando backend...
curl -s http://localhost:8000/health > nul 2>&1
if errorlevel 1 (
    echo    ⚠️ Backend ainda nao respondeu, mas pode estar iniciando...
) else (
    echo    ✅ Backend OK
)

echo.
echo ========================================
echo ✅ SISTEMA INICIADO COM SUCESSO!
echo ========================================
echo.
echo 🌐 URL PRINCIPAL: https://unencroached-despina-semitropically.ngrok-free.dev
echo 🔗 LOGIN: https://unencroached-despina-semitropically.ngrok-free.dev/auth/login
echo 📊 DASHBOARD: https://unencroached-despina-semitropically.ngrok-free.dev/api/dashboard/
echo 📚 API DOCS: https://unencroached-despina-semitropically.ngrok-free.dev/docs
echo.
echo ⚠️  MANTENHA A JANELA PRETA DO NGROK ABERTA!
echo ⚠️  NAO FECHE ESTA JANELA!
echo.

:: Abrir navegador na página de login correta
start https://unencroached-despina-semitropically.ngrok-free.dev/auth/login

echo.
echo 💡 Para PARAR o sistema, pressione Ctrl+C ou feche esta janela.
echo.

pause