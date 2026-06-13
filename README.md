# selenium-ai-observer

Mini servizio Docker per usare `browser-use` come sidecar AI accanto a framework Selenium.

Il servizio espone:

- `GET /health`
- `POST /agent/run`
- `POST /agent/run` con `dry_run=true`
- `POST /observe/test-event`
- `POST /observe/diagnose`

Il framework Selenium resta responsabile di aprire browser, eseguire step e fare assert. Questo servizio puo' essere usato come componente separato per prove agentiche, osservazione eventi e future analisi AI.

## Architettura

```text
framework Selenium
        |
        | HTTP
        v
selenium-ai-observer
        |
        +-- storage eventi JSON
        +-- diagnosi deterministica dry-run
        +-- browser-use adapter
```

La parte agentica e' isolata nell'adapter `browser_agent`; gli endpoint di osservazione e diagnosi funzionano anche senza chiavi AI.

## Avvio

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

## Esecuzione agentica browser-use

```bash
curl -X POST http://localhost:8015/agent/run \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Open https://example.com and summarize what is on the page",
    "headless": true,
    "allowed_domains": ["example.com"],
    "max_steps": 10
  }'
```

## Osservazione da framework Selenium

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

Diagnosi deterministica senza LLM:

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

## Validazione locale

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m compileall app tests
pytest -q
docker compose config
```

## Variabili

```text
BROWSER_USE_API_KEY
OPENAI_API_KEY
AI_OBSERVER_MODEL
AI_OBSERVER_HEADLESS
AI_OBSERVER_PORT
AI_OBSERVER_ALLOWED_DOMAINS
```

Se `BROWSER_USE_API_KEY` e' presente, il servizio usa `ChatBrowserUse`.
Se non e' presente ma esiste `OPENAI_API_KEY`, il servizio usa `ChatOpenAI`.

## Nota su CI

In Jenkins conviene eseguire questo servizio come container separato e farlo chiamare dai test Java via HTTP.
