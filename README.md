# Assistente Fluidnow com IA

Atendimento automatizado de duvidas sobre a documentacao Fluidnow usando RAG,
FastAPI, SQLite, RAGAS, LangSmith e n8n local.

Documentacao completa do projeto: [DOCUMENTACAO_GERAL.md](DOCUMENTACAO_GERAL.md).

## Fluxo

```text
Usuario no Telegram
  -> Telegram Bot
  -> n8n Schedule Trigger
  -> HTTP Request para getUpdates do Telegram
  -> HTTP Request para POST /perguntar
  -> Agente Python com RAG obrigatorio
  -> SQLite local registra a duvida
  -> Telegram responde ao usuario
  -> IF urgencia == alta
      -> Discord #alertas-urgentes
      -> Discord #duvidas-normais
```

## Variaveis de ambiente

Copie `.env.example` para `.env` e preencha:

```env
GROQ_API_KEY=
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=assistente-fluidnow

TELEGRAM_BOT_TOKEN=
DISCORD_WEBHOOK_URGENTE=
DISCORD_WEBHOOK_NORMAL=
```

Nunca envie o arquivo `.env` para o GitHub.

## Instalar dependencias

```powershell
python -m venv .venv311
.\.venv311\Scripts\activate
pip install -r requirements.txt
```

## Preparar a base RAG

Coloque os materiais da documentacao Fluidnow em `documentos/`.

O script indexa arquivos `.pdf`, `.md` e `.txt` que tenham `fluidnow` no nome.
Ao reindexar, a collection antiga do ChromaDB e recriada para evitar chunks
duplicados.
A primeira execucao pode baixar o modelo local de embeddings do Hugging Face.
Se a rede estiver bloqueada, rode novamente em um ambiente com acesso a internet.

```powershell
python src\ingestao.py
```

Materiais atualmente indexados:

- `documentos/fluidnow_resumo.md`
- `documentos/fluidnow-autenticacao-integracoes.pdf`

## Rodar a API

```powershell
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

Teste:

```powershell
Invoke-RestMethod http://localhost:8000/health

$body = '{"pergunta": "Como funcionam os processos no Fluidnow?", "usuario_id": "teste"}'
Invoke-RestMethod -Uri http://localhost:8000/perguntar -Method Post -Body $body -ContentType "application/json"
```

Cada pergunta respondida e registrada em `registros.db`.

## Rodar o n8n

Use o Compose para que o n8n receba as variaveis do `.env` usadas pelos nodes do
Telegram e Discord. O `docker-compose.yml` tambem libera o uso de `$env` nos
nodes com `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`.

```powershell
docker compose up
```

Acesse:

```text
http://localhost:5678
```

Importe o workflow `workflow/suporte_n8n.json` no n8n. Ele usa polling via
`Schedule Trigger` + `HTTP Request`, entao nao precisa de webhook HTTPS.

Confira no n8n:

- node `Schedule Trigger` rodando a cada 5 segundos;
- node `Buscar Mensagens Telegram` usando `$env.TELEGRAM_BOT_TOKEN`;
- node `Chamar Agente` apontando para `http://host.docker.internal:8000/perguntar`;
- node `Responder no Telegram` usando `$env.TELEGRAM_BOT_TOKEN`;
- nodes do Discord usando `$env.DISCORD_WEBHOOK_URGENTE` e `$env.DISCORD_WEBHOOK_NORMAL`.

## RAGAS

Atualize `avaliacao/golden_set.json` com perguntas sobre o material indexado.

```powershell
python avaliacao\rodar_ragas.py
```

Metas esperadas:

- faithfulness acima de 0.7;
- answer_relevancy acima de 0.7;
- context_precision acima de 0.6.

## Entregas

- Print do workflow n8n ativo.
- Print do Telegram com pelo menos 3 perguntas.
- Print dos dois canais do Discord.
- Print dos traces no LangSmith.
- Arquivo `golden_set.json`.
- Print da saida do RAGAS.
- Link do repositorio GitHub.
- Gravacao de tela mostrando o fluxo completo.
