"""Testes da versão de lembretes: campo, notificações, bot, visões, adiar.

O Telegram é sempre simulado: nenhum teste manda mensagem de verdade.
"""

import sqlite3
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

import taskmanager.api.main as main
import taskmanager.cli as cli
from taskmanager import config
from taskmanager.api.dependencies import get_gerenciador
from taskmanager.bot import BotTelegram, ClienteTelegram, ErroTelegram
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.repositorio import RepositorioTarefas
from taskmanager.tarefa import Tarefa

AGORA = datetime(2027, 1, 2, 12, 0)


def criar(gerenciador, titulo="Tarefa", prazo=None, lembrete=None, **kw):
    return gerenciador.criar_tarefa(
        titulo, "Descrição", "Ana", prazo=prazo,
        lembrete_minutos_antes=lembrete, **kw,
    )


# -- campo lembrete ---------------------------------------------------------


def test_lembrete_valores_permitidos_e_horario():
    prazo = datetime(2027, 1, 3, 9, 0)
    assert Tarefa(1, "T", "D", "Ana", prazo=prazo,
                  lembrete_minutos_antes=0).horario_lembrete == prazo
    assert Tarefa(1, "T", "D", "Ana", prazo=prazo,
                  lembrete_minutos_antes=60).horario_lembrete == prazo - timedelta(hours=1)
    assert Tarefa(1, "T", "D", "Ana", prazo=prazo,
                  lembrete_minutos_antes=1440).horario_lembrete == prazo - timedelta(days=1)
    assert Tarefa(1, "T", "D", "Ana", prazo=prazo).horario_lembrete is None


@pytest.mark.parametrize("invalido", [30, -60, True, "60"])
def test_lembrete_invalido_e_rejeitado(invalido):
    with pytest.raises(ValueError):
        Tarefa(1, "T", "D", "Ana", prazo=datetime(2027, 1, 3),
               lembrete_minutos_antes=invalido)


def test_lembrete_sem_prazo_e_rejeitado():
    with pytest.raises(ValueError, match="SÓ COM PRAZO"):
        Tarefa(1, "T", "D", "Ana", lembrete_minutos_antes=0)


def test_remover_prazo_remove_lembrete_junto():
    gerenciador = GerenciadorTarefas()
    tarefa = criar(gerenciador, prazo=AGORA + timedelta(days=1), lembrete=60)
    atualizada = gerenciador.atualizar_tarefa(tarefa.id, prazo=None)
    assert atualizada.prazo is None
    assert atualizada.lembrete_minutos_antes is None


def test_banco_antigo_ganha_coluna_e_tabela_sem_perder_tarefas(tmp_path):
    caminho = tmp_path / "antigo.db"
    conexao = sqlite3.connect(caminho)
    conexao.executescript("""
        CREATE TABLE categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE COLLATE NOCASE
        );
        CREATE TABLE tarefas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL, descricao TEXT NOT NULL,
            responsavel TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pendente',
            prioridade TEXT NOT NULL DEFAULT 'Média',
            categoria_id INTEGER NOT NULL REFERENCES categorias(id),
            prazo TEXT, criada_em TEXT NOT NULL, concluida_em TEXT,
            arquivada INTEGER NOT NULL DEFAULT 0
        );
        INSERT INTO categorias (nome) VALUES ('Pessoal');
        INSERT INTO tarefas (titulo, descricao, responsavel, categoria_id,
                             prazo, criada_em)
        VALUES ('Do banco antigo', 'D', 'Ana', 1,
                '2027-01-05T09:00:00', '2027-01-01T09:00:00');
    """)
    conexao.commit()
    conexao.close()

    gerenciador = GerenciadorTarefas(RepositorioTarefas(caminho))
    tarefas = gerenciador.listar_tarefas()
    assert [t.titulo for t in tarefas] == ["Do banco antigo"]
    assert tarefas[0].lembrete_minutos_antes is None
    # E a tarefa antiga pode ganhar lembrete depois da migração.
    atualizada = gerenciador.atualizar_tarefa(
        tarefas[0].id, lembrete_minutos_antes=1440
    )
    assert atualizada.lembrete_minutos_antes == 1440


