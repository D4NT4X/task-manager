from datetime import date, datetime, time, timedelta

OPCOES_STATUS = ("Pendente", "Em andamento", "Concluído")
OPCOES_PRIORIDADE = ("Baixa", "Média", "Alta")
CATEGORIA_PADRAO = "Pessoal"
# Minutos antes do prazo em que o lembrete dispara; None = sem lembrete.
OPCOES_LEMBRETE_MINUTOS = (0, 60, 1440)
ROTULOS_LEMBRETE = {None: "Sem lembrete", 0: "No prazo", 60: "1 hora antes", 1440: "1 dia antes"}


def _normalizar_texto_obrigatorio(valor, campo):
    if not isinstance(valor, str):
        raise ValueError("Apenas texto é permitido!")
    texto = " ".join(valor.split())
    if not texto:
        raise ValueError(
            "\nTitulo, Descrição e Responsável não podem ficar em branco!"
            if campo in ("titulo", "descricao", "responsavel")
            else f"\nO campo {campo} não pode ficar em branco!"
        )
    return texto


def normalizar_data_hora(valor, campo="prazo", fim_do_dia=False):
    """Aceita datetime (ou date) e devolve datetime local sem fuso.

    Uma data sem hora vira o fim daquele dia (23:59) quando
    ``fim_do_dia`` está ligado, como acontece com o prazo: "vence dia
    31" significa que o dia 31 inteiro ainda vale.

    O banco guarda datas em ISO no horário local; um datetime com fuso é
    convertido para o horário local antes de perder o fuso, para a
    comparação de vencimento continuar correta.
    """
    if valor is None:
        return None
    if isinstance(valor, datetime):
        if valor.tzinfo is not None:
            valor = valor.astimezone().replace(tzinfo=None)
        return valor
    if isinstance(valor, date):
        return datetime.combine(valor, time(23, 59) if fim_do_dia else time.min)
    raise TypeError(f"O campo {campo} precisa ser uma data e hora.")


def formatar_data_hora(valor):
    if valor is None:
        return "-"
    return valor.strftime("%d/%m/%Y %H:%M")


class Tarefa:

    def __init__(
        self,
        idd: int,
        titulo: str,
        descricao: str,
        responsavel: str,
        status: str = "Pendente",
        prazo: datetime | None = None,
        prioridade: str = "Média",
        categoria: str = CATEGORIA_PADRAO,
        criada_em: datetime | None = None,
        concluida_em: datetime | None = None,
        arquivada: bool = False,
        lembrete_minutos_antes: int | None = None,
    ):
        if not isinstance(idd, int) or isinstance(idd, bool):
            raise TypeError('O ID PRECISA SER UM NÚMERO INTEIRO !')
        if idd < 0:
            raise ValueError('APENAS NÚMEROS POSITIVOS SÃO PERMITIDOS !')

        self.id = idd
        self.titulo = _normalizar_texto_obrigatorio(titulo, "titulo")
        self.descricao = _normalizar_texto_obrigatorio(descricao, "descricao")
        self.responsavel = _normalizar_texto_obrigatorio(responsavel, "responsavel")
        self.prazo = normalizar_data_hora(prazo, "prazo", fim_do_dia=True)
        self.criada_em = normalizar_data_hora(criada_em, "criada_em")
        self.concluida_em = normalizar_data_hora(concluida_em, "concluida_em")

        if prioridade not in OPCOES_PRIORIDADE:
            raise ValueError(
                f"\nPRIORIDADE INVÁLIDA: {prioridade!r}. "
                f"OPÇÕES: {', '.join(OPCOES_PRIORIDADE)}."
            )
        self.prioridade = prioridade
        self.categoria = _normalizar_texto_obrigatorio(categoria, "categoria")

        if lembrete_minutos_antes is not None:
            if (isinstance(lembrete_minutos_antes, bool)
                    or lembrete_minutos_antes not in OPCOES_LEMBRETE_MINUTOS):
                raise ValueError(
                    "\nLEMBRETE INVÁLIDO. Opções: sem lembrete, no prazo, "
                    "1 hora antes ou 1 dia antes."
                )
            if self.prazo is None:
                raise ValueError(
                    "\nLEMBRETE SÓ COM PRAZO: defina o prazo da tarefa "
                    "antes de escolher o lembrete."
                )
        self.lembrete_minutos_antes = lembrete_minutos_antes

        if not isinstance(arquivada, bool):
            raise TypeError("O campo arquivada precisa ser verdadeiro ou falso.")
        self.arquivada = arquivada

        self.__status = "Pendente"
        self.status = status  # valida contra OPCOES_STATUS

    @property
    def horario_lembrete(self):
        """Quando o lembrete dispara, ou None se não houver lembrete."""
        if self.prazo is None or self.lembrete_minutos_antes is None:
            return None
        return self.prazo - timedelta(minutes=self.lembrete_minutos_antes)

    @property
    def vencida(self):
        return (
            self.prazo is not None
            and self.status != "Concluído"
            and self.prazo < datetime.now()
        )

    def __str__(self):
        return f"""
    ID          = {self.id}
    TITULO      = {self.titulo}
    DESCRIÇÃO   = {self.descricao}
    RESPONSÁVEL = {self.responsavel}
    STATUS      = {self.status}
    PRIORIDADE  = {self.prioridade}
    CATEGORIA   = {self.categoria}
    PRAZO       = {formatar_data_hora(self.prazo)}
    LEMBRETE    = {ROTULOS_LEMBRETE[self.lembrete_minutos_antes]}
    CRIADA EM   = {formatar_data_hora(self.criada_em)}
    CONCLUÍDA EM= {formatar_data_hora(self.concluida_em)}
    ARQUIVADA   = {"Sim" if self.arquivada else "Não"}
    """

    def __repr__(self):
        return (
            f"(classe={self.__class__.__name__}, idd={self.id!r}, "
            f"titulo={self.titulo!r}, descricao={self.descricao!r}, "
            f"responsavel={self.responsavel!r}, status={self.status!r}, "
            f"prioridade={self.prioridade!r}, categoria={self.categoria!r}, "
            f"prazo={self.prazo!r}, arquivada={self.arquivada!r}, "
            f"lembrete_minutos_antes={self.lembrete_minutos_antes!r})"
        )

    def __eq__(self, valor: object):
        if not isinstance(valor, Tarefa):
            return NotImplemented
        return self.id == valor.id

    __hash__ = object.__hash__

    @property
    def status(self):
        return self.__status

    @status.setter
    def status(self, atualizar: str):
        if atualizar in OPCOES_STATUS:
            self.__status = atualizar
        else:
            raise ValueError(
                f"\nAtualização de status do \"[ ID {self.id} ]\" não autorizada!"
            )
