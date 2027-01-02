"""Conversão Tarefa <-> dict e leitura do JSON legado.

O fluxo principal grava no SQLite (ver repositorio.py). Este módulo
continua existindo para a migração do dados/tarefas.json antigo e como
utilitário de serialização; salvar/carregar JSON não são mais usados
pela CLI nem pela API.
"""

from datetime import datetime
import json

from taskmanager.tarefa import Tarefa

_CHAVES_OBRIGATORIAS = {'id', 'titulo', 'descricao', 'responsavel', 'status'}
_CHAVES_OPCIONAIS = {'prazo', 'prioridade', 'categoria', 'criada_em', 'concluida_em', 'arquivada', 'lembrete_minutos_antes'}


def _data_para_texto(momento):
    return momento.isoformat(timespec="seconds") if momento is not None else None


def _texto_para_data(valor, fim_do_dia=False):
    if valor is None or isinstance(valor, datetime):
        return valor
    # Data sem hora ("2030-01-31") vale até o fim daquele dia.
    if fim_do_dia and len(valor.strip()) == 10:
        return datetime.fromisoformat(valor.strip()).replace(hour=23, minute=59)
    return datetime.fromisoformat(valor)


def tarefa_para_dict(obj: Tarefa):
    if not isinstance(obj, Tarefa):
        raise TypeError('\nAPENAS OBJETOS DA INSTÂNCIA DE TAREFA')

    return {
        "id": obj.id,
        "titulo": obj.titulo,
        "descricao": obj.descricao,
        "responsavel": obj.responsavel,
        "status": obj.status,
        "prioridade": obj.prioridade,
        "categoria": obj.categoria,
        "prazo": _data_para_texto(obj.prazo),
        "criada_em": _data_para_texto(obj.criada_em),
        "concluida_em": _data_para_texto(obj.concluida_em),
        "arquivada": obj.arquivada,
        "lembrete_minutos_antes": obj.lembrete_minutos_antes,
    }


def dict_para_tarefa(dados: dict):
    """Aceita o dict atual e também o legado (sem os campos novos)."""
    if not isinstance(dados, dict):
        raise ValueError('APENAS DICIONÁRIOS SERÃO ACEITOS.')

    chaves_faltando = _CHAVES_OBRIGATORIAS - dados.keys()
    if chaves_faltando:
        faltando = ', '.join(sorted(chaves_faltando))
        raise KeyError(f'CHAVE(S) OBRIGATÓRIA(S) AUSENTE(S): {faltando}')

    chaves_extras = dados.keys() - _CHAVES_OBRIGATORIAS - _CHAVES_OPCIONAIS
    if chaves_extras:
        raise KeyError('NÃO É PERMITIDO ADICIONAR CHAVES EXTRAS.')

    return Tarefa(
        dados['id'],
        dados['titulo'],
        dados['descricao'],
        dados['responsavel'],
        status=dados['status'],
        prazo=_texto_para_data(dados.get('prazo'), fim_do_dia=True),
        prioridade=dados.get('prioridade') or "Média",
        categoria=dados.get('categoria') or "Pessoal",
        criada_em=_texto_para_data(dados.get('criada_em')),
        concluida_em=_texto_para_data(dados.get('concluida_em')),
        arquivada=bool(dados.get('arquivada', False)),
        lembrete_minutos_antes=dados.get('lembrete_minutos_antes'),
    )


def salvar_tarefas(lista_tarefas: list, caminho_arquivo: str):
    lista = [tarefa_para_dict(tarefa) for tarefa in lista_tarefas]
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
            raise ValueError(
                f'\nO CONTEÚDO DO JSON É DO TIPO {dados.__class__.__name__}, '
                'O JSON DEVE SER UMA LISTA.'
            )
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