# -- notificações sem duplicar ------------------------------------------------


def test_lembrete_pendente_respeita_antecedencia_e_nao_duplica():
    gerenciador = GerenciadorTarefas()
    tarefa = criar(gerenciador, prazo=AGORA + timedelta(hours=2), lembrete=60)
    criar(gerenciador, "Sem lembrete", prazo=AGORA - timedelta(hours=1))
    criar(gerenciador, "Concluída", prazo=AGORA - timedelta(hours=1),
          lembrete=0, status="Concluído")

    # 1h antes do prazo ainda não chegou (faltam 2h).
    assert gerenciador.lembretes_pendentes(AGORA) == []
    # No horário do lembrete, aparece uma vez.
    horario = AGORA + timedelta(hours=1)
    pendentes = gerenciador.lembretes_pendentes(horario)
    assert [t.id for t in pendentes] == [tarefa.id]
    # Registrado o aviso, não aparece de novo nem após "reiniciar".
    assert gerenciador.registrar_notificacao(pendentes[0], horario) is True
    assert gerenciador.registrar_notificacao(pendentes[0], horario) is False
    assert gerenciador.lembretes_pendentes(horario + timedelta(days=1)) == []


def test_editar_prazo_rearma_o_lembrete_para_o_novo_horario():
    gerenciador = GerenciadorTarefas()
    tarefa = criar(gerenciador, prazo=AGORA, lembrete=0)
    pendente = gerenciador.lembretes_pendentes(AGORA)[0]
    gerenciador.registrar_notificacao(pendente, AGORA)
    assert gerenciador.lembretes_pendentes(AGORA) == []

    novo_prazo = AGORA + timedelta(days=1)
    gerenciador.atualizar_tarefa(tarefa.id, prazo=novo_prazo)
    assert gerenciador.lembretes_pendentes(AGORA) == []
    assert [t.id for t in gerenciador.lembretes_pendentes(novo_prazo)] == [tarefa.id]


# -- visões e adiar ------------------------------------------------------------


def test_visoes_hoje_e_semana():
    gerenciador = GerenciadorTarefas()
    vencida = criar(gerenciador, "Vencida", prazo=AGORA - timedelta(days=2))
    hoje = criar(gerenciador, "Hoje", prazo=AGORA + timedelta(hours=3))
    amanha = criar(gerenciador, "Amanhã", prazo=AGORA + timedelta(days=1))
    semana = criar(gerenciador, "Em 6 dias", prazo=AGORA + timedelta(days=6))
    criar(gerenciador, "Em 30 dias", prazo=AGORA + timedelta(days=30))
    criar(gerenciador, "Sem prazo")
    criar(gerenciador, "Concluída hoje", prazo=AGORA, status="Concluído")

    assert {t.id for t in gerenciador.tarefas_hoje(AGORA)} == {vencida.id, hoje.id}
    assert {t.id for t in gerenciador.tarefas_semana(AGORA)} == {
        vencida.id, hoje.id, amanha.id, semana.id,
    }
    with pytest.raises(ValueError):
        gerenciador.listar_tarefas(visao="mes")


def test_adiar_empurra_prazo_e_lembrete():
    gerenciador = GerenciadorTarefas()
    prazo = AGORA + timedelta(days=2)
    tarefa = criar(gerenciador, prazo=prazo, lembrete=60)
    adiada = gerenciador.adiar_tarefa(tarefa.id, dias=7, agora=AGORA)
    assert adiada.prazo == prazo + timedelta(days=7)
    assert adiada.horario_lembrete == prazo + timedelta(days=7, hours=-1)


