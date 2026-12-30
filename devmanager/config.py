from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / 'dados'
DATA_DIR.mkdir(parents=True, exist_ok=True)

TAREFAS_FILE = DATA_DIR / 'tarefas.json'


DEBUG = os.getenv('TAREFAS_DEBUG', "false").lower() == "true"

ENCODING = 'utf-8'