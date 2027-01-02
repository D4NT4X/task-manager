# Task Manager

[![Testes](https://github.com/D4NT4X/task-manager/actions/workflows/testes.yml/badge.svg)](https://github.com/D4NT4X/task-manager/actions/workflows/testes.yml)

Gerenciador de tarefas pessoal em Python, com interface web, interface de linha de comando (CLI), API REST e bot do Telegram para lembretes e comandos rápidos. Nasceu para o meu uso no dia a dia: cadastrar, acompanhar e concluir as minhas tarefas numa ferramenta própria, simples de rodar e de entender por dentro.

Os dados ficam num banco SQLite local (`dados/taskmanager.db`), criado automaticamente na primeira execução. Esse arquivo não é versionado: suas tarefas são suas e não vão parar num commit.

Quem usava a versão anterior, com `dados/tarefas.json`, não perde nada: na primeira execução, as tarefas do JSON são importadas para o SQLite preservando IDs e status, e o JSON fica intacto. A importação acontece uma única vez; depois disso, o banco é a fonte dos dados.

## Funcionalidades

- Cadastro de tarefas com título, descrição, responsável, prazo (data e hora ou só a data, opcional), prioridade (`Baixa`, `Média` ou `Alta`), categoria e lembrete (sem lembrete, no prazo, 1 hora antes ou 1 dia antes)
- Cinco categorias padrão (Trabalho, Estudos, Pessoal, Casa e Finanças) e opção de adicionar, renomear e excluir categorias próprias (excluir só categoria vazia, para nenhuma tarefa sumir junto)
- Visões **Hoje** (vencidas e as que vencem hoje) e **Próximos 7 dias**, na web e no bot, com a mesma regra
- Adiar tarefa com um clique: amanhã ou semana que vem, empurrando prazo e lembrete juntos
- Bot do Telegram (processo próprio, só biblioteca padrão): manda o lembrete na hora certa com botões **Concluir** e **Adiar 1 dia**, e responde aos comandos `/hoje`, `/vencidas`, `/semana` e `/ajuda` de qualquer lugar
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
- Atalhos `iniciar.bat` (Windows) e `iniciar.sh` (Linux/Mac) para subir o servidor e o bot juntos, sem digitar comando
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

O menu permite cadastrar (o ID é gerado pelo banco), listar, buscar, atualizar, remover tarefas, adicionar, renomear e excluir categorias (excluir só vazia), arquivar tarefa concluída e ver/desarquivar as arquivadas. O título e a descrição ficam como você digitou. O prazo é digitado como `dd/mm/aaaa hh:mm` ou só `dd/mm/aaaa` (vale até o fim daquele dia, 23:59), e pode ficar vazio. Com prazo, o cadastro pergunta o lembrete: ENTER para sem lembrete, ou `no prazo`, `1 hora` ou `1 dia` antes. Na atualização, pressionar ENTER sem digitar mantém o valor atual do campo, `-` no prazo remove o prazo e o lembrete juntos, e `-` no lembrete remove só o lembrete. Tarefa concluída há 7 dias ou mais é arquivada automaticamente ao abrir/listar; reabrir uma arquivada desarquiva.

### Iniciar com dois cliques (atalhos)

Com as dependências instaladas e o token gerado (veja a seção do celular
abaixo), dá para subir tudo sem digitar comando. Os atalhos sobem o
servidor e, se o bot do Telegram estiver configurado no `.env`, o bot
junto. Sem o bot configurado, sobe só o servidor e o atalho avisa, sem
travar nada.

- **Windows:** dois cliques em `iniciar.bat`. Ele ativa o ambiente virtual
  se existir, sobe o servidor aberto para a rede local e mostra o
  endereço deste computador e o link pronto para abrir no celular. O bot
  sobe numa janela própria, visível, intitulada "Task Manager - Bot
  Telegram". Se algo der errado, as janelas ficam abertas mostrando o erro.
- **Linux/Mac:** no terminal, na pasta do projeto:

  ```bash
  ./iniciar.sh
  ```

  Se o sistema recusar por permissão, rode `chmod +x iniciar.sh` uma vez
  e tente de novo. O script mostra o endereço local e o da rede, e o bot
  roda no mesmo terminal.

- **Celular:** não precisa de atalho, é só abrir o endereço no navegador,
  como explicado na seção de acesso pelo celular.

Para parar: no Windows, feche a janela do servidor e a janela do bot (ou
pressione `Ctrl+C` em cada uma); no Linux/Mac, `Ctrl+C` para os dois
juntos. Nada fica rodando escondido.
Sem token configurado, não use os atalhos: eles sobem o servidor aberto
para a rede local, e qualquer aparelho no seu Wi-Fi entraria sem senha.

### Interface web e API

```bash
uvicorn taskmanager.api.main:app --reload
```

Abra `http://127.0.0.1:8000` no navegador para usar a interface web: cadastrar (com prazo, lembrete e a opção "só a data", que vale até o fim do dia), filtrar por status, categoria e prioridade, usar as visões **Hoje** e **Próximos 7 dias**, buscar, editar, trocar o status, adiar para amanhã ou semana que vem e excluir tarefas na tela. As categorias podem ser adicionadas, renomeadas e excluídas (só vazias) no painel do formulário. Tarefas vencidas aparecem destacadas em vermelho.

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

### Lembretes e bot do Telegram

Cada tarefa com prazo pode ter um lembrete: **no prazo**, **1 hora
antes** ou **1 dia antes** (ou nenhum). Quem manda o aviso é um bot do
Telegram rodando no seu computador, em processo próprio e usando só a
biblioteca padrão do Python. A mensagem traz título, prazo, prioridade
e categoria, com os botões **Concluir** e **Adiar 1 dia**. O bot também
responde aos comandos `/hoje`, `/vencidas`, `/semana` e `/ajuda`, com a
lista de tarefas e botão de concluir em cada uma.

Como a conexão é sempre de saída (do seu computador para o Telegram),
nenhuma porta precisa ser aberta no roteador: o aviso chega no celular
em qualquer lugar, e os comandos mostram suas tarefas mesmo fora de
casa. O site continua sendo só da rede local. Só a sua conversa é
atendida; qualquer outra pessoa que falar com o bot recebe silêncio.

Limites honestos:

- O computador precisa estar **ligado e o bot aberto** para o lembrete
  sair na hora. Se um lembrete vencer com tudo desligado, ele chega ao
  ligar, marcado como **atrasado**.
- Cada aviso enviado fica registrado no banco, então reiniciar o bot
  não duplica aviso. Editar o prazo ou o lembrete muda o horário, e o
  aviso volta a valer para o horário novo.
- O token do bot é uma senha: fica só no seu `.env`, fora do Git. Nunca
  mande esse token para ninguém, nem cole em chats ou sites.

#### Criar o bot e configurar (passo a passo)

1. No Telegram, procure o usuário oficial **@BotFather** e envie
   `/newbot`. Ele pede um nome para o bot (ex.: `Minhas Tarefas`) e um
   nome de usuário terminado em `bot` (ex.: `minhas_tarefas_bot`).
2. O BotFather responde com um **token** (uma sequência longa com dois
   pontos no meio). Copie esse token; ele não vai para o Git nem para
   conversa nenhuma, só para o seu arquivo `.env`.
3. Abra o arquivo `.env` na raiz do projeto (se não existir, copie o
   `.env.example` para `.env`) e adicione as duas linhas:

   ```text
   TELEGRAM_BOT_TOKEN=cole-aqui-o-token-do-botfather
   TELEGRAM_CHAT_ID=cole-aqui-o-seu-chat-id
   ```

4. Para descobrir o seu **chat_id**: abra a conversa com o seu bot
   recém-criado, envie qualquer mensagem (ex.: `oi`) e, no navegador do
   computador, abra o endereço abaixo trocando `SEU_TOKEN` pelo token
   do passo 2:

   ```text
   https://api.telegram.org/botSEU_TOKEN/getUpdates
   ```

   Na resposta, procure `"chat":{"id":` seguido de um número: esse
   número é o seu `TELEGRAM_CHAT_ID`. Cole ele no `.env` e salve.
5. Suba tudo pelo atalho (`iniciar.bat` ou `./iniciar.sh`) ou, só o bot,
   pelo comando:

   ```bash
   python -m taskmanager bot
   ```

   Se faltar alguma das duas linhas no `.env`, o bot não sobe e avisa
   exatamente o que falta; o resto da ferramenta funciona igual.
6. No Telegram, envie `/ajuda` para o bot para confirmar que respondeu,
   e cadastre uma tarefa de teste com prazo daqui a poucos minutos e
   lembrete "no prazo" para ver o aviso chegar.

### Backup automático

A cada alteração de dados (cadastrar, editar, excluir, mudar status,
nova categoria, arquivar, aviso de lembrete enviado), o banco é copiado para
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
| GET | `/tarefas` | Lista as tarefas ativas (filtros: `status`, `categoria`, `prioridade`, `vencidas`, `visao=hoje` ou `visao=semana`; `arquivadas=true` lista só as arquivadas) |
| POST | `/tarefas` | Cadastra uma tarefa (ID gerado automaticamente) |
| GET | `/tarefas/{id}` | Busca uma tarefa pelo ID |
| PUT | `/tarefas/{id}` | Atualiza campos da tarefa; `prazo: null` limpa prazo e lembrete, `lembrete_minutos_antes: null` limpa só o lembrete |
| DELETE | `/tarefas/{id}` | Remove uma tarefa |
| POST | `/tarefas/{id}/adiar` | Adia o prazo (corpo `{"dias": 1}` ou `{"dias": 7}`), empurrando o lembrete junto |
| POST | `/tarefas/{id}/arquivar` | Arquiva uma tarefa concluída |
| POST | `/tarefas/{id}/desarquivar` | Desarquiva uma tarefa |
| GET | `/categorias` | Lista as categorias |
| POST | `/categorias` | Adiciona uma categoria |
| PUT | `/categorias/{nome}` | Renomeia uma categoria (corpo `{"nome": "Novo nome"}`) |
| DELETE | `/categorias/{nome}` | Exclui uma categoria vazia; com tarefas, responde 422 |

O campo `lembrete_minutos_antes` aceita `0` (no prazo), `60` (1 hora
antes), `1440` (1 dia antes) ou `null` (sem lembrete), e só pode ser
usado junto com um `prazo`. Prazo só com data (`"2030-01-31"`) vale até
o fim daquele dia (23:59).

Com token configurado, inclua o cabeçalho de autenticação nas chamadas,
por exemplo `-H "Authorization: Bearer SEU-TOKEN"`.

Exemplo de cadastro:

```bash
curl -X POST http://127.0.0.1:8000/tarefas \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Estudar FastAPI", "descricao": "Aprender criação de APIs REST", "responsavel": "Ana", "prazo": "2030-01-31T09:00:00", "prioridade": "Alta", "categoria": "Estudos", "lembrete_minutos_antes": 60}'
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
├── iniciar.bat             # atalho servidor + bot no Windows (dois cliques)
├── iniciar.sh              # atalho servidor + bot no Linux/Mac
├── taskmanager/
│   ├── api/
│   │   ├── dependencies.py # gerenciador compartilhado da API
│   │   ├── main.py         # rotas da API
│   │   └── schemas.py      # modelos de entrada e resposta
│   ├── web/                # interface web (HTML, CSS e JavaScript)
│   ├── __main__.py         # entrada: python -m taskmanager
│   ├── bot.py              # bot do Telegram: lembretes e comandos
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

CLI, API, interface web e bot do Telegram falam com a mesma camada de serviço (`gerenciador.py`), que é a única que usa o repositório SQLite. É esse desenho que permite plugar novas entradas sem reescrever a ferramenta.

## Contribuições

Contribuições são bem-vindas. Veja o [CONTRIBUTING.md](CONTRIBUTING.md) para saber como preparar o ambiente, rodar os testes e enviar uma alteração.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
