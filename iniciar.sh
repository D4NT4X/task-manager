#!/usr/bin/env bash
# Task Manager - inicia o servidor e o bot do Telegram (Linux/Mac).
# Sobe aberto para a rede local (celular no mesmo Wi-Fi), protegido
# pelo token do arquivo .env. Gere o token antes com:
#   python -m taskmanager gerar-token
# O bot do Telegram (lembretes e comandos) sobe junto, se estiver
# configurado no .env, e para junto quando este script para (Ctrl+C).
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
echo

BOT_PID=""
if python -m taskmanager bot --verificar-config >/dev/null 2>&1; then
    echo "Subindo o bot do Telegram junto..."
    python -m taskmanager bot &
    BOT_PID=$!
else
    echo "Bot do Telegram não configurado no .env: subindo só o servidor,"
    echo "sem lembretes. Veja a seção do bot no README para configurar."
fi

# Ao parar (Ctrl+C ou fechar), o bot para junto: nada fica rodando escondido.
parar_bot() {
    if [ -n "$BOT_PID" ]; then
        kill "$BOT_PID" 2>/dev/null || true
    fi
}
trap parar_bot EXIT INT TERM

echo "Para parar o servidor (e o bot), pressione Ctrl+C."
echo

python -m uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
