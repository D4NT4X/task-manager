"""Repositório SQLite do Task Manager, com SQL escrito à mão.

Este módulo é a única parte do projeto que fala com o banco de dados.
CLI, API, interface web e (no futuro) o bot chamam a camada de serviço
(GerenciadorTarefas), que por sua vez usa este repositório.

Conceitos de SQL usados aqui, de propósito básicos para dar para ler e
aprender: CREATE TABLE com CHECK e chave estrangeira, INSERT, SELECT
com JOIN e WHERE, UPDATE, DELETE, ORDER BY com CASE e consultas
parametrizadas (o "?" no lugar do valor, que evita injeção de SQL).
"""

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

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
    concluida_em TEXT
);

CREATE INDEX IF NOT EXISTS idx_tarefas_status ON tarefas(status);
CREATE INDEX IF NOT EXISTS idx_tarefas_prazo ON tarefas(prazo);
CREATE INDEX IF NOT EXISTS idx_tarefas_categoria ON tarefas(categoria_id);
"""

# JOIN: junta a tarefa com o nome da categoria dela numa consulta só.
_SELECT_TAREFA = """
SELECT t.id, t.titulo, t.descricao, t.responsavel, t.status,
       t.prioridade, c.nome AS categoria, t.prazo, t.criada_em, t.concluida_em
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
    )


class RepositorioTarefas:
    """Acesso ao banco SQLite. `caminho` pode ser ":memory:" (testes)."""

    def __init__(self, caminho):
        self.caminho = str(caminho)
        self._memoria = self.caminho == ":memory:"
        self._trava = threading.RLock()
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
            # INSERT OR IGNORE: semeia as categorias padrão sem duplicar
            # quando o banco já existe.
            conexao.executemany(
                "INSERT OR IGNORE INTO categorias (nome) VALUES (?)",
                [(nome,) for nome in CATEGORIAS_PADRAO],
            )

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
        return nome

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

    # -- tarefas ---------------------------------------------------------

    def contar_tarefas(self):
        with self._conexao() as conexao:
            return conexao.execute("SELECT COUNT(*) FROM tarefas").fetchone()[0]

    def listar(self, status=None, categoria=None, prioridade=None,
               vencidas=False, agora=None):
        agora = agora or datetime.now()
        condicoes = []
        parametros = {"agora": _para_texto(agora)}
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
        return tarefa

    def remover(self, id_tarefa):
        tarefa = self.buscar(id_tarefa)
        if tarefa is None:
            return None
        with self._conexao() as conexao:
            conexao.execute("DELETE FROM tarefas WHERE id = ?", (id_tarefa,))
        return tarefa

    def limpar_tarefas(self):
        with self._conexao() as conexao:
            conexao.execute("DELETE FROM tarefas")

    def listar_com_prazo_ate(self, limite):
        """Tarefas não concluídas com prazo até `limite` (vencidas + vencendo).

        É a consulta que o futuro bot de lembretes vai usar.
        """
        sql = (
            _SELECT_TAREFA
            + "WHERE t.prazo IS NOT NULL AND t.prazo <= :limite "
              "AND t.status <> 'Concluído'\n"
            + _ORDEM_PADRAO
        )
        parametros = {"limite": _para_texto(limite), "agora": _para_texto(datetime.now())}
        with self._conexao() as conexao:
            linhas = conexao.execute(sql, parametros).fetchall()
        return [_linha_para_tarefa(linha) for linha in linhas]
