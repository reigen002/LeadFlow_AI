# LeadFlow

A local operations console for a small technology-services sales desk. Instagram DMs, comments, lead forms and website submissions enter one durable workflow. One language model extracts evidence. Python rules control scores, consent, routing and simulated delivery.

Prewise AI Engineer (AI Workflows) assessment · Panshul Pratik Sarma · GitHub `reigen002`

On 51 frozen synthetic scenarios, the evidence-first prompt classified 37 of 41 ordinary leads correctly, captured 10 of 11 Hot leads and selected the expected route in 41 of 51 scenarios. Both prompt variants ran on the same local Qwen weights. The report includes per-case failures and the effect of requiring corroborated service fit before awarding Hot. [Evaluation report](docs/evaluation-report.md)

## Run the console

Install Docker Compose and uv. From the repository root run:

```sh
uv sync --frozen --python 3.12
uv run python -m scripts.setup
docker compose up --build -d
```

Open **http://127.0.0.1:8000** and unlock the console with `OPERATOR_TOKEN` from your local `.env`. Setup creates a random token when the file is absent. An existing file is preserved. A blank token disables operator access. The health endpoint reports the extraction provider and delivery mode. Compose builds one image, runs Alembic to completion, then starts separate API and worker processes sharing a named volume. Local host commands use a separate database under `data/`.

Expand **Simulate an enquiry** and select a source. Try a Hot enquiry, choose a UTC slot, then confirm. Try Warm to see a scheduled follow-up, Cold to see a parked lead, and Adversarial to inspect and resolve a handover. Polling updates the console about every two seconds. Follow-up delay defaults to 60 seconds. Set `FOLLOWUP_SECONDS=3` in `.env` and recreate the services for the short recording setup. Delivery and booking always remain simulations.

```sh
docker compose logs --tail 40 worker
docker compose down
```

### Native setup

After running setup, run `npm ci` and `npm run build` inside `frontend/`. From the project root start these in separate terminals. Build the console before starting the API.

```sh
uv run uvicorn app.api:app --host 127.0.0.1 --port 8000 --no-access-log
uv run python -m app.worker
```

For frontend development run `npm run dev` in `frontend/`. Vite proxies API requests to port 8000. Use Python 3.12 and Node 22 or newer within Vite's supported versions.

## Exercise the API

Interactive schema and operator endpoints are available at **/docs**. Use only synthetic data. These examples use POSIX shell quoting. On PowerShell use `Invoke-RestMethod -Method Post -ContentType application/json -Uri http://127.0.0.1:8000/webhooks/website -Body '{"event_id":"w1","email":"demo@example.test","message":"Exploring a mobile app next quarter."}'`.

```sh
curl -X POST http://127.0.0.1:8000/webhooks/website -H 'Content-Type: application/json' -d '{"event_id":"web-01","email":"studio@example.test","name":"Harbor Studio","message":"I own the business. Need a customer portal next week. Budget USD 14000."}'

curl -X POST http://127.0.0.1:8000/webhooks/instagram -H 'Content-Type: application/json' -d '{"event_id":"ig-01","kind":"dm","sender_id":"studio-demo","email":"studio@example.test","text":"select 1"}'
```

After the invitation is delivered, send the selection. Wait for the selected-slot acknowledgement, then send `confirm` with a new event ID and the same identity. The 202 response includes lead ID, internal event ID, duplicate indicator and correlation ID. Reusing the event ID with different normalized content returns 409. Invalid source fields or ambiguous local phone numbers return 422. Payloads over 32 KiB return 413. Operator endpoints require `Authorization: Bearer <local token>`.

## Providers and experiments

On Windows x64, `powershell -File scripts/start-local-model.ps1` downloads and verifies the pinned model and CPU runtime into the ignored local cache, then starts the loopback server. The first download includes about 1.1 GB of weights. Leave that terminal running during evaluation. Other platforms can use the equivalent llama-server command below.

