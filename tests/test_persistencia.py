
import json
import pytest

from taskmanager.tarefa import Tarefa
from taskmanager.persistencia import (
    tarefa_para_dict,
    dict_para_tarefa,
    salvar_tarefas,
    carregar_tarefas,
)


def criar_tarefa(
    id=1,
    titulo="Estudar Python",
    descricao="Revisar orientação a objetos",
    responsavel="Ana",
    status="Pendente",
):
    tarefa = Tarefa(id, titulo, descricao, responsavel)
    tarefa.status = status
    return tarefa


def criar_dados_validos():
    return {
        "id": 1,
        "titulo": "Estudar Python",
        "descricao": "Revisar orientação a objetos",
        "responsavel": "Ana",
        "status": "Pendente",
    }


# TAREFA PARA DICIONÁRIO

def test_converter_tarefa_para_dicionario():
    tarefa = criar_tarefa()

    resultado = tarefa_para_dict(tarefa)

    esperado = criar_dados_validos()
    esperado.update({
        "prioridade": "Média",
        "categoria": "Pessoal",
        "prazo": None,
        "criada_em": None,
        "concluida_em": None,
        "arquivada": False,
        "lembrete_minutos_antes": None,
    })
    assert resultado == esperado


def test_dicionario_deve_conter_todas_as_chaves():
    tarefa = criar_tarefa()

    resultado = tarefa_para_dict(tarefa)

    assert set(resultado.keys()) == {
        "id",
        "titulo",
        "descricao",
        "responsavel",
        "status",
        "prioridade",
        "categoria",
        "prazo",
        "criada_em",
        "concluida_em",
        "arquivada",
        "lembrete_minutos_antes",
    }


@pytest.mark.parametrize("objeto_invalido", ["texto", 123, None, {}])
def test_rejeitar_objeto_que_nao_seja_tarefa(objeto_invalido):
    with pytest.raises(TypeError):
        tarefa_para_dict(objeto_invalido)


# DICIONÁRIO PARA TAREFA

def test_converter_dicionario_para_tarefa():
    dados = criar_dados_validos()

    resultado = dict_para_tarefa(dados)

    assert isinstance(resultado, Tarefa)
    assert resultado.id == dados["id"]
    assert resultado.titulo == dados["titulo"]
    assert resultado.descricao == dados["descricao"]
    assert resultado.responsavel == dados["responsavel"]
    assert resultado.status == dados["status"]


def test_preservar_status_durante_conversao():
    dados = criar_dados_validos()
    dados["status"] = "Concluído"

    resultado = dict_para_tarefa(dados)

    assert resultado.status == "Concluído"


@pytest.mark.parametrize("objeto_invalido", ["texto", 123, None, []])
def test_rejeitar_valores_que_nao_sejam_dicionarios(objeto_invalido):
    with pytest.raises(ValueError):
        dict_para_tarefa(objeto_invalido)


@pytest.mark.parametrize(
    "chave_ausente",
    ["id", "titulo", "descricao", "responsavel", "status"],
)
def test_rejeitar_dicionario_sem_chave_obrigatoria(chave_ausente):
    dados = criar_dados_validos()
    del dados[chave_ausente]

    with pytest.raises(KeyError):
        dict_para_tarefa(dados)


def test_rejeitar_dicionario_com_chave_extra():
    dados = criar_dados_validos()
    dados["cor"] = "azul"

    with pytest.raises(KeyError):
        dict_para_tarefa(dados)


@pytest.mark.parametrize(
    "campo, valor_invalido",
    [
        ("id", -1),
        ("id", "1"),
        ("titulo", 123),
        ("descricao", None),
        ("responsavel", True),
    ],
)
def test_rejeitar_dados_invalidos_durante_conversao(campo, valor_invalido):
    dados = criar_dados_validos()
    dados[campo] = valor_invalido

    with pytest.raises((TypeError, ValueError)):
        dict_para_tarefa(dados)


def test_rejeitar_status_invalido_durante_conversao():
    dados = criar_dados_validos()
    dados["status"] = "Cancelado"

    with pytest.raises((TypeError, ValueError)):
        dict_para_tarefa(dados)


# SALVAR TAREFAS

def test_salvar_multiplas_tarefas(tmp_path):
    caminho = tmp_path / "tarefas.json"
    tarefas = [
        criar_tarefa(1),
        criar_tarefa(2, "Estudar pytest", status="Em andamento"),
    ]

    salvar_tarefas(tarefas, caminho)

    with caminho.open("r", encoding="utf-8") as arquivo:
        resultado = json.load(arquivo)

    assert len(resultado) == 2
    assert resultado[0] == tarefa_para_dict(tarefas[0])
    assert resultado[1] == tarefa_para_dict(tarefas[1])


def test_salvar_lista_vazia(tmp_path):
    caminho = tmp_path / "tarefas.json"

    salvar_tarefas([], caminho)

    with caminho.open("r", encoding="utf-8") as arquivo:
        resultado = json.load(arquivo)

    assert resultado == []


