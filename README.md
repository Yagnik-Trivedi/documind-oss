# DocuMind

**Ask questions about your documents and get answers that cite the exact page, or say that it is not there.**

[![Tests](https://github.com/Yagnik-Trivedi/documind/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Yagnik-Trivedi/documind/actions/workflows/ci.yml) [![MIT licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE) [![Good first issues](https://img.shields.io/github/issues/Yagnik-Trivedi/documind/good%20first%20issue?label=good%20first%20issues&color=0e8a16)](https://github.com/Yagnik-Trivedi/documind/labels/good%20first%20issue)

### [Try the live demo](https://documind-demo-c273.onrender.com)

It answers questions about three made-up documents. The website runs on [Render](https://render.com) and the database on [Supabase](https://supabase.com), both on free plans, so the first visit can take a minute. How it is set up: [docs/deploy.md](docs/deploy.md).

![An answer with its page number, and the cited page open beside it](docs/images/answer.png)

_The screenshot shows a made-up sample document and the built-in test answers._

Upload PDFs, ask questions in plain language, and get answers that link to the page they came from.
When the documents don't say, DocuMind says so.

The demo library is public **government scheme and scholarship documents**: long PDFs that
people need answers from and rarely read.

**Works today:** a website to upload documents, ask questions, open the cited page, and return to earlier conversations. It runs on your own computer or server and opens in any browser. Next steps: [ROADMAP](ROADMAP.md).

---

## How it works

```mermaid
flowchart LR
  PDF[PDFs] --> P[Parse<br/>page-aware] --> C[Chunk<br/>by section] --> E[Embed] --> DB[(Postgres<br/>pgvector + full-text)]
  Q[Question] --> R[Rewrite follow-ups] --> H[Hybrid search<br/>vector + keyword, RRF]
  DB --> H --> G[Answer with citations<br/>streamed] --> UI[Web app<br/>click a citation → page]
```

- **Page-aware parsing.** Every chunk remembers its page and section heading, which is what makes a citation clickable.
- **Hybrid retrieval.** Vector search finds paraphrases; keyword search finds exact names and codes ("PM-KISAN",
  "SCH-2026-114"). The two rankings are fused with Reciprocal Rank Fusion in a single SQL query.
- **Grounded generation.** The model may only use numbered sources and must cite them. Invented citations are
  detected and counted. When the sources don't contain the answer, it says so.
- **Provider-agnostic.** Any OpenAI-compatible endpoint: Google Gemini by default, **Ollama** for a fully local, free setup.
- **Streaming.** Server-Sent Events; any `<think>` reasoning is stripped before it reaches the user.

More: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Quick start

The commands are for Windows PowerShell. For Mac and Linux, and to run it without an AI key, see [CONTRIBUTING.md](CONTRIBUTING.md).

Prerequisites: Docker Desktop, [uv](https://docs.astral.sh/uv/), Git, and **either** a free Gemini API key
(Google AI Studio) **or** Ollama. [.env.example](.env.example) explains both.

```powershell
git clone https://github.com/Yagnik-Trivedi/documind.git; cd documind
Copy-Item .env.example .env          # add GEMINI_API_KEY (or switch to the Ollama block)
docker compose up -d db              # Postgres + pgvector

cd apps/api
uv sync
uv run python -m scripts.ingest_folder ../../corpus    # index the PDFs in corpus/
uv run python -m scripts.ask "Who is eligible for PM-KISAN?"
uv run uvicorn app.main:app --reload                   # the app: http://localhost:8000  API docs: /docs
```

**No key at all?** Set `LLM_PROVIDER=fake` and `EMBED_PROVIDER=fake`. Everything runs offline with
deterministic stand-ins, which is how the tests run.

**Without installing Python:** `docker compose up -d --build` starts the database and the website together.

**Scanned PDFs (optional OCR):** Install Tesseract with English, Hindi, and Gujarati data so scanned pages are read automatically: `sudo apt install tesseract-ocr tesseract-ocr-hin tesseract-ocr-guj` (Ubuntu/Debian), `brew install tesseract tesseract-lang` (macOS), or on Windows install [UB Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki), select `hin` and `guj`, and add its folder to `PATH` or set `TESSDATA_PREFIX` (otherwise PyMuPDF skips scanned pages without a message).

**Online:** [docs/deploy.md](docs/deploy.md) sets up a public demo or a site for your team.

## API
| Method | Path | |
|---|---|---|
| `POST` | `/documents` | Upload PDF/MD/TXT (multipart: `file`, optional `title`, `source_url`) |
| `GET` | `/documents` · `/documents/{id}` | List / status (`queued → parsing → embedding → ready / failed`) |
| `GET` | `/documents/{id}/file` | The original file, to open it at a cited page |
| `DELETE` | `/documents/{id}` | Remove a document and its chunks |
| `POST` | `/chat` | **SSE stream**: `meta` → `token`… → `citations` → `done` |
| `POST` | `/chat/sync` | Same pipeline, one JSON response |
| `GET` | `/conversations` | Earlier conversations, newest first |
| `GET` | `/conversations/{id}` | One conversation, with its sources |
| `POST` | `/messages/{id}/feedback` | 👍 / 👎 (`{"value": 1 \| -1}`) |
| `GET` | `/health` | Liveness + configured model |

## Tech stack
FastAPI · Postgres 17 + pgvector (HNSW) + full-text search · psycopg 3 (async) · PyMuPDF · OpenAI SDK
against Gemini / Ollama · Docker Compose · GitHub Actions · pytest · ruff

## Tests
```powershell
cd apps/api
uv run pytest -q
$env:TEST_DATABASE_URL="postgresql://documind:documind@localhost:5432/documind_test"; uv run pytest -q
```

## Docs
[Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/decisions.md) · [Roadmap](ROADMAP.md)

## Contributing
Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the [roadmap](ROADMAP.md). Taking part in Social Winter of Code? See [docs/swoc.md](docs/swoc.md). You can run everything without an AI key.

## Disclaimer
DocuMind summarises documents and can be wrong. Verify anything important in the cited source.

## License
MIT. See [LICENSE](LICENSE).
