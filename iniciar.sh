#!/usr/bin/env bash
# Task Manager - inicia o servidor (Linux/Mac).
# Sobe aberto para a rede local (celular no mesmo Wi-Fi), protegido
# pelo token do arquivo .env. Gere o token antes com:
#   python -m taskmanager gerar-token
set -e
cd "$(dirname "$0")"

if [ -f ".venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    . ".venv/bin/activate"
fi

echo "Iniciando o Task Manager..."
echo "  Neste computador: http://127.0.0.1:8000"
IP_LOCAL="$(hostname -I 2>/dev/null | awk '{print $1}')"
if [ -z "$IP_LOCAL" ]; then
    # macOS nao tem hostname -I; tenta o IP da interface principal.
    IP_LOCAL="$(ipconfig getifaddr en0 2>/dev/null || true)"
fi
if [ -n "$IP_LOCAL" ]; then
    echo "  No celular (mesmo Wi-Fi): http://$IP_LOCAL:8000"
fi
echo "Para parar o servidor, pressione Ctrl+C."
echo

exec python -m uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
