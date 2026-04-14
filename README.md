# Municipality RAG

A conversational search system for Japanese municipalities, powered by Retrieval-Augmented Generation (RAG). Users can ask natural-language questions to find municipalities that match specific needs — such as hunting license subsidies, migration support, or childcare assistance.

## Overview

```
User asks a question
       │
       ▼
Embed query with OpenAI text-embedding-3-small
       │
       ▼
Vector similarity search in PostgreSQL (pgvector)
       │
       ▼
Top 3 matching municipalities injected as context
       │
       ▼
GPT-4o generates a grounded answer with sources
```

## Tech Stack

| Layer       | Technology                                |
|-------------|-------------------------------------------|
| Frontend    | Next.js 14, React 18, TypeScript          |
| Backend     | FastAPI, Python 3.12, Uvicorn             |
| AI          | OpenAI `text-embedding-3-small`, GPT-4o   |
| Database    | PostgreSQL 16 + pgvector                  |
| Infra       | Docker Compose                            |

## Project Structure

```
municipality-rag/
├── backend/
│   ├── main.py              # FastAPI app — indexing & chat endpoints
│   ├── init.sql             # PostgreSQL schema + IVFFlat vector index
│   ├── requirements.txt
│   ├── Dockerfile
│   └── data/
│       └── municipalities.json   # Source dataset (10 municipalities)
├── frontend/
│   ├── app/
│   │   ├── page.tsx         # Chat UI component
│   │   └── layout.tsx       # Root layout
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── .env                     # OpenAI API key + DB connection string
```

## Getting Started

### Prerequisites

- Docker & Docker Compose
- An OpenAI API key

### Setup

1. **Clone the repository**

   ```bash
   git clone <repo-url>
   cd municipality-rag
   ```

2. **Configure environment variables**

   Edit `.env` in the project root:

   ```env
   OPENAI_API_KEY=sk-...
   DATABASE_URL=postgresql://postgres:postgres@db:5432/municipalities
   ```

3. **Start all services**

   ```bash
   docker compose up
   ```

   This starts:
   - `db` — PostgreSQL 16 with pgvector on port `5432`
   - `backend` — FastAPI on port `8000`
   - `frontend` — Next.js dev server on port `3000`

4. **Open the app**

   Visit [http://localhost:3000](http://localhost:3000)

5. **Build the index**

   Click the **"Build Index"** button. This reads the municipality dataset, generates embeddings, and stores them in the database. This step is required before querying.

6. **Ask a question**

   Type a question in the chat box (Japanese or English), for example:
   - *"Find municipalities with hunting license subsidies"*
   - *"Which areas offer relocation support?"*
   - *"Are there any municipalities with fertility treatment subsidies?"*

## API Endpoints

| Method | Path      | Description                                      |
|--------|-----------|--------------------------------------------------|
| `GET`  | `/health` | Health check                                     |
| `POST` | `/index`  | Embed municipality data and store in pgvector    |
| `POST` | `/chat`   | Accept conversation history, return RAG response |

### `POST /chat` Request Body

```json
{
  "messages": [
    { "role": "user", "content": "Find municipalities with hunting support" }
  ]
}
```

### `POST /chat` Response

```json
{
  "answer": "The following municipalities offer hunting support: ...",
  "sources": ["Municipality A", "Municipality B"]
}
```

## Dataset

The dataset (`backend/data/municipalities.json`) contains 10 Japanese municipalities with structured information across three categories:

- **Hunting support** — license subsidies, hunter associations, hunting areas, target species, game meat (gibier) programs
- **Migration support** — relocation subsidies, housing assistance
- **Childcare support** — fertility treatment subsidies, childcare fee reductions

## How RAG Works Here

1. On `/index`: each municipality's structured JSON is converted to a human-readable text description, embedded with `text-embedding-3-small` (1536 dimensions), and stored in PostgreSQL alongside its metadata.

2. On `/chat`: the latest user message is embedded, a cosine similarity search retrieves the top 3 most relevant municipalities, and their descriptions are prepended to the GPT-4o prompt as grounding context. The model is instructed to cite sources and rely only on the provided data.

## Development

Services mount local directories as volumes, so code changes are reflected immediately without rebuilding containers.

```bash
# Rebuild containers after dependency changes
docker compose build

# Tear down and remove volumes (resets the database)
docker compose down -v
```
