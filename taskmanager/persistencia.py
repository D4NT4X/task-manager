from taskmanager.tarefa import Tarefa
import json


def tarefa_para_dict(obj: Tarefa):
    if not isinstance(obj, Tarefa):
        raise TypeError('\nAPENAS OBJETOS DA INSTÂNCIA DE TAREFA')


    dados = {
        "id": obj.id,
        "titulo": obj.titulo,
        "descricao": obj.descricao,
        "responsavel": obj.responsavel,
        "status": obj.status
    } 


    return dados


def dict_para_tarefa(dados: dict):
    if not isinstance(dados, dict):
        raise ValueError('APENAS DICIONÁRIOS SERÃO ACEITOS.')

    chaves_obrigatorias = {'id', 'titulo', 'descricao', 'responsavel', 'status'}
    chaves_faltando = chaves_obrigatorias - dados.keys()

    if chaves_faltando:
        faltando = ', '.join(sorted(chaves_faltando))
        raise KeyError(f'CHAVE(S) OBRIGATÓRIA(S) AUSENTE(S): {faltando}')
    
    if dados.keys() != chaves_obrigatorias:
        raise KeyError('NÃO É PERMITIDO ADICIONAR CHAVES EXTRAS.')

    obj = Tarefa(
        dados['id'],
        dados['titulo'],
        dados['descricao'],
        dados['responsavel']
    )

    obj.status = dados['status']

    return obj
    

def salvar_tarefas(lista_tarefas:list, caminho_arquivo: str):
    lista = []

    for tarefa in lista_tarefas:
        lista.append(tarefa_para_dict(tarefa))

    try:
        with open(caminho_arquivo, 'w', encoding='utf-8') as arquivo:
            json.dump(lista, arquivo, ensure_ascii=False, indent=4)

    except (PermissionError, OSError):
        print('ERRO AO TENTAR SALVAR ARQUIVO JSON.')
        raise
    


def carregar_tarefas(caminho_arquivo: str) -> list:
    lista = []
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as arquivo:
            dados = json.load(arquivo)
        if not isinstance(dados, list):
            raise ValueError(F'\nO CONTEÚDO DO JSON É DO TIPO {dados.__class__.__name__}, O JSON DEVE SER UMA LISTA.')

        for item in dados:
            lista.append(dict_para_tarefa(item))

    except FileNotFoundError:
        try:
            with open(caminho_arquivo, 'w', encoding='utf-8') as arquivo_vazio:
                json.dump(lista, arquivo_vazio, ensure_ascii=False, indent=4)
        except (PermissionError, OSError):
            print('ERRO AO TENTAR CRIAR LISTA VAZIA.')
            raise

    except json.decoder.JSONDecodeError:
        raise ValueError('\nArquivo JSON contém dados inválidos.')

    except PermissionError:
        print(f'SEM PERMISSÃO PARA LER O ARQUIVO {caminho_arquivo}.')
        raise

    except OSError as erro:
        print(f'ERRO DO SISTEMA AO ACESSAR O ARQUIVO {caminho_arquivo}: {erro}')
        raise
        

    return lista
