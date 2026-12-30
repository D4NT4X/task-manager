
import pytest

from taskmanager.tarefa import Tarefa


def criar_tarefa():
    return Tarefa(1, "Estudar Python", "Revisar orientação a objetos", "Ana")


def test_criar_tarefa_com_dados_validos():
    tarefa = criar_tarefa()

    assert tarefa.id == 1
    assert tarefa.titulo == "Estudar Python"
    assert tarefa.descricao == "Revisar orientação a objetos"
    assert tarefa.responsavel == "Ana"


def test_aceitar_id_zero():
    tarefa = Tarefa(0, "Título", "Descrição", "Responsável")

    assert tarefa.id == 0


@pytest.mark.parametrize("id_invalido", [-1, -10])
def test_rejeitar_id_negativo(id_invalido):
    with pytest.raises(ValueError):
        Tarefa(id_invalido, "Título", "Descrição", "Responsável")


@pytest.mark.parametrize("id_invalido", ["1", 1.5, None, True, False])
def test_rejeitar_id_que_nao_seja_inteiro(id_invalido):
    with pytest.raises((TypeError, ValueError)):
        Tarefa(id_invalido, "Título", "Descrição", "Responsável")


@pytest.mark.parametrize("campo", ["titulo", "descricao", "responsavel"])
@pytest.mark.parametrize("valor_invalido", [None, 123, 1.5, True, False])
def test_rejeitar_campos_que_nao_sejam_strings(campo, valor_invalido):
    dados = {
        "id": 1,
        "titulo": "Título",
        "descricao": "Descrição",
        "responsavel": "Responsável",
    }
    dados[campo] = valor_invalido

    with pytest.raises((TypeError, ValueError)):
        Tarefa(**dados)


def test_normalizar_espacos_dos_campos_textuais():
    tarefa = Tarefa(
        1,
        "  Estudar   Python  ",
        "  Revisar    orientação a objetos ",
        "  Ana   Silva  ",
    )

    assert tarefa.titulo == "Estudar Python"
    assert tarefa.descricao == "Revisar orientação a objetos"
    assert tarefa.responsavel == "Ana Silva"


def test_status_inicial_deve_ser_pendente():
    tarefa = criar_tarefa()

    assert tarefa.status == "Pendente"


@pytest.mark.parametrize(
    "status",
    ["Pendente", "Em andamento", "Concluído"],
)
def test_aceitar_status_validos(status):
    tarefa = criar_tarefa()
    tarefa.status = status

    assert tarefa.status == status


@pytest.mark.parametrize(
    "status_invalido",
    ["pendente", "Concluido", "Cancelado", "", None, 123, True],
)
def test_rejeitar_status_invalidos(status_invalido):
    tarefa = criar_tarefa()

    with pytest.raises((TypeError, ValueError)):
        tarefa.status = status_invalido


def test_tarefas_com_mesmo_id_sao_iguais():
    tarefa1 = Tarefa(1, "Título A", "Descrição A", "Ana")
    tarefa2 = Tarefa(1, "Título B", "Descrição B", "Carlos")

    assert tarefa1 == tarefa2


def test_tarefas_com_ids_diferentes_sao_diferentes():
    tarefa1 = Tarefa(1, "Título", "Descrição", "Ana")
    tarefa2 = Tarefa(2, "Título", "Descrição", "Ana")

    assert tarefa1 != tarefa2


def test_comparacao_com_tipo_diferente_retorna_not_implemented():
    tarefa = Tarefa(1, "Título", "Descrição", "Ana")

    assert tarefa.__eq__("texto") is NotImplemented


def test_repr_contem_informacoes_da_tarefa():
    tarefa = Tarefa(1, "Título", "Descrição", "Ana")

    representacao = repr(tarefa)

    assert "Tarefa" in representacao
    assert "Título" in representacao
    assert "Descrição" in representacao
    assert "Ana" in representacao


def test_str_contem_informacoes_da_tarefa():
    tarefa = Tarefa(1, "Título", "Descrição", "Ana")

    representacao = str(tarefa)

    assert "Título" in representacao
    assert "Descrição" in representacao
    assert "Ana" in representacao

@pytest.mark.parametrize(
    "titulo, descricao, responsavel",
    [
        ("", "Descrição", "Ana"),
        ("Título", "", "Ana"),
        ("Título", "Descrição", ""),
    ]
)
def test_rejeita_campos_obrigatorios_em_branco(titulo, descricao, responsavel):
    with pytest.raises(ValueError, match="não podem ficar em branco"):
        Tarefa(1, titulo, descricao, responsavel)