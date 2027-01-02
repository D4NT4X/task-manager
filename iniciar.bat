@echo off
rem Task Manager - inicia o servidor e o bot do Telegram (Windows).
rem Sobe aberto para a rede local (celular no mesmo Wi-Fi), protegido
rem pelo token do arquivo .env. Gere o token antes com:
rem   python -m taskmanager gerar-token
rem O bot do Telegram (lembretes e comandos) sobe numa janela propria,
rem visivel, se estiver configurado no .env. Para parar tudo, feche
rem esta janela e a janela do bot.
cd /d "%~dp0"

if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)

rem Descobre o IP deste computador na rede local para montar o link
rem do celular ja pronto, sem exemplo ficticio.
set "IP_LOCAL="
for /f %%i in ('python -c "import socket; s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); print(s.getsockname()[0])" 2^>nul') do set "IP_LOCAL=%%i"

echo Iniciando o Task Manager...
echo   Neste computador: http://127.0.0.1:8000
if defined IP_LOCAL (
    echo   No celular ^(mesmo Wi-Fi^): http://%IP_LOCAL%:8000
) else (
    echo   No celular ^(mesmo Wi-Fi^), use o Endereco IPv4 abaixo:
    ipconfig | findstr /C:"IPv4"
)
echo.

rem Bot do Telegram: so sobe se TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID
rem estiverem no .env. Sem configuracao, avisa e segue so com o servidor.
python -m taskmanager bot --verificar-config >nul 2>&1
if errorlevel 1 (
    echo Bot do Telegram nao configurado no .env: subindo so o servidor,
    echo sem lembretes. Veja a secao do bot no README para configurar.
) else (
    echo Subindo o bot do Telegram numa janela separada...
    start "Task Manager - Bot Telegram" cmd /k python -m taskmanager bot
)
echo.
echo Para parar o servidor, feche esta janela ou pressione Ctrl+C.
echo Se o bot subiu, feche tambem a janela dele para parar os lembretes.
echo.

python -m uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
if errorlevel 1 (
    echo.
    echo Algo deu errado ao iniciar. Confira se as dependencias foram
    echo instaladas: pip install -r requirements.txt
    pause
)
