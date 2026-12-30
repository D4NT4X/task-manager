from fastapi.testclient import TestClient

import taskmanager.api.main as main
from taskmanager.api.dependencies import get_gerenciador
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.repositorio import RepositorioTarefas


def test_tarefa_cadastrada_persiste_no_sqlite(tmp_path):
    caminho_banco = tmp_path / "taskmanager.db"
    gerenciador = GerenciadorTarefas(RepositorioTarefas(caminho_banco))
    main.app.dependency_overrides[get_gerenciador] = lambda: gerenciador
    try:
        with TestClient(main.app) as client:
            resposta = client.post(
                "/tarefas",
                json={
                    "titulo": "Tarefa de teste",
                    "descricao": "Validar persistência no SQLite",
                    "responsavel": "Ana",
                },
            )
            assert resposta.status_code == 201
    finally:
        main.app.dependency_overrides.clear()
        gerenciador.fechar()

    # Um gerenciador novo sobre o mesmo arquivo enxerga a tarefa:
    # ela foi gravada no banco, não ficou só na memória.
    outro = GerenciadorTarefas(RepositorioTarefas(caminho_banco))
    tarefas = outro.listar_tarefas()
    assert len(tarefas) == 1
    assert tarefas[0].titulo == "Tarefa de teste"
    outro.fechar()
