import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator

_DATA_SEM_HORA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _prazo_fim_do_dia(valor):
    """Prazo só com data ("2030-01-31") vale até o fim do dia (23:59)."""
    if isinstance(valor, str) and _DATA_SEM_HORA.match(valor.strip()):
        return valor.strip() + "T23:59:00"
    return valor

StatusTarefa = Literal["Pendente", "Em andamento", "Concluído"]
PrioridadeTarefa = Literal["Baixa", "Média", "Alta"]
# Minutos antes do prazo; null = sem lembrete.
LembreteMinutos = Literal[0, 60, 1440]


class TarefaSchema(BaseModel):
    titulo: str
    descricao: str
    responsavel: str
    prazo: datetime | None = None
    prioridade: PrioridadeTarefa = "Média"
    categoria: str = "Pessoal"
    lembrete_minutos_antes: LembreteMinutos | None = None

    _validar_prazo = field_validator("prazo", mode="before")(
        classmethod(lambda cls, valor: _prazo_fim_do_dia(valor))
    )


class TarefaAtualizacaoSchema(BaseModel):
    titulo: str | None = None
    descricao: str | None = None
    responsavel: str | None = None
    status: StatusTarefa | None = None
    # prazo ausente mantém o atual; prazo: null limpa o prazo.
    prazo: datetime | None = None
    prioridade: PrioridadeTarefa | None = None
    categoria: str | None = None
    # lembrete ausente mantém; null remove o lembrete.
    lembrete_minutos_antes: LembreteMinutos | None = None

    _validar_prazo = field_validator("prazo", mode="before")(
        classmethod(lambda cls, valor: _prazo_fim_do_dia(valor))
    )


class TarefaRespostaSchema(BaseModel):
    id: int
    titulo: str
    descricao: str
    responsavel: str
    status: StatusTarefa
    prioridade: PrioridadeTarefa
    categoria: str
    prazo: datetime | None = None
    criada_em: datetime | None = None
    concluida_em: datetime | None = None
    arquivada: bool = False
    lembrete_minutos_antes: LembreteMinutos | None = None


class CategoriaSchema(BaseModel):
    nome: str


class CategoriaRespostaSchema(BaseModel):
    nome: str


class AdiarSchema(BaseModel):
    dias: Literal[1, 7] = 1