def test_adiar_vencida_conta_de_agora():
    gerenciador = GerenciadorTarefas()
    tarefa = criar(gerenciador, prazo=AGORA - timedelta(days=10), lembrete=0)
    adiada = gerenciador.adiar_tarefa(tarefa.id, dias=1, agora=AGORA)
    assert adiada.prazo == AGORA + timedelta(days=1)


def test_adiar_sem_prazo_ou_dias_invalidos():
    gerenciador = GerenciadorTarefas()
    sem_prazo = criar(gerenciador)
    with pytest.raises(ValueError):
        gerenciador.adiar_tarefa(sem_prazo.id, dias=1)
    com_prazo = criar(gerenciador, "Com prazo", prazo=AGORA)
    with pytest.raises(ValueError):
        gerenciador.adiar_tarefa(com_prazo.id, dias=3)


# -- categorias renomear/excluir ----------------------------------------------


def test_renomear_e_excluir_categoria(tmp_path):
    gerenciador = GerenciadorTarefas(RepositorioTarefas(tmp_path / "banco.db"))
    gerenciador.adicionar_categoria("Projetos")
    tarefa = criar(gerenciador, categoria="Projetos")
    # Com tarefa dentro, excluir é recusado e nada some.
    with pytest.raises(ValueError, match="NÃO PODE SER EXCLUÍDA"):
        gerenciador.excluir_categoria("Projetos")
    # Renomear mantém as tarefas ligadas.
    assert gerenciador.renomear_categoria("projetos", "Trabalho Remoto") == "Trabalho Remoto"
    assert gerenciador.buscar_tarefa_por_id(tarefa.id).categoria == "Trabalho Remoto"
    with pytest.raises(ValueError, match="JÁ EXISTE"):
        gerenciador.renomear_categoria("Trabalho Remoto", "pessoal")
    # Vazia, exclui; e categoria padrão excluída não ressuscita ao reabrir.
    gerenciador.remover_tarefa(tarefa.id)
    assert gerenciador.excluir_categoria("Trabalho Remoto") == "Trabalho Remoto"
    gerenciador.excluir_categoria("Finanças")
    reaberto = GerenciadorTarefas(RepositorioTarefas(tmp_path / "banco.db"))
    assert "Finanças" not in reaberto.listar_categorias()
    assert "Trabalho Remoto" not in reaberto.listar_categorias()


# -- prazo só com data ----------------------------------------------------------


def test_prazo_so_data_vale_ate_fim_do_dia():
    tarefa = Tarefa(1, "T", "D", "Ana", prazo=datetime(2027, 1, 31).date())
    assert tarefa.prazo == datetime(2027, 1, 31, 23, 59)
    assert cli._ler_prazo("31/01/2027") == datetime(2027, 1, 31, 23, 59)
    assert cli._ler_prazo("31/01/2027 09:00") == datetime(2027, 1, 31, 9, 0)


# -- bot com Telegram simulado ---------------------------------------------------


class TelegramSimulado:
    """Cliente falso: registra tudo, não fala com a rede."""

    def __init__(self, falhar_envio=False):
        self.mensagens = []
        self.callbacks_respondidos = []
        self.falhar_envio = falhar_envio

    def enviar_mensagem(self, chat_id, texto, botoes=None):
        if self.falhar_envio:
            raise ErroTelegram("sem rede (simulado)")
        self.mensagens.append((chat_id, texto, botoes))
        return {}

    def responder_callback(self, callback_id, texto):
        self.callbacks_respondidos.append((callback_id, texto))
        return {}


def montar_bot():
    gerenciador = GerenciadorTarefas()
    cliente = TelegramSimulado()
    return gerenciador, cliente, BotTelegram(gerenciador, cliente, chat_id=123)


def update_mensagem(texto, chat_id=123):
    return {"update_id": 1, "message": {"chat": {"id": chat_id}, "text": texto}}


def update_callback(dados, chat_id=123):
    return {
        "update_id": 2,
        "callback_query": {
            "id": "cb1", "data": dados,
            "message": {"chat": {"id": chat_id}},
        },
    }


