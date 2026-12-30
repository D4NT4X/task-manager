
import pytest
from fastapi.testclient import TestClient

import taskmanager.api.main as main
from taskmanager.api.dependencies import gerenciador


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "TAREFAS_FILE", tmp_path / "tarefas.json")
    gerenciador.limpar()

    with TestClient(main.app) as cliente:
        yield cliente

    gerenciador.limpar()


def test_rota_inicial_serve_interface_web(client):
    resposta = client.get("/")

    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/html")
    assert "Task Manager" in resposta.text
    assert "/static/app.js" in resposta.text


def test_arquivos_estaticos_da_interface(client):
    for caminho in ("/static/style.css", "/static/app.js"):
        resposta = client.get(caminho)

        assert resposta.status_code == 200
        assert resposta.text.strip()


def test_verificar_saude(client):
    resposta = client.get("/health")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_listar_tarefas(client):
    resposta = client.get("/tarefas")

    assert resposta.status_code == 200
    assert isinstance(resposta.json(), list)


def test_cadastrar_tarefa(client):
    resposta = client.post(
        "/tarefas",
        json={
            "titulo": "Implementar autenticação",
            "descricao": "Criar autenticação da API",
            "responsavel": "Ana"
        }
    )

    assert resposta.status_code == 201

    dados = resposta.json()
    assert dados["id"] > 0
    assert dados["titulo"] == "Implementar autenticação"
    assert dados["descricao"] == "Criar autenticação da API"
    assert dados["responsavel"] == "Ana"
    assert dados["status"] == "Pendente"
    assert "_Tarefa__status" not in dados


def test_cadastrar_tarefa_com_campos_vazios(client):
    resposta = client.post(
        "/tarefas",
        json={
            "titulo": "",
            "descricao": "Descrição válida",
            "responsavel": "Ana"
        }
    )

    assert resposta.status_code == 422


def test_buscar_tarefa_existente(client):
    cadastro = client.post(
        "/tarefas",
        json={
            "titulo": "Testar busca",
            "descricao": "Validar consulta por ID",
            "responsavel": "Ana"
        }
    )

    id_tarefa = cadastro.json()["id"]

    resposta = client.get(f"/tarefas/{id_tarefa}")

    assert resposta.status_code == 200
    assert resposta.json()["id"] == id_tarefa
    assert resposta.json()["titulo"] == "Testar busca"


def test_buscar_tarefa_inexistente(client):
    resposta = client.get("/tarefas/999999")

    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Tarefa não encontrada."



def test_buscar_tarefa_com_id_negativo_retorna_422(client):
    resposta = client.get("/tarefas/-1")

    assert resposta.status_code == 422


def test_atualizar_status_da_tarefa(client):
    cadastro = client.post(
        "/tarefas",
        json={
            "titulo": "Estudar FastAPI",
            "descricao": "Aprender criação de APIs REST",
            "responsavel": "Ana"
        }
    )
    id_tarefa = cadastro.json()["id"]

    resposta = client.put(
        f"/tarefas/{id_tarefa}",
        json={"status": "Concluído"}
    )

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "Concluído"


def test_atualizar_status_invalido_retorna_422(client):
    cadastro = client.post(
        "/tarefas",
        json={
            "titulo": "Estudar FastAPI",
            "descricao": "Aprender criação de APIs REST",
            "responsavel": "Ana"
        }
    )
    id_tarefa = cadastro.json()["id"]

    resposta = client.put(
        f"/tarefas/{id_tarefa}",
        json={"status": "Feito"}
    )

    assert resposta.status_code == 422
