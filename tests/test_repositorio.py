import json
import sqlite3
from datetime import datetime, timedelta

import pytest

from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.persistencia import dict_para_tarefa, tarefa_para_dict
from taskmanager.repositorio import CATEGORIAS_PADRAO, RepositorioTarefas
from taskmanager.tarefa import Tarefa


def criar_gerenciador(tmp_path):
    return GerenciadorTarefas(RepositorioTarefas(tmp_path / "taskmanager.db"))


def test_categorias_padrao_semeadas(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    assert gerenciador.listar_categorias() == list(CATEGORIAS_PADRAO)


def test_adicionar_categoria_propria_normalizada_e_unica(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)

    assert gerenciador.adicionar_categoria("  Projetos   Pessoais ") == "Projetos Pessoais"
    assert "Projetos Pessoais" in gerenciador.listar_categorias()

    with pytest.raises(ValueError):
        gerenciador.adicionar_categoria("projetos pessoais")
    with pytest.raises(ValueError):
        gerenciador.adicionar_categoria("   ")


def test_tarefa_com_categoria_inexistente_e_rejeitada(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    with pytest.raises(ValueError):
        gerenciador.criar_tarefa("T", "D", "Ana", categoria="Não Existe")
    assert gerenciador.listar_tarefas() == []


def test_categoria_e_casada_sem_diferenciar_caixa(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = gerenciador.criar_tarefa("T", "D", "Ana", categoria="trabalho")
    assert tarefa.categoria == "Trabalho"
    assert gerenciador.buscar_tarefa_por_id(tarefa.id).categoria == "Trabalho"


def test_id_gerado_pelo_banco_e_campos_novos(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    prazo = datetime(2030, 1, 31, 9, 0)

    tarefa = gerenciador.criar_tarefa(
        "Revisar relatório", "Conferir números", "Ana",
        prazo=prazo, prioridade="Alta", categoria="Trabalho",
    )

    assert tarefa.id > 0
    gravada = gerenciador.buscar_tarefa_por_id(tarefa.id)
    assert gravada.prazo == prazo
    assert gravada.prioridade == "Alta"
    assert gravada.categoria == "Trabalho"
    assert gravada.criada_em is not None
    assert gravada.concluida_em is None


def test_dados_persistem_ao_reabrir_o_banco(tmp_path):
    caminho = tmp_path / "taskmanager.db"
    primeiro = GerenciadorTarefas(RepositorioTarefas(caminho))
    primeiro.criar_tarefa("Persistir", "Fechar e abrir", "Ana")
    primeiro.fechar()

    segundo = GerenciadorTarefas(RepositorioTarefas(caminho))
    assert [t.titulo for t in segundo.listar_tarefas()] == ["Persistir"]
    # Categorias padrão não duplicam ao reabrir.
    assert segundo.listar_categorias() == list(CATEGORIAS_PADRAO)


def test_ordenacao_vencidas_prazo_prioridade(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    agora = datetime.now()
    gerenciador.criar_tarefa("Sem prazo baixa", "D", "Ana", prioridade="Baixa")
    gerenciador.criar_tarefa(
        "Futura", "D", "Ana", prazo=agora + timedelta(days=2), prioridade="Alta"
    )
    gerenciador.criar_tarefa(
        "Vencida recente", "D", "Ana",
        prazo=agora - timedelta(hours=1), prioridade="Baixa",
    )
    gerenciador.criar_tarefa(
        "Vencida antiga", "D", "Ana",
        prazo=agora - timedelta(days=3), prioridade="Baixa",
    )
    gerenciador.criar_tarefa("Sem prazo alta", "D", "Ana", prioridade="Alta")

    titulos = [t.titulo for t in gerenciador.listar_tarefas()]
    assert titulos == [
        "Vencida antiga",
        "Vencida recente",
        "Futura",
        "Sem prazo alta",
        "Sem prazo baixa",
    ]


def test_vencidas_e_vencendo(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    agora = datetime.now()
    gerenciador.criar_tarefa("Vencida", "D", "Ana", prazo=agora - timedelta(hours=2))
    gerenciador.criar_tarefa("Vence logo", "D", "Ana", prazo=agora + timedelta(hours=3))
    gerenciador.criar_tarefa("Longe", "D", "Ana", prazo=agora + timedelta(days=30))
    concluida = gerenciador.criar_tarefa(
        "Concluída vencida", "D", "Ana", prazo=agora - timedelta(days=1)
    )
    gerenciador.atualizar_tarefa(concluida.id, status="Concluído")

    assert [t.titulo for t in gerenciador.tarefas_vencidas()] == ["Vencida"]
    assert [t.titulo for t in gerenciador.tarefas_vencendo()] == [
        "Vencida", "Vence logo",
    ]


def test_concluir_grava_concluida_em_e_reabrir_limpa(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = gerenciador.criar_tarefa("T", "D", "Ana")

    concluida = gerenciador.atualizar_tarefa(tarefa.id, status="Concluído")
    assert concluida.concluida_em is not None

    reaberta = gerenciador.atualizar_tarefa(tarefa.id, status="Em andamento")
    assert reaberta.concluida_em is None


def test_atualizar_prazo_prioridade_categoria_e_limpar_prazo(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = gerenciador.criar_tarefa("T", "D", "Ana")
    prazo = datetime(2030, 6, 1, 18, 30)

    atualizada = gerenciador.atualizar_tarefa(
        tarefa.id, prazo=prazo, prioridade="Alta", categoria="Estudos"
    )
    assert atualizada.prazo == prazo
    assert atualizada.prioridade == "Alta"
    assert atualizada.categoria == "Estudos"

    # Sem informar prazo, ele é mantido; com None, é limpo.
    assert gerenciador.atualizar_tarefa(tarefa.id, titulo="Outro").prazo == prazo
    assert gerenciador.atualizar_tarefa(tarefa.id, prazo=None).prazo is None


def test_banco_recusa_status_e_prioridade_invalidos(tmp_path):
    caminho = tmp_path / "taskmanager.db"
    gerenciador = GerenciadorTarefas(RepositorioTarefas(caminho))
    gerenciador.criar_tarefa("T", "D", "Ana")
    gerenciador.fechar()

    # Mesmo escrevendo SQL direto, o CHECK do schema barra valor inválido.
    conexao = sqlite3.connect(caminho)
    with pytest.raises(sqlite3.IntegrityError):
        conexao.execute("UPDATE tarefas SET status = 'Feito'")
    with pytest.raises(sqlite3.IntegrityError):
        conexao.execute("UPDATE tarefas SET prioridade = 'Urgente'")
    conexao.close()


def test_migracao_json_legado_preserva_ids_e_status(tmp_path):
    caminho_json = tmp_path / "tarefas.json"
    legado = [
        {"id": 7, "titulo": "Antiga", "descricao": "Do JSON",
         "responsavel": "Ana", "status": "Em andamento"},
        {"id": 12, "titulo": "Feita", "descricao": "Do JSON",
         "responsavel": "Ana", "status": "Concluído"},
    ]
    caminho_json.write_text(json.dumps(legado), encoding="utf-8")
    conteudo_original = caminho_json.read_text(encoding="utf-8")

    gerenciador = criar_gerenciador(tmp_path)
    importadas = gerenciador.migrar_json_legado(caminho_json)

    assert importadas == 2
    tarefas = {t.id: t for t in gerenciador.listar_tarefas()}
    assert tarefas[7].status == "Em andamento"
    assert tarefas[12].status == "Concluído"
    assert tarefas[7].prioridade == "Média"
    assert tarefas[7].categoria == "Pessoal"
    # O JSON fica intacto como backup.
    assert caminho_json.read_text(encoding="utf-8") == conteudo_original

    # Rodar a migração de novo não duplica nada.
    assert gerenciador.migrar_json_legado(caminho_json) == 0
    assert len(gerenciador.listar_tarefas()) == 2

    # Cadastro novo depois da migração não colide com os IDs importados.
    nova = gerenciador.criar_tarefa("Nova", "D", "Ana")
    assert nova.id > 12


def test_migracao_sem_json_ou_com_banco_ocupado_nao_faz_nada(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    assert gerenciador.migrar_json_legado(tmp_path / "nao-existe.json") == 0

    gerenciador.criar_tarefa("Já existe", "D", "Ana")
    caminho_json = tmp_path / "tarefas.json"
    caminho_json.write_text(
        json.dumps([{"id": 1, "titulo": "Legada", "descricao": "D",
                     "responsavel": "Ana", "status": "Pendente"}]),
        encoding="utf-8",
    )
    assert gerenciador.migrar_json_legado(caminho_json) == 0
    assert [t.titulo for t in gerenciador.listar_tarefas()] == ["Já existe"]


def test_migracao_nao_ressuscita_tarefa_apagada(tmp_path):
    # Regressão: apagar todas as tarefas e reabrir não pode importar o
    # JSON antigo de novo. A migração acontece uma vez só.
    caminho_json = tmp_path / "tarefas.json"
    caminho_json.write_text(
        json.dumps([{"id": 1, "titulo": "Antiga", "descricao": "D",
                     "responsavel": "Ana", "status": "Pendente"}]),
        encoding="utf-8",
    )
    gerenciador = criar_gerenciador(tmp_path)
    assert gerenciador.migrar_json_legado(caminho_json) == 1

    gerenciador.remover_tarefa(1)
    assert gerenciador.listar_tarefas() == []

    # Reabrir o programa (novo gerenciador sobre o mesmo banco).
    reaberto = criar_gerenciador(tmp_path)
    assert reaberto.migrar_json_legado(caminho_json) == 0
    assert reaberto.listar_tarefas() == []


def test_banco_ja_em_uso_nao_importa_json_depois_de_zerar(tmp_path):
    # Quem já usava o banco antes desta correção: a primeira abertura
    # marca a migração como encerrada, e zerar a lista depois também
    # não ressuscita o JSON antigo.
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = gerenciador.criar_tarefa("Atual", "D", "Ana")
    caminho_json = tmp_path / "tarefas.json"
    caminho_json.write_text(
        json.dumps([{"id": 1, "titulo": "Antiga", "descricao": "D",
                     "responsavel": "Ana", "status": "Pendente"}]),
        encoding="utf-8",
    )
    assert gerenciador.migrar_json_legado(caminho_json) == 0

    gerenciador.remover_tarefa(tarefa.id)
    reaberto = criar_gerenciador(tmp_path)
    assert reaberto.migrar_json_legado(caminho_json) == 0
    assert reaberto.listar_tarefas() == []


def test_dict_legado_e_dict_atual_convertem(tmp_path):
    legada = dict_para_tarefa({
        "id": 3, "titulo": "Antiga", "descricao": "D",
        "responsavel": "Ana", "status": "Pendente",
    })
    assert legada.prioridade == "Média"
    assert legada.categoria == "Pessoal"
    assert legada.prazo is None

    atual = Tarefa(
        4, "Nova", "D", "Ana", prazo=datetime(2030, 1, 1, 9, 0),
        prioridade="Alta", categoria="Casa",
    )
    convertida = dict_para_tarefa(tarefa_para_dict(atual))
    assert convertida.prazo == atual.prazo
    assert convertida.prioridade == "Alta"
    assert convertida.categoria == "Casa"
