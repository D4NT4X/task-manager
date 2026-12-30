
import pytest
from fastapi.testclient import TestClient

import taskmanager.api.main as main
from taskmanager.api.dependencies import get_gerenciador
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.repositorio import RepositorioTarefas


@pytest.fixture
def client(tmp_path):
    # Banco temporário isolado: os testes nunca tocam em dados/.
    gerenciador = GerenciadorTarefas(RepositorioTarefas(tmp_path / "teste.db"))
    main.app.dependency_overrides[get_gerenciador] = lambda: gerenciador

    with TestClient(main.app) as cliente:
        yield cliente

    main.app.dependency_overrides.clear()
    gerenciador.fechar()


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


def _cadastrar(client, **extras):
    dados = {
        "titulo": "Tarefa",
        "descricao": "Descrição",
        "responsavel": "Ana",
    }
    dados.update(extras)
    return client.post("/tarefas", json=dados)


def test_cadastrar_tarefa_com_prazo_prioridade_e_categoria(client):
    resposta = _cadastrar(
        client,
        prazo="2030-01-31T09:00:00",
        prioridade="Alta",
        categoria="Trabalho",
    )

    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["prazo"] == "2030-01-31T09:00:00"
    assert dados["prioridade"] == "Alta"
    assert dados["categoria"] == "Trabalho"
    assert dados["criada_em"] is not None
    assert dados["concluida_em"] is None


def test_cadastrar_tarefa_com_categoria_inexistente_retorna_422(client):
    resposta = _cadastrar(client, categoria="Não Existe")
    assert resposta.status_code == 422


def test_listar_categorias_padrao(client):
    resposta = client.get("/categorias")

    assert resposta.status_code == 200
    nomes = [categoria["nome"] for categoria in resposta.json()]
    assert nomes == ["Trabalho", "Estudos", "Pessoal", "Casa", "Finanças"]


def test_criar_categoria_propria(client):
    resposta = client.post("/categorias", json={"nome": "  Projetos   Pessoais "})

    assert resposta.status_code == 201
    assert resposta.json() == {"nome": "Projetos Pessoais"}

    nomes = [c["nome"] for c in client.get("/categorias").json()]
    assert "Projetos Pessoais" in nomes


def test_criar_categoria_duplicada_retorna_422(client):
    assert client.post("/categorias", json={"nome": "Trabalho"}).status_code == 422
    assert client.post("/categorias", json={"nome": "trabalho"}).status_code == 422
    assert client.post("/categorias", json={"nome": "   "}).status_code == 422


def test_filtros_de_listagem(client):
    _cadastrar(client, titulo="A", categoria="Trabalho", prioridade="Alta")
    _cadastrar(client, titulo="B", categoria="Casa", prioridade="Baixa")
    _cadastrar(client, titulo="C", categoria="Trabalho", prioridade="Baixa")

    por_categoria = client.get("/tarefas", params={"categoria": "Trabalho"}).json()
    assert [t["titulo"] for t in por_categoria] == ["A", "C"]

    por_prioridade = client.get("/tarefas", params={"prioridade": "Baixa"}).json()
    assert [t["titulo"] for t in por_prioridade] == ["B", "C"]

    por_status = client.get("/tarefas", params={"status": "Concluído"}).json()
    assert por_status == []

    assert client.get(
        "/tarefas", params={"prioridade": "Urgente"}
    ).status_code == 422


def test_filtro_vencidas(client):
    _cadastrar(client, titulo="Vencida", prazo="2020-01-01T09:00:00")
    _cadastrar(client, titulo="Futura", prazo="2999-01-01T09:00:00")
    _cadastrar(client, titulo="Sem prazo")
    concluida = _cadastrar(
        client, titulo="Concluída vencida", prazo="2020-01-01T09:00:00"
    ).json()
    client.put(f"/tarefas/{concluida['id']}", json={"status": "Concluído"})

    vencidas = client.get("/tarefas", params={"vencidas": True}).json()
    assert [t["titulo"] for t in vencidas] == ["Vencida"]


def test_concluir_grava_concluida_em_e_reabrir_limpa(client):
    tarefa = _cadastrar(client).json()

    concluida = client.put(
        f"/tarefas/{tarefa['id']}", json={"status": "Concluído"}
    ).json()
    assert concluida["concluida_em"] is not None

    reaberta = client.put(
        f"/tarefas/{tarefa['id']}", json={"status": "Pendente"}
    ).json()
    assert reaberta["concluida_em"] is None


def test_atualizar_e_limpar_prazo(client):
    tarefa = _cadastrar(client, prazo="2030-05-01T10:00:00").json()

    # Sem o campo prazo no corpo, o prazo atual é mantido.
    mantida = client.put(
        f"/tarefas/{tarefa['id']}", json={"titulo": "Novo título"}
    ).json()
    assert mantida["prazo"] == "2030-05-01T10:00:00"

    limpa = client.put(
        f"/tarefas/{tarefa['id']}", json={"prazo": None}
    ).json()
    assert limpa["prazo"] is None
