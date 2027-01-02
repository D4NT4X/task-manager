"""Repositório SQLite do Task Manager, com SQL escrito à mão.

Este módulo é a única parte do projeto que fala com o banco de dados.
CLI, API, interface web e o bot do Telegram chamam a camada de serviço
(GerenciadorTarefas), que por sua vez usa este repositório.

Conceitos de SQL usados aqui, de propósito básicos para dar para ler e
aprender: CREATE TABLE com CHECK e chave estrangeira, INSERT, SELECT
com JOIN e WHERE, UPDATE, DELETE, ORDER BY com CASE e consultas
parametrizadas (o "?" no lugar do valor, que evita injeção de SQL).
"""

import logging
import os
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# Quantos backups diários ficam guardados em dados/backups/.
BACKUPS_MANTIDOS = 7
_PADRAO_BACKUP = re.compile(r"^taskmanager-(\d{4}-\d{2}-\d{2})\.db$")

from taskmanager.tarefa import Tarefa

CATEGORIAS_PADRAO = ("Trabalho", "Estudos", "Pessoal", "Casa", "Finanças")

# CHECK: o próprio banco recusa status/prioridade fora das opções, mesmo
# que algum código futuro tente gravar um valor inválido.
# REFERENCES: categoria_id precisa existir na tabela categorias.
_SCHEMA = """
CREATE TABLE IF NOT EXISTS categorias (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS tarefas (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo       TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
    descricao    TEXT NOT NULL CHECK (length(trim(descricao)) > 0),
    responsavel  TEXT NOT NULL CHECK (length(trim(responsavel)) > 0),
    status       TEXT NOT NULL DEFAULT 'Pendente'
                 CHECK (status IN ('Pendente', 'Em andamento', 'Concluído')),
    prioridade   TEXT NOT NULL DEFAULT 'Média'
                 CHECK (prioridade IN ('Baixa', 'Média', 'Alta')),
    categoria_id INTEGER NOT NULL REFERENCES categorias(id),
    prazo        TEXT,
    criada_em    TEXT NOT NULL,
    concluida_em TEXT,
    arquivada    INTEGER NOT NULL DEFAULT 0 CHECK (arquivada IN (0, 1)),
    lembrete_minutos_antes INTEGER
                 CHECK (lembrete_minutos_antes IS NULL
                        OR lembrete_minutos_antes IN (0, 60, 1440))
);

-- Avisos de lembrete já enviados. A chave única (tarefa, horário) é o
-- que impede o mesmo aviso de sair de novo depois de reiniciar o bot;
-- editar prazo/lembrete muda o horário, e o novo horário volta a valer.
CREATE TABLE IF NOT EXISTS notificacoes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    tarefa_id        INTEGER NOT NULL REFERENCES tarefas(id) ON DELETE CASCADE,
    horario_lembrete TEXT NOT NULL,
    enviado_em       TEXT NOT NULL,
    UNIQUE (tarefa_id, horario_lembrete)
);

-- Tabela de controle interno: guarda marcas do próprio programa, como
-- "a migração do JSON antigo já aconteceu", para ela rodar uma vez só.
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tarefas_status ON tarefas(status);
CREATE INDEX IF NOT EXISTS idx_tarefas_prazo ON tarefas(prazo);
CREATE INDEX IF NOT EXISTS idx_tarefas_categoria ON tarefas(categoria_id);
"""

# JOIN: junta a tarefa com o nome da categoria dela numa consulta só.
_SELECT_TAREFA = """
SELECT t.id, t.titulo, t.descricao, t.responsavel, t.status,
       t.prioridade, c.nome AS categoria, t.prazo, t.criada_em,
       t.concluida_em, t.arquivada, t.lembrete_minutos_antes
FROM tarefas t
JOIN categorias c ON c.id = t.categoria_id
"""

# Ordenação padrão: vencidas primeiro, depois o prazo mais próximo
# (sem prazo por último), prioridade Alta > Média > Baixa e, por fim, id.
_ORDEM_PADRAO = """
ORDER BY
    CASE WHEN t.prazo IS NOT NULL AND t.prazo < :agora
              AND t.status <> 'Concluído' THEN 0 ELSE 1 END,
    t.prazo IS NULL,
    t.prazo ASC,
    CASE t.prioridade WHEN 'Alta' THEN 0 WHEN 'Média' THEN 1 ELSE 2 END,
    t.id ASC
"""


