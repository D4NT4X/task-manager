# Task Manager

[![Testes](https://github.com/D4NT4X/task-manager/actions/workflows/testes.yml/badge.svg)](https://github.com/D4NT4X/task-manager/actions/workflows/testes.yml)

Gerenciador de tarefas pessoal em Python, com interface web, interface de linha de comando (CLI) e API REST. Nasceu para o meu uso no dia a dia: cadastrar, acompanhar e concluir as minhas tarefas numa ferramenta própria, simples de rodar e de entender por dentro.

Os dados ficam num banco SQLite local (`dados/taskmanager.db`), criado automaticamente na primeira execução. Esse arquivo não é versionado: suas tarefas são suas e não vão parar num commit.

Quem usava a versão anterior, com `dados/tarefas.json`, não perde nada: na primeira execução, as tarefas do JSON são importadas para o SQLite preservando IDs e status, e o JSON fica intacto. A importação acontece uma única vez; depois disso, o banco é a fonte dos dados.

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
- Acesso pelo celular na rede local protegido por token (opcional, configurado num arquivo `.env` fora do Git), com gerador de token local na CLI
- Backup automático do banco a cada alteração: um arquivo por dia em `dados/backups/`, mantendo os últimos 7 dias
- Arquivar tarefas concluídas: manual, pelo botão na web ou opção na CLI, e automático após 7 dias da conclusão; arquivadas saem da lista principal e podem ser desarquivadas, nada é apagado
- Atalhos `iniciar.bat` (Windows) e `iniciar.sh` (Linux/Mac) para subir o servidor sem digitar comando
- Testes automáticos no GitHub (CI) a cada push e pull request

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

O menu permite cadastrar (o ID é gerado pelo banco), listar, buscar, atualizar, remover tarefas, adicionar categorias, arquivar tarefa concluída e ver/desarquivar as arquivadas. O prazo é digitado no formato `dd/mm/aaaa hh:mm` e pode ficar vazio. Na atualização, pressionar ENTER sem digitar mantém o valor atual do campo, e `-` no prazo remove o prazo da tarefa. Tarefa concluída há 7 dias ou mais é arquivada automaticamente ao abrir/listar; reabrir uma arquivada desarquiva.

### Iniciar com dois cliques (atalhos)

Com as dependências instaladas e o token gerado (veja a seção do celular
abaixo), dá para subir o servidor sem digitar comando:

- **Windows:** dois cliques em `iniciar.bat`. Ele ativa o ambiente virtual
  se existir, sobe o servidor aberto para a rede local e mostra o
  endereço deste computador e o link pronto para abrir no celular. Se
  algo der errado, a janela fica aberta mostrando o erro.
- **Linux/Mac:** no terminal, na pasta do projeto:

  ```bash
  ./iniciar.sh
  ```

  Se o sistema recusar por permissão, rode `chmod +x iniciar.sh` uma vez
  e tente de novo. O script mostra o endereço local e o da rede.

- **Celular:** não precisa de atalho, é só abrir o endereço no navegador,
  como explicado na seção de acesso pelo celular.

Para parar o servidor, feche a janela do atalho ou pressione `Ctrl+C`.
Sem token configurado, não use os atalhos: eles sobem o servidor aberto
para a rede local, e qualquer aparelho no seu Wi-Fi entraria sem senha.

### Interface web e API

```bash
uvicorn taskmanager.api.main:app --reload
```

Abra `http://127.0.0.1:8000` no navegador para usar a interface web: cadastrar, filtrar por status, categoria e prioridade, buscar, editar, trocar o status e excluir tarefas na tela. Tarefas vencidas aparecem destacadas em vermelho.

### Acesso pelo celular (rede local, com token)

Sem token configurado, a ferramenta é só local e sem login, como no uso
acima. Para entrar pelo celular, primeiro gere um token de acesso com o
comando local da própria ferramenta:

```bash
python -m taskmanager gerar-token
```

Ele gera um token forte, grava no arquivo `.env` na raiz do projeto
(preservando outras linhas que já existirem) e mostra o token no
terminal para você copiar e colar na tela de entrada do navegador. Se
já houver um token, ele pede confirmação antes de substituir, porque os
aparelhos que usam o token atual vão precisar entrar de novo. O gerador
é 100% local: nenhuma rota da web/API gera ou mostra token.

Alternativa manual: copie o `.env.example` para `.env` e troque o valor
por um token longo e aleatório, por exemplo gerado com
`python -c "import secrets; print(secrets.token_urlsafe(32))"`, deixando
o arquivo assim:

```text
TASKMANAGER_TOKEN=cole-o-token-gerado-aqui
```

O `.env` fica fora do Git e nunca deve ser compartilhado. Com o token
configurado, as rotas de tarefas e categorias exigem o token em cada
requisição (cabeçalho `Authorization: Bearer <token>` ou
`X-TaskManager-Token`), e a interface web mostra uma tela de entrada
pedindo o token, que fica guardado no navegador. A CLI não muda: ela
acessa o banco direto no computador.

Depois rode o servidor escutando na rede local, pelo atalho
(`iniciar.bat` no Windows, `./iniciar.sh` no Linux/Mac) ou pelo comando:

```bash
uvicorn taskmanager.api.main:app --host 0.0.0.0 --port 8000
```

Os atalhos detectam o IP do computador na rede local e já mostram o link
pronto para o celular, no formato `http://IP-DO-COMPUTADOR:8000`. Se você
subir pelo comando manual, descubra o IP: no Windows, rode `ipconfig` no
prompt de comando e procure o "Endereço IPv4" do adaptador Wi-Fi. Na
primeira vez, o firewall do Windows pode perguntar se permite o acesso do
Python à rede; permita apenas em redes privadas.

No celular, conectado no mesmo Wi-Fi, abra o link mostrado pelo atalho.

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

### Backup automático

A cada alteração de dados (cadastrar, editar, excluir, mudar status,
nova categoria, arquivar), o banco é copiado para
`dados/backups/taskmanager-AAAA-MM-DD.db`, substituindo a cópia do mesmo
dia. Os backups dos dias anteriores ficam intactos e só os últimos 7
dias são mantidos; os mais antigos são apagados automaticamente. A pasta
`dados/backups/` fica fora do Git.

Se um dia precisar restaurar: pare o servidor e a CLI, copie o arquivo
de backup escolhido por cima de `dados/taskmanager.db` e inicie de novo.
Se a cópia de hoje já tiver uma exclusão acidental, use a de ontem.

### API REST

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Verifica se a API está no ar |
| GET | `/tarefas` | Lista as tarefas ativas (filtros: `status`, `categoria`, `prioridade`, `vencidas`; `arquivadas=true` lista só as arquivadas) |
| POST | `/tarefas` | Cadastra uma tarefa (ID gerado automaticamente) |
| GET | `/tarefas/{id}` | Busca uma tarefa pelo ID |
| PUT | `/tarefas/{id}` | Atualiza campos da tarefa; `prazo: null` limpa o prazo |
| DELETE | `/tarefas/{id}` | Remove uma tarefa |
| POST | `/tarefas/{id}/arquivar` | Arquiva uma tarefa concluída |
| POST | `/tarefas/{id}/desarquivar` | Desarquiva uma tarefa |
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
No GitHub, a mesma suíte roda automaticamente a cada push e pull request
(workflow `Testes`, Python 3.10 e 3.12); o resultado aparece na aba
Actions e como ✓ ou ✗ ao lado do commit.

## Estrutura do projeto

```text
task-manager/
├── dados/                  # taskmanager.db e backups/ locais (não versionados)
├── .github/workflows/      # CI: testes automáticos a cada push
├── iniciar.bat             # atalho do servidor no Windows (dois cliques)
├── iniciar.sh              # atalho do servidor no Linux/Mac
├── taskmanager/
│   ├── api/
│   │   ├── dependencies.py # gerenciador compartilhado da API
│   │   ├── main.py         # rotas da API
│   │   └── schemas.py      # modelos de entrada e resposta
│   ├── web/                # interface web (HTML, CSS e JavaScript)
│   ├── __main__.py         # entrada: python -m taskmanager
│   ├── cli.py              # interface de linha de comando e gerador de token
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
