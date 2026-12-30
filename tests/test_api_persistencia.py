from fastapi.testclient import TestClient
import taskmanager.api.main as main


def test_erro_ao_salvar_retorna_500(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "TAREFAS_FILE", tmp_path / "tarefas.json")
    def simular_erro(*args, **kwargs):
        raise OSError("Disco indisponível")

    monkeypatch.setattr(main, "salvar_tarefas", simular_erro)

    with TestClient(main.app) as client:
        resposta = client.post(
            "/tarefas",
            json={
                "titulo": "Tarefa de teste",
                "descricao": "Testar falha de persistência",
                "responsavel": "Ana"
            }
        )

    assert resposta.status_code == 500
    assert resposta.json()["detail"] == "Erro ao salvar os dados."