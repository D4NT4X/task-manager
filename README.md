# Task Manager

Gerenciador de tarefas pessoal em Python, com interface web, interface de linha de comando (CLI) e API REST. Nasceu para o meu uso no dia a dia: cadastrar, acompanhar e concluir as minhas tarefas numa ferramenta própria, simples de rodar e de entender por dentro.

Os dados ficam num arquivo JSON local (`dados/tarefas.json`), criado automaticamente na primeira execução. Esse arquivo não é versionado: suas tarefas são suas e não vão parar num commit.

## Funcionalidades

- Cadastro de tarefas com título, descrição e responsável
- Listagem e busca por ID
- Atualização de título, descrição, responsável e status
- Remoção de tarefas
- Status de cada tarefa: `Pendente`, `Em andamento` ou `Concluído`
- Persistência automática em JSON
- Validação dos dados na entrada, na CLI e na API
- Interface web com contadores por status, filtro, busca, edição e exclusão na tela

## Requisitos

- Python 3.10 ou superior
- Git (para clonar o repositório)

A CLI usa só a biblioteca padrão do Python. A API usa FastAPI e Uvicorn, instalados pelo `requirements.txt`.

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

O menu permite cadastrar, listar, buscar, atualizar (incluindo o status) e remover tarefas. Na atualização, pressionar ENTER sem digitar mantém o valor atual do campo.

### Interface web e API

```bash
uvicorn taskmanager.api.main:app --reload
```

Abra `http://127.0.0.1:8000` no navegador para usar a interface web: cadastrar, filtrar por status, buscar, editar, trocar o status e excluir tarefas na tela.

A documentação interativa da API fica em `http://127.0.0.1:8000/docs`.

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Verifica se a API está no ar |
| GET | `/tarefas` | Lista as tarefas |
| POST | `/tarefas` | Cadastra uma tarefa (ID gerado automaticamente) |
| GET | `/tarefas/{id}` | Busca uma tarefa pelo ID |
| PUT | `/tarefas/{id}` | Atualiza campos da tarefa, incluindo o status |
| DELETE | `/tarefas/{id}` | Remove uma tarefa |

Exemplo de cadastro:

```bash
curl -X POST http://127.0.0.1:8000/tarefas \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Estudar FastAPI", "descricao": "Aprender criação de APIs REST", "responsavel": "Ana"}'
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

Os testes usam arquivos temporários e não tocam no seu `dados/tarefas.json`.

## Estrutura do projeto

```text
task-manager/
├── dados/                  # tarefas.json local (não versionado)
├── taskmanager/
│   ├── api/
│   │   ├── dependencies.py # instância compartilhada do gerenciador
│   │   ├── main.py         # rotas da API
│   │   └── schemas.py      # modelos de entrada e resposta
│   ├── web/                # interface web (HTML, CSS e JavaScript)
│   ├── __main__.py         # entrada: python -m taskmanager
│   ├── cli.py              # interface de linha de comando
│   ├── config.py           # caminhos e configurações
│   ├── gerenciador.py      # regras de cadastro, busca, atualização e remoção
│   ├── persistencia.py     # leitura e gravação do JSON
│   └── tarefa.py           # classe Tarefa e validações
├── tests/                  # testes automatizados com pytest
├── __main__.py             # entrada alternativa pela raiz
├── requirements.txt        # dependências da API
└── requirements-dev.txt    # dependências de desenvolvimento e testes
```

## Contribuições

Contribuições são bem-vindas. Veja o [CONTRIBUTING.md](CONTRIBUTING.md) para saber como preparar o ambiente, rodar os testes e enviar uma alteração.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
