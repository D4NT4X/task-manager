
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
        ["Estudar SQL", "revisar testes de API", "ana silva",
         "31/12/2030 09:00", "1 hora", "alta", "Estudos"],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is True
    tarefas = gerenciador.listar_tarefas()
    assert len(tarefas) == 1
    tarefa = tarefas[0]
    assert tarefa.id > 0  # ID gerado pelo banco, sem pedir ao usuário
    # O texto fica como foi digitado, sem .title()/.capitalize().
    assert tarefa.titulo == "Estudar SQL"
    assert tarefa.descricao == "revisar testes de API"
    assert tarefa.responsavel == "ana silva"
    assert tarefa.lembrete_minutos_antes == 60
    assert tarefa.prazo is not None and tarefa.prazo.year == 2030
    assert tarefa.prioridade == "Alta"
    assert tarefa.categoria == "Estudos"
    assert "Estudar SQL" in capsys.readouterr().out


def test_opcao_cadastrar_com_padroes_ao_pressionar_enter(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["tarefa simples", "descrição", "carlos", "", "", ""],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is True
    tarefa = gerenciador.listar_tarefas()[0]
    assert tarefa.prazo is None
    assert tarefa.prioridade == "Média"
    assert tarefa.categoria == "Pessoal"


def test_opcao_cadastrar_rejeita_prazo_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["título", "descrição", "responsável", "amanhã de manhã", "", ""],
    )

    resultado = cli.opcao_cadastrar(gerenciador)

    assert resultado is False
    assert gerenciador.listar_tarefas() == []
    assert "ERRO:" in capsys.readouterr().out


def test_opcao_cadastrar_rejeita_texto_vazio(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["   ", "descrição", "ana"],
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
        ["1", "Carlos", "Novo título", "Nova descrição", "", "", "", "", ""],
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

    fornecer_entradas(monkeypatch, ["1", "", "Novo título", "", "", "", "", "", ""])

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

    fornecer_entradas(monkeypatch, ["1", "", "", "", "", "", "", "", ""])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    assert gerenciador.buscar_tarefa_por_id(1).titulo == "Estudar Python"


def test_opcao_atualizar_com_valor_invalido(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(monkeypatch, ["1", "", "", "   ", "", "", "", "", ""])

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

def test_menu_encerrar_sem_tarefas(monkeypatch):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["0"])

    cli.menu(gerenciador)

    assert gerenciador.listar_tarefas() == []


def test_menu_cadastrar_grava_no_banco(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(
        monkeypatch,
        ["1", "estudar python", "revisar testes", "ana", "", "", "", "0"],
    )

    cli.menu(gerenciador)

    assert len(gerenciador.listar_tarefas()) == 1
    assert "TAREFA CADASTRADA COM SUCESSO" in capsys.readouterr().out


def test_menu_trata_erro_ao_abrir_banco(monkeypatch, capsys):
    def falhar():
        raise OSError("Falha de leitura")

    monkeypatch.setattr(cli, "criar_gerenciador_padrao", falhar)

    cli.menu()

    assert "Falha de leitura" in capsys.readouterr().out


def test_menu_opcao_invalida_e_depois_sair(monkeypatch, capsys):
    fornecer_entradas(monkeypatch, ["99", "0"])

    cli.menu(GerenciadorTarefas())

    assert "OPÇÃO INVÁLIDA" in capsys.readouterr().out


def test_menu_entrada_nao_numerica_e_depois_sair(monkeypatch, capsys):
    fornecer_entradas(monkeypatch, ["abc", "0"])

    cli.menu(GerenciadorTarefas())

    assert "ERRO:" in capsys.readouterr().out


def test_menu_atualizacao_e_remocao(monkeypatch):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())
    fornecer_entradas(
        monkeypatch,
        ["4", "1", "", "Novo título", "", "", "", "", "", "", "5", "1", "0"],
    )

    cli.menu(gerenciador)

    assert gerenciador.listar_tarefas() == []


def test_menu_adicionar_categoria(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["6", "Projetos", "0"])

    cli.menu(gerenciador)

    assert "Projetos" in gerenciador.listar_categorias()
    assert "ADICIONADA" in capsys.readouterr().out


def test_menu_despacha_listagem_busca_e_trata_falhas(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    gerenciador.cadastrar_tarefa(criar_tarefa())

    fornecer_entradas(
        monkeypatch,
        [
            "2",        # Listar
            "3", "1",   # Buscar tarefa existente
            "4", "99",  # Atualizar tarefa inexistente
            "5", "99",  # Remover tarefa inexistente
            "1", "   ", # Cadastro com título vazio
            "0",        # Sair
        ],
    )

    cli.menu(gerenciador)

    saida = capsys.readouterr().out
    assert "Estudar Python" in saida
    assert "NÃO ENCONTRADA" in saida
    assert "ERRO:" in saida


def test_opcao_adicionar_categoria_duplicada(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, ["Trabalho"])

    resultado = cli.opcao_adicionar_categoria(gerenciador)

    assert resultado is False
    assert "ERRO:" in capsys.readouterr().out


def test_opcao_atualizar_com_dados_iguais_retorna_false(monkeypatch):
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()
    gerenciador.cadastrar_tarefa(tarefa)

    fornecer_entradas(
        monkeypatch,
        ["1", "Ana", "Estudar Python", "Revisar conceitos", "", "", "", "", ""]
    )

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is False
    gravada = gerenciador.buscar_tarefa_por_id(1)
    assert gravada.responsavel == "Ana"
    assert gravada.titulo == "Estudar Python"
    assert gravada.descricao == "Revisar conceitos"

def test_opcao_atualizar_status(monkeypatch):
    gerenciador = GerenciadorTarefas()
    tarefa = criar_tarefa()
    gerenciador.cadastrar_tarefa(tarefa)

    fornecer_entradas(monkeypatch, ["1", "", "", "", "Concluído", "", "", "", ""])

    resultado = cli.opcao_atualizar(gerenciador)

    assert resultado is True
    gravada = gerenciador.buscar_tarefa_por_id(1)
    assert gravada.status == "Concluído"
    assert gravada.concluida_em is not None
