import secrets

from fastapi import Header, HTTPException

from taskmanager.config import obter_token
from taskmanager.gerenciador import GerenciadorTarefas, criar_gerenciador_padrao

_gerenciador: GerenciadorTarefas | None = None


def get_gerenciador() -> GerenciadorTarefas:
    """Gerenciador único da API, criado na primeira utilização.

    Criar sob demanda evita tocar no banco real só por importar o módulo
    (os testes substituem esta dependência por um banco temporário).
    A criação já roda a migração do JSON legado, se ela ainda não ocorreu.
    """
    global _gerenciador
    if _gerenciador is None:
        _gerenciador = criar_gerenciador_padrao()
    return _gerenciador


def verificar_token(
    authorization: str | None = Header(default=None),
    x_taskmanager_token: str | None = Header(default=None),
) -> None:
    """Exige o token de acesso nas rotas de dados, quando ele existe.

    Sem token configurado (.env/variável de ambiente), libera tudo: é o
    uso local de sempre. Com token, aceita o cabeçalho
    "Authorization: Bearer <token>" ou "X-TaskManager-Token: <token>".
    A comparação é em tempo constante para não vazar o token por timing.
    """
    esperado = obter_token()
    if esperado is None:
        return

    recebido = None
    if authorization:
        partes = authorization.split(None, 1)
        if len(partes) == 2 and partes[0].lower() == 'bearer':
            recebido = partes[1].strip()
    if recebido is None:
        recebido = (x_taskmanager_token or '').strip() or None

    if recebido is None or not secrets.compare_digest(
        recebido.encode('utf-8'), esperado.encode('utf-8')
    ):
        raise HTTPException(
            status_code=401,
            detail='Token de acesso ausente ou inválido.',
            headers={'WWW-Authenticate': 'Bearer'},
        )
