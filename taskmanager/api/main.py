from contextlib import asynccontextmanager
from pathlib import Path as CaminhoArquivo

from fastapi import Depends, FastAPI, HTTPException, Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from taskmanager.api.dependencies import get_gerenciador, verificar_token
from taskmanager.config import obter_token
from taskmanager.api.schemas import (
    AdiarSchema,
    CategoriaRespostaSchema,
    CategoriaSchema,
    PrioridadeTarefa,
    StatusTarefa,
    TarefaAtualizacaoSchema,
    TarefaRespostaSchema,
    TarefaSchema,
)
from taskmanager.gerenciador import GerenciadorTarefas
from taskmanager.persistencia import tarefa_para_dict


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Garante banco criado e migração do JSON legado já na subida.
    # Respeita dependency_overrides para os testes não tocarem em dados/.
    fabrica = app.dependency_overrides.get(get_gerenciador, get_gerenciador)
    fabrica()
    yield


# Com token configurado, a documentação interativa (/docs, /redoc e o
# esquema OpenAPI) fica desligada: ela expõe só o formato das rotas, mas
# não há motivo para mostrá-la na rede. Sem token (uso local), ela abre.
_TOKEN_CONFIGURADO = obter_token() is not None

app = FastAPI(
    title='Task Manager API',
    version='1.2.0',
    lifespan=lifespan,
    docs_url=None if _TOKEN_CONFIGURADO else '/docs',
    redoc_url=None if _TOKEN_CONFIGURADO else '/redoc',
    openapi_url=None if _TOKEN_CONFIGURADO else '/openapi.json',
)

WEB_DIR = CaminhoArquivo(__file__).resolve().parent.parent / 'web'
app.mount('/static', StaticFiles(directory=WEB_DIR), name='static')


@app.get("/", include_in_schema=False)
def inicio():
    return FileResponse(WEB_DIR / 'index.html')


@app.get("/health")
def verificar_saude():
    return {"status": "ok"}


@app.get('/tarefas', response_model=list[TarefaRespostaSchema],
         dependencies=[Depends(verificar_token)])
