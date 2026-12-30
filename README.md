# DevManager 📋

Um gerenciador de tarefas desenvolvido em Python, com interface de linha de comando (CLI), organização modular e persistência de dados em arquivos JSON.

O projeto foi desenvolvido com o objetivo de praticar conceitos de Python, programação orientada a objetos, organização de código e arquitetura de software.

## 🚀 Funcionalidades

Atualmente, o DevManager oferece:

- **Cadastro de tarefas:** criação de tarefas com ID, título, descrição e responsável.
- **Listagem de tarefas:** visualização das tarefas cadastradas.
- **Busca por ID:** localização de uma tarefa específica.
- **Atualização de tarefas:** alteração do título, descrição e responsável.
- **Remoção de tarefas:** exclusão de tarefas cadastradas.
- **Controle de status:** cada tarefa possui um status, com as opções Pendente, Em andamento e Concluído.
- **Persistência de dados:** armazenamento e carregamento automático das tarefas em arquivo JSON.
- **Validação de dados:** verificação dos valores recebidos durante o cadastro e a atualização.

## 🛠️ Tecnologias e requisitos

- Python 3.10 ou superior.
- Git.
- Ambiente virtual Python (`venv`).

**Dependências externas:** nenhuma. O projeto utiliza recursos da biblioteca padrão do Python.

## 📁 Estrutura do projeto

```text
Dev_manager/
├── dados/
│   └── tarefas.json
├── devmanager/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── config.py
│   ├── gerenciador.py
│   ├── persistencia.py
│   └── tarefa.py
├── __main__.py
├── .gitignore
├── AGENTS.md
└── README.md
```

### Organização dos módulos

| Arquivo | Responsabilidade |
|---|---|
| `tarefa.py` | Define a classe Tarefa e suas validações. |
| `gerenciador.py` | Gerencia o cadastro, a busca, a atualização, a listagem e a remoção de tarefas. |
| `persistencia.py` | Responsável pela serialização, desserialização, leitura e gravação dos dados JSON. |
| `config.py` | Centraliza os caminhos e as configurações do projeto. |
| `cli.py` | Contém a interface de linha de comando e suas operações. |
| `devmanager/__main__.py` | Permite iniciar o projeto como um pacote Python. |
| `__main__.py` | Ponto de entrada da aplicação pela raiz do projeto. |

## ⚙️ Instalação e configuração

### 1. Clonar o repositório

```bash
git clone <URL_DO_REPOSITORIO>
cd Dev_manager
```

### 2. Criar o ambiente virtual

No Linux:

```bash
python3 -m venv .venv
```

### 3. Ativar o ambiente virtual

```bash
source .venv/bin/activate
```

### 4. Executar a aplicação

Com o ambiente virtual ativado, execute um dos comandos abaixo a partir da raiz do projeto:

**Opção 1 — Inicialização pela raiz:**

```bash
python __main__.py
```

**Opção 2 — Inicialização como pacote Python:**

```bash
python -m devmanager
```

## 💾 Persistência de dados

Os dados das tarefas são armazenados no arquivo:

```text
dados/tarefas.json
```

O arquivo é criado automaticamente quando ainda não existe.

As tarefas cadastradas são carregadas durante a inicialização da aplicação e salvas após operações que modificam os dados.

## 🔮 Próximos objetivos

O DevManager está em desenvolvimento e possui como objetivos futuros:

- Implementação de testes automatizados com Pytest.
- Desenvolvimento de uma API REST com FastAPI.
- Integração com banco de dados SQLite.
- Utilização de SQLAlchemy.
- Melhorias na arquitetura e na qualidade do código.

## 📌 Status do projeto

Em desenvolvimento.

Este projeto faz parte de um portfólio de estudos e evolução prática em desenvolvimento backend com Python.