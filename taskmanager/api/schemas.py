from datetime import datetime
from typing import Literal

from pydantic import BaseModel

StatusTarefa = Literal["Pendente", "Em andamento", "Concluído"]
PrioridadeTarefa = Literal["Baixa", "Média", "Alta"]


class TarefaSchema(BaseModel):
    titulo: str
    descricao: str
    responsavel: str
    prazo: datetime | None = None
    prioridade: PrioridadeTarefa = "Média"
    categoria: str = "Pessoal"


class TarefaAtualizacaoSchema(BaseModel):
    titulo: str | None = None
    descricao: str | None = None
    responsavel: str | None = None
    status: StatusTarefa | None = None
    # prazo ausente mantém o atual; prazo: null limpa o prazo.
    prazo: datetime | None = None
    prioridade: PrioridadeTarefa | None = None
    categoria: str | None = None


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


class CategoriaSchema(BaseModel):
    nome: str


class CategoriaRespostaSchema(BaseModel):
    nome: str
