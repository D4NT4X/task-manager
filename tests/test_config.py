
import importlib
from pathlib import Path

import taskmanager.config as config


def test_base_dir_aponta_para_raiz_do_projeto():
    importlib.reload(config)

    esperado = Path(config.__file__).resolve().parent.parent

    assert config.BASE_DIR == esperado


def test_data_dir_aponta_para_pasta_dados():
    importlib.reload(config)

    assert config.DATA_DIR == config.BASE_DIR / "dados"


def test_tarefas_file_aponta_para_json():
    importlib.reload(config)

    assert config.TAREFAS_FILE == config.DATA_DIR / "tarefas.json"


def test_config_cria_diretorio_de_dados(monkeypatch):
    chamadas = []
    mkdir_original = Path.mkdir

    def registrar_mkdir(self, *args, **kwargs):
        chamadas.append((self, args, kwargs))
        return mkdir_original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", registrar_mkdir)

    importlib.reload(config)

    assert any(
        chamada[0] == config.DATA_DIR
        and chamada[2].get("parents") is True
        and chamada[2].get("exist_ok") is True
        for chamada in chamadas
    )


def test_debug_ativado_por_variavel_de_ambiente(monkeypatch):
    monkeypatch.setenv("TAREFAS_DEBUG", "true")

    importlib.reload(config)

    assert config.DEBUG is True


def test_debug_desativado_quando_variavel_nao_existe(monkeypatch):
    monkeypatch.delenv("TAREFAS_DEBUG", raising=False)

    importlib.reload(config)

    assert config.DEBUG is False


def test_debug_ignora_maiusculas_na_variavel(monkeypatch):
    monkeypatch.setenv("TAREFAS_DEBUG", "TRUE")

    importlib.reload(config)

    assert config.DEBUG is True


def test_encoding_deve_ser_utf8():
    importlib.reload(config)

    assert config.ENCODING == "utf-8"


def test_banco_file_aponta_para_sqlite(monkeypatch):
    monkeypatch.delenv("TASKMANAGER_DB", raising=False)
    importlib.reload(config)

    assert config.BANCO_FILE == config.DATA_DIR / "taskmanager.db"
