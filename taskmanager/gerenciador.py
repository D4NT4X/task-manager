"""Camada de serviço do Task Manager.

CLI, API, interface web e o bot do Telegram falam só com o GerenciadorTarefas;
as regras (validação, concluida_em, vencidas) moram aqui, e o acesso ao
SQLite mora no repositório.
"""

from datetime import datetime, time, timedelta
from pathlib import Path

from taskmanager import config
from taskmanager.repositorio import RepositorioTarefas
from taskmanager.tarefa import OPCOES_PRIORIDADE, OPCOES_STATUS, Tarefa

# Sentinela para distinguir "não mexer no prazo" de "limpar o prazo" (None).
_MANTER = object()

# Concluída há mais tempo que isso sai da lista principal sozinha.
DIAS_PARA_ARQUIVAR = 7


class GerenciadorTarefas:

    def __init__(self, repositorio: RepositorioTarefas | None = None) -> None:
        # Sem repositório informado, usa banco em memória: quem constrói o
        # gerenciador assim (testes, por exemplo) nunca toca nos dados reais.
        # A aplicação de verdade usa criar_gerenciador_padrao().
        self.repositorio = repositorio or RepositorioTarefas(":memory:")
        # Na inicialização já arquiva as concluídas antigas, sem precisar
        # de processo em segundo plano.
        self.arquivar_concluidas_antigas()

    # -- cadastro --------------------------------------------------------

    def cadastrar_tarefa(self, obj: Tarefa) -> Tarefa:
        if not isinstance(obj, Tarefa):
            raise TypeError('\nAPENAS INSTÂNCIAS DE TAREFAS PODEM SER CADASTRADAS.')
        if obj.status == "Concluído" and obj.concluida_em is None:
            obj.concluida_em = datetime.now()
        # ID 0 significa "novo cadastro": o banco gera o ID.
        # ID maior que 0 é preservado (migração e testes antigos).
        return self.repositorio.inserir(obj, preservar_id=obj.id > 0)

    def criar_tarefa(self, titulo, descricao, responsavel, prazo=None,
                     prioridade="Média", categoria="Pessoal",
                     status="Pendente", lembrete_minutos_antes=None) -> Tarefa:
        tarefa = Tarefa(
            0, titulo, descricao, responsavel,
            status=status, prazo=prazo, prioridade=prioridade,
            categoria=categoria,
            lembrete_minutos_antes=lembrete_minutos_antes,
        )
        return self.cadastrar_tarefa(tarefa)

    def carregar_tarefas(self, lista_tarefas: list):
        for item in lista_tarefas:
            self.cadastrar_tarefa(item)

    # -- consulta --------------------------------------------------------

    def listar_tarefas(self, status=None, categoria=None, prioridade=None,
                       vencidas=False, arquivadas=False, visao=None,
                       agora=None) -> list[Tarefa]:
        # Verificação na listagem: concluída antiga some da lista principal
        # mesmo com o servidor aberto há dias.
        self.arquivar_concluidas_antigas()
        if status is not None and status not in OPCOES_STATUS:
            raise ValueError(
                f"\nSTATUS INVÁLIDO: {status!r}. "
                f"OPÇÕES: {', '.join(OPCOES_STATUS)}."
            )
        if prioridade is not None and prioridade not in OPCOES_PRIORIDADE:
            raise ValueError(
                f"\nPRIORIDADE INVÁLIDA: {prioridade!r}. "
                f"OPÇÕES: {', '.join(OPCOES_PRIORIDADE)}."
            )
        prazo_ate = None
        if visao is not None:
            prazo_ate = self._limite_visao(visao, agora)
        return self.repositorio.listar(
            status=status, categoria=categoria,
            prioridade=prioridade, vencidas=vencidas,
            arquivadas=arquivadas, prazo_ate=prazo_ate,
        )

    @staticmethod
    def _limite_visao(visao, agora=None):
        """Limite de prazo das visões Hoje e Próximos 7 dias.

        É a mesma regra na web e no bot: Hoje pega as vencidas e as que
        vencem até o fim de hoje; Semana, as vencidas e as dos próximos
        7 dias. Concluídas e arquivadas ficam fora das duas.
        """
        agora = agora or datetime.now()
        if visao == "hoje":
            return datetime.combine(agora.date(), time(23, 59, 59))
        if visao == "semana":
            return agora + timedelta(days=7)
        raise ValueError(
            f"\nVISÃO INVÁLIDA: {visao!r}. Opções: hoje, semana."
        )

    def tarefas_hoje(self, agora=None) -> list[Tarefa]:
        return self.listar_tarefas(visao="hoje", agora=agora)

    def tarefas_semana(self, agora=None) -> list[Tarefa]:
        return self.listar_tarefas(visao="semana", agora=agora)

    def buscar_tarefa_por_id(self, id_tarefa: int) -> Tarefa | None:
        if not isinstance(id_tarefa, int) or isinstance(id_tarefa, bool):
            raise TypeError('\nO ID PRECISA SER UM NÚMERO INTEIRO.')
        if id_tarefa < 0:
            raise ValueError('\nAPENAS NÚMEROS POSITIVOS SÃO PERMITIDOS.')
        return self.repositorio.buscar(id_tarefa)

    def tarefas_vencidas(self) -> list[Tarefa]:
        return self.repositorio.listar(vencidas=True)

    def tarefas_vencendo(self, dentro_de: timedelta = timedelta(hours=24)):
        """Não concluídas vencidas ou com prazo até agora + `dentro_de`.

        Consulta de prazo próximo usada pelas visões.
        """
        return self.repositorio.listar_com_prazo_ate(datetime.now() + dentro_de)

    # -- arquivar --------------------------------------------------------

    def arquivar_concluidas_antigas(self, agora=None) -> int:
        """Arquiva concluídas há DIAS_PARA_ARQUIVAR dias ou mais."""
        limite = (agora or datetime.now()) - timedelta(days=DIAS_PARA_ARQUIVAR)
        return self.repositorio.arquivar_concluidas_ate(limite)

    def arquivar_tarefa(self, id_tarefa: int) -> Tarefa:
        tarefa = self.buscar_tarefa_por_id(id_tarefa)
        if tarefa is None:
            raise ValueError(f"\nTAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")
        if tarefa.status != "Concluído":
            raise ValueError(
                "\nSÓ TAREFA CONCLUÍDA PODE SER ARQUIVADA. "
                f"A tarefa {id_tarefa} está \"{tarefa.status}\"."
            )
        if tarefa.arquivada:
            return tarefa
        tarefa.arquivada = True
        return self.repositorio.atualizar(tarefa)

    def desarquivar_tarefa(self, id_tarefa: int) -> Tarefa:
        tarefa = self.buscar_tarefa_por_id(id_tarefa)
        if tarefa is None:
            raise ValueError(f"\nTAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")
        if not tarefa.arquivada:
            return tarefa
        tarefa.arquivada = False
        return self.repositorio.atualizar(tarefa)

    # -- atualização -----------------------------------------------------

    def normalizar_texto(self, texto: str | None):
        if texto is None:
            return None
        if not isinstance(texto, str):
            raise TypeError("\nAPENAS TEXTOS SÃO PERMITIDOS!")
        texto_normalizado = " ".join(texto.split())
        if not texto_normalizado:
            raise ValueError("\nCAMPOS NÃO PODEM SER VAZIOS OU CONTER APENAS ESPAÇOS.")
        return texto_normalizado

    def atualizar_tarefa(
        self,
        id_tarefa: int,
        responsavel: str | None = None,
        titulo: str | None = None,
        descricao: str | None = None,
        status: str | None = None,
        prazo=_MANTER,
        prioridade: str | None = None,
        categoria: str | None = None,
        lembrete_minutos_antes=_MANTER,
    ) -> Tarefa:
        atual = self.buscar_tarefa_por_id(id_tarefa)
        if atual is None:
            raise ValueError(f"\nTAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")

        if status is not None and status not in OPCOES_STATUS:
            raise ValueError(
                f"\nSTATUS INVÁLIDO: {status!r}. "
                f"OPÇÕES: {', '.join(OPCOES_STATUS)}."
            )
        if prioridade is not None and prioridade not in OPCOES_PRIORIDADE:
            raise ValueError(
                f"\nPRIORIDADE INVÁLIDA: {prioridade!r}. "
                f"OPÇÕES: {', '.join(OPCOES_PRIORIDADE)}."
            )

        # Monta a tarefa nova validando tudo antes de gravar: se algo for
        # inválido, o banco continua com os dados antigos.
        novo_status = status if status is not None else atual.status
        if novo_status == "Concluído":
            concluida_em = atual.concluida_em or datetime.now()
        else:
            concluida_em = None

        novo_prazo = atual.prazo if prazo is _MANTER else prazo
        if lembrete_minutos_antes is _MANTER:
            novo_lembrete = atual.lembrete_minutos_antes
        else:
            novo_lembrete = lembrete_minutos_antes
        if novo_prazo is None:
            # Sem prazo não há lembrete: remover o prazo remove os dois,
            # em vez de travar a edição com um erro.
            novo_lembrete = None

        atualizada = Tarefa(
            atual.id,
            self.normalizar_texto(titulo) or atual.titulo,
            self.normalizar_texto(descricao) or atual.descricao,
            self.normalizar_texto(responsavel) or atual.responsavel,
            status=novo_status,
            prazo=novo_prazo,
            prioridade=prioridade if prioridade is not None else atual.prioridade,
            categoria=(
                self.normalizar_texto(categoria)
                if categoria is not None else atual.categoria
            ),
            criada_em=atual.criada_em,
            concluida_em=concluida_em,
            # Reabrir (sair de Concluído) desarquiva; continuar concluída
            # mantém o estado de arquivada.
            arquivada=atual.arquivada if novo_status == "Concluído" else False,
            lembrete_minutos_antes=novo_lembrete,
        )
        return self.repositorio.atualizar(atualizada)

    def adiar_tarefa(self, id_tarefa: int, dias: int = 1, agora=None) -> Tarefa:
        """Empurra o prazo (e o lembrete junto) em 1 ou 7 dias.

        Conta a partir do prazo atual; se a tarefa já venceu, conta a
        partir de agora, para o adiamento realmente tirar ela do atraso.
        """
        if dias not in (1, 7):
            raise ValueError("\nADIAR SÓ 1 DIA OU 1 SEMANA (7 DIAS).")
        atual = self.buscar_tarefa_por_id(id_tarefa)
        if atual is None:
            raise ValueError(f"\nTAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")
        if atual.prazo is None:
            raise ValueError(
                "\nTAREFA SEM PRAZO NÃO TEM O QUE ADIAR. "
                "Defina um prazo antes."
            )
        base = max(atual.prazo, agora or datetime.now())
        return self.atualizar_tarefa(
            id_tarefa, prazo=base + timedelta(days=dias)
        )

    # -- lembretes ---------------------------------------------------------

    def lembretes_pendentes(self, agora=None) -> list[Tarefa]:
        return self.repositorio.lembretes_pendentes(agora)

    def registrar_notificacao(self, tarefa: Tarefa, enviado_em=None) -> bool:
        if tarefa.horario_lembrete is None:
            return False
        return self.repositorio.registrar_notificacao(
            tarefa.id, tarefa.horario_lembrete, enviado_em
        )

    def remover_notificacao(self, tarefa: Tarefa) -> None:
        if tarefa.horario_lembrete is not None:
            self.repositorio.remover_notificacao(
                tarefa.id, tarefa.horario_lembrete
            )

    def remover_tarefa(self, id_tarefa: int) -> Tarefa:
        removida = self.repositorio.remover(
            self._validar_id(id_tarefa)
        )
        if removida is None:
            raise ValueError(f"TAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")
        return removida

    def _validar_id(self, id_tarefa):
        if not isinstance(id_tarefa, int) or isinstance(id_tarefa, bool):
            raise TypeError('\nO ID PRECISA SER UM NÚMERO INTEIRO.')
        if id_tarefa < 0:
            raise ValueError('\nAPENAS NÚMEROS POSITIVOS SÃO PERMITIDOS.')
        return id_tarefa

    def limpar(self) -> None:
        self.repositorio.limpar_tarefas()

    # -- categorias ------------------------------------------------------

    def listar_categorias(self) -> list[str]:
        return self.repositorio.listar_categorias()

    def adicionar_categoria(self, nome: str) -> str:
        nome = self.normalizar_texto(nome)
        if nome is None:
            raise ValueError("\nO nome da categoria não pode ficar em branco!")
        return self.repositorio.adicionar_categoria(nome)

    def renomear_categoria(self, nome_atual: str, nome_novo: str) -> str:
        nome_novo = self.normalizar_texto(nome_novo)
        if nome_novo is None:
            raise ValueError("\nO nome da categoria não pode ficar em branco!")
        return self.repositorio.renomear_categoria(nome_atual, nome_novo)

    def excluir_categoria(self, nome: str) -> str:
        return self.repositorio.excluir_categoria(nome)

    # -- migração --------------------------------------------------------

    def migrar_json_legado(self, caminho_json) -> int:
        """Importa o dados/tarefas.json antigo uma única vez.

        Na primeira execução, se o banco estiver vazio e o JSON existir,
        importa preservando IDs e status e mantém o JSON intacto. Depois
        disso, marca no banco que a migração já aconteceu: apagar todas
        as tarefas não faz o JSON antigo ser importado de novo ao abrir.
        Retorna quantas tarefas foram importadas.
        """
        if self.repositorio.migracao_json_ja_feita():
            return 0
        caminho = Path(caminho_json)
        if self.repositorio.contar_tarefas() > 0 or not caminho.exists():
            # Banco já em uso (migração é coisa do passado) ou sem JSON
            # para importar: encerra a migração do mesmo jeito.
            self.repositorio.marcar_migracao_json_feita()
            return 0
        from taskmanager.persistencia import carregar_tarefas

        tarefas = carregar_tarefas(caminho)
        importadas = self.repositorio.importar(tarefas) if tarefas else 0
        self.repositorio.marcar_migracao_json_feita()
        return importadas

    def fechar(self):
        self.repositorio.fechar()


def criar_gerenciador_padrao() -> GerenciadorTarefas:
    """Gerenciador da aplicação real: banco em dados/ + migração do JSON."""
    gerenciador = GerenciadorTarefas(RepositorioTarefas(config.BANCO_FILE))
    gerenciador.migrar_json_legado(config.TAREFAS_FILE)
    return gerenciador
