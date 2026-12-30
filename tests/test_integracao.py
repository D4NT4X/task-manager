
import json

from taskmanager.tarefa import Tarefa
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.persistencia import salvar_tarefas, carregar_tarefas


def criar_tarefa(
    id,
    titulo="Estudar Python",
    descricao="Revisar orientação a objetos",
    responsavel="Ana",
    status="Pendente",
):
    tarefa = Tarefa(id, titulo, descricao, responsavel)
    tarefa.status = status
    return tarefa


def test_integracao_cadastro_e_persistencia(tmp_path):
    caminho = tmp_path / "tarefas.json"
    gerenciador = GerenciadorTarefas()

    tarefa = criar_tarefa(1)
    gerenciador.cadastrar_tarefa(tarefa)
    salvar_tarefas(gerenciador.listar_tarefas(), caminho)

    tarefas_carregadas = carregar_tarefas(caminho)

    assert len(tarefas_carregadas) == 1
    assert tarefas_carregadas[0].id == 1
    assert tarefas_carregadas[0].titulo == "Estudar Python"


def test_integracao_atualizacao_e_persistencia(tmp_path):
    caminho = tmp_path / "tarefas.json"
    gerenciador = GerenciadorTarefas()

    gerenciador.cadastrar_tarefa(criar_tarefa(1))
    gerenciador.atualizar_tarefa(
        1,
        titulo="Novo título",
        descricao="Nova descrição",
        responsavel="Carlos",
    )

    salvar_tarefas(gerenciador.listar_tarefas(), caminho)
    tarefas_carregadas = carregar_tarefas(caminho)

    tarefa = tarefas_carregadas[0]

    assert tarefa.titulo == "Novo título"
    assert tarefa.descricao == "Nova descrição"
    assert tarefa.responsavel == "Carlos"


def test_integracao_remocao_e_persistencia(tmp_path):
    caminho = tmp_path / "tarefas.json"
    gerenciador = GerenciadorTarefas()

    gerenciador.cadastrar_tarefa(criar_tarefa(1))
    gerenciador.cadastrar_tarefa(criar_tarefa(2, titulo="Estudar pytest"))

    gerenciador.remover_tarefa(1)

    salvar_tarefas(gerenciador.listar_tarefas(), caminho)
    tarefas_carregadas = carregar_tarefas(caminho)

    assert len(tarefas_carregadas) == 1
    assert tarefas_carregadas[0].id == 2


def test_integracao_preservar_status_apos_salvar_e_carregar(tmp_path):
    caminho = tmp_path / "tarefas.json"
    gerenciador = GerenciadorTarefas()

    tarefa = criar_tarefa(1, status="Concluído")
    gerenciador.cadastrar_tarefa(tarefa)

    salvar_tarefas(gerenciador.listar_tarefas(), caminho)
    tarefas_carregadas = carregar_tarefas(caminho)

    assert tarefas_carregadas[0].status == "Concluído"


def test_integracao_carregar_tarefas_no_gerenciador(tmp_path):
    caminho = tmp_path / "tarefas.json"

    tarefas_originais = [
        criar_tarefa(1),
        criar_tarefa(2, titulo="Estudar pytest", status="Em andamento"),
    ]

    salvar_tarefas(tarefas_originais, caminho)

    tarefas_carregadas = carregar_tarefas(caminho)
    gerenciador = GerenciadorTarefas()
    gerenciador.carregar_tarefas(tarefas_carregadas)

    assert len(gerenciador.listar_tarefas()) == 2
    assert gerenciador.buscar_tarefa_por_id(1) is not None
    assert gerenciador.buscar_tarefa_por_id(2).status == "Em andamento"


def test_integracao_manter_dados_apos_multiplas_operacoes(tmp_path):
    caminho = tmp_path / "tarefas.json"
    gerenciador = GerenciadorTarefas()

    gerenciador.cadastrar_tarefa(criar_tarefa(1))
    gerenciador.cadastrar_tarefa(criar_tarefa(2, titulo="Estudar pytest"))
    gerenciador.atualizar_tarefa(1, responsavel="Carlos")
    gerenciador.remover_tarefa(2)

    salvar_tarefas(gerenciador.listar_tarefas(), caminho)

    tarefas_carregadas = carregar_tarefas(caminho)

    assert len(tarefas_carregadas) == 1
    assert tarefas_carregadas[0].id == 1
    assert tarefas_carregadas[0].responsavel == "Carlos"


def test_integracao_salvar_e_carregar_lista_vazia(tmp_path):
    caminho = tmp_path / "tarefas.json"
    gerenciador = GerenciadorTarefas()

    salvar_tarefas(gerenciador.listar_tarefas(), caminho)

    tarefas_carregadas = carregar_tarefas(caminho)

    assert tarefas_carregadas == []
    assert json.loads(caminho.read_text(encoding="utf-8")) == []
