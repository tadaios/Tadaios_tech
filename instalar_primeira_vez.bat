@echo off
title INSTALANDO SISTEMA DE CONTRATOS - PRIMEIRA VEZ
color 0E

echo.
echo ========================================
echo    INSTALANDO SISTEMA DE CONTRATOS
echo    PRIMEIRA EXECUCAO - PODE DEMORAR
echo ========================================
echo.

:: Navegar para a pasta do projeto
cd /d C:\Users\PICHAU\Desktop\sistema-contratos-eleitorais

:: Verificar Docker
echo [1/4] Verificando Docker...
docker --version > nul 2>&1
if errorlevel 1 (
    echo ❌ Docker nao encontrado!
    echo    Instale o Docker Desktop primeiro.
    pause
    exit /b 1
)
echo ✅ Docker OK

:: Criar arquivo .env se não existir
echo [2/4] Configurando ambiente...
if not exist .env (
    copy nul .env
    echo DB_NAME=contratos_eleitorais >> .env
    echo DB_USER=admin >> .env
    echo DB_PASSWORD=123456 >> .env
    echo SECRET_KEY=98fd64592508376cfbd8e17f4c850fd1f96915bd893b2fe1f78e4e9f6165a78a >> .env
    echo ADMIN_USER=admin >> .env
    echo ADMIN_PASSWORD=admin123 >> .env
    echo BASE_URL=https://unencroached-despina-semitropically.ngrok-free.dev >> .env
    echo APP_NAME=Sistema de Contratos Eleitorais >> .env
    echo APP_VERSION=2.0.0 >> .env
    echo telegram_bot_token= >> .env
)

:: Baixar e subir containers
echo [3/4] Baixando e iniciando containers (pode demorar 5-10 min)...
docker-compose up -d --build

:: Aguardar
echo [4/4] Aguardando sistema iniciar...
timeout /t 15 /nobreak > nul

echo.
echo ========================================
echo ✅ INSTALACAO CONCLUIDA!
echo ========================================
echo.
echo 🌐 Acesse: https://unencroached-despina-semitropically.ngrok-free.dev
echo 📝 Login: admin / admin123
echo.
echo 💡 Para criar o primeiro administrador:
echo    python scripts/create_admin.py
echo.
echo 💡 Para criar um candidato:
echo    python scripts/generate_links.py
echo.

pause