def test_bot_envia_lembrete_com_botoes_e_nao_duplica():
    gerenciador, cliente, bot = montar_bot()
    criar(gerenciador, "Pagar conta", prazo=AGORA, lembrete=0,
          prioridade="Alta", categoria="Finanças")
    assert bot.verificar_lembretes(AGORA) == 1
    chat_id, texto, botoes = cliente.mensagens[0]
    assert chat_id == 123
    assert "Pagar conta" in texto and "Alta" in texto and "Finanças" in texto
    assert "atrasado" not in texto
    rotulos = [b["text"] for linha in botoes for b in linha]
    assert rotulos == ["Concluir", "Adiar 1 dia"]
    # Segunda checagem (ex.: bot reiniciado) não manda de novo.
    assert bot.verificar_lembretes(AGORA + timedelta(hours=1)) == 0
    assert len(cliente.mensagens) == 1


def test_bot_lembrete_vencido_com_pc_desligado_chega_atrasado():
    gerenciador, cliente, bot = montar_bot()
    criar(gerenciador, "Atrasada", prazo=AGORA - timedelta(days=1), lembrete=60)
    assert bot.verificar_lembretes(AGORA) == 1
    assert "atrasado" in cliente.mensagens[0][1]


def test_bot_falha_de_envio_nao_perde_o_lembrete():
    gerenciador, cliente, bot = montar_bot()
    criar(gerenciador, "Tarefa", prazo=AGORA, lembrete=0)
    cliente.falhar_envio = True
    with pytest.raises(ErroTelegram):
        bot.verificar_lembretes(AGORA)
    cliente.falhar_envio = False
    assert bot.verificar_lembretes(AGORA) == 1


def test_bot_comandos_listam_com_botao_concluir():
    gerenciador, cliente, bot = montar_bot()
    hoje = criar(gerenciador, "De hoje", prazo=datetime.now() + timedelta(hours=1))
    criar(gerenciador, "Vencida", prazo=datetime.now() - timedelta(days=1))
    criar(gerenciador, "Longe", prazo=datetime.now() + timedelta(days=30))

    bot.processar_update(update_mensagem("/hoje"))
    textos = [texto for _, texto, _ in cliente.mensagens]
    assert any("De hoje" in t for t in textos)
    assert any("Vencida" in t for t in textos)
    assert not any("Longe" in t for t in textos)
    botoes = [b for _, _, b in cliente.mensagens if b]
    assert botoes and botoes[0][0][0]["text"] == "Concluir"

    cliente.mensagens.clear()
    bot.processar_update(update_mensagem("/semana@MeuBot"))
    assert any("De hoje" in t for _, t, _ in cliente.mensagens)

    cliente.mensagens.clear()
    bot.processar_update(update_mensagem("/vencidas"))
    textos = [texto for _, texto, _ in cliente.mensagens]
    assert any("Vencida" in t for t in textos)
    assert not any("De hoje" in t for t in textos)

    cliente.mensagens.clear()
    bot.processar_update(update_mensagem("/ajuda"))
    assert "/hoje" in cliente.mensagens[0][1]
    assert hoje.id > 0


def test_bot_ignora_outro_chat_id():
    gerenciador, cliente, bot = montar_bot()
    tarefa = criar(gerenciador, prazo=datetime.now(), lembrete=0)
    bot.processar_update(update_mensagem("/hoje", chat_id=999))
    bot.processar_update(update_callback(f"concluir:{tarefa.id}", chat_id=999))
    assert cliente.mensagens == []
    assert cliente.callbacks_respondidos == []
    assert gerenciador.buscar_tarefa_por_id(tarefa.id).status == "Pendente"


