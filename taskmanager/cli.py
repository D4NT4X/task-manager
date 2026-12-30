from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.tarefa import Tarefa
from taskmanager.persistencia import carregar_tarefas, salvar_tarefas
from taskmanager.config import TAREFAS_FILE


def opcao_cadastrar(gerenciador: GerenciadorTarefas):
    try:
        idd = int(input("ID: "))
        titulo = gerenciador.normalizar_texto(input("TITULO: ")).title()
        descricao = gerenciador.normalizar_texto(input("DESCRIÇÃO: ")).capitalize()
        responsavel = gerenciador.normalizar_texto(input("RESPONSÁVEL: ")).capitalize()

        nova_tarefa = Tarefa(idd, titulo, descricao, responsavel)

        gerenciador.cadastrar_tarefa(nova_tarefa)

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

        responsavel_antigo = tarefa.responsavel
        titulo_antigo = tarefa.titulo
        descricao_antigo = tarefa.descricao
        status_antigo = tarefa.status

        
        responsavel = (input('RESPONSÁVEL: ')) or None
        titulo = (input("TÍTULO: ")) or None
        descricao = (input("DESCRIÇÃO: ")) or None
        print('STATUS: Pendente, Em andamento ou Concluído')
        status = (input("STATUS: ")) or None

        if (responsavel is None and titulo is None and descricao is None
                and status is None):
                return False

        gerenciador.atualizar_tarefa(
            id_tarefa, responsavel, titulo, descricao, status=status
        )

        if (responsavel_antigo == tarefa.responsavel
                and titulo_antigo == tarefa.titulo
                and descricao_antigo == tarefa.descricao
                and status_antigo == tarefa.status):
            return False
        return True

        
    except (ValueError, TypeError) as erro:
        print(f'\nERRO: {erro}')
        return False
    
    
def opcao_remover(gerenciador: GerenciadorTarefas):
    try:
        id_tarefa = int(input('\nINSIRA O ID PARA REMOVER A TAREFA\n\nID: '))
        removida = gerenciador.remover_tarefa(id_tarefa)
        return True

    except (ValueError, TypeError) as erro:
        print(f'\nERRO: {erro}')

    return False


def menu():
    gerenciador = GerenciadorTarefas()
    try:
        dados = carregar_tarefas(TAREFAS_FILE)
        gerenciador.carregar_tarefas(dados)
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
        [ 0 ] SAIR

        
    Escolha uma opção: """))

            match opcao:
                case 0:
                    salvar_tarefas(gerenciador.listar_tarefas(), TAREFAS_FILE)
                    break
                case 1:
                    cadastro = opcao_cadastrar(gerenciador)
                    if cadastro:
                        salvar_tarefas(gerenciador.listar_tarefas(), TAREFAS_FILE)
                        print('\nTAREFA CADASTRADA COM SUCESSO!')
                case 2:
                    opcao_listar(gerenciador)
                    continue
                case 3:
                    opcao_buscar(gerenciador)
                    continue
                case 4:
                    atualizar = opcao_atualizar(gerenciador)
                    if atualizar:
                        salvar_tarefas(gerenciador.listar_tarefas(), TAREFAS_FILE)
                        print('\nTAREFA ATUALIZADA COM SUCESSO.')
                case 5:
                    remover = opcao_remover(gerenciador)
                    if remover:
                        salvar_tarefas(gerenciador.listar_tarefas(), TAREFAS_FILE)
                        print('\nTAREFA REMOVIDA COM SUCESSO.')
                case _:
                    print('\nOPÇÃO INVÁLIDA!!')

        except (ValueError, TypeError, PermissionError, OSError) as erro:
            print(f'\nERRO: {erro}')