# qa-ai-sidecar

Servizio HTTP containerizzato per supporto QA su test E2E.

Funzionalita':

- acquisizione eventi test;
- persistenza artifact JSON;
- diagnosi deterministica;
- diagnosi tramite LLM locale;
- esecuzione agentica browser tramite browser-use;
- exploratory testing da casi naturali prodotti da Ragger.

## Boundaries

Il servizio non include dipendenze Selenium, TestNG, JUnit o Page Object. I framework di test inviano dati via HTTP e mantengono la responsabilita' di esecuzione, asserzioni e risultato finale della pipeline.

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

## Moduli

```text
app.api
app.storage
app.diagnostics
app.llm
app.browser_agent
app.exploratory
```

## Avvio

```bash
cp .env.example .env
docker compose up --build
```

```bash
curl http://localhost:8015/health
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

Provider per `/agent/run`:

- `BROWSER_USE_API_KEY`: usa `ChatBrowserUse`;
- `OPENAI_API_KEY`: usa `ChatOpenAI`;
- nessuna chiave: usare `dry_run=true`.

## Agent dry-run

```bash
curl -X POST http://localhost:8015/agent/run \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Open the checkout page and report visible state",
    "dry_run": true
  }'
```

## Eventi test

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

Artifact:

```text
runs/
```

## Diagnosi deterministica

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

Regole incluse:

- `NoSuchElementException`: elemento non trovato;
- `StaleElementReferenceException`: riferimento DOM non piu' valido;
- `timeout`: attesa o stato asincrono;
- `network_errors`: errore API/backend/test data;
- `AssertionError`: asserzione funzionale fallita.

## Diagnosi con Ollama

Avvio servizio Ollama:

```bash
docker compose --profile local-llm up -d ollama
docker exec -it qa-ai-sidecar-ollama ollama pull qwen2.5:7b
```

Configurazione:

```text
AI_OBSERVER_LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:7b
```

Avvio completo:

```bash
docker compose --profile local-llm up --build
```

Richiesta:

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

Se Ollama non risponde, la risposta usa il provider `deterministic-fallback`.

## Exploratory testing da Ragger

Endpoint dedicato:

```text
POST /ragger/exploratory/run
```

Richiesta dry-run:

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

Con `dry_run=false`, il servizio costruisce il task operativo e lo inoltra a browser-use.

## Vincoli operativi

- usare ambienti di test isolati;
- limitare `allowed_domains`;
- usare credenziali non produttive;
- escludere azioni distruttive dai casi naturali;
- trattare l'output exploratory come evidenza, non come unico gate di release.

## Validazione

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m compileall app tests
pytest -q
docker compose config
```

## CI

La repo contiene pipeline GitHub Actions e GitLab CI con compilazione Python, test e validazione Docker Compose.
