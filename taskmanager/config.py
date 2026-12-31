from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / 'dados'
DATA_DIR.mkdir(parents=True, exist_ok=True)

# JSON da versão anterior: continua apontado aqui apenas para a migração
# automática para o SQLite na primeira execução. Depois de migrado, ele
# fica intacto como backup e não é mais usado pelo fluxo principal.
# TASKMANAGER_JSON_LEGADO permite apontar outro arquivo (testes, por exemplo).
TAREFAS_FILE = Path(os.getenv('TASKMANAGER_JSON_LEGADO') or DATA_DIR / 'tarefas.json')

# Banco SQLite principal. TASKMANAGER_DB permite usar outro arquivo sem
# tocar nos dados reais (testes e smoke tests usam isso).
BANCO_FILE = Path(os.getenv('TASKMANAGER_DB') or DATA_DIR / 'taskmanager.db')

DEBUG = os.getenv('TAREFAS_DEBUG', "false").lower() == "true"

ENCODING = 'utf-8'

# Token de acesso opcional para usar a interface web/API pela rede local
# (celular no mesmo Wi-Fi). Sem token configurado, o uso é só local e sem
# login, como antes. Com token, as rotas de tarefas e categorias exigem o
# token em cada requisição.
#
# O token fica num arquivo .env na raiz do projeto, fora do Git:
#   TASKMANAGER_TOKEN=um-token-longo-e-aleatorio
# Variável de ambiente real tem prioridade sobre o arquivo .env.
ENV_FILE = BASE_DIR / '.env'


def ler_arquivo_env(caminho) -> dict:
    """Lê um arquivo .env simples: linhas CHAVE=valor.

    Ignora linhas vazias e comentários (#). Aceita prefixo "export " e
    valor entre aspas simples ou duplas. Arquivo inexistente retorna {}.
    """
    valores = {}
    try:
        linhas = Path(caminho).read_text(encoding='utf-8').splitlines()
    except OSError:
        return valores

    for linha in linhas:
        linha = linha.strip()
        if not linha or linha.startswith('#') or '=' not in linha:
            continue
        if linha.startswith('export '):
            linha = linha[len('export '):].lstrip()
        chave, _, valor = linha.partition('=')
        chave = chave.strip()
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in ('"', "'"):
            valor = valor[1:-1]
        if chave:
            valores[chave] = valor
    return valores


def obter_token(caminho_env=None) -> str | None:
    """Token de acesso configurado, ou None se não houver.

    Prioridade: variável de ambiente TASKMANAGER_TOKEN (mesmo vazia, que
    desliga o token), depois o arquivo .env. Lido a cada chamada para a
    configuração valer sem reiniciar testes e sem cache escondido.
    """
    if 'TASKMANAGER_TOKEN' in os.environ:
        return os.environ['TASKMANAGER_TOKEN'].strip() or None

    caminho = caminho_env or os.getenv('TASKMANAGER_ENV_FILE') or ENV_FILE
    token = ler_arquivo_env(caminho).get('TASKMANAGER_TOKEN', '').strip()
    return token or None