def test_bot_botoes_concluir_e_adiar():
    gerenciador, cliente, bot = montar_bot()
    tarefa = criar(gerenciador, prazo=datetime.now() + timedelta(hours=2),
                   lembrete=0)
    bot.processar_update(update_callback(f"adiar:{tarefa.id}"))
    adiada = gerenciador.buscar_tarefa_por_id(tarefa.id)
    assert adiada.prazo > tarefa.prazo
    assert "adiada" in cliente.callbacks_respondidos[-1][1]

    bot.processar_update(update_callback(f"concluir:{tarefa.id}"))
    assert gerenciador.buscar_tarefa_por_id(tarefa.id).status == "Concluído"
    assert "concluída" in cliente.callbacks_respondidos[-1][1]

    bot.processar_update(update_callback("concluir:9999"))
    assert "não encontrada" in cliente.callbacks_respondidos[-1][1]


def test_cliente_telegram_monta_pedido_sem_rede():
    pedidos = []

    class Resposta:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"ok": true, "result": []}'

    def abrir(pedido, timeout=None):
        pedidos.append(pedido)
        return Resposta()

    cliente = ClienteTelegram("token-de-teste", abrir_url=abrir)
    assert cliente.receber_updates(offset=5, timeout=1) == []
    assert pedidos[0].full_url.endswith("/getUpdates")


