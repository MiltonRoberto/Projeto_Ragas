# Guia de setup - Assistente Fluidnow com n8n

## Status do projeto

O projeto esta estruturado e pronto para configuracao/testes, mas a entrega so
fica completa depois de validar o fluxo ponta a ponta e gerar os prints pedidos.

## 1. Configurar credenciais

Copie `.env.example` para `.env` e preencha:

```powershell
Copy-Item .env.example -Destination .env
```

Campos obrigatorios:

```env
GROQ_API_KEY=<sua_chave_groq>
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=<sua_chave_langsmith>
LANGCHAIN_PROJECT=trabalho_lab

TELEGRAM_BOT_TOKEN=<seu_token_telegram>

DISCORD_WEBHOOK_URGENTE=<seu_webhook_urgente>
DISCORD_WEBHOOK_NORMAL=<seu_webhook_normal>
```

Onde obter:

- `GROQ_API_KEY`: console.groq.com
- `LANGCHAIN_API_KEY`: smith.langchain.com
- `TELEGRAM_BOT_TOKEN`: BotFather no Telegram
- `DISCORD_WEBHOOK_*`: webhooks dos canais do Discord

## 2. Preparar a base RAG

O projeto inclui `documentos/fluidnow_resumo.md` e
`documentos/fluidnow-autenticacao-integracoes.pdf`. Para melhorar ainda mais a
qualidade do RAG e do RAGAS, adicione mais arquivos reais do Fluidnow em
`documentos/`. Os nomes precisam conter `fluidnow` e as extensoes aceitas sao
`.pdf`, `.md` e `.txt`.

Depois rode:

```powershell
python src\ingestao.py
```

A reindexacao recria a collection `documentacao` no ChromaDB para evitar chunks
duplicados.
A primeira execucao pode baixar o modelo local de embeddings do Hugging Face.
Se a rede estiver bloqueada, a indexacao deve ser feita em um ambiente com acesso
a internet.

## 3. Rodar a API FastAPI

```powershell
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

Teste:

```powershell
Invoke-RestMethod http://localhost:8000/health

$body = @{
    pergunta = "Como funciona o Fluidnow?"
    usuario_id = "teste"
} | ConvertTo-Json

Invoke-RestMethod -Uri http://localhost:8000/perguntar -Method Post -Body $body -ContentType "application/json"
```

Resultado esperado: JSON com `resposta`, `fontes`, `urgencia`,
`tools_utilizadas` e `latencia_s`.

## 4. Rodar o n8n com Docker

Use o Compose para carregar o workflow, repassar as variaveis do `.env` ao n8n
e liberar o uso de `$env` nos nodes:

```powershell
docker compose up
```

Acesse:

```text
http://localhost:5678
```

## 5. Configurar workflow no n8n

Depois de abrir o n8n:

1. Importe e abra o workflow `Assistente Fluidnow - Telegram Polling`.
2. Confira o node `Schedule Trigger`, que executa o fluxo a cada 5 segundos.
3. Confira o node `Buscar Mensagens Telegram`, que usa `$env.TELEGRAM_BOT_TOKEN`.
4. No node `Chamar Agente`, confirme a URL `http://host.docker.internal:8000/perguntar`.
5. Confira o node `Responder no Telegram`, que usa `$env.TELEGRAM_BOT_TOKEN`.
6. Nos nodes do Discord, mantenha as URLs como variaveis de ambiente:
   `$env.DISCORD_WEBHOOK_URGENTE` e `$env.DISCORD_WEBHOOK_NORMAL`.
7. Ative o workflow.

## 6. Teste ponta a ponta

Com API e n8n rodando:

1. Envie uma pergunta comum ao bot no Telegram.
2. Confira a resposta no Telegram.
3. Confira o registro em `registros.db`.
4. Confira a mensagem no canal normal do Discord.
5. Envie uma pergunta urgente e confira o canal de urgencias.
6. Confira os traces no LangSmith.

## 7. Rodar RAGAS

```powershell
python avaliacao\rodar_ragas.py
```

Metas:

- `faithfulness` acima de 0.7;
- `answer_relevancy` acima de 0.7;
- `context_precision` acima de 0.6.

## Checklist final

- [ ] `.env` preenchido com credenciais reais.
- [ ] Base RAG reindexada.
- [ ] API testada em `/health` e `/perguntar`.
- [ ] n8n iniciado com `docker compose up`.
- [ ] Workflow importado na versao polling.
- [ ] Workflow ativo.
- [ ] Telegram respondeu pelo bot.
- [ ] Discord recebeu mensagem normal e urgente.
- [ ] LangSmith mostrou traces.
- [ ] RAGAS executou e gerou scores.
- [ ] Prints e gravacao de tela foram separados para entrega.
