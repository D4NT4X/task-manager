@echo off
rem Task Manager - inicia o servidor com dois cliques (Windows).
rem Sobe aberto para a rede local (celular no mesmo Wi-Fi), protegido
rem pelo token do arquivo .env. Gere o token antes com:
rem   python -m taskmanager gerar-token
cd /d "%~dp0"

if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)

echo Iniciando o Task Manager...
echo   Neste computador: http://127.0.0.1:8000
echo   No celular (mesmo Wi-Fi), use o Endereco IPv4 abaixo:
ipconfig | findstr /C:"IPv4"
echo   Exemplo: http://192.168.0.10:8000
echo.
echo Para parar o servidor, feche esta janela ou pressione Ctrl+C.
echo.

python -m uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
if errorlevel 1 (
    echo.
    echo Algo deu errado ao iniciar. Confira se as dependencias foram
    echo instaladas: pip install -r requirements.txt
    pause
)