The default mock is a small deterministic English/Hinglish fixture adapter. It makes no paid calls. The recorded model comparison used **Qwen2.5-1.5B-Instruct Q4_K_M** through a loopback llama.cpp server. Install a compatible llama.cpp build and download the official Q4_K_M GGUF. The measured setup used CPU build b13415, six threads, one slot, an 8192-token context and SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. Run the server on the same host as the native worker or benchmark runner. [Official weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) · [Server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)

```sh
llama-server -m /path/to/qwen2.5-1.5b-instruct-q4_k_m.gguf --alias leadflow-local -c 8192 --parallel 1 -t 6 --host 127.0.0.1 --port 8091
uv run python -m evaluation.runner --provider local --prompt v1
uv run python -m evaluation.runner --provider local --prompt v2
uv run python -m evaluation.compare --provider local
uv run python -m evaluation.runner --provider mock --prompt v2
uv run pytest -q
```

Use `LOCAL_LLM_URL` for a different base URL. The recorded run used port 8092. For interactive real inference, set `PROVIDER=local` and `PROMPT_VERSION=v2` before starting the native worker. To opt into hosted OpenAI, supply `OPENAI_API_KEY`, choose an available structured-output model with `OPENAI_MODEL`, and select `PROVIDER=openai`. Hosted usage incurs charges. The adapter uses Chat Completions with strict JSON Schema and handles refusals. The example hosted snapshot is deprecated and requires account availability. No hosted result is claimed. [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Model availability and rates](https://developers.openai.com/api/docs/models/gpt-4o-mini)

## Architecture and assumptions

- FastAPI validates and persists input before acknowledgement. The worker leases jobs, releases the connection for inference, and atomically commits qualified evidence, score, transitions and outbox actions.
- Email case and international phone formatting are normalized. Each Instagram sender and website visitor ID is source scoped. The simulator assumes submitted contact keys are reliable. Real identity verification would require channel authentication or contact verification. A name alone cannot link people.
- The worker reads the last eight events, limited to 16,000 characters. The newest arrival supersedes older in-flight work. Client timestamps are retained. Arrival order determines processing order. Ambiguous context can require review.
- Hot starts at 72, Warm at 38. The conservative provisional tier is Cold with confidence 0.15. Review tasks keep these leads visible. One clarification round can ask two questions. Timeout defaults to one day. Five automated messages are allowed per lead, with at most one delivered Warm campaign message. Cold leads are parked.
- The local calendar offers up to three future 10:00 or 14:00 UTC slots in a configurable day window. A slot can disappear before confirmation. Staff review handles full capacity. No real meeting URL is generated.
- A single operator token suits a loopback demonstration. Simulated webhooks are unsigned. Keep the ports local. The CRM contains synthetic conversation text and provider output. Application logs carry IDs and outcomes. Multi-user authentication, retention tooling and real channel verification remain production work.

## Walkthrough materials

Watch the [4:08 narrated demo](docs/leadflow-demo.mp4). It shows the live console using synthetic leads and the offline provider. Its narration is synthesized. The two real-model runs cover 51 frozen scenarios per variant. Each full runner command processes the core and holdout databases independently. Pass `--cohort core` or `--cohort holdout` to inspect one part. Set `LOCAL_MODEL_LABEL` to the actual weights served when changing the local model.

Start with the [workflow diagram](docs/workflow-diagram.md), [scoring rubric](docs/scoring-rubric.md) and [model evaluation](docs/evaluation-report.md). The [architecture](docs/architecture.md), [database ADR](docs/adr/001-sqlite.md), [prompt design](docs/prompt-design.md), [mini PRD](docs/mini-prd.md), [reflection](docs/reflection.md), [interview notes](docs/interview-notes.md), [demo script](docs/demo-script.md), [disclosure](docs/ai-assistance.md) and [requirement audit](docs/audit.md) cover the technical walkthrough. The candidate controls publication and submission.
