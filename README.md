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
- Acesso pelo celular na rede local protegido por token (opcional, configurado num arquivo `.env` fora do Git)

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

### Acesso pelo celular (rede local, com token)

Sem token configurado, a ferramenta é só local e sem login, como no uso
acima. Para entrar pelo celular, primeiro configure um token de acesso:
copie o `.env.example` para `.env` na raiz do projeto e troque o valor por
um token longo e aleatório. Para gerar um:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

```text
TASKMANAGER_TOKEN=cole-o-token-gerado-aqui
```

O `.env` fica fora do Git e nunca deve ser compartilhado. Com o token
configurado, as rotas de tarefas e categorias exigem o token em cada
requisição (cabeçalho `Authorization: Bearer <token>` ou
`X-TaskManager-Token`), e a interface web mostra uma tela de entrada
pedindo o token, que fica guardado no navegador. A CLI não muda: ela
acessa o banco direto no computador.

Depois rode o servidor escutando na rede local:

```bash
uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
```

Descubra o IP do computador na rede: no Windows, rode `ipconfig` no prompt
de comando e procure o "Endereço IPv4" do adaptador Wi-Fi (algo como
`192.168.0.10`). Na primeira vez, o firewall do Windows pode perguntar se
permite o acesso do Python à rede; permita apenas em redes privadas.

No celular, conectado no mesmo Wi-Fi, abra:

```text
http://IP-DO-COMPUTADOR:8000
```

Digite o token na tela de entrada uma vez; nas próximas, o navegador
lembra. O botão "Sair" apaga o token guardado naquele aparelho.

Avisos importantes:

- **Sem token, não abra o servidor para a rede** (`--host 0.0.0.0`):
  qualquer aparelho no seu Wi-Fi conseguiria ler e apagar suas tarefas.
- Isso é acesso pela **rede local**, com o computador ligado. **Não abra
  porta no roteador para a internet**: sem HTTPS, o token e os dados
  viajariam sem criptografia.
- Com token configurado, a documentação interativa (`/docs`) fica
  desligada. Sem token, ela abre em `http://127.0.0.1:8000/docs`.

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

Com token configurado, inclua o cabeçalho de autenticação nas chamadas,
por exemplo `-H "Authorization: Bearer SEU-TOKEN"`.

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
