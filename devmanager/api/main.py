from fastapi import FastAPI, HTTPException, Path
from devmanager.api.dependencies import gerenciador
from devmanager.api.schemas import TarefaSchema, TarefaAtualizacaoSchema
from devmanager.tarefa import Tarefa
from devmanager.persistencia import carregar_tarefas, salvar_tarefas
from contextlib import asynccontextmanager
from devmanager.config import TAREFAS_FILE


@asynccontextmanager
async def lifespan(app: FastAPI):
    dados = carregar_tarefas(TAREFAS_FILE)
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
    title='DevManager API',
    version='1.0.0',
    lifespan=lifespan
)

@app.get("/")
def inicio():
    return {"mensagem": "DevManager API está funcionando!"}

@app.get("/health")
def verificar_saude():
    return {"status": "ok"}

@app.get('/tarefas')
def listar_tarefas():
    return gerenciador.listar_tarefas()


@app.post('/tarefas')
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

    return nova_tarefa

@app.get("/tarefas/{id_tarefa}")
def buscar_tarefa(id_tarefa: int):
    tarefa = gerenciador.buscar_tarefa_por_id(id_tarefa)

    if tarefa is None:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada."
        )
    
    return tarefa


@app.put("/tarefas/{id_tarefa}")
def atualizar_tarefa(id_tarefa: int, dados: TarefaAtualizacaoSchema):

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
            descricao=dados.descricao
        )
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro))

    salvar_estado()
    return tarefa

@app.delete("/tarefas/{id_tarefa}")
def remover_tarefa(id_tarefa: int):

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