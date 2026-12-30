
import pytest

import taskmanager.cli as cli
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.tarefa import Tarefa


def criar_tarefa(id=1, titulo="Estudar Python"):
    return Tarefa(id, titulo, "Revisar conceitos", "Ana")


def fornecer_entradas(monkeypatch, entradas):
    iterator = iter(entradas)
    monkeypatch.setattr("builtins.input", lambda *_: next(iterator))


# OPÇÃO CADASTRAR

def test_opcao_cadastrar_com_sucesso(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["1", "estudar python", "revisar testes", "ana silva"],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is True
    tarefa = gerenciador.buscar_tarefa_por_id(1)
    assert tarefa is not None
    assert tarefa.titulo == "Estudar Python"
    assert tarefa.descricao == "Revisar testes"
    assert tarefa.responsavel == "Ana silva"
    assert "Estudar Python" in capsys.readouterr().out


def test_opcao_cadastrar_rejeita_id_duplicado(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(
        monkeypatch,
        ["1", "outra tarefa", "descrição", "carlos"],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is False
    assert len(gerenciador.listar_tarefas()) == 1
    assert "ERRO:" in capsys.readouterr().out


def test_opcao_cadastrar_rejeita_id_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["abc", "título", "descrição", "responsável"],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is False
    assert gerenciador.listar_tarefas() == []
    assert "ERRO:" in capsys.readouterr().out


def test_opcao_cadastrar_rejeita_texto_vazio(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["1", "   ", "descrição", "ana"],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is False
    assert gerenciador.listar_tarefas() == []
    assert "ERRO:" in capsys.readouterr().out


# OPÇÃO LISTAR
def test_opcao_listar_sem_tarefas(capsys):
    gerenciador = GerenciadorTarefas()

    cli.opcao_listar(gerenciador)

    assert "NENHUMA TAREFA CADASTRADA" in capsys.readouterr().out


def test_opcao_listar_com_tarefas(capsys):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    cli.opcao_listar(gerenciador)

    assert "Estudar Python" in capsys.readouterr().out


# OPÇÃO BUSCAR

def test_opcao_buscar_tarefa_existente(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())
    fornecer_entradas(monkeypatch, ["1"])

    cli.opcao_buscar(gerenciador)

    assert "Estudar Python" in capsys.readouterr().out


def test_opcao_buscar_tarefa_inexistente(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["99"])

    cli.opcao_buscar(gerenciador)

    assert "ID NÃO EXISTENTE" in capsys.readouterr().out


def test_opcao_buscar_id_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["abc"])

    cli.opcao_buscar(gerenciador)

    assert "ERRO:" in capsys.readouterr().out


# OPÇÃO ATUALIZAR

def test_opcao_atualizar_tarefa_com_sucesso(monkeypatch):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(
        monkeypatch,
        ["1", "Carlos", "Novo título", "Nova descrição", ""],
    )

    resultado = cli.opcao_atualizar(gerenciador)

    tarefa = gerenciador.buscar_tarefa_por_id(1)

    assert resultado is True
    assert tarefa.responsavel == "Carlos"
    assert tarefa.titulo == "Novo título"
    assert tarefa.descricao == "Nova descrição"


def test_opcao_atualizar_preserva_campos_vazios(monkeypatch):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(monkeypatch, ["1", "", "Novo título", "", ""])

    resultado = cli.opcao_atualizar(gerenciador)

    tarefa = gerenciador.buscar_tarefa_por_id(1)

    assert resultado is True
    assert tarefa.titulo == "Novo título"
    assert tarefa.descricao == "Revisar conceitos"
    assert tarefa.responsavel == "Ana"


def test_opcao_atualizar_id_inexistente(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["99"])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    assert "NÃO ENCONTRADA" in capsys.readouterr().out


def test_opcao_atualizar_sem_novas_informacoes(monkeypatch):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(monkeypatch, ["1", "", "", "", ""])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    assert gerenciador.buscar_tarefa_por_id(1).titulo == "Estudar Python"


def test_opcao_atualizar_com_valor_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(monkeypatch, ["1", "", "", "   ", ""])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    assert gerenciador.buscar_tarefa_por_id(1).descricao == "Revisar conceitos"
    assert "ERRO:" in capsys.readouterr().out


def test_opcao_atualizar_id_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["abc"])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    assert "ERRO:" in capsys.readouterr().out


# OPÇÃO REMOVER

def test_opcao_remover_tarefa_existente(monkeypatch):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())
    fornecer_entradas(monkeypatch, ["1"])

    resultado = cli.opcao_remover(gerenciador)

    assert resultado is True
    assert gerenciador.buscar_tarefa_por_id(1) is None


def test_opcao_remover_tarefa_inexistente(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["99"])

    resultado = cli.opcao_remover(gerenciador)

    assert resultado is False
    assert "ERRO:" in capsys.readouterr().out


def test_opcao_remover_id_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["abc"])

    resultado = cli.opcao_remover(gerenciador)

    assert resultado is False
    assert "ERRO:" in capsys.readouterr().out


# MENU

