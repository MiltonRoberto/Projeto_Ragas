# Assistente Fluidnow com IA

Sistema de atendimento automatizado para duvidas sobre a documentacao Fluidnow.
O projeto recebe mensagens pelo Telegram, consulta uma base RAG local, responde
ao usuario, registra os atendimentos em SQLite e notifica o Discord conforme a
prioridade do chamado.

## Arquitetura

```text
Telegram
  -> n8n com polling via getUpdates
  -> FastAPI /perguntar
  -> RAG local com ChromaDB
  -> Groq LLM
  -> SQLite
  -> Telegram sendMessage
  -> Discord normal ou urgente
  -> LangSmith para observabilidade
```

## Estrutura do projeto

```text
projeto-final/
  avaliacao/
    golden_set.json
    rodar_ragas.py
  documentos/
    fluidnow_resumo.md
    fluidnow-autenticacao-integracoes.pdf
  src/
    api.py
    agente.py
    config.py
    ingestao.py
  workflow/
    suporte_n8n.json
  .env.example
  docker-compose.yml
  requirements.txt
```

## Componentes

- `src/api.py`: API FastAPI com os endpoints `/health` e `/perguntar`.
- `src/agente.py`: busca RAG, resposta do assistente e classificacao de urgencia.
- `src/ingestao.py`: leitura dos documentos e criacao da base vetorial ChromaDB.
- `src/config.py`: resolucao do modelo de embeddings local ou remoto.
- `workflow/suporte_n8n.json`: workflow n8n com polling do Telegram.
- `avaliacao/rodar_ragas.py`: avaliacao automatica com RAGAS.
- `avaliacao/golden_set.json`: perguntas de referencia para avaliacao.

## Requisitos

- Python 3.11+
- Docker Desktop
- Conta e chave da Groq
- Conta e chave da LangSmith
- Bot do Telegram
- Dois webhooks do Discord: um para prioridade normal e outro para prioridade alta

## Variaveis de ambiente

Copie `.env.example` para `.env` e preencha os valores reais:

```env
GROQ_API_KEY=
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=trabalho_lab

TELEGRAM_BOT_TOKEN=
DISCORD_WEBHOOK_URGENTE=
DISCORD_WEBHOOK_NORMAL=

EMBEDDING_MODEL_PATH=
```

`EMBEDDING_MODEL_PATH` e opcional. Use apenas se quiser apontar manualmente para
uma pasta local do modelo de embeddings. Sem essa variavel, o projeto tenta usar
o cache local do Hugging Face e, se nao encontrar, baixa o modelo
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

O arquivo `.env` nao deve ser versionado.

## Instalacao

```powershell
python -m venv .venv311
.\.venv311\Scripts\activate
pip install -r requirements.txt
```

## Base de conhecimento

Os documentos usados pelo RAG ficam em `documentos/`. O script de ingestao indexa
arquivos `.pdf`, `.md` e `.txt` que tenham `fluidnow` no nome.

Documentos atuais:

- `documentos/fluidnow_resumo.md`
- `documentos/fluidnow-autenticacao-integracoes.pdf`

Para gerar ou atualizar a base vetorial:

```powershell
python src\ingestao.py
```

A base e salva localmente em `chroma_db/`.

## API

Inicie a API:

```powershell
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

Teste de saude:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

Teste de pergunta:

```powershell
$body = '{"pergunta": "Como configuro uma integracao no Fluidnow?", "usuario_id": "teste"}'
Invoke-RestMethod -Uri http://localhost:8000/perguntar -Method Post -Body $body -ContentType "application/json"
```

## n8n

Suba o n8n:

```powershell
docker-compose up
```

Acesse:

```text
http://localhost:5678
```

Importe o workflow:

```text
workflow/suporte_n8n.json
```

O workflow usa polling com `getUpdates`, entao nao precisa de webhook HTTPS ou
ngrok.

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

Mensagens com prazo imediato, erro critico, ambiente parado, bloqueio de uso,
entrega urgente ou pedido explicito de urgencia sao classificadas como prioridade
alta.

## Avaliacao RAGAS

Execute:

```powershell
python avaliacao\rodar_ragas.py
```

Resultado da ultima avaliacao:

```text
faithfulness: 0.9600
answer_relevancy: 0.6874
context_precision: 1.0000
```

## Seguranca

O `.gitignore` bloqueia arquivos locais e sensiveis, incluindo:

- `.env`
- ambientes virtuais
- `chroma_db/`
- `registros.db`
- caches locais
- `node_modules/`
- logs e bancos locais

Antes de publicar, confira:

```powershell
git status --short
git check-ignore -v .env registros.db chroma_db .venv .venv311 node_modules .npm-cache .docker-temp
```
