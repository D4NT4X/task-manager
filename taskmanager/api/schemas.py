from typing import Literal

from pydantic import BaseModel

StatusTarefa = Literal["Pendente", "Em andamento", "Concluído"]


class TarefaSchema(BaseModel):
    titulo: str
    descricao: str
    responsavel: str


class TarefaAtualizacaoSchema(BaseModel):
    titulo: str | None = None
    descricao: str | None = None
    responsavel: str | None = None
    status: StatusTarefa | None = None


class TarefaRespostaSchema(BaseModel):
    id: int
    titulo: str
    descricao: str
    responsavel: str
    status: StatusTarefa
