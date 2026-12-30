from pydantic import BaseModel


class TarefaSchema(BaseModel):
    titulo: str
    descricao: str
    responsavel: str

class TarefaAtualizacaoSchema(BaseModel):
    titulo: str | None = None
    descricao: str | None = None
    responsavel: str | None = None