def listar_tarefas(
    status: StatusTarefa | None = None,
    categoria: str | None = None,
    prioridade: PrioridadeTarefa | None = None,
    vencidas: bool = False,
    arquivadas: bool = False,
    visao: str | None = None,
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    try:
        tarefas = gerenciador.listar_tarefas(
            status=status, categoria=categoria,
            prioridade=prioridade, vencidas=vencidas, arquivadas=arquivadas,
            visao=visao,
        )
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return [tarefa_para_dict(tarefa) for tarefa in tarefas]


@app.post('/tarefas', response_model=TarefaRespostaSchema, status_code=201,
          dependencies=[Depends(verificar_token)])
def cadastrar_tarefas(
    dados: TarefaSchema,
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    try:
        nova_tarefa = gerenciador.criar_tarefa(
            dados.titulo,
            dados.descricao,
            dados.responsavel,
            prazo=dados.prazo,
            prioridade=dados.prioridade,
            categoria=dados.categoria,
            lembrete_minutos_antes=dados.lembrete_minutos_antes,
        )
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro

    return tarefa_para_dict(nova_tarefa)


@app.get("/tarefas/{id_tarefa}", response_model=TarefaRespostaSchema,
         dependencies=[Depends(verificar_token)])
def buscar_tarefa(
    id_tarefa: int = Path(ge=0),
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    tarefa = gerenciador.buscar_tarefa_por_id(id_tarefa)
    if tarefa is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
    return tarefa_para_dict(tarefa)


@app.put("/tarefas/{id_tarefa}", response_model=TarefaRespostaSchema,
         dependencies=[Depends(verificar_token)])
def atualizar_tarefa(
    dados: TarefaAtualizacaoSchema,
    id_tarefa: int = Path(ge=0),
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    if gerenciador.buscar_tarefa_por_id(id_tarefa) is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")

    # prazo só entra na atualização se o campo veio no corpo da requisição:
    # ausente mantém, null limpa.
    extras = {}
    if "prazo" in dados.model_fields_set:
        extras["prazo"] = dados.prazo
    if "lembrete_minutos_antes" in dados.model_fields_set:
        extras["lembrete_minutos_antes"] = dados.lembrete_minutos_antes

    try:
        tarefa = gerenciador.atualizar_tarefa(
            id_tarefa,
            responsavel=dados.responsavel,
            titulo=dados.titulo,
            descricao=dados.descricao,
            status=dados.status,
            prioridade=dados.prioridade,
            categoria=dados.categoria,
            **extras,
        )
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro

    return tarefa_para_dict(tarefa)


@app.post("/tarefas/{id_tarefa}/arquivar",
          response_model=TarefaRespostaSchema,
          dependencies=[Depends(verificar_token)])
def arquivar_tarefa(
    id_tarefa: int = Path(ge=0),
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    if gerenciador.buscar_tarefa_por_id(id_tarefa) is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
    try:
        tarefa = gerenciador.arquivar_tarefa(id_tarefa)
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return tarefa_para_dict(tarefa)


@app.post("/tarefas/{id_tarefa}/desarquivar",
          response_model=TarefaRespostaSchema,
          dependencies=[Depends(verificar_token)])
def desarquivar_tarefa(
    id_tarefa: int = Path(ge=0),
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    if gerenciador.buscar_tarefa_por_id(id_tarefa) is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
    tarefa = gerenciador.desarquivar_tarefa(id_tarefa)
    return tarefa_para_dict(tarefa)


@app.post("/tarefas/{id_tarefa}/adiar",
          response_model=TarefaRespostaSchema,
          dependencies=[Depends(verificar_token)])
def adiar_tarefa(
    dados: AdiarSchema,
    id_tarefa: int = Path(ge=0),
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    if gerenciador.buscar_tarefa_por_id(id_tarefa) is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")
    try:
        tarefa = gerenciador.adiar_tarefa(id_tarefa, dias=dados.dias)
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return tarefa_para_dict(tarefa)


@app.delete("/tarefas/{id_tarefa}", dependencies=[Depends(verificar_token)])
def remover_tarefa(
    id_tarefa: int = Path(ge=0),
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    if gerenciador.buscar_tarefa_por_id(id_tarefa) is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada.")

    tarefa = gerenciador.remover_tarefa(id_tarefa)
    return {
        "mensagem": "Tarefa removida com sucesso.",
        "id": tarefa.id,
    }


@app.get('/categorias', response_model=list[CategoriaRespostaSchema],
         dependencies=[Depends(verificar_token)])
def listar_categorias(
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    return [{"nome": nome} for nome in gerenciador.listar_categorias()]


@app.post('/categorias', response_model=CategoriaRespostaSchema, status_code=201,
          dependencies=[Depends(verificar_token)])
def cadastrar_categoria(
    dados: CategoriaSchema,
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    try:
        nome = gerenciador.adicionar_categoria(dados.nome)
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return {"nome": nome}


@app.put('/categorias/{nome}', response_model=CategoriaRespostaSchema,
         dependencies=[Depends(verificar_token)])
def renomear_categoria(
    nome: str,
    dados: CategoriaSchema,
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    try:
        novo_nome = gerenciador.renomear_categoria(nome, dados.nome)
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return {"nome": novo_nome}


@app.delete('/categorias/{nome}', dependencies=[Depends(verificar_token)])
def excluir_categoria(
    nome: str,
    gerenciador: GerenciadorTarefas = Depends(get_gerenciador),
):
    """Exclui só categoria vazia; com tarefas, responde 422 e não apaga nada."""
    try:
        excluida = gerenciador.excluir_categoria(nome)
    except (ValueError, TypeError) as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return {"mensagem": "Categoria excluída com sucesso.", "nome": excluida}
