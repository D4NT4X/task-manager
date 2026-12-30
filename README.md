# Task Manager

Gerenciador de tarefas pessoal em Python, com interface web, interface de linha de comando (CLI) e API REST. Nasceu para o meu uso no dia a dia: cadastrar, acompanhar e concluir as minhas tarefas numa ferramenta própria, simples de rodar e de entender por dentro.

Os dados ficam num banco SQLite local (`dados/taskmanager.db`), criado automaticamente na primeira execução. Esse arquivo não é versionado: suas tarefas são suas e não vão parar num commit.

Quem usava a versão anterior, com `dados/tarefas.json`, não perde nada: na primeira execução com o banco vazio, as tarefas do JSON são importadas para o SQLite preservando IDs e status, e o JSON fica intacto como backup.

## Funcionalidades

- Cadastro de tarefas com título, descrição, responsável, prazo (data e hora, opcional), prioridade (`Baixa`, `Média` ou `Alta`) e categoria
- Cinco categorias padrão (Trabalho, Estudos, Pessoal, Casa e Finanças) e opção de adicionar categorias próprias
- Listagem ordenada com as vencidas primeiro, depois o prazo mais próximo e a prioridade mais alta
- Busca por ID e filtros por status, categoria, prioridade e vencidas
- Atualização de todos os campos, incluindo o status (`Pendente`, `Em andamento` ou `Concluído`); concluir grava a data de conclusão, reabrir limpa
- Remoção de tarefas
- Persistência em SQLite com SQL escrito à mão (`sqlite3` da biblioteca padrão, sem ORM)
- Validação dos dados na entrada, na CLI, na API e no próprio banco (restrições `CHECK` e chave estrangeira)
- Interface web adaptativa: no computador o formulário fica fixo ao lado da lista; no celular a tela principal é a lista de tarefas e o formulário abre pelo botão "+ Nova tarefa"

## Requisitos

- Python 3.10 ou superior
- Git (para clonar o repositório)

A CLI e o banco usam só a biblioteca padrão do Python. A API usa FastAPI e Uvicorn, instalados pelo `requirements.txt`.

## Instalação

```bash
git clone https://github.com/D4NT4X/task-manager.git
cd task-manager
```

Crie e ative o ambiente virtual:

No Windows:

```bat
py -m venv .venv
.venv\Scripts\activate
```

No Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências da API:

```bash
pip install -r requirements.txt
```

## Uso

### CLI

```bash
python -m taskmanager
```

O menu permite cadastrar (o ID é gerado pelo banco), listar, buscar, atualizar, remover tarefas e adicionar categorias. O prazo é digitado no formato `dd/mm/aaaa hh:mm` e pode ficar vazio. Na atualização, pressionar ENTER sem digitar mantém o valor atual do campo, e `-` no prazo remove o prazo da tarefa.

### Interface web e API

```bash
uvicorn taskmanager.api.main:app --reload
```

Abra `http://127.0.0.1:8000` no navegador para usar a interface web: cadastrar, filtrar por status, categoria e prioridade, buscar, editar, trocar o status e excluir tarefas na tela. Tarefas vencidas aparecem destacadas em vermelho.

No celular, na mesma rede Wi-Fi, rode o servidor escutando na rede local e abra o endereço do computador:

```bash
uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
```

```text
http://IP-DO-COMPUTADOR:8000
```

Atenção: a API ainda não tem autenticação, então qualquer aparelho na sua rede local consegue acessar. Não abra a porta no roteador para a internet.

A documentação interativa da API fica em `http://127.0.0.1:8000/docs`.

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Verifica se a API está no ar |
| GET | `/tarefas` | Lista as tarefas (filtros: `status`, `categoria`, `prioridade`, `vencidas`) |
| POST | `/tarefas` | Cadastra uma tarefa (ID gerado automaticamente) |
| GET | `/tarefas/{id}` | Busca uma tarefa pelo ID |
| PUT | `/tarefas/{id}` | Atualiza campos da tarefa; `prazo: null` limpa o prazo |
| DELETE | `/tarefas/{id}` | Remove uma tarefa |
| GET | `/categorias` | Lista as categorias |
| POST | `/categorias` | Adiciona uma categoria |

Exemplo de cadastro:

```bash
curl -X POST http://127.0.0.1:8000/tarefas \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Estudar FastAPI", "descricao": "Aprender criação de APIs REST", "responsavel": "Ana", "prazo": "2030-01-31T09:00:00", "prioridade": "Alta", "categoria": "Estudos"}'
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

Os testes usam bancos temporários e não tocam nos seus dados em `dados/`.

## Estrutura do projeto

```text
task-manager/
├── dados/                  # taskmanager.db local (não versionado)
├── taskmanager/
│   ├── api/
│   │   ├── dependencies.py # gerenciador compartilhado da API
│   │   ├── main.py         # rotas da API
│   │   └── schemas.py      # modelos de entrada e resposta
│   ├── web/                # interface web (HTML, CSS e JavaScript)
│   ├── __main__.py         # entrada: python -m taskmanager
│   ├── cli.py              # interface de linha de comando
│   ├── config.py           # caminhos e configurações
│   ├── gerenciador.py      # camada de serviço: regras e migração do JSON
│   ├── persistencia.py     # conversão Tarefa/dict e leitura do JSON legado
│   ├── repositorio.py      # acesso ao SQLite com SQL à mão
│   └── tarefa.py           # classe Tarefa e validações
├── tests/                  # testes automatizados com pytest
├── __main__.py             # entrada alternativa pela raiz
├── requirements.txt        # dependências da API
└── requirements-dev.txt    # dependências de desenvolvimento e testes
```

CLI, API e interface web falam com a mesma camada de serviço (`gerenciador.py`), que é a única que usa o repositório SQLite. É esse desenho que permite plugar novas entradas no futuro, como um bot de lembretes, sem reescrever a ferramenta.

## Contribuições

Contribuições são bem-vindas. Veja o [CONTRIBUTING.md](CONTRIBUTING.md) para saber como preparar o ambiente, rodar os testes e enviar uma alteração.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
