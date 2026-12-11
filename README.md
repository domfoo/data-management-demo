# RenovAIte – Technical Proof of Concept

Data architecture demo for agentic AI in home renovation:
**PostgreSQL (relational + JSONB + pgvector) · SeaweedFS (S3 API) · LangGraph
Memory (Postgres Checkpointer/Store) · local embeddings**.

The notebook `notebooks/renovation_demo.ipynb` shows the complete data flow:

```text
Raw data → Object storage (SeaweedFS/S3) → Information extraction →
PostgreSQL (SQL/JSONB) → Retrieval (Vector/SQL/Hybrid) → Memory (LangGraph) →
Deterministic cost estimate
```

## Prerequisites

- Docker + Docker Compose (v2)
- [uv](https://docs.astral.sh/uv/) (Python package manager, installs Python 3.12 automatically)
- ~2 GB free disk space (containers + embedding model `paraphrase-multilingual-MiniLM-L12-v2`)

## Installation with uv

```bash
uv sync
```

This resolves all dependencies, including **torch in the CPU-only variant**
(see `[tool.uv.sources]` in `pyproject.toml`), and creates a `.venv`.

## Configuration

```bash
cp .env.example .env
# Adjust values as needed – the defaults are sufficient for the local demo.
```

Credentials are **never stored in the notebook**. The SeaweedFS container
generates its S3 credential file (`s3.json`) at startup from the same
environment variables (see `docker-compose.yml`).

## Starting the infrastructure

```bash
docker compose up -d
```

Starts:

| Service | Image | Ports |
|---|---|---|
| PostgreSQL 17 + pgvector | `pgvector/pgvector:pg17` | 5432 |
| SeaweedFS (Master/Volume/Filer + S3 gateway) | `chrislusf/seaweedfs:3.80` | 8333 (S3), 9333 (Master UI) |

Both services persist in named Docker volumes
(`renovaite-demo_postgres_data`, `renovaite-demo_seaweedfs_data`).
The application accesses SeaweedFS **exclusively via the S3 API**.

## Pre-loading the embedding model (recommended)

On the first notebook run, sentence-transformers downloads the model (~470 MB)
into the HuggingFace cache (`~/.cache/huggingface`). Pre-load it once before
the presentation:

```bash
uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
```

## Starting Jupyter and running the demo

```bash
uv run jupyter lab notebooks/renovation_demo.ipynb
```

Then **Run All** (or top to bottom). The notebook is fully re-launchable: it
resets its demo tables and checkpoint data idempotently, re-uploads the sample
data from `data/`, and runs through without manual intermediate steps after a
kernel restart.

## Known limitations

- **Image annotations are simulated** (clearly labeled in the notebook): no
  vision model in the PoC; only simple image statistics are computed.
- **No LLM in the system**: the assistant in Section 6 responds rule-based;
  the cost estimate (Section 7) is computed deterministically in Python.
- **SeaweedFS 3.80**: S3 credentials via `s3.json` (no native env-var login);
  the AWS region is ignored (`us-east-1` is mandatory for boto3); some S3 API
  features (object locking, fine-grained IAM) are not covered – irrelevant for
  the operations used in the PoC (Put/Get/List/Bucket).
- **FTS in hybrid search** joins query terms with OR (a deliberate choice for
  lexical recall, see the cell in Section 5).
- Demo scale: 3 images, 3 documents, 10 cost items, ~13 chunks. Not a
  production architecture; Section 8 of the notebook deliberately evaluates
  which components (lakehouse, OpenSearch, GraphRAG) are **not** needed and
  when that would change.
