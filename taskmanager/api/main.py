from pathlib import Path as CaminhoArquivo

from fastapi import FastAPI, HTTPException, Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from taskmanager.api.dependencies import gerenciador
from taskmanager.api.schemas import (
    TarefaAtualizacaoSchema,
    TarefaRespostaSchema,
    TarefaSchema,
)
from taskmanager.tarefa import Tarefa
from taskmanager.persistencia import (
    carregar_tarefas,
    salvar_tarefas,
    tarefa_para_dict,
)
from contextlib import asynccontextmanager
from taskmanager.config import TAREFAS_FILE


@asynccontextmanager
async def lifespan(app: FastAPI):
    dados = carregar_tarefas(TAREFAS_FILE)
    gerenciador.limpar()
    gerenciador.carregar_tarefas(dados)

    yield

def salvar_estado():
    try:
        salvar_tarefas(gerenciador.listar_tarefas(), TAREFAS_FILE)
    except OSError as erro:
        raise HTTPException(
            status_code=500,
            detail="Erro ao salvar os dados."
        ) from erro


app = FastAPI(
    title='Task Manager API',
    version='1.0.0',
    lifespan=lifespan
)

WEB_DIR = CaminhoArquivo(__file__).resolve().parent.parent / 'web'
app.mount('/static', StaticFiles(directory=WEB_DIR), name='static')


@app.get("/", include_in_schema=False)
def inicio():
    return FileResponse(WEB_DIR / 'index.html')

@app.get("/health")
def verificar_saude():
    return {"status": "ok"}

@app.get('/tarefas', response_model=list[TarefaRespostaSchema])
def listar_tarefas():
    return [tarefa_para_dict(tarefa) for tarefa in gerenciador.listar_tarefas()]


@app.post('/tarefas', response_model=TarefaRespostaSchema, status_code=201)
def cadastrar_tarefas(dados: TarefaSchema):
    novo_id = max(
        (tarefa.id for tarefa in gerenciador.listar_tarefas()),
        default=0
    ) + 1

    try:
        nova_tarefa = Tarefa(
            novo_id,
            dados.titulo,
            dados.descricao,
            dados.responsavel
        )

        gerenciador.cadastrar_tarefa(nova_tarefa)

    except (ValueError, TypeError) as erro:
        raise HTTPException(
            status_code=422,
            detail=str(erro)
        ) from erro

    salvar_estado()

    return tarefa_para_dict(nova_tarefa)

@app.get("/tarefas/{id_tarefa}", response_model=TarefaRespostaSchema)
def buscar_tarefa(id_tarefa: int = Path(ge=0)):
    tarefa = gerenciador.buscar_tarefa_por_id(id_tarefa)

    if tarefa is None:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada."
        )
    
    return tarefa_para_dict(tarefa)


@app.put("/tarefas/{id_tarefa}", response_model=TarefaRespostaSchema)
def atualizar_tarefa(
    dados: TarefaAtualizacaoSchema,
    id_tarefa: int = Path(ge=0),
):

    tarefa_existente = gerenciador.buscar_tarefa_por_id(id_tarefa)

    if tarefa_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada."
        )

    try:
        tarefa = gerenciador.atualizar_tarefa(
            id_tarefa,
            responsavel=dados.responsavel,
            titulo=dados.titulo,
            descricao=dados.descricao,
            status=dados.status
        )
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro))

    salvar_estado()
    return tarefa_para_dict(tarefa)

@app.delete("/tarefas/{id_tarefa}")
def remover_tarefa(id_tarefa: int = Path(ge=0)):

    tarefa_existente = gerenciador.buscar_tarefa_por_id(id_tarefa)

    if tarefa_existente is None:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada."
        )

    tarefa = gerenciador.remover_tarefa(id_tarefa)
    salvar_estado()

    return {
        "mensagem": "Tarefa removida com sucesso.",
        "id": tarefa.id
    }