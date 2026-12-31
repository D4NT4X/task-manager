import pytest
from fastapi.testclient import TestClient

import taskmanager.api.main as main
from taskmanager.api.dependencies import get_gerenciador
from taskmanager.config import ler_arquivo_env, obter_token
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.repositorio import RepositorioTarefas

TOKEN = "token-de-teste-bem-longo"


@pytest.fixture
def client(tmp_path):
    gerenciador = GerenciadorTarefas(RepositorioTarefas(tmp_path / "teste.db"))
    main.app.dependency_overrides[get_gerenciador] = lambda: gerenciador

    with TestClient(main.app) as cliente:
        yield cliente

    main.app.dependency_overrides.clear()
    gerenciador.fechar()


@pytest.fixture
def client_com_token(client, monkeypatch):
    monkeypatch.setenv("TASKMANAGER_TOKEN", TOKEN)
    return client


def test_sem_token_configurado_acesso_livre(client):
    assert client.get("/tarefas").status_code == 200
    assert client.get("/categorias").status_code == 200


def test_com_token_sem_cabecalho_retorna_401(client_com_token):
    resposta = client_com_token.get("/tarefas")

    assert resposta.status_code == 401
    assert "token" in resposta.json()["detail"].lower()


def test_com_token_cabecalho_errado_retorna_401(client_com_token):
    resposta = client_com_token.get(
        "/tarefas", headers={"Authorization": "Bearer token-errado"}
    )

    assert resposta.status_code == 401


def test_com_token_bearer_correto_libera(client_com_token):
    resposta = client_com_token.get(
        "/tarefas", headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert resposta.status_code == 200


def test_com_token_cabecalho_proprio_correto_libera(client_com_token):
    resposta = client_com_token.get(
        "/categorias", headers={"X-TaskManager-Token": TOKEN}
    )

    assert resposta.status_code == 200


def test_post_protegido_sem_token(client_com_token):
    resposta = client_com_token.post(
        "/tarefas",
        json={"titulo": "X", "descricao": "Y", "responsavel": "Ana"},
    )

    assert resposta.status_code == 401


def test_post_com_token_cadastra(client_com_token):
    resposta = client_com_token.post(
        "/tarefas",
        json={"titulo": "X", "descricao": "Y", "responsavel": "Ana"},
        headers={"Authorization": f"Bearer {TOKEN}"},
    )

    assert resposta.status_code == 201


def test_health_e_pagina_publicos_com_token(client_com_token):
    assert client_com_token.get("/health").status_code == 200

    pagina = client_com_token.get("/")
    assert pagina.status_code == 200
    assert "formulario-entrada" in pagina.text
    assert client_com_token.get("/static/app.js").status_code == 200


def test_ler_arquivo_env(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text(
        "# comentário\n"
        "\n"
        "TASKMANAGER_TOKEN=abc123\n"
        'OUTRA="valor com espaços"\n'
        "export TERCEIRA='xyz'\n"
        "linha sem igual\n",
        encoding="utf-8",
    )

    valores = ler_arquivo_env(arquivo)

    assert valores == {
        "TASKMANAGER_TOKEN": "abc123",
        "OUTRA": "valor com espaços",
        "TERCEIRA": "xyz",
    }


def test_ler_arquivo_env_inexistente(tmp_path):
    assert ler_arquivo_env(tmp_path / "nao-existe.env") == {}


def test_obter_token_do_arquivo_env(tmp_path, monkeypatch):
    monkeypatch.delenv("TASKMANAGER_TOKEN", raising=False)
    arquivo = tmp_path / ".env"
    arquivo.write_text("TASKMANAGER_TOKEN=do-arquivo\n", encoding="utf-8")

    assert obter_token(arquivo) == "do-arquivo"


def test_variavel_de_ambiente_tem_prioridade_sobre_env(tmp_path, monkeypatch):
    arquivo = tmp_path / ".env"
    arquivo.write_text("TASKMANAGER_TOKEN=do-arquivo\n", encoding="utf-8")
    monkeypatch.setenv("TASKMANAGER_TOKEN", "do-ambiente")

    assert obter_token(arquivo) == "do-ambiente"


def test_variavel_vazia_desliga_token_do_arquivo(tmp_path, monkeypatch):
    arquivo = tmp_path / ".env"
    arquivo.write_text("TASKMANAGER_TOKEN=do-arquivo\n", encoding="utf-8")
    monkeypatch.setenv("TASKMANAGER_TOKEN", "")

    assert obter_token(arquivo) is None
