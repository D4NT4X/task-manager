from datetime import datetime

from taskmanager.gerenciador import GerenciadorTarefas, criar_gerenciador_padrao
from taskmanager.tarefa import OPCOES_PRIORIDADE, OPCOES_STATUS, formatar_data_hora

_FORMATOS_PRAZO = ("%d/%m/%Y %H:%M", "%d/%m/%Y")


def _ler_prazo(texto):
    texto = texto.strip()
    if not texto:
        return None
    for formato in _FORMATOS_PRAZO:
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    raise ValueError(
        "\nPRAZO INVÁLIDO. Use o formato dd/mm/aaaa hh:mm "
        "(ex.: 31/12/2026 09:00) ou ENTER para deixar sem prazo."
    )


def _ler_prioridade(texto):
    texto = " ".join(texto.split()).lower()
    if not texto:
        return None
    mapa = {"baixa": "Baixa", "média": "Média", "media": "Média", "alta": "Alta"}
    if texto not in mapa:
        raise ValueError(
            f"\nPRIORIDADE INVÁLIDA. Opções: {', '.join(OPCOES_PRIORIDADE)}."
        )
    return mapa[texto]


def opcao_cadastrar(gerenciador: GerenciadorTarefas):
    try:
        titulo = gerenciador.normalizar_texto(input("TITULO: ")).title()
        descricao = gerenciador.normalizar_texto(input("DESCRIÇÃO: ")).capitalize()
        responsavel = gerenciador.normalizar_texto(input("RESPONSÁVEL: ")).capitalize()
        prazo = _ler_prazo(input("PRAZO (dd/mm/aaaa hh:mm, ENTER = sem prazo): "))
        prioridade = _ler_prioridade(
            input(f"PRIORIDADE ({', '.join(OPCOES_PRIORIDADE)}; ENTER = Média): ")
        ) or "Média"
        print(f"CATEGORIAS: {', '.join(gerenciador.listar_categorias())}")
        categoria = input("CATEGORIA (ENTER = Pessoal): ").strip() or "Pessoal"

        nova_tarefa = gerenciador.criar_tarefa(
            titulo, descricao, responsavel,
            prazo=prazo, prioridade=prioridade, categoria=categoria,
        )
        print(nova_tarefa)
        return True

    except (ValueError, TypeError) as erro:
        print(f'ERRO: {erro}')

    return False


def opcao_listar(gerenciador: GerenciadorTarefas):
    lista = gerenciador.listar_tarefas()
    if not lista:
        print('\nNENHUMA TAREFA CADASTRADA.')
        return
    for tarefa in lista:
        print(tarefa)


def opcao_buscar(gerenciador: GerenciadorTarefas):
    try:
        id_tarefa = int(input('ID: '))
        buscar = gerenciador.buscar_tarefa_por_id(id_tarefa)
        if buscar is None:
            print('\nID NÃO EXISTENTE.')
        else:
            print(buscar)
    except (ValueError, TypeError) as erro:
        print(f'\nERRO: {erro}')