def test_menu_encerrar_salva_lista(monkeypatch, tmp_path):
    caminho = tmp_path / "tarefas.json"
    chamadas_salvar = []

    monkeypatch.setattr(cli, "TAREFAS_FILE", caminho)
    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [])
    monkeypatch.setattr(
        cli,
        "salvar_tarefas",
        lambda tarefas, arquivo: chamadas_salvar.append((list(tarefas), arquivo)),
    )
    fornecer_entradas(monkeypatch, ["0"])

    cli.menu()

    assert len(chamadas_salvar) == 1
    assert chamadas_salvar[0] == ([], caminho)


def test_menu_cadastrar_e_salvar(monkeypatch, tmp_path, capsys):
    caminho = tmp_path / "tarefas.json"
    chamadas_salvar = []

    monkeypatch.setattr(cli, "TAREFAS_FILE", caminho)
    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [])
    monkeypatch.setattr(
        cli,
        "salvar_tarefas",
        lambda tarefas, arquivo: chamadas_salvar.append(list(tarefas)),
    )
    fornecer_entradas(
        monkeypatch,
        ["1", "1", "estudar python", "revisar testes", "ana", "0"],
    )

    cli.menu()

    assert len(chamadas_salvar) == 2
    assert len(chamadas_salvar[0]) == 1
    assert "TAREFA CADASTRADA COM SUCESSO" in capsys.readouterr().out


def test_menu_trata_erro_ao_carregar(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "carregar_tarefas",
        lambda _: (_ for _ in ()).throw(OSError("Falha de leitura")),
    )

    cli.menu()

    assert "Falha de leitura" in capsys.readouterr().out


def test_menu_opcao_invalida_e_depois_sair(monkeypatch, capsys):
    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [])
    monkeypatch.setattr(cli, "salvar_tarefas", lambda *_: None)
    fornecer_entradas(monkeypatch, ["99", "0"])

    cli.menu()

    assert "OPÇÃO INVÁLIDA" in capsys.readouterr().out


def test_menu_entrada_nao_numerica_e_depois_sair(monkeypatch, capsys):
    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [])
    monkeypatch.setattr(cli, "salvar_tarefas", lambda *_: None)
    fornecer_entradas(monkeypatch, ["abc", "0"])

    cli.menu()

    assert "ERRO:" in capsys.readouterr().out


def test_menu_salva_apos_atualizacao_e_remocao(monkeypatch):
    caminho = object()
    tarefa = criar_tarefa()
    chamadas_salvar = []

    monkeypatch.setattr(cli, "TAREFAS_FILE", caminho)
    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [tarefa])
    monkeypatch.setattr(
        cli,
        "salvar_tarefas",
        lambda tarefas, arquivo: chamadas_salvar.append(
            ([item.id for item in tarefas], arquivo)
        ),
    )
    fornecer_entradas(
        monkeypatch,
        ["4", "1", "", "Novo título", "", "", "5", "1", "0"],
    )

    cli.menu()

    assert chamadas_salvar == [
        ([1], caminho),
        ([], caminho),
        ([], caminho),
    ]



def test_menu_trata_erro_ao_salvar(monkeypatch, capsys):
    chamadas = 0

    def salvar_com_falha_na_primeira_tentativa(*args):
        nonlocal chamadas
        chamadas += 1

        if chamadas == 1:
            raise PermissionError("Sem permissão")

    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [])
    monkeypatch.setattr(cli, "salvar_tarefas", salvar_com_falha_na_primeira_tentativa)
    fornecer_entradas(monkeypatch, ["0", "0"])

    cli.menu()

    assert chamadas == 2
    assert "Sem permissão" in capsys.readouterr().out


def test_menu_despacha_listagem_busca_e_trata_falhas(
    monkeypatch,
    capsys,
):
    tarefa = criar_tarefa()
    monkeypatch.setattr(cli, "carregar_tarefas", lambda _: [tarefa])
    monkeypatch.setattr(cli, "salvar_tarefas", lambda *_: None)

    fornecer_entradas(
        monkeypatch,
        [
            "2",       # Listar
            "3", "1",  # Buscar tarefa existente
            "4", "99", # Atualizar tarefa inexistente
            "5", "99", # Remover tarefa inexistente
            "1", "abc", # Cadastro com ID inválido
            "0",       # Sair
        ],
    )

    cli.menu()

    saida = capsys.readouterr().out

    assert "Estudar Python" in saida
    assert "NÃO ENCONTRADA" in saida
    assert "ERRO:" in saida

def test_opcao_atualizar_com_dados_iguais_retorna_false(monkeypatch):
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()
    gerenciador.cadastrar_tarefa(tarefa)

    fornecer_entradas(
        monkeypatch,
        ["1", "Ana", "Estudar Python", "Revisar conceitos", ""]
    )

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    assert tarefa.responsavel == "Ana"
    assert tarefa.titulo == "Estudar Python"
    assert tarefa.descricao == "Revisar conceitos"

def test_opcao_atualizar_status(monkeypatch):
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()
    gerenciador.cadastrar_tarefa(tarefa)

    fornecer_entradas(monkeypatch, ["1", "", "", "", "Concluído"])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is True
    assert tarefa.status == "Concluído"
