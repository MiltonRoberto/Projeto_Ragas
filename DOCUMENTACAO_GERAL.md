# Documentacao Geral - Assistente Fluidnow

## Visao geral

Este projeto implementa um assistente de atendimento para duvidas sobre a
documentacao Fluidnow. A solucao recebe mensagens pelo Telegram, consulta uma
base RAG local com documentos Fluidnow, responde ao usuario, registra o chamado
em SQLite e envia uma notificacao ao Discord separando prioridade normal e alta.

## Arquitetura

```text
Telegram
  -> n8n com polling via getUpdates
  -> FastAPI /perguntar
  -> RAG local com ChromaDB
  -> Groq LLM
  -> SQLite registros.db
  -> Telegram sendMessage
  -> Discord normal ou urgente
  -> LangSmith para traces
```

## Componentes

- `src/api.py`: API FastAPI com endpoints `/health` e `/perguntar`.
- `src/agente.py`: logica do assistente, busca RAG e classificacao de urgencia.
- `src/ingestao.py`: leitura dos documentos e criacao da base vetorial.
- `src/config.py`: resolucao do modelo de embeddings local ou remoto.
- `workflow/suporte_n8n.json`: workflow n8n com polling do Telegram.
- `avaliacao/rodar_ragas.py`: avaliacao automatica com RAGAS.
- `avaliacao/golden_set.json`: perguntas de referencia da avaliacao.
- `documentos/`: materiais usados como conhecimento do assistente.

## Materiais indexados

- `documentos/fluidnow_resumo.md`
- `documentos/fluidnow-autenticacao-integracoes.pdf`

A base atual foi reindexada com 498 chunks na collection `documentacao` do
ChromaDB.

## Variaveis de ambiente

Crie um arquivo `.env` a partir de `.env.example`:

```env
GROQ_API_KEY=
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=trabalho_lab

TELEGRAM_BOT_TOKEN=
DISCORD_WEBHOOK_URGENTE=
DISCORD_WEBHOOK_NORMAL=
```

O arquivo `.env` nao deve ser versionado. Ele esta protegido pelo `.gitignore`.

Variavel opcional:

```env
EMBEDDING_MODEL_PATH=
```

Use somente se quiser apontar manualmente para uma pasta local do modelo de
embeddings. Caso nao seja preenchida, o projeto tenta usar o cache local do
Hugging Face e, se nao encontrar, usa o modelo remoto
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

## Como rodar

### 1. Ambiente Python

```powershell
python -m venv .venv311
.\.venv311\Scripts\activate
pip install -r requirements.txt
```

### 2. Indexar documentos

```powershell
python src\ingestao.py
```

### 3. Rodar API

```powershell
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

Teste:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

### 4. Rodar n8n

```powershell
docker-compose up
```

Abra:

```text
http://localhost:5678
```

Importe o workflow:

```text
workflow/suporte_n8n.json
```

O workflow usa polling, entao nao precisa de webhook HTTPS ou ngrok.

## Formato dos chamados

O Discord recebe mensagens no formato:

```text
Chamado Fluidnow | Prioridade normal
Origem: Telegram
Solicitante: <usuario>
Mensagem: <duvida>

Resposta do Assistente Fluidnow:
<resposta>
```

Mensagens com termos como urgencia, erro critico, ambiente parado, prazo
imediato ou entrega hoje sao classificadas como prioridade alta.

## Avaliacao RAGAS

Execute:

```powershell
python avaliacao\rodar_ragas.py
```

Ultimo resultado obtido:

```text
faithfulness: 0.9600
answer_relevancy: 0.6874
context_precision: 1.0000
```

O `answer_relevancy` ficou levemente abaixo da meta de 0.7, mas os demais
indicadores passaram. Uma nova execucao pode variar por causa do modelo LLM e
limites de taxa da Groq.

## Seguranca para GitHub

Nao subir:

- `.env`
- `.venv/`, `.venv311/`
- `chroma_db/`
- `registros.db`
- `node_modules/`
- `.npm-cache/`
- `.docker-temp/`
- logs e bancos locais

Esses itens ja estao no `.gitignore`.

Antes de publicar, confirme:

```powershell
git status --short
git check-ignore -v .env registros.db chroma_db .venv .venv311 node_modules .npm-cache .docker-temp
```

## Entrega

Artefatos esperados:

- print do workflow n8n ativo;
- print do Telegram com pelo menos 3 perguntas e respostas;
- print do Discord com chamado normal;
- print do Discord com chamado urgente;
- print dos traces no LangSmith;
- print da saida do RAGAS;
- gravacao de tela mostrando o fluxo completo;
- link do repositorio GitHub.
