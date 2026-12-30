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
