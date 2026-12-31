import pytest


@pytest.fixture(autouse=True)
def sem_token_de_acesso(monkeypatch):
    """Isola os testes de um .env real na raiz do projeto.

    Variável de ambiente vazia tem prioridade sobre o arquivo .env e
    desliga o token; os testes de autenticação definem o token deles.
    """
    monkeypatch.setenv("TASKMANAGER_TOKEN", "")
