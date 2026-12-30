
import pytest

from taskmanager.tarefa import Tarefa
from taskmanager.gerenciador import GerenciadorTarefas


def criar_tarefa(
    id=1,
    titulo="Estudar Python",
    descricao="Revisar orientação a objetos",
    responsavel="Ana",
):
    return Tarefa(id, titulo, descricao, responsavel)


def criar_gerenciador_com_tarefa():
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()
    gerenciador.cadastrar_tarefa(tarefa)
    return gerenciador, tarefa


# CADASTRO

def test_cadastrar_tarefa_valida():
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()

    gerenciador.cadastrar_tarefa(tarefa)

    assert gerenciador.buscar_tarefa_por_id(1).titulo == tarefa.titulo


@pytest.mark.parametrize("objeto_invalido", ["texto", 123, None, {}])
def test_rejeitar_cadastro_de_objeto_que_nao_seja_tarefa(objeto_invalido):
    gerenciador = GerenciadorTarefas()

    with pytest.raises(TypeError):
        gerenciador.cadastrar_tarefa(objeto_invalido)


def test_rejeitar_cadastro_com_id_duplicado():
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    with pytest.raises(ValueError):
        gerenciador.cadastrar_tarefa(criar_tarefa())


def test_tarefa_cadastrada_permanece_armazenada():
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()

    gerenciador.cadastrar_tarefa(tarefa)

    assert gerenciador.buscar_tarefa_por_id(1).id == 1


# LISTAGEM

def test_listar_tarefas_cadastradas():
    gerenciador = GerenciadorTarefas()
    tarefa1 = criar_tarefa(1)
    tarefa2 = criar_tarefa(2, "Estudar testes")

    gerenciador.cadastrar_tarefa(tarefa1)
    gerenciador.cadastrar_tarefa(tarefa2)

    resultado = gerenciador.listar_tarefas()

    assert resultado == [tarefa1, tarefa2]


def test_listar_tarefas_sem_cadastros_retorna_lista_vazia():
    gerenciador = GerenciadorTarefas()

    resultado = gerenciador.listar_tarefas()

    assert resultado == []


def test_listar_tarefas_retorna_uma_lista():
    gerenciador = GerenciadorTarefas()

    assert isinstance(gerenciador.listar_tarefas(), list)


# BUSCA

def test_buscar_tarefa_por_id_existente():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.buscar_tarefa_por_id(1)

    assert resultado.id == tarefa.id
    assert resultado.titulo == tarefa.titulo


def test_buscar_tarefa_por_id_inexistente_retorna_none():
    gerenciador = GerenciadorTarefas()

    assert gerenciador.buscar_tarefa_por_id(99) is None


@pytest.mark.parametrize("id_invalido", [-1, -10])
def test_rejeitar_busca_com_id_negativo(id_invalido):
    gerenciador = GerenciadorTarefas()

    with pytest.raises(ValueError):
        gerenciador.buscar_tarefa_por_id(id_invalido)


@pytest.mark.parametrize("id_invalido", ["1", 1.5, None, True, False])
def test_rejeitar_busca_com_id_que_nao_seja_inteiro(id_invalido):
    gerenciador = GerenciadorTarefas()

    with pytest.raises((TypeError, ValueError)):
        gerenciador.buscar_tarefa_por_id(id_invalido)


# ATUALIZAÇÃO

def test_atualizar_somente_titulo():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.atualizar_tarefa(1, titulo="Novo título")

    assert resultado.titulo == "Novo título"
    assert resultado.descricao == "Revisar orientação a objetos"
    assert resultado.responsavel == "Ana"
    assert gerenciador.buscar_tarefa_por_id(1).titulo == "Novo título"


def test_atualizar_somente_descricao():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.atualizar_tarefa(1, descricao="Nova descrição")

    assert resultado.titulo == "Estudar Python"
    assert resultado.descricao == "Nova descrição"
    assert tarefa.responsavel == "Ana"


