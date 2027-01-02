import pytest


@pytest.fixture(autouse=True)
def sem_token_de_acesso(monkeypatch):
    """Isola os testes de um .env real na raiz do projeto.

    Variável de ambiente vazia tem prioridade sobre o arquivo .env e
    desliga o token; os testes de autenticação definem o token deles.
    """
    monkeypatch.setenv("TASKMANAGER_TOKEN", "")
    # Idem para o bot: teste nenhum usa token/chat reais do .env.
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "")