def test_rejeitar_item_invalido_ao_salvar(tmp_path):
    caminho = tmp_path / "tarefas.json"

    with pytest.raises(TypeError):
        salvar_tarefas([criar_tarefa(), "inválido"], caminho)


def test_rejeitar_caminho_sem_permissao_ao_salvar(monkeypatch):
    def abrir_com_erro(*args, **kwargs):
        raise PermissionError("Sem permissão")

    monkeypatch.setattr("builtins.open", abrir_com_erro)

    with pytest.raises(PermissionError):
        salvar_tarefas([criar_tarefa()], "arquivo.json")


# CARREGAR TAREFAS

def test_carregar_multiplas_tarefas(tmp_path):
    caminho = tmp_path / "tarefas.json"
    dados = [
        criar_dados_validos(),
        {
            "id": 2,
            "titulo": "Estudar pytest",
            "descricao": "Criar testes",
            "responsavel": "Carlos",
            "status": "Em andamento",
        },
    ]

    caminho.write_text(
        json.dumps(dados, ensure_ascii=False),
        encoding="utf-8",
    )

    resultado = carregar_tarefas(caminho)

    assert len(resultado) == 2
    assert all(isinstance(item, Tarefa) for item in resultado)
    assert resultado[0].titulo == "Estudar Python"
    assert resultado[1].titulo == "Estudar pytest"
    assert resultado[1].status == "Em andamento"


def test_carregar_lista_vazia(tmp_path):
    caminho = tmp_path / "tarefas.json"
    caminho.write_text("[]", encoding="utf-8")

    resultado = carregar_tarefas(caminho)

    assert resultado == []


def test_criar_json_vazio_quando_arquivo_nao_existir(tmp_path):
    caminho = tmp_path / "tarefas.json"

    resultado = carregar_tarefas(caminho)

    assert resultado == []
    assert caminho.exists()

    with caminho.open("r", encoding="utf-8") as arquivo:
        assert json.load(arquivo) == []


def test_rejeitar_json_malformado(tmp_path):
    caminho = tmp_path / "tarefas.json"
    caminho.write_text("{conteudo inválido", encoding="utf-8")

    with pytest.raises(ValueError):
        carregar_tarefas(caminho)


@pytest.mark.parametrize(
    "conteudo",
    [
        '{"id": 1}',
        '"texto"',
        "123",
        "null",
        "true",
    ],
)
def test_rejeitar_json_que_nao_contenha_uma_lista(tmp_path, conteudo):
    caminho = tmp_path / "tarefas.json"
    caminho.write_text(conteudo, encoding="utf-8")

    with pytest.raises(ValueError):
        carregar_tarefas(caminho)


def test_rejeitar_item_invalido_dentro_da_lista(tmp_path):
    caminho = tmp_path / "tarefas.json"
    dados = [criar_dados_validos(), {"id": 2}]

    caminho.write_text(
        json.dumps(dados, ensure_ascii=False),
        encoding="utf-8",
    )

    with pytest.raises(KeyError):
        carregar_tarefas(caminho)


def test_rejeitar_json_com_status_invalido(tmp_path):
    caminho = tmp_path / "tarefas.json"
    dados = criar_dados_validos()
    dados["status"] = "Cancelado"

    caminho.write_text(
        json.dumps([dados], ensure_ascii=False),
        encoding="utf-8",
    )

    with pytest.raises((TypeError, ValueError)):
        carregar_tarefas(caminho)


def test_tratar_falha_de_permissao_ao_carregar(monkeypatch):
    def abrir_com_erro(*args, **kwargs):
        raise PermissionError("Sem permissão")

    monkeypatch.setattr("builtins.open", abrir_com_erro)

    with pytest.raises(PermissionError):
        carregar_tarefas("arquivo.json")


def test_tratar_falha_de_sistema_ao_carregar(monkeypatch):
    def abrir_com_erro(*args, **kwargs):
        raise OSError("Erro de sistema")

    monkeypatch.setattr("builtins.open", abrir_com_erro)

    with pytest.raises(OSError):
        carregar_tarefas("arquivo.json")


def test_tratar_erro_de_sistema_ao_salvar(monkeypatch):
    def abrir_com_erro(*args, **kwargs):
        raise OSError("Erro de sistema")

    monkeypatch.setattr("builtins.open", abrir_com_erro)

    with pytest.raises(OSError):
        salvar_tarefas([criar_tarefa()], "arquivo.json")


def test_tratar_erro_ao_criar_json_quando_arquivo_nao_existe(
    monkeypatch,
    tmp_path,
):
    caminho = tmp_path / "tarefas.json"
    chamadas = 0

    def abrir_com_erro(*args, **kwargs):
        nonlocal chamadas
        chamadas += 1

        if chamadas == 1:
            raise FileNotFoundError("Arquivo inexistente")

        raise PermissionError("Sem permissão para criar arquivo")

    monkeypatch.setattr("builtins.open", abrir_com_erro)

    with pytest.raises(PermissionError):
        carregar_tarefas(caminho)
