class Tarefa:

    def __init__(self, idd:int, titulo:str, descricao:str, responsavel:str):

        if not isinstance(idd, int) or isinstance(idd, bool):
            raise TypeError('O ID PRECISA SER UM NÚMERO INTEIRO !') 
        if idd < 0:
            raise ValueError('APENAS NÚMEROS POSITIVOS SÃO PERMITIDOS !')
        if not isinstance(titulo, str) or not isinstance(descricao, str) or not isinstance(responsavel, str):
            raise ValueError("Apenas texto é permitido!")
        
        titulo = " ".join(titulo.split())
        descricao = " ".join(descricao.split())
        responsavel = " ".join(responsavel.split())

        if not all([titulo, descricao, responsavel]):
            raise ValueError("\nTitulo, Descrição e Responsável não podem ficar em branco!")


        self.id = idd
        self.titulo = titulo
        self.descricao = descricao
        self.responsavel = responsavel
        self.__status = "Pendente"



    def __str__(self):
        return f"""
    ID          = {self.id}
    TITULO      = {self.titulo}
    DESCRIÇÃO   = {self.descricao}
    RESPONSÁVEL = {self.responsavel}
    STATUS      = {self.status}
    """  

    def __repr__(self):
        return f"(classe={self.__class__.__name__}, idd={self.id!r}, titulo={self.titulo!r}, descricao={self.descricao!r}, responsavel={self.responsavel!r}, status={self.status!r})" 

    def __eq__(self, valor:object):
        if not isinstance(valor, Tarefa):
            return NotImplemented

        return self.id == valor.id


    @property
    def status(self):
        return self.__status

    @status.setter
    def status(self, atualizar:str):

        opcoes_status = ["Pendente", "Em andamento", "Concluído"]

        if atualizar in opcoes_status:
            self.__status = atualizar

        else:
           raise ValueError(f"\nAtualização de status do \"[ ID {self.id} ]\" não autorizada!")