def test_atualizar_somente_responsavel():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.atualizar_tarefa(1, responsavel="Carlos")

    assert resultado.titulo == "Estudar Python"
    assert resultado.descricao == "Revisar orientação a objetos"
    assert resultado.responsavel == "Carlos"


def test_atualizar_todos_os_campos():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.atualizar_tarefa(
        1,
        titulo="Novo título",
        descricao="Nova descrição",
        responsavel="Carlos",
    )

    assert resultado.titulo == "Novo título"
    assert resultado.descricao == "Nova descrição"
    assert resultado.responsavel == "Carlos"


def test_preservar_campos_nao_informados_na_atualizacao():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.atualizar_tarefa(1, titulo="Novo título")

    assert resultado.descricao == "Revisar orientação a objetos"
    assert resultado.responsavel == "Ana"


def test_atualizar_id_inexistente():
    gerenciador = GerenciadorTarefas()

    with pytest.raises(ValueError):
        gerenciador.atualizar_tarefa(99, titulo="Novo título")


@pytest.mark.parametrize(
    "campo, valor_invalido",
    [
        ("titulo", 123),
        ("titulo", ""),
        ("descricao", ""),
        ("responsavel", 123),
        ("responsavel", ""),
    ],
)
def test_rejeitar_valores_invalidos_na_atualizacao(campo, valor_invalido):
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    dados_originais = (
        tarefa.titulo,
        tarefa.descricao,
        tarefa.responsavel,
    )

    with pytest.raises((TypeError, ValueError)):
        gerenciador.atualizar_tarefa(1, **{campo: valor_invalido})

    dados_atuais = (
        tarefa.titulo,
        tarefa.descricao,
        tarefa.responsavel,
    )

    assert dados_atuais == dados_originais


def test_atualizar_sem_informar_campos_nao_modifica_tarefa():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.atualizar_tarefa(1)

    assert resultado.id == tarefa.id
    assert resultado.titulo == "Estudar Python"
    assert resultado.descricao == "Revisar orientação a objetos"
    assert resultado.responsavel == "Ana"


# REMOÇÃO

def test_remover_tarefa_existente():
    gerenciador, tarefa = criar_gerenciador_com_tarefa()

    resultado = gerenciador.remover_tarefa(1)

    assert resultado.id == tarefa.id
    assert resultado.titulo == tarefa.titulo


def test_tarefa_removida_nao_permanece_no_gerenciador():
    gerenciador, _ = criar_gerenciador_com_tarefa()

    gerenciador.remover_tarefa(1)

    assert gerenciador.buscar_tarefa_por_id(1) is None
    assert gerenciador.listar_tarefas() == []


def test_rejeitar_remocao_de_id_inexistente():
    gerenciador = GerenciadorTarefas()

    with pytest.raises(ValueError):
        gerenciador.remover_tarefa(99)


# CARREGAMENTO

def test_carregar_lista_de_objetos_tarefa():
    gerenciador = GerenciadorTarefas()
    tarefas = [
        criar_tarefa(1),
        criar_tarefa(2, "Estudar pytest"),
        criar_tarefa(3, "Estudar Git"),
    ]

    gerenciador.carregar_tarefas(tarefas)

    assert gerenciador.listar_tarefas() == tarefas


def test_rejeitar_ids_duplicados_durante_carregamento():
    gerenciador = GerenciadorTarefas()
    tarefas = [
        criar_tarefa(1),
        criar_tarefa(1, "Outra tarefa"),
    ]

    with pytest.raises(ValueError):
        gerenciador.carregar_tarefas(tarefas)


def test_atualizar_status_invalido_nao_altera_tarefa():
    gerenciador = GerenciadorTarefas()
    tarefa = Tarefa(1, "Estudar Python", "Revisar conceitos", "Ana")
    gerenciador.cadastrar_tarefa(tarefa)

    with pytest.raises(ValueError):
        gerenciador.atualizar_tarefa(1, titulo="Novo título", status="Feito")

    gravada = gerenciador.buscar_tarefa_por_id(1)
    assert gravada.titulo == "Estudar Python"
    assert gravada.status == "Pendente"