def opcao_atualizar(gerenciador: GerenciadorTarefas):
    try:
        print("\nINSIRA O ID DA TAREFA PARA ATUALIZAR")
        id_tarefa = int(input("\nID: "))
        print('\npressione ENTER sem digitar nada para manter o campo atual.\n')
        tarefa = gerenciador.buscar_tarefa_por_id(id_tarefa)

        if tarefa is None:
            print(f'\nTAREFA COM ID {id_tarefa} NÃO ENCONTRADA.')
            return False

        antes = (
            tarefa.responsavel, tarefa.titulo, tarefa.descricao, tarefa.status,
            tarefa.prazo, tarefa.prioridade, tarefa.categoria,
        )

        responsavel = input('RESPONSÁVEL: ') or None
        titulo = input("TÍTULO: ") or None
        descricao = input("DESCRIÇÃO: ") or None
        print(f'STATUS: {", ".join(OPCOES_STATUS)}')
        status = input("STATUS: ") or None
        print(f'PRAZO ATUAL: {formatar_data_hora(tarefa.prazo)} '
              '(ENTER mantém, "-" remove o prazo)')
        prazo_texto = input("PRAZO (dd/mm/aaaa hh:mm): ").strip()
        prioridade = _ler_prioridade(
            input(f"PRIORIDADE ({', '.join(OPCOES_PRIORIDADE)}): ")
        )
        print(f"CATEGORIAS: {', '.join(gerenciador.listar_categorias())}")
        categoria = input("CATEGORIA: ").strip() or None

        extras = {}
        if prazo_texto == "-":
            extras["prazo"] = None
        elif prazo_texto:
            extras["prazo"] = _ler_prazo(prazo_texto)

        if (responsavel is None and titulo is None and descricao is None
                and status is None and prioridade is None
                and categoria is None and not extras):
            return False

        atualizada = gerenciador.atualizar_tarefa(
            id_tarefa, responsavel, titulo, descricao,
            status=status, prioridade=prioridade, categoria=categoria,
            **extras,
        )

        depois = (
            atualizada.responsavel, atualizada.titulo, atualizada.descricao,
            atualizada.status, atualizada.prazo, atualizada.prioridade,
            atualizada.categoria,
        )
        return depois != antes

    except (ValueError, TypeError) as erro:
        print(f'\nERRO: {erro}')
        return False


def opcao_remover(gerenciador: GerenciadorTarefas):
    try:
        id_tarefa = int(input('\nINSIRA O ID PARA REMOVER A TAREFA\n\nID: '))
        gerenciador.remover_tarefa(id_tarefa)
        return True
    except (ValueError, TypeError) as erro:
        print(f'\nERRO: {erro}')
    return False


def opcao_adicionar_categoria(gerenciador: GerenciadorTarefas):
    try:
        print(f"\nCATEGORIAS ATUAIS: {', '.join(gerenciador.listar_categorias())}")
        nome = input("NOVA CATEGORIA: ")
        criada = gerenciador.adicionar_categoria(nome)
        print(f'\nCATEGORIA "{criada}" ADICIONADA.')
        return True
    except (ValueError, TypeError) as erro:
        print(f'\nERRO: {erro}')
    return False


def menu(gerenciador: GerenciadorTarefas | None = None):
    if gerenciador is None:
        try:
            gerenciador = criar_gerenciador_padrao()
        except (OSError, ValueError, TypeError, KeyError) as erro:
            print(f'ERRO: {erro}')
            return

    while True:
        try:
            opcao = int(input(f"""
    {'='*10}  TASK MANAGER {'='*10}


        [ 1 ] CADASTRAR TAREFA
        [ 2 ] LISTAR TAREFA
        [ 3 ] BUSCAR TAREFA
        [ 4 ] ATUALIZAR TAREFA
        [ 5 ] REMOVER TAREFA
        [ 6 ] ADICIONAR CATEGORIA
        [ 0 ] SAIR


    Escolha uma opção: """))

            match opcao:
                case 0:
                    break
                case 1:
                    if opcao_cadastrar(gerenciador):
                        print('\nTAREFA CADASTRADA COM SUCESSO!')
                case 2:
                    opcao_listar(gerenciador)
                case 3:
                    opcao_buscar(gerenciador)
                case 4:
                    if opcao_atualizar(gerenciador):
                        print('\nTAREFA ATUALIZADA COM SUCESSO.')
                case 5:
                    if opcao_remover(gerenciador):
                        print('\nTAREFA REMOVIDA COM SUCESSO.')
                case 6:
                    opcao_adicionar_categoria(gerenciador)
                case _:
                    print('\nOPÇÃO INVÁLIDA!!')

        except EOFError:
            break
        except (ValueError, TypeError, PermissionError, OSError) as erro:
            print(f'\nERRO: {erro}')
