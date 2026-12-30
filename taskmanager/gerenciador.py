from taskmanager.tarefa import OPCOES_STATUS, Tarefa


class GerenciadorTarefas:

    def __init__(self) -> None:
        self._dados = {}


    def cadastrar_tarefa(self,obj:Tarefa):
        if not isinstance(obj, Tarefa):
            raise TypeError('\nAPENAS INSTÂNCIAS DE TAREFAS PODEM SER CADASTRADAS.')
        if obj.id in self._dados:
            raise ValueError(f"TAREFA COM ID {obj.id} JÁ CADASTRADO.")

        self._dados[obj.id] = obj


    def limpar(self) -> None:
        self._dados.clear()


    def listar_tarefas(self) -> list[Tarefa]:
        return list(self._dados.values())


    def buscar_tarefa_por_id(self, id_tarefa:int) -> Tarefa | None:
        if not isinstance(id_tarefa, int) or isinstance(id_tarefa, bool):
            raise TypeError('\nO ID PRECISA SER UM NÚMERO INTEIRO.')
        if id_tarefa < 0:
            raise ValueError('\nAPENAS NÚMEROS POSITIVOS SÃO PERMITIDOS.')
        
        return self._dados.get(id_tarefa)


    def normalizar_texto(self, texto: str | None):
        if texto is None:
            return None
        if not isinstance(texto, str | None):
            raise TypeError("\nAPENAS TEXTOS SÃO PERMITIDOS!")
        
        texto_normalizado = " ".join(texto.split())

        if not texto_normalizado:
            raise ValueError("\nCAMPOS NÃO PODEM SER VAZIOS OU CONTER APENAS ESPAÇOS.")
        
        return texto_normalizado

        
    def atualizar_tarefa(self, 
                         id_tarefa:int,
                         responsavel: str | None = None,
                         titulo: str | None = None,
                         descricao: str | None = None,
                         status: str | None = None
                         ) -> Tarefa:


        tarefa = self.buscar_tarefa_por_id(id_tarefa)

        if tarefa is None:
            raise ValueError(f"\nTAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")

        if status is not None and status not in OPCOES_STATUS:
            raise ValueError(
                f"\nSTATUS INVÁLIDO: {status!r}. "
                f"OPÇÕES: {', '.join(OPCOES_STATUS)}."
            )

        novo_responsavel = self.normalizar_texto(responsavel)
        novo_titulo = self.normalizar_texto(titulo)
        nova_descricao = self.normalizar_texto(descricao)        

        if (novo_responsavel is None and nova_descricao is None
                and novo_titulo is None and status is None):
            return tarefa

        if novo_responsavel is not None:
            tarefa.responsavel = novo_responsavel

        if novo_titulo is not None:
            tarefa.titulo = novo_titulo

        if nova_descricao is not None:
            tarefa.descricao = nova_descricao

        if status is not None:
            tarefa.status = status

        return tarefa

    def remover_tarefa(self, id_tarefa:int) -> Tarefa:

        tarefa = self.buscar_tarefa_por_id(id_tarefa)

        if tarefa is None:
            raise ValueError(f"TAREFA COM ID {id_tarefa} NÃO ENCONTRADA.")

        del self._dados[id_tarefa]

        return tarefa


    def carregar_tarefas(self, lista_tarefas:list):

        for item in lista_tarefas:
            self.cadastrar_tarefa(item)