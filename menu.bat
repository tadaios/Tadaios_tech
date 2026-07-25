@echo off
title Sistema de Contratos Eleitorais - Menu Principal
color 0F

:MENU
cls
echo ========================================
echo   SISTEMA DE CONTRATOS ELEITORAIS
echo ========================================
echo.
echo   [1] Iniciar sistema (local)
echo   [2] Iniciar sistema completo (com ngrok)
echo   [3] Parar sistema
echo   [4] Reiniciar sistema
echo   [5] Ver status dos serviços
echo   [6] Abrir painel ngrok
echo   [7] Gerar novo candidato/link
echo   [8] Sair
echo.
set /p opcao="Escolha uma opcao: "

if "%opcao%"=="1" goto INICIAR_LOCAL
if "%opcao%"=="2" goto INICIAR_COMPLETO
if "%opcao%"=="3" goto PARAR
if "%opcao%"=="4" goto REINICIAR
if "%opcao%"=="5" goto STATUS
if "%opcao%"=="6" goto NGROK_PAINEL
if "%opcao%"=="7" goto GERAR_LINK
if "%opcao%"=="8" exit
goto MENU

:INICIAR_LOCAL
call start.bat
goto MENU

:INICIAR_COMPLETO
call start_completo.bat
goto MENU

:PARAR
call stop.bat
goto MENU

:REINICIAR
call restart.bat
goto MENU

:STATUS
cls
echo Status dos servicos:
echo -------------------
docker-compose ps
echo.
echo Ngrok:
tasklist | find "ngrok.exe" > nul && echo   Rodando || echo   Parado
echo.
pause
goto MENU

:NGROK_PAINEL
start http://localhost:4040
goto MENU

:GERAR_LINK
cls
echo ========================================
echo   GERAR LINK PARA CANDIDATO
echo ========================================
echo.
set /p candidato_id="ID do candidato (ou 0 para criar novo): "
if "%candidato_id%"=="0" goto CRIAR_CANDIDATO
echo.
echo Gerando link...
curl -s "http://localhost:8000/api/candidatos/%candidato_id%/link"
echo.
echo.
pause
goto MENU

:CRIAR_CANDIDATO
python scripts/create_candidato.py
pause
goto MENU