"""Bot do Telegram do Task Manager: lembretes e comandos rápidos.

Processo próprio, separado do servidor web, usando só a biblioteca
padrão do Python para falar com a API de bots do Telegram por HTTPS.

Como funciona: o bot fica rodando no computador onde o banco mora e
pergunta ao Telegram, de tempos em tempos, se chegou comando novo
(long polling). A conexão é sempre de saída (do computador para o
Telegram), então nenhuma porta precisa ser aberta no roteador: o aviso
chega no celular em qualquer lugar, e os comandos mostram as tarefas
mesmo fora de casa. O site continua sendo só da rede local.

Limite honesto: o computador precisa estar ligado e o bot aberto. Se um
lembrete vencer com tudo desligado, ele chega ao ligar, marcado como
atrasado. Cada aviso enviado fica registrado no banco (tabela
notificacoes), então reiniciar o bot não duplica aviso.

Configuração no arquivo .env, fora do Git:
    TELEGRAM_BOT_TOKEN=<token dado pelo BotFather>
    TELEGRAM_CHAT_ID=<id numérico da sua conversa com o bot>
Sem essas duas linhas o bot não sobe e avisa o que falta. Só o chat_id
configurado é atendido; qualquer outra pessoa recebe silêncio.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

from taskmanager import config
from taskmanager.gerenciador import criar_gerenciador_padrao
from taskmanager.tarefa import ROTULOS_LEMBRETE, formatar_data_hora

API_TELEGRAM = "https://api.telegram.org"
# Lembrete enviado mais que isso depois do horário conta como atrasado.
TOLERANCIA_ATRASO = timedelta(minutes=5)
# Teto de tarefas por lista, para a conversa não virar uma enxurrada.
MAX_TAREFAS_LISTA = 20

TEXTO_AJUDA = (
    "Task Manager — comandos:\n"
    "/hoje — vencidas e as que vencem hoje\n"
    "/vencidas — só as vencidas\n"
    "/semana — vencidas e as dos próximos 7 dias\n"
    "/ajuda — esta lista\n\n"
    "Nos lembretes e nas listas, os botões Concluir e Adiar 1 dia "
    "agem direto na tarefa."
)


class ErroTelegram(Exception):
    """Falha ao falar com a API do Telegram (rede ou resposta de erro)."""


class ClienteTelegram:
    """Cliente mínimo da API de bots, só com urllib da biblioteca padrão.

    `abrir_url` é injetável para os testes simularem o Telegram sem
    mandar mensagem de verdade.
    """

    def __init__(self, token, abrir_url=None, timeout=35):
        self._token = token
        self._abrir_url = abrir_url or urllib.request.urlopen
        self._timeout = timeout

    def chamar(self, metodo, payload=None):
        url = f"{API_TELEGRAM}/bot{self._token}/{metodo}"
        corpo = json.dumps(payload or {}).encode("utf-8")
        pedido = urllib.request.Request(
            url, data=corpo, headers={"Content-Type": "application/json"}
        )
        try:
            with self._abrir_url(pedido, timeout=self._timeout) as resposta:
                dados = json.loads(resposta.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as erro:
            raise ErroTelegram(f"Falha ao chamar {metodo}: {erro}") from erro
        if not dados.get("ok"):
            raise ErroTelegram(
                f"Telegram recusou {metodo}: {dados.get('description', dados)}"
            )
        return dados.get("result")

    def enviar_mensagem(self, chat_id, texto, botoes=None):
        payload = {"chat_id": chat_id, "text": texto}
        if botoes:
            payload["reply_markup"] = {"inline_keyboard": botoes}
        return self.chamar("sendMessage", payload)

    def responder_callback(self, callback_id, texto):
        return self.chamar(
            "answerCallbackQuery",
            {"callback_query_id": callback_id, "text": texto},
        )

    def receber_updates(self, offset=None, timeout=30):
        payload = {"timeout": timeout, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            payload["offset"] = offset
        return self.chamar("getUpdates", payload) or []


def _botoes_tarefa(tarefa, com_adiar=False):
    botoes = [[{"text": "Concluir", "callback_data": f"concluir:{tarefa.id}"}]]
    if com_adiar:
        botoes[0].append(
            {"text": "Adiar 1 dia", "callback_data": f"adiar:{tarefa.id}"}
        )
    return botoes


def _linha_tarefa(tarefa):
    prazo = formatar_data_hora(tarefa.prazo)
    vencida = " (VENCIDA)" if tarefa.vencida else ""
    return (
        f"#{tarefa.id} {tarefa.titulo}\n"
        f"Prazo: {prazo}{vencida} · Prioridade: {tarefa.prioridade} · "
        f"Categoria: {tarefa.categoria}"
    )


class BotTelegram:
    """Regras do bot: comandos, botões e lembretes, sobre o serviço."""

    def __init__(self, gerenciador, cliente, chat_id):
        self.gerenciador = gerenciador
        self.cliente = cliente
        self.chat_id = int(chat_id)

    # -- lembretes -------------------------------------------------------

    def verificar_lembretes(self, agora=None):
        """Envia os lembretes vencidos ainda não avisados. Retorna quantos.

        O aviso é registrado no banco antes do envio: se o envio falhar,
        o registro é desfeito e o lembrete volta a ficar pendente para a
        próxima checagem. Assim, reiniciar não duplica e falha de rede
        não perde o aviso.
        """
        agora = agora or datetime.now()
        enviados = 0
        for tarefa in self.gerenciador.lembretes_pendentes(agora):
            if not self.gerenciador.registrar_notificacao(tarefa, agora):
                continue  # outro processo já avisou esse horário
            atrasado = agora - tarefa.horario_lembrete > TOLERANCIA_ATRASO
            texto = (
                f"{'⏰ Lembrete atrasado' if atrasado else '⏰ Lembrete'}: "
                f"{tarefa.titulo}\n"
                f"Prazo: {formatar_data_hora(tarefa.prazo)} · "
                f"Prioridade: {tarefa.prioridade} · "
                f"Categoria: {tarefa.categoria}\n"
                f"({ROTULOS_LEMBRETE[tarefa.lembrete_minutos_antes]})"
            )
            try:
                self.cliente.enviar_mensagem(
                    self.chat_id, texto, _botoes_tarefa(tarefa, com_adiar=True)
                )
            except ErroTelegram:
                self.gerenciador.remover_notificacao(tarefa)
                raise
            enviados += 1
        return enviados

    # -- comandos ----------------------------------------------------------

    def _enviar_lista(self, titulo, tarefas):
        if not tarefas:
            self.cliente.enviar_mensagem(self.chat_id, f"{titulo}: nenhuma tarefa.")
            return
        self.cliente.enviar_mensagem(
            self.chat_id, f"{titulo} ({len(tarefas)}):"
        )
        for tarefa in tarefas[:MAX_TAREFAS_LISTA]:
            self.cliente.enviar_mensagem(
                self.chat_id, _linha_tarefa(tarefa), _botoes_tarefa(tarefa)
            )
        if len(tarefas) > MAX_TAREFAS_LISTA:
            self.cliente.enviar_mensagem(
                self.chat_id,
                f"... e mais {len(tarefas) - MAX_TAREFAS_LISTA} tarefa(s). "
                "Veja a lista completa na interface web.",
            )

    def processar_comando(self, texto):
        comando = texto.strip().split()[0].lower() if texto.strip() else ""
        comando = comando.split("@")[0]  # /hoje@MeuBot vira /hoje
        if comando == "/hoje":
            self._enviar_lista("Hoje", self.gerenciador.tarefas_hoje())
        elif comando == "/vencidas":
            self._enviar_lista("Vencidas", self.gerenciador.tarefas_vencidas())
        elif comando == "/semana":
            self._enviar_lista(
                "Próximos 7 dias", self.gerenciador.tarefas_semana()
            )
        elif comando in ("/ajuda", "/start"):
            self.cliente.enviar_mensagem(self.chat_id, TEXTO_AJUDA)
        else:
            self.cliente.enviar_mensagem(
                self.chat_id,
                "Comando não reconhecido. Envie /ajuda para ver a lista.",
            )

    # -- botões (callbacks) ------------------------------------------------

    def processar_callback(self, callback):
        dados = callback.get("data") or ""
        acao, _, id_texto = dados.partition(":")
        try:
            id_tarefa = int(id_texto)
        except ValueError:
            self.cliente.responder_callback(callback["id"], "Botão inválido.")
            return
        tarefa = self.gerenciador.buscar_tarefa_por_id(id_tarefa)
        if tarefa is None:
            self.cliente.responder_callback(
                callback["id"], "Tarefa não encontrada (talvez excluída)."
            )
            return
        try:
            if acao == "concluir":
                self.gerenciador.atualizar_tarefa(id_tarefa, status="Concluído")
                resposta = f"Tarefa #{id_tarefa} concluída."
            elif acao == "adiar":
                atualizada = self.gerenciador.adiar_tarefa(id_tarefa, dias=1)
                resposta = (
                    f"Tarefa #{id_tarefa} adiada para "
                    f"{formatar_data_hora(atualizada.prazo)}."
                )
            else:
                resposta = "Botão inválido."
        except ValueError as erro:
            resposta = str(erro).strip()
        self.cliente.responder_callback(callback["id"], resposta)

    # -- updates -----------------------------------------------------------

    def processar_update(self, update):
        """Trata um update do Telegram. Só o chat_id configurado é atendido."""
        mensagem = update.get("message")
        if mensagem:
            chat_id = (mensagem.get("chat") or {}).get("id")
            if chat_id != self.chat_id:
                return  # silêncio para qualquer outra pessoa
            texto = mensagem.get("text") or ""
            if texto.startswith("/"):
                self.processar_comando(texto)
            elif texto:
                self.cliente.enviar_mensagem(
                    self.chat_id,
                    "Envie um comando: /hoje, /vencidas, /semana ou /ajuda.",
                )
            return

        callback = update.get("callback_query")
        if callback:
            chat_id = ((callback.get("message") or {}).get("chat") or {}).get("id")
            if chat_id != self.chat_id:
                return  # silêncio, nem o botão é respondido
            self.processar_callback(callback)

    # -- laço principal ------------------------------------------------------

    def executar(self, parar=None):
        """Long polling + checagem de lembretes a cada volta (<= 30s).

        `parar` é uma função opcional que devolve True para encerrar
        (usada nos testes); sem ela, roda até Ctrl+C.
        """
        offset = None
        print("Bot do Telegram rodando. Para parar, pressione Ctrl+C "
              "ou feche esta janela.")
        while True:
            try:
                self.verificar_lembretes()
            except ErroTelegram as erro:
                print(f"Aviso: {erro}")
            try:
                updates = self.cliente.receber_updates(offset=offset, timeout=30)
            except ErroTelegram as erro:
                print(f"Aviso: {erro} Tentando de novo em 10 segundos.")
                time.sleep(10)
                updates = []
            for update in updates:
                offset = update["update_id"] + 1
                try:
                    self.processar_update(update)
                except ErroTelegram as erro:
                    print(f"Aviso: {erro}")
            if parar is not None and parar():
                return


def verificar_configuracao(caminho_env=None):
    """Imprime o que falta configurar. Retorna True se está tudo pronto."""
    faltas = config.faltas_config_telegram(caminho_env)
    if not faltas:
        print("Bot do Telegram configurado.")
        return True
    print(
        "Bot do Telegram não configurado: falta "
        + " e ".join(faltas)
        + " no arquivo .env. Veja a seção do bot no README."
    )
    return False


def main(argumentos=None):
    argumentos = list(sys.argv[1:] if argumentos is None else argumentos)
    if argumentos == ["--verificar-config"]:
        return 0 if verificar_configuracao() else 3
    if argumentos:
        print("Uso: python -m taskmanager.bot [--verificar-config]")
        return 2
    token, chat_id = config.obter_config_telegram()
    if token is None:
        verificar_configuracao()
        return 3
    gerenciador = criar_gerenciador_padrao()
    bot = BotTelegram(gerenciador, ClienteTelegram(token), chat_id)
    try:
        bot.executar()
    except KeyboardInterrupt:
        print("\nBot parado.")
    finally:
        gerenciador.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
