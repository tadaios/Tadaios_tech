@echo off
echo ========================================
echo   VERIFICANDO CONFIGURACAO DA URL
echo ========================================
echo.

for /f "tokens=2 delims==" %%a in ('findstr "BASE_URL" .env') do set CURRENT_URL=%%a

echo URL atual configurada: %CURRENT_URL%
echo.

echo Testando conexao com backend local...
curl -s http://localhost:8000/health > nul 2>&1
if errorlevel 1 (
    echo   ❌ Backend local NAO esta respondendo
) else (
    echo   ✅ Backend local OK
)

echo.
echo Testando conexao com URL publica...
curl -s %CURRENT_URL%/health > nul 2>&1
if errorlevel 1 (
    echo   ❌ URL publica NAO esta respondendo
    echo   Certifique-se que o ngrok esta rodando
) else (
    echo   ✅ URL publica OK
)

echo.
pause