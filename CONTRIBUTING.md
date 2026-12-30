# Contribuindo com o Task Manager

Obrigado pelo interesse em contribuir. O projeto é um gerenciador de tarefas pessoal, então alterações que mantenham a ferramenta simples, confiável e fácil de rodar são as mais bem-vindas.

## Preparando o ambiente

```bash
git clone https://github.com/D4NT4X/task-manager.git
cd task-manager
python -m venv .venv
```

Ative o ambiente virtual (`.venv\Scripts\activate` no Windows, `source .venv/bin/activate` no Linux) e instale as dependências de desenvolvimento:

```bash
pip install -r requirements-dev.txt
```

## Rodando os testes

```bash
pytest
```

Todos os testes precisam passar antes do envio. Os testes usam arquivos temporários e não alteram o `dados/tarefas.json` local.

## Enviando uma alteração

1. Crie uma branch a partir da `main` com um nome curto, por exemplo `correcao-status-api`.
2. Faça a alteração mantendo o estilo do código existente e adicione ou ajuste testes quando o comportamento mudar.
3. Rode `pytest` e confira se está tudo verde.
4. Abra um pull request descrevendo o que mudou e por quê.

Correções de bug, melhorias de documentação e testes novos são contribuições especialmente úteis.
