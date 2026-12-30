
import pytest
from fastapi.testclient import TestClient

from devmanager.api.main import app
from devmanager.api.dependencies import gerenciador


@pytest.fixture
def client():
    gerenciador._dados.clear()

    with TestClient(app) as cliente:
        yield cliente

    gerenciador._dados.clear()


def test_rota_inicial(client):
    resposta = client.get("/")

    assert resposta.status_code == 200
    assert resposta.json() == {
        "mensagem": "DevManager API está funcionando!"
    }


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

    assert resposta.status_code == 200

    dados = resposta.json()
    assert dados["id"] > 0
    assert dados["titulo"] == "Implementar autenticação"
    assert dados["descricao"] == "Criar autenticação da API"
    assert dados["responsavel"] == "Ana"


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

