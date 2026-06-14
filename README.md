# qa-ai-sidecar

Servizio Docker per due funzionalita' QA:

1. osservazione e diagnosi dei test E2E;
2. exploratory testing agentico da casi naturali prodotti da Ragger.

Il framework di test resta proprietario dell'esecuzione Selenium. Questo servizio riceve contesto via HTTP, salva artifact, produce diagnosi e puo' usare `browser-use` per task agentici controllati.

## Responsabilita'

Fa:

- ricezione eventi test;
- salvataggio artifact JSON;
- diagnosi deterministica senza LLM;
- diagnosi AI locale via Ollama;
- esecuzione browser-use come adapter separato;
- exploratory testing da casi naturali prodotti da Ragger.

Non fa:

- non contiene Selenium;
- non contiene TestNG/JUnit;
- non contiene Page Object;
- non decide il pass/fail della pipeline principale;
- non modifica automaticamente test o locator.

## Endpoint

```text
GET  /health
POST /agent/run
POST /observe/test-event
POST /observe/diagnose
POST /observe/diagnose-ai
POST /exploratory/run
POST /ragger/exploratory/run
```

`/ragger/exploratory/run` e' l'endpoint pensato per Ragger. `/exploratory/run` resta alias generico.

## Architettura

```text
Ragger / Framework Selenium
        |
        | HTTP
        v
qa-ai-sidecar
        |
        +-- app.api
        +-- app.storage
        +-- app.diagnostics
        +-- app.llm
        +-- app.browser_agent
        +-- app.exploratory
```

La parte browser-use e' isolata in `browser_agent`. La parte Ollama e' isolata in `llm`.

## Avvio rapido

```bash
cp .env.example .env
docker compose up --build
```

Health check:

```bash
curl http://localhost:8015/health
```

Dry-run senza chiavi:

```bash
curl -X POST http://localhost:8015/agent/run \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Open the checkout page and explain what is visible",
    "dry_run": true
  }'
```

## Configurazione

```text
BROWSER_USE_API_KEY=
OPENAI_API_KEY=
AI_OBSERVER_MODEL=browser-use/bu-30b-a3b-preview
AI_OBSERVER_HEADLESS=true
AI_OBSERVER_PORT=8015
AI_OBSERVER_ALLOWED_DOMAINS=*
AI_OBSERVER_LLM_PROVIDER=deterministic
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:7b
APP_BASE_URL=
```

Provider agentico:

- se `BROWSER_USE_API_KEY` e' presente, `/agent/run` usa `ChatBrowserUse`;
- se non e' presente ma esiste `OPENAI_API_KEY`, `/agent/run` usa `ChatOpenAI`;
- se nessuna chiave e' presente, usare `dry_run=true`.

## Osservazione da framework test

Il framework Java puo' inviare snapshot del test:

```bash
curl -X POST http://localhost:8015/observe/test-event \
  -H "Content-Type: application/json" \
  -d '{
    "test_name": "CheckoutTest.shouldCompleteCheckout",
    "step_name": "Verify checkout summary",
    "url": "https://app.test/checkout",
    "page_title": "Checkout",
    "exception": "AssertionError: expected total 42.00",
    "console_logs": [],
    "network_errors": []
  }'
```

Gli eventi vengono salvati in:

```text
runs/
```

## Diagnosi deterministica

Funziona senza LLM. Usa regole su exception, console log, network error e metadati:

```bash
curl -X POST http://localhost:8015/observe/diagnose \
  -H "Content-Type: application/json" \
  -d '{
    "observation": {
      "test_name": "CheckoutTest.shouldCompleteCheckout",
      "step_name": "Verify checkout summary",
      "exception": "AssertionError: expected total 42.00",
      "network_errors": ["GET /api/cart-summary 500"]
    }
  }'
```

Esempi di classificazione:

- `NoSuchElementException`: possibile locator o elemento non presente;
- `StaleElementReferenceException`: DOM aggiornato dopo il lookup;
- `timeout`: wait/loading/backend lento;
- `network_errors`: errore API, backend o test data;
- `AssertionError`: assert funzionale fallita.

## Ollama locale

Per usare un LLM locale per diagnosi testuale:

```bash
docker compose --profile local-llm up -d ollama
docker exec -it qa-ai-sidecar-ollama ollama pull qwen2.5:7b
```

Configura `.env`:

```text
AI_OBSERVER_LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:7b
```

Avvia:

```bash
docker compose --profile local-llm up --build
```

Endpoint:

```bash
curl -X POST http://localhost:8015/observe/diagnose-ai \
  -H "Content-Type: application/json" \
  -d '{
    "observation": {
      "test_name": "LoginTest.shouldLogin",
      "step_name": "Click login",
      "exception": "NoSuchElementException: login button",
      "console_logs": ["Cannot read properties of undefined"],
      "network_errors": []
    }
  }'
```

Se Ollama non risponde, il servizio torna alla diagnosi deterministica e marca il provider come `deterministic-fallback`.

Nota: l'endpoint attuale passa al LLM solo segnali testuali e indica se lo screenshot e' presente. Per analisi vision locale serve un adapter dedicato con modello vision compatibile.

## Exploratory testing da Ragger

Ragger invia un caso naturale a:

```text
POST /ragger/exploratory/run
```

Esempio dry-run:

```bash
curl -X POST http://localhost:8015/ragger/exploratory/run \
  -H "Content-Type: application/json" \
  -d '{
    "case_id": "RAG-001",
    "title": "Checkout smoke",
    "natural_language_test": "User can add one product to cart and complete checkout.",
    "base_url": "https://app.test",
    "acceptance_criteria": [
      "Cart contains one product",
      "Checkout confirmation is visible"
    ],
    "dry_run": true
  }'
```

Quando `dry_run=false`, il servizio costruisce un task controllato e lo passa a browser-use.

Flusso consigliato:

```text
Ragger
  -> estrae casi naturali
  -> chiama /ragger/exploratory/run in dry-run per preview
  -> chiama /ragger/exploratory/run reale in ambiente controllato
  -> salva risultato come evidence
  -> un processo separato genera bozze di test Java
```

Regole consigliate:

- usare ambienti disposable;
- limitare `allowed_domains`;
- usare credenziali di test;
- vietare azioni distruttive nel prompt;
- trattare il risultato come exploratory evidence, non come gate deterministico di release.

## Validazione locale

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m compileall app tests
pytest -q
docker compose config
```

## CI

La repo contiene:

- GitHub Actions;
- GitLab CI;
- test Python;
- validazione `docker compose config`.

In Jenkins conviene eseguire questo servizio come container separato e farlo chiamare dai test Java via HTTP.
