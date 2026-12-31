"""Testes da fase backup automático / arquivar / gerador de token."""

import logging
import sqlite3
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

import taskmanager.api.main as main
import taskmanager.cli as cli
from taskmanager.api.dependencies import get_gerenciador
from taskmanager.config import ler_arquivo_env
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.repositorio import BACKUPS_MANTIDOS, RepositorioTarefas
from taskmanager.tarefa import Tarefa


def criar_gerenciador(tmp_path):
    return GerenciadorTarefas(RepositorioTarefas(tmp_path / "taskmanager.db"))


def arquivo_backup_do_dia(tmp_path):
    return tmp_path / "backups" / f"taskmanager-{date.today().isoformat()}.db"


def titulos_no_backup(caminho):
    conexao = sqlite3.connect(caminho)
    try:
        return [linha[0] for linha in conexao.execute(
            "SELECT titulo FROM tarefas ORDER BY id"
        )]
    finally:
        conexao.close()


# -- backup automático ----------------------------------------------------

def test_backup_criado_e_atualizado_a_cada_alteracao(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    backup = arquivo_backup_do_dia(tmp_path)
    assert not backup.exists()

    tarefa = gerenciador.criar_tarefa("Primeira", "D", "Ana")
    assert backup.exists()
    assert titulos_no_backup(backup) == ["Primeira"]

    gerenciador.atualizar_tarefa(tarefa.id, titulo="Editada")
    assert titulos_no_backup(backup) == ["Editada"]

    gerenciador.adicionar_categoria("Projetos")
    conexao = sqlite3.connect(backup)
    categorias = [linha[0] for linha in conexao.execute(
        "SELECT nome FROM categorias"
    )]
    conexao.close()
    assert "Projetos" in categorias

    gerenciador.remover_tarefa(tarefa.id)
    assert titulos_no_backup(backup) == []

    # Um arquivo só por dia, sem temporários esquecidos.
    arquivos = list((tmp_path / "backups").iterdir())
    assert arquivos == [backup]


def test_backup_retencao_mantem_ultimos_7_dias(tmp_path):
    pasta = tmp_path / "backups"
    pasta.mkdir()
    hoje = date.today()
    for dias_atras in range(1, 11):
        dia = hoje - timedelta(days=dias_atras)
        (pasta / f"taskmanager-{dia.isoformat()}.db").write_bytes(b"antigo")
    (pasta / "outro-arquivo.txt").write_text("não mexer", encoding="utf-8")

    gerenciador = criar_gerenciador(tmp_path)
    gerenciador.criar_tarefa("T", "D", "Ana")

    restantes = sorted(
        arquivo.name for arquivo in pasta.glob("taskmanager-*.db")
    )
    assert len(restantes) == BACKUPS_MANTIDOS
    assert arquivo_backup_do_dia(tmp_path).name in restantes
    # Os mais antigos foram apagados; arquivo alheio fica intacto.
    assert f"taskmanager-{(hoje - timedelta(days=10)).isoformat()}.db" \
        not in restantes
    assert (pasta / "outro-arquivo.txt").exists()


def test_falha_de_backup_nao_quebra_operacao(tmp_path, monkeypatch, caplog):
    gerenciador = criar_gerenciador(tmp_path)

    def falhar(hoje):
        raise OSError("disco cheio")

    monkeypatch.setattr(gerenciador.repositorio, "_gravar_backup", falhar)
    with caplog.at_level(logging.WARNING):
        tarefa = gerenciador.criar_tarefa("Sobrevive", "D", "Ana")

    assert gerenciador.buscar_tarefa_por_id(tarefa.id).titulo == "Sobrevive"
    assert "backup" in caplog.text.lower()


def test_banco_em_memoria_nao_gera_backup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    gerenciador = GerenciadorTarefas()
    gerenciador.criar_tarefa("T", "D", "Ana")
    assert gerenciador.repositorio.fazer_backup() is None
    assert list(tmp_path.iterdir()) == []


# -- arquivar -------------------------------------------------------------

def concluir(gerenciador, titulo="T", concluida_em=None):
    tarefa = gerenciador.criar_tarefa(titulo, "D", "Ana")
    gerenciador.atualizar_tarefa(tarefa.id, status="Concluído")
    if concluida_em is not None:
        gravada = gerenciador.buscar_tarefa_por_id(tarefa.id)
        gravada.concluida_em = concluida_em
        gerenciador.repositorio.atualizar(gravada)
    return tarefa


def test_arquivar_manual_some_da_lista_e_desarquiva(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = concluir(gerenciador)
    aberta = gerenciador.criar_tarefa("Aberta", "D", "Ana")

    arquivada = gerenciador.arquivar_tarefa(tarefa.id)
    assert arquivada.arquivada is True
    assert [t.id for t in gerenciador.listar_tarefas()] == [aberta.id]
    assert [t.id for t in gerenciador.listar_tarefas(arquivadas=True)] \
        == [tarefa.id]
    # Nada foi apagado: continua buscável pelo ID.
    assert gerenciador.buscar_tarefa_por_id(tarefa.id) is not None

    gerenciador.desarquivar_tarefa(tarefa.id)
    assert tarefa.id in [t.id for t in gerenciador.listar_tarefas()]
    assert gerenciador.listar_tarefas(arquivadas=True) == []


def test_arquivar_tarefa_nao_concluida_e_rejeitado(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = gerenciador.criar_tarefa("Aberta", "D", "Ana")
    with pytest.raises(ValueError):
        gerenciador.arquivar_tarefa(tarefa.id)
    with pytest.raises(ValueError):
        gerenciador.arquivar_tarefa(9999)


def test_arquivamento_automatico_apos_7_dias(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    antiga = concluir(
        gerenciador, "Antiga",
        concluida_em=datetime.now() - timedelta(days=8),
    )
    recente = concluir(
        gerenciador, "Recente",
        concluida_em=datetime.now() - timedelta(days=6),
    )

    # A listagem dispara a verificação automática.
    ids_ativas = [t.id for t in gerenciador.listar_tarefas()]
    assert antiga.id not in ids_ativas
    assert recente.id in ids_ativas
    assert [t.id for t in gerenciador.listar_tarefas(arquivadas=True)] \
        == [antiga.id]


def test_reabrir_tarefa_arquivada_desarquiva(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = concluir(gerenciador)
    gerenciador.arquivar_tarefa(tarefa.id)

    reaberta = gerenciador.atualizar_tarefa(tarefa.id, status="Pendente")
    assert reaberta.arquivada is False
    assert reaberta.concluida_em is None
    assert tarefa.id in [t.id for t in gerenciador.listar_tarefas()]


def test_schema_antigo_ganha_coluna_arquivada(tmp_path):
    caminho = tmp_path / "antigo.db"
    conexao = sqlite3.connect(caminho)
    conexao.executescript("""
        CREATE TABLE categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE COLLATE NOCASE
        );
        CREATE TABLE tarefas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            responsavel TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pendente',
            prioridade TEXT NOT NULL DEFAULT 'Média',
            categoria_id INTEGER NOT NULL REFERENCES categorias(id),
            prazo TEXT,
            criada_em TEXT NOT NULL,
            concluida_em TEXT
        );
        INSERT INTO categorias (nome) VALUES ('Pessoal');
        INSERT INTO tarefas (titulo, descricao, responsavel, categoria_id,
                             criada_em)
        VALUES ('Do banco antigo', 'D', 'Ana', 1, '2026-12-01T09:00:00');
    """)
    conexao.commit()
    conexao.close()

    gerenciador = GerenciadorTarefas(RepositorioTarefas(caminho))
    tarefas = gerenciador.listar_tarefas()
    assert [t.titulo for t in tarefas] == ["Do banco antigo"]
    assert tarefas[0].arquivada is False


# -- API de arquivadas ----------------------------------------------------

@pytest.fixture
def client(tmp_path):
    gerenciador = criar_gerenciador(tmp_path)
    main.app.dependency_overrides[get_gerenciador] = lambda: gerenciador
    with TestClient(main.app) as cliente:
        yield cliente
    main.app.dependency_overrides.clear()
    gerenciador.fechar()


def test_api_arquivar_listar_e_desarquivar(client):
    criada = client.post("/tarefas", json={
        "titulo": "T", "descricao": "D", "responsavel": "Ana",
    }).json()
    assert criada["arquivada"] is False

    # Não concluída não arquiva.
    resposta = client.post(f"/tarefas/{criada['id']}/arquivar")
    assert resposta.status_code == 422

    client.put(f"/tarefas/{criada['id']}", json={"status": "Concluído"})
    resposta = client.post(f"/tarefas/{criada['id']}/arquivar")
    assert resposta.status_code == 200
    assert resposta.json()["arquivada"] is True

    assert client.get("/tarefas").json() == []
    arquivadas = client.get("/tarefas", params={"arquivadas": True}).json()
    assert [t["id"] for t in arquivadas] == [criada["id"]]

    resposta = client.post(f"/tarefas/{criada['id']}/desarquivar")
    assert resposta.json()["arquivada"] is False
    assert len(client.get("/tarefas").json()) == 1

    assert client.post("/tarefas/9999/arquivar").status_code == 404


def test_api_arquivar_exige_token_quando_configurado(client, monkeypatch):
    monkeypatch.setenv("TASKMANAGER_TOKEN", "token-secreto-de-teste")
    assert client.post("/tarefas/1/arquivar").status_code == 401
    assert client.get("/tarefas", params={"arquivadas": True}).status_code == 401


# -- CLI: arquivar ---------------------------------------------------------

def alimentar(monkeypatch, respostas):
    iterador = iter(respostas)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(iterador))


def test_cli_arquivar_e_desarquivar(tmp_path, monkeypatch, capsys):
    gerenciador = criar_gerenciador(tmp_path)
    tarefa = concluir(gerenciador, "Para arquivar")

    alimentar(monkeypatch, [str(tarefa.id)])
    assert cli.opcao_arquivar(gerenciador) is True
    assert gerenciador.listar_tarefas() == []

    alimentar(monkeypatch, [str(tarefa.id)])
    assert cli.opcao_arquivadas(gerenciador) is True
    assert [t.id for t in gerenciador.listar_tarefas()] == [tarefa.id]
    assert "DESARQUIVADA" in capsys.readouterr().out


# -- gerador de token ------------------------------------------------------

def test_gerar_token_cria_env_e_mostra_no_terminal(tmp_path, capsys):
    caminho = tmp_path / ".env"
    token = cli.gerar_token(caminho)

    assert token and len(token) >= 32
    assert ler_arquivo_env(caminho)["TASKMANAGER_TOKEN"] == token
    saida = capsys.readouterr().out
    assert token in saida


def test_gerar_token_preserva_outras_linhas(tmp_path, monkeypatch):
    caminho = tmp_path / ".env"
    caminho.write_text(
        "# comentário\nOUTRA_COISA=valor\nTASKMANAGER_TOKEN=antigo\n",
        encoding="utf-8",
    )
    alimentar(monkeypatch, ["s"])
    token = cli.gerar_token(caminho)

    conteudo = caminho.read_text(encoding="utf-8")
    assert "# comentário" in conteudo
    assert "OUTRA_COISA=valor" in conteudo
    assert "antigo" not in conteudo
    assert ler_arquivo_env(caminho)["TASKMANAGER_TOKEN"] == token


def test_gerar_token_cancelado_nao_muda_nada(tmp_path, monkeypatch):
    caminho = tmp_path / ".env"
    caminho.write_text("TASKMANAGER_TOKEN=token-atual\n", encoding="utf-8")
    alimentar(monkeypatch, ["n"])

    assert cli.gerar_token(caminho) is None
    assert caminho.read_text(encoding="utf-8") == \
        "TASKMANAGER_TOKEN=token-atual\n"


def test_gerar_token_forte_e_unico(tmp_path):
    tokens = {
        cli.gerar_token(tmp_path / f".env-{indice}")
        for indice in range(5)
    }
    assert len(tokens) == 5
    assert all(len(token) >= 32 for token in tokens)


def test_tarefa_arquivada_invalida():
    with pytest.raises(TypeError):
        Tarefa(1, "T", "D", "Ana", arquivada="sim")
