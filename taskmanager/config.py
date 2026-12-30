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