def _para_texto(momento):
    # Datas são guardadas como texto ISO (ex.: 2026-12-31T09:00:00), que
    # ordena e compara certo como texto, sem precisar de tipo data.
    return momento.isoformat(timespec="seconds") if momento is not None else None


def _para_data_hora(texto):
    return datetime.fromisoformat(texto) if texto else None


def _linha_para_tarefa(linha):
    return Tarefa(
        linha["id"],
        linha["titulo"],
        linha["descricao"],
        linha["responsavel"],
        status=linha["status"],
        prazo=_para_data_hora(linha["prazo"]),
        prioridade=linha["prioridade"],
        categoria=linha["categoria"],
        criada_em=_para_data_hora(linha["criada_em"]),
        concluida_em=_para_data_hora(linha["concluida_em"]),
        arquivada=bool(linha["arquivada"]),
        lembrete_minutos_antes=linha["lembrete_minutos_antes"],
    )


class RepositorioTarefas:
    """Acesso ao banco SQLite. `caminho` pode ser ":memory:" (testes)."""

    def __init__(self, caminho):
        self.caminho = str(caminho)
        self._memoria = self.caminho == ":memory:"
        self._trava = threading.RLock()
        self._trava_backup = threading.Lock()
        self._conexao_memoria = None
        if not self._memoria:
            Path(self.caminho).parent.mkdir(parents=True, exist_ok=True)
        self._criar_schema()

    # -- conexão ---------------------------------------------------------

    def _nova_conexao(self):
        conexao = sqlite3.connect(self.caminho, timeout=5.0, check_same_thread=False)
        conexao.row_factory = sqlite3.Row  # permite ler coluna pelo nome
        # WAL: leitura e escrita ao mesmo tempo sem travar tanto (CLI + API).
        # busy_timeout: espera até 5s se outro processo estiver escrevendo.
        # foreign_keys: liga a conferência das chaves estrangeiras.
        conexao.execute("PRAGMA journal_mode=WAL")
        conexao.execute("PRAGMA busy_timeout=5000")
        conexao.execute("PRAGMA foreign_keys=ON")
        return conexao

    @contextmanager
    def _conexao(self):
        if self._memoria:
            # Banco em memória some quando a conexão fecha, então ele usa
            # uma conexão única, protegida por trava entre threads.
            with self._trava:
                if self._conexao_memoria is None:
                    self._conexao_memoria = self._nova_conexao()
                try:
                    yield self._conexao_memoria
                    self._conexao_memoria.commit()
                except Exception:
                    self._conexao_memoria.rollback()
                    raise
        else:
            conexao = self._nova_conexao()
            try:
                yield conexao
                conexao.commit()
            except Exception:
                conexao.rollback()
                raise
            finally:
                conexao.close()

    def fechar(self):
        if self._conexao_memoria is not None:
            self._conexao_memoria.close()
            self._conexao_memoria = None

    def _criar_schema(self):
        with self._conexao() as conexao:
            conexao.executescript(_SCHEMA)
            # Migração de schema: banco criado por versão anterior não tem
            # a coluna arquivada. PRAGMA table_info lista as colunas atuais;
            # se faltar, ALTER TABLE adiciona sem perder nenhuma tarefa.
            colunas = {
                linha["name"]
                for linha in conexao.execute("PRAGMA table_info(tarefas)")
            }
            if "arquivada" not in colunas:
                conexao.execute(
                    "ALTER TABLE tarefas ADD COLUMN arquivada "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (arquivada IN (0, 1))"
                )
            if "lembrete_minutos_antes" not in colunas:
                # Banco de versão anterior: adiciona a coluna vazia (sem
                # lembrete) sem tocar nas tarefas que já existem.
                conexao.execute(
                    "ALTER TABLE tarefas ADD COLUMN lembrete_minutos_antes "
                    "INTEGER CHECK (lembrete_minutos_antes IS NULL "
                    "OR lembrete_minutos_antes IN (0, 60, 1440))"
                )
            conexao.execute(
                "CREATE INDEX IF NOT EXISTS idx_tarefas_arquivada "
                "ON tarefas(arquivada)"
            )
            # Semeia as categorias padrão só num banco novo (sem nenhuma
            # categoria). Semear sempre ressuscitaria uma categoria padrão
            # que a pessoa renomeou ou excluiu de propósito.
            total_categorias = conexao.execute(
                "SELECT COUNT(*) FROM categorias"
            ).fetchone()[0]
            if total_categorias == 0:
                conexao.executemany(
                    "INSERT OR IGNORE INTO categorias (nome) VALUES (?)",
                    [(nome,) for nome in CATEGORIAS_PADRAO],
                )

    # -- backup automático -----------------------------------------------
    #
    # Um arquivo por dia em <pasta do banco>/backups/, atualizado a cada
    # alteração de dados e substituindo a cópia do mesmo dia: perda
    # máxima praticamente zero. Os dias anteriores ficam intactos (é o
    # que protege de uma exclusão acidental já refletida no backup de
    # hoje) e só os últimos BACKUPS_MANTIDOS dias são mantidos.

    @property
    def pasta_backups(self):
        return Path(self.caminho).parent / "backups"

    def fazer_backup(self, hoje=None):
        """Atualiza o backup do dia. Retorna o caminho, ou None.

        Banco em memória (testes) não gera backup. Falha de backup nunca
        derruba a operação principal: ela já foi gravada no banco; aqui
        só registramos o aviso.
        """
        if self._memoria:
            return None
        try:
            return self._gravar_backup(hoje or date.today())
        except Exception as erro:  # backup é rede de segurança, não trava o uso
            logger.warning("Não foi possível atualizar o backup do banco: %s", erro)
            return None

    def _gravar_backup(self, hoje):
        with self._trava_backup:
            pasta = self.pasta_backups
            pasta.mkdir(parents=True, exist_ok=True)
            destino = pasta / f"taskmanager-{hoje.isoformat()}.db"
            # Escreve num temporário e só então substitui (os.replace é
            # atômico): nunca fica um backup pela metade no lugar do bom.
            temporario = pasta / f".{destino.name}.tmp-{os.getpid()}-{uuid.uuid4().hex}"
            try:
                origem = sqlite3.connect(self.caminho, timeout=5.0)
                try:
                    copia = sqlite3.connect(temporario)
                    try:
                        # backup() do sqlite3 copia com o banco em uso, sem
                        # precisar parar servidor nem CLI.
                        origem.backup(copia)
                    finally:
                        copia.close()
                finally:
                    origem.close()
                os.replace(temporario, destino)
            finally:
                temporario.unlink(missing_ok=True)
            self._limpar_backups_antigos(pasta)
            return destino

    def _limpar_backups_antigos(self, pasta):
        backups = []
        for arquivo in pasta.iterdir():
            casamento = _PADRAO_BACKUP.match(arquivo.name)
            if casamento:
                try:
                    backups.append((date.fromisoformat(casamento.group(1)), arquivo))
                except ValueError:
                    continue
        backups.sort(key=lambda item: item[0], reverse=True)
        for _, arquivo in backups[BACKUPS_MANTIDOS:]:
            arquivo.unlink(missing_ok=True)

    # -- categorias ------------------------------------------------------

    def listar_categorias(self):
        with self._conexao() as conexao:
            linhas = conexao.execute(
                "SELECT nome FROM categorias ORDER BY id"
            ).fetchall()
        return [linha["nome"] for linha in linhas]

    def adicionar_categoria(self, nome):
        nome = " ".join(str(nome).split())
        if not nome:
            raise ValueError("\nO nome da categoria não pode ficar em branco!")
        with self._conexao() as conexao:
            existente = conexao.execute(
                "SELECT nome FROM categorias WHERE nome = ? COLLATE NOCASE",
                (nome,),
            ).fetchone()
            if existente is not None:
                raise ValueError(f"\nCATEGORIA JÁ EXISTE: {existente['nome']}.")
            conexao.execute("INSERT INTO categorias (nome) VALUES (?)", (nome,))
        self.fazer_backup()
        return nome

    def renomear_categoria(self, nome_atual, nome_novo):
        nome_novo = " ".join(str(nome_novo).split())
        if not nome_novo:
            raise ValueError("\nO nome da categoria não pode ficar em branco!")
        with self._conexao() as conexao:
            categoria_id, nome_existente = self._categoria_id(conexao, nome_atual)
            conflito = conexao.execute(
                "SELECT nome FROM categorias WHERE nome = ? COLLATE NOCASE "
                "AND id <> ?",
                (nome_novo, categoria_id),
            ).fetchone()
            if conflito is not None:
                raise ValueError(f"\nCATEGORIA JÁ EXISTE: {conflito['nome']}.")
            conexao.execute(
                "UPDATE categorias SET nome = ? WHERE id = ?",
                (nome_novo, categoria_id),
            )
        self.fazer_backup()
        return nome_novo

    def excluir_categoria(self, nome):
        """Exclui só categoria vazia: tarefa nenhuma é apagada junto."""
        with self._conexao() as conexao:
            categoria_id, nome_existente = self._categoria_id(conexao, nome)
            total = conexao.execute(
                "SELECT COUNT(*) FROM tarefas WHERE categoria_id = ?",
                (categoria_id,),
            ).fetchone()[0]
            if total:
                raise ValueError(
                    f"\nCATEGORIA \"{nome_existente}\" TEM {total} "
                    "TAREFA(S) E NÃO PODE SER EXCLUÍDA. Mova ou exclua "
                    "as tarefas dela antes."
                )
            conexao.execute("DELETE FROM categorias WHERE id = ?", (categoria_id,))
        self.fazer_backup()
        return nome_existente

    def _categoria_id(self, conexao, nome):
        linha = conexao.execute(
            "SELECT id, nome FROM categorias WHERE nome = ? COLLATE NOCASE",
            (nome,),
        ).fetchone()
        if linha is None:
            raise ValueError(
                f"\nCATEGORIA NÃO EXISTE: {nome}. "
                f"Categorias: {', '.join(self.listar_categorias())}."
            )
        return linha["id"], linha["nome"]

    # -- controle interno --------------------------------------------------

    def migracao_json_ja_feita(self):
        with self._conexao() as conexao:
            linha = conexao.execute(
                "SELECT valor FROM meta WHERE chave = 'migracao_json'"
            ).fetchone()
            return linha is not None

    def marcar_migracao_json_feita(self):
        with self._conexao() as conexao:
            conexao.execute(
                "INSERT OR IGNORE INTO meta (chave, valor) "
                "VALUES ('migracao_json', 'feita')"
            )

    # -- tarefas ---------------------------------------------------------

    def contar_tarefas(self):
        with self._conexao() as conexao:
            return conexao.execute("SELECT COUNT(*) FROM tarefas").fetchone()[0]

    def listar(self, status=None, categoria=None, prioridade=None,
               vencidas=False, agora=None, arquivadas=False, prazo_ate=None):
        agora = agora or datetime.now()
        # Por padrão só as ativas; arquivadas=True lista só as arquivadas.
        condicoes = ["t.arquivada = :arquivadas"]
        parametros = {"agora": _para_texto(agora),
                      "arquivadas": 1 if arquivadas else 0}
        if status is not None:
            condicoes.append("t.status = :status")
            parametros["status"] = status
        if categoria is not None:
            condicoes.append("c.nome = :categoria COLLATE NOCASE")
            parametros["categoria"] = categoria
        if prioridade is not None:
            condicoes.append("t.prioridade = :prioridade")
            parametros["prioridade"] = prioridade
        if vencidas:
            condicoes.append(
                "t.prazo IS NOT NULL AND t.prazo < :agora "
                "AND t.status <> 'Concluído'"
            )
        if prazo_ate is not None:
            # Visões Hoje/Semana: não concluídas com prazo até o limite
            # (vencidas entram, porque o prazo delas já passou do limite).
            condicoes.append(
                "t.prazo IS NOT NULL AND t.prazo <= :prazo_ate "
                "AND t.status <> 'Concluído'"
            )
            parametros["prazo_ate"] = _para_texto(prazo_ate)
        sql = _SELECT_TAREFA
        if condicoes:
            sql += "WHERE " + " AND ".join(condicoes) + "\n"
        sql += _ORDEM_PADRAO
        with self._conexao() as conexao:
            linhas = conexao.execute(sql, parametros).fetchall()
        return [_linha_para_tarefa(linha) for linha in linhas]

    def buscar(self, id_tarefa):
        with self._conexao() as conexao:
            linha = conexao.execute(
                _SELECT_TAREFA + "WHERE t.id = ?", (id_tarefa,)
            ).fetchone()
        return _linha_para_tarefa(linha) if linha is not None else None

    def _valores(self, conexao, tarefa):
        categoria_id, categoria_nome = self._categoria_id(conexao, tarefa.categoria)
        tarefa.categoria = categoria_nome  # usa a grafia já cadastrada
        if tarefa.criada_em is None:
            tarefa.criada_em = datetime.now()
        return {
            "titulo": tarefa.titulo,
            "descricao": tarefa.descricao,
            "responsavel": tarefa.responsavel,
            "status": tarefa.status,
            "prioridade": tarefa.prioridade,
            "categoria_id": categoria_id,
            "prazo": _para_texto(tarefa.prazo),
            "criada_em": _para_texto(tarefa.criada_em),
            "concluida_em": _para_texto(tarefa.concluida_em),
            "arquivada": 1 if tarefa.arquivada else 0,
            "lembrete_minutos_antes": tarefa.lembrete_minutos_antes,
        }

    def inserir(self, tarefa, preservar_id=False):
        """Insere a tarefa. Com preservar_id, mantém o ID informado (migração)."""
        with self._conexao() as conexao:
            valores = self._valores(conexao, tarefa)
            colunas = ", ".join(valores)
            marcadores = ", ".join(f":{coluna}" for coluna in valores)
            if preservar_id:
                colunas = "id, " + colunas
                marcadores = ":id, " + marcadores
                valores["id"] = tarefa.id
            try:
                cursor = conexao.execute(
                    f"INSERT INTO tarefas ({colunas}) VALUES ({marcadores})",
                    valores,
                )
            except sqlite3.IntegrityError as erro:
                raise ValueError(
                    f"TAREFA COM ID {tarefa.id} JÁ CADASTRADO."
                ) from erro
            if not preservar_id:
                tarefa.id = cursor.lastrowid  # ID gerado pelo banco
        self.fazer_backup()
        return tarefa

    def importar(self, tarefas):
        """Insere várias tarefas preservando IDs, tudo ou nada (transação)."""
        with self._conexao() as conexao:
            for tarefa in tarefas:
                valores = self._valores(conexao, tarefa)
                valores["id"] = tarefa.id
                colunas = ", ".join(valores)
                marcadores = ", ".join(f":{coluna}" for coluna in valores)
                try:
                    conexao.execute(
                        f"INSERT INTO tarefas ({colunas}) VALUES ({marcadores})",
                        valores,
                    )
                except sqlite3.IntegrityError as erro:
                    raise ValueError(
                        f"TAREFA COM ID {tarefa.id} JÁ CADASTRADO."
                    ) from erro
        self.fazer_backup()
        return len(tarefas)

    def atualizar(self, tarefa):
        with self._conexao() as conexao:
            valores = self._valores(conexao, tarefa)
            valores["id"] = tarefa.id
            atribuicoes = ", ".join(
                f"{coluna} = :{coluna}" for coluna in valores if coluna != "id"
            )
            cursor = conexao.execute(
                f"UPDATE tarefas SET {atribuicoes} WHERE id = :id", valores
            )
            if cursor.rowcount == 0:
                raise ValueError(f"\nTAREFA COM ID {tarefa.id} NÃO ENCONTRADA.")
        self.fazer_backup()
        return tarefa

    def remover(self, id_tarefa):
        tarefa = self.buscar(id_tarefa)
        if tarefa is None:
            return None
        with self._conexao() as conexao:
            conexao.execute("DELETE FROM tarefas WHERE id = ?", (id_tarefa,))
        self.fazer_backup()
        return tarefa

    def limpar_tarefas(self):
        with self._conexao() as conexao:
            conexao.execute("DELETE FROM tarefas")
        self.fazer_backup()

    def arquivar_concluidas_ate(self, limite):
        """Arquiva concluídas com concluida_em até `limite`. Retorna quantas."""
        with self._conexao() as conexao:
            cursor = conexao.execute(
                "UPDATE tarefas SET arquivada = 1 "
                "WHERE status = 'Concluído' AND arquivada = 0 "
                "AND concluida_em IS NOT NULL AND concluida_em <= ?",
                (_para_texto(limite),),
            )
            quantidade = cursor.rowcount
        if quantidade:
            self.fazer_backup()
        return quantidade

    def listar_com_prazo_ate(self, limite):
        """Tarefas não concluídas com prazo até `limite` (vencidas + vencendo).

        Consulta das visões de prazo próximo.
        """
        sql = (
            _SELECT_TAREFA
            + "WHERE t.prazo IS NOT NULL AND t.prazo <= :limite "
              "AND t.status <> 'Concluído' AND t.arquivada = 0\n"
            + _ORDEM_PADRAO
        )
        parametros = {"limite": _para_texto(limite), "agora": _para_texto(datetime.now())}
        with self._conexao() as conexao:
            linhas = conexao.execute(sql, parametros).fetchall()
        return [_linha_para_tarefa(linha) for linha in linhas]


    # -- notificações de lembrete -----------------------------------------
    # O bot pergunta quais lembretes já venceram e ainda não foram
    # avisados; cada aviso enviado fica registrado em notificacoes.

    def lembretes_pendentes(self, agora=None):
        """Tarefas com lembrete vencido e ainda sem aviso registrado.

        O horário do lembrete é prazo menos a antecedência, calculado no
        SQL com datetime(). Tarefa concluída ou arquivada não avisa.
        """
        agora = agora or datetime.now()
        sql = (
            _SELECT_TAREFA
            + "WHERE t.prazo IS NOT NULL "
              "AND t.lembrete_minutos_antes IS NOT NULL "
              "AND t.status <> 'Concluído' AND t.arquivada = 0 "
              "AND strftime('%Y-%m-%dT%H:%M:%S', t.prazo, "
              "'-' || t.lembrete_minutos_antes || ' minutes') <= :agora "
              "AND NOT EXISTS ("
              "  SELECT 1 FROM notificacoes n "
              "  WHERE n.tarefa_id = t.id "
              "  AND n.horario_lembrete = strftime("
              "      '%Y-%m-%dT%H:%M:%S', t.prazo, "
              "      '-' || t.lembrete_minutos_antes || ' minutes')"
              ")\n"
            + _ORDEM_PADRAO
        )
        parametros = {"agora": _para_texto(agora)}
        with self._conexao() as conexao:
            linhas = conexao.execute(sql, parametros).fetchall()
        return [_linha_para_tarefa(linha) for linha in linhas]

    def registrar_notificacao(self, tarefa_id, horario_lembrete, enviado_em=None):
        """Registra o aviso. False se esse horário já tinha sido avisado."""
        with self._conexao() as conexao:
            cursor = conexao.execute(
                "INSERT OR IGNORE INTO notificacoes "
                "(tarefa_id, horario_lembrete, enviado_em) VALUES (?, ?, ?)",
                (tarefa_id, _para_texto(horario_lembrete),
                 _para_texto(enviado_em or datetime.now())),
            )
            registrou = cursor.rowcount > 0
        if registrou:
            self.fazer_backup()
        return registrou

    def remover_notificacao(self, tarefa_id, horario_lembrete):
        """Desfaz o registro (envio que falhou volta a ficar pendente)."""
        with self._conexao() as conexao:
            conexao.execute(
                "DELETE FROM notificacoes "
                "WHERE tarefa_id = ? AND horario_lembrete = ?",
                (tarefa_id, _para_texto(horario_lembrete)),
            )