def test_config_telegram_do_env(tmp_path, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    arquivo = tmp_path / ".env"
    arquivo.write_text("TELEGRAM_BOT_TOKEN=abc\nTELEGRAM_CHAT_ID=123\n")
    assert config.obter_config_telegram(arquivo) == ("abc", 123)
    assert config.faltas_config_telegram(arquivo) == []

    arquivo.write_text("TELEGRAM_CHAT_ID=nao-e-numero\n")
    assert config.obter_config_telegram(arquivo) == (None, None)
    assert config.faltas_config_telegram(arquivo) == [
        "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
    ]


# -- API ------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path):
    gerenciador = GerenciadorTarefas(RepositorioTarefas(tmp_path / "banco.db"))
    main.app.dependency_overrides[get_gerenciador] = lambda: gerenciador
    with TestClient(main.app) as cliente:
        yield cliente, gerenciador
    main.app.dependency_overrides.clear()
    gerenciador.fechar()


def test_api_lembrete_criar_atualizar_e_validar(client):
    cliente, _ = client
    criada = cliente.post("/tarefas", json={
        "titulo": "T", "descricao": "D", "responsavel": "Ana",
        "prazo": "2030-01-31", "lembrete_minutos_antes": 60,
    })
    assert criada.status_code == 201
    dados = criada.json()
    assert dados["prazo"] == "2030-01-31T23:59:00"  # só data = fim do dia
    assert dados["lembrete_minutos_antes"] == 60

    # Lembrete sem prazo e valor fora das opções são recusados.
    assert cliente.post("/tarefas", json={
        "titulo": "T", "descricao": "D", "responsavel": "Ana",
        "lembrete_minutos_antes": 0,
    }).status_code == 422
    assert cliente.post("/tarefas", json={
        "titulo": "T", "descricao": "D", "responsavel": "Ana",
        "prazo": "2030-01-31T09:00:00", "lembrete_minutos_antes": 30,
    }).status_code == 422

    # PUT sem o campo mantém; com null remove; prazo null remove os dois.
    mantida = cliente.put(f"/tarefas/{dados['id']}", json={"titulo": "Novo"})
    assert mantida.json()["lembrete_minutos_antes"] == 60
    removido = cliente.put(
        f"/tarefas/{dados['id']}", json={"lembrete_minutos_antes": None}
    )
    assert removido.json()["lembrete_minutos_antes"] is None
    cliente.put(f"/tarefas/{dados['id']}", json={"lembrete_minutos_antes": 0})
    sem_prazo = cliente.put(f"/tarefas/{dados['id']}", json={"prazo": None})
    assert sem_prazo.json()["prazo"] is None
    assert sem_prazo.json()["lembrete_minutos_antes"] is None


def test_api_visao_e_adiar(client):
    cliente, gerenciador = client
    hoje = criar(gerenciador, "Hoje", prazo=datetime.now() + timedelta(hours=1))
    criar(gerenciador, "Longe", prazo=datetime.now() + timedelta(days=30))

    visao = cliente.get("/tarefas", params={"visao": "hoje"})
    assert [t["id"] for t in visao.json()] == [hoje.id]
    assert cliente.get("/tarefas", params={"visao": "mes"}).status_code == 422

    adiada = cliente.post(f"/tarefas/{hoje.id}/adiar", json={"dias": 7})
    assert adiada.status_code == 200
    assert adiada.json()["prazo"] > hoje.prazo.isoformat()
    assert cliente.post(f"/tarefas/{hoje.id}/adiar",
                        json={"dias": 3}).status_code == 422
    assert cliente.post("/tarefas/9999/adiar",
                        json={"dias": 1}).status_code == 404


def test_api_categorias_renomear_excluir_e_token(client, monkeypatch):
    cliente, gerenciador = client
    cliente.post("/categorias", json={"nome": "Projetos"})
    criar(gerenciador, categoria="Projetos")
    # Com tarefa, excluir responde 422.
    assert cliente.delete("/categorias/Projetos").status_code == 422
    renomeada = cliente.put("/categorias/Projetos", json={"nome": "Remoto"})
    assert renomeada.json() == {"nome": "Remoto"}
    assert cliente.put("/categorias/Remoto",
                       json={"nome": "Pessoal"}).status_code == 422
    # Vazia, exclui.
    cliente.post("/categorias", json={"nome": "Vazia"})
    assert cliente.delete("/categorias/Vazia").status_code == 200
    nomes = [c["nome"] for c in cliente.get("/categorias").json()]
    assert "Vazia" not in nomes and "Remoto" in nomes

    # As rotas novas também exigem o token quando ele está configurado.
    monkeypatch.setenv("TASKMANAGER_TOKEN", "segredo")
    assert cliente.post("/tarefas/1/adiar", json={"dias": 1}).status_code == 401
    assert cliente.put("/categorias/Remoto",
                       json={"nome": "X"}).status_code == 401
    assert cliente.delete("/categorias/Remoto").status_code == 401
    assert cliente.get("/tarefas", params={"visao": "hoje"}).status_code == 401


# -- CLI ------------------------------------------------------------------------


def fornecer_entradas(monkeypatch, entradas):
    iterator = iter(entradas)
    monkeypatch.setattr("builtins.input", lambda *_: next(iterator))


def test_cli_cadastrar_preserva_caixa_e_lembrete(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    fornecer_entradas(monkeypatch, [
        "Estudar SQL", "revisar JOIN e GROUP BY", "ana",
        "31/01/2027", "1 dia", "", "",
    ])
    assert cli.opcao_cadastrar(gerenciador) is True
    tarefa = gerenciador.listar_tarefas()[0]
    assert tarefa.titulo == "Estudar SQL"
    assert tarefa.descricao == "revisar JOIN e GROUP BY"
    assert tarefa.prazo == datetime(2027, 1, 31, 23, 59)
    assert tarefa.lembrete_minutos_antes == 1440


def test_cli_atualizar_lembrete_e_categorias(monkeypatch, capsys):
    gerenciador = GerenciadorTarefas()
    tarefa = criar(gerenciador, prazo=datetime(2027, 2, 1, 9, 0))
    fornecer_entradas(monkeypatch, [
        str(tarefa.id), "", "", "", "", "", "no prazo", "", "",
    ])
    assert cli.opcao_atualizar(gerenciador) is True
    assert gerenciador.buscar_tarefa_por_id(tarefa.id).lembrete_minutos_antes == 0

    gerenciador.adicionar_categoria("Projetos")
    fornecer_entradas(monkeypatch, ["Projetos", "Remoto"])
    assert cli.opcao_renomear_categoria(gerenciador) is True
    fornecer_entradas(monkeypatch, ["Remoto"])
    assert cli.opcao_excluir_categoria(gerenciador) is True
    assert "Remoto" not in gerenciador.listar_categorias()
