# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Overview

LightRAG is an advanced Retrieval-Augmented Generation (RAG) framework with graph-based knowledge representation. The project consists of three major components:

1. **Core Python Package** (`lightrag/`): RAG orchestrator, storage adapters, LLM bindings, and utilities
2. **FastAPI Server** (`lightrag/api/`): REST API with WebUI for document processing and querying
3. **React Frontend** (`lightrag_webui/`): TypeScript client using React 19, Bun, and Vite

## Development Setup

### Python Environment Setup

```bash
# Create and activate virtual environment (Python 3.13.x preferred)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install for core development
pip install -e .

# Install with API extras for server development
pip install -e ".[api]"

# Install with test dependencies
pip install -e ".[test]"
```

**Using uv (recommended for faster dependency resolution):**

```bash
# Automatically creates .venv and installs dependencies
uv sync
source .venv/bin/activate

# With API extras
uv sync --extra api

# With test extras
uv sync --extra test
```

### Frontend Setup

The WebUI requires Bun (not npm or yarn):

```bash
cd lightrag_webui
bun install --frozen-lockfile
bun run dev     # Development server
bun run build   # Production build
bun test        # Run tests
```

### Configuration Files

Before running the server, copy example configurations:

```bash
cp env.example .env
cp config.ini.example config.ini
```

Edit `.env` to configure:
- LLM provider (OpenAI, Ollama, Gemini, Azure, etc.)
- Embedding model
- Storage backends (PostgreSQL, Neo4j, MongoDB, Redis, etc.)
- Server settings (port, workers, etc.)

## Common Commands

### Running the Server

```bash
# Development mode (Uvicorn, single process)
lightrag-server

# Production mode (Gunicorn + Uvicorn, multi-process, Linux/macOS only)
lightrag-gunicorn --workers 4

# With custom settings
lightrag-server --port 9621 --workspace myspace --working-dir ./my_storage
```

### Running Tests

```bash
# Run offline tests (default, no external services needed)
python -m pytest tests

# Run all tests including integration tests (requires external services)
python -m pytest tests --run-integration

# Run specific test file
python -m pytest tests/test_graph_storage.py

# Run with markers
python -m pytest -m "offline"           # Only offline tests
python -m pytest -m "not integration"   # Skip integration tests
python -m pytest -m "requires_db"       # Only database tests

# Keep test artifacts for debugging
python -m pytest tests --keep-artifacts

# Stress test mode with custom workers
python -m pytest tests --stress-test --test-workers 5
```

**Environment Variables for Testing:**

```bash
export LIGHTRAG_RUN_INTEGRATION=true      # Enable integration tests
export LIGHTRAG_KEEP_ARTIFACTS=true       # Keep temp files
export LIGHTRAG_STRESS_TEST=true          # Enable stress testing
export LIGHTRAG_TEST_WORKERS=5            # Set parallel workers
```

### Linting and Formatting

```bash
# Lint Python code
ruff check .

# Auto-fix linting issues
ruff check . --fix

# Format code
ruff format .
```

### Docker

```bash
# Build and run with Docker Compose
docker compose up

# Build and run in background
docker compose up -d

# Build custom image
docker build -t lightrag:custom .
```

## Architecture Overview

### Core Storage Architecture

LightRAG uses a four-layer storage abstraction:

1. **KV_STORAGE**: Caches LLM responses, text chunks, document metadata
   - Implementations: JsonKVStorage (default), PGKVStorage, RedisKVStorage, MongoKVStorage

2. **VECTOR_STORAGE**: Entity/relation/chunk embeddings
   - Implementations: NanoVectorDBStorage (default), PGVectorStorage, MilvusVectorDBStorage, ChromaVectorDBStorage, FaissVectorDBStorage, MongoVectorDBStorage, QdrantVectorDBStorage

3. **GRAPH_STORAGE**: Knowledge graph (entities and relationships)
   - Implementations: NetworkXStorage (default), Neo4JStorage, PGGraphStorage, MemgraphStorage

4. **DOC_STATUS_STORAGE**: Document processing status tracking
   - Implementations: JsonDocStatusStorage (default), PGDocStatusStorage, MongoDocStatusStorage

All storage adapters inherit from base classes in `lightrag/base.py` and live in `lightrag/kg/`.

### Key Modules

- **`lightrag/lightrag.py`**: Main LightRAG class, initialization, insert/query orchestration
- **`lightrag/operate.py`**: Core RAG operations (entity extraction, graph building, retrieval)
- **`lightrag/prompt.py`**: LLM prompt templates for extraction and generation
- **`lightrag/utils.py`**: Logging setup, embedding utilities, token tracking
- **`lightrag/utils_graph.py`**: Graph algorithms and operations
- **`lightrag/llm/`**: LLM provider integrations (OpenAI, Ollama, Gemini, Azure, etc.)
- **`lightrag/kg/`**: Storage adapter implementations
- **`lightrag/api/lightrag_server.py`**: FastAPI server entry point
- **`lightrag/api/routers/`**: API route handlers
- **`lightrag/rerank.py`**: Reranking model integrations (Cohere, Jina, Aliyun)

### Async Initialization Pattern

**CRITICAL**: LightRAG requires explicit async initialization before use:

```python
import asyncio
from lightrag import LightRAG

async def main():
    rag = LightRAG(working_dir="./storage", ...)
    
    # REQUIRED: Initialize storage backends
    await rag.initialize_storages()
    
    # Now safe to use
    await rag.ainsert("text")
    result = await rag.aquery("question")
    
    # Cleanup when done
    await rag.finalize_storages()

asyncio.run(main())
```

Forgetting `initialize_storages()` causes `AttributeError: __aenter__` or `KeyError: 'history_messages'`.

### Testing Architecture

Tests use pytest with custom markers and fixtures:

- **Markers**: `offline`, `integration`, `requires_db`, `requires_api`
- **Default behavior**: Runs only offline tests (skips `integration` marker)
- **Custom CLI options**: `--run-integration`, `--keep-artifacts`, `--stress-test`, `--test-workers N`
- **Configuration**: `tests/conftest.py` defines fixtures and test collection logic

## Storage Configuration Notes

- **Workspace isolation**: Use `WORKSPACE` env var or `--workspace` CLI arg to logically separate data across LightRAG instances
- **Embedding model switching**: Changing embedding models requires clearing vector tables/collections, as dimensions are fixed at creation
- **PostgreSQL**: Version 16.6+ required; supports pgvector (vectors) + Apache AGE (graph)
- **Neo4j**: Recommended over PostgreSQL AGE for production graph workloads
- **MongoDB**: Requires MongoDB Atlas for native vector search (`$vectorSearch`)

## API Server Architecture

- **Entry point**: `lightrag/api/lightrag_server.py` (Uvicorn/Gunicorn)
- **Routers**: `lightrag/api/routers/` contains modular API endpoints
- **WebUI**: Served from `lightrag/api/webui/` (built React artifacts)
- **Ollama emulation**: Server provides Ollama-compatible API for chat applications
- **Multi-instance support**: Use `WORKSPACE` + `PORT` env vars to run multiple isolated instances

## Frontend Architecture

- **Framework**: React 19 with TypeScript, functional components + hooks
- **Build tool**: Vite + Bun (Bun is mandatory, not npm/yarn)
- **Styling**: Tailwind CSS utilities
- **Location**: `lightrag_webui/src/`
- **Build output**: `lightrag/api/webui/` (copied during Python package build)

## Important Implementation Notes

### LLM and Embedding Injection

LightRAG requires LLM and embedding functions at initialization. Use decorators for embedding functions:

```python
from lightrag.utils import wrap_embedding_func_with_attrs

@wrap_embedding_func_with_attrs(embedding_dim=1024, max_token_size=8192, model_name="my-model")
async def embedding_func(texts: list[str]) -> np.ndarray:
    # Call actual embedding API
    return embeddings
```

**Do NOT nest embedding decorators** - use `.func` to access unwrapped functions when composing.

### Query Modes

LightRAG supports multiple retrieval modes via `QueryParam`:
- `naive`: Basic vector search on chunks
- `local`: Entity-focused, context-dependent retrieval
- `global`: Relation-focused, global knowledge retrieval
- `hybrid`: Combines local + global
- `mix`: Integrates knowledge graph + vector retrieval (recommended with reranking)

### Document Processing

- Batch insertion supported via `rag.insert([doc1, doc2, ...], ids=[id1, id2, ...])`
- Concurrency controlled by `MAX_PARALLEL_INSERT` (default 2, recommended 2-10)
- LLM bottleneck is typical; increase `MAX_ASYNC` for faster LLMs

### Cache Management

```python
# Clear all cache
await rag.aclear_cache()

# Clear specific modes
await rag.aclear_cache(modes=["local", "global", "hybrid"])

# Clear extraction cache
await rag.aclear_cache(modes=["default"])
```

## Example Workflows

### Running a Quick Test

```bash
# Activate environment
source .venv/bin/activate

# Run offline tests (fast, no external deps)
python -m pytest tests -m "not integration"

# Run a specific test
python -m pytest tests/test_chunking.py::test_basic_chunking -v
```

### Starting Development Server

```bash
# Terminal 1: Start API server
source .venv/bin/activate
lightrag-server

# Terminal 2: Start frontend dev server (if developing UI)
cd lightrag_webui
bun run dev
```

### Building for Production

```bash
# Build frontend
cd lightrag_webui
bun run build
cd ..

# Install package with API extras
pip install -e ".[api]"

# Run in production mode
lightrag-gunicorn --workers 4
```

## References

- **Main README**: `README.md` (detailed usage, examples, evaluation)
- **API Documentation**: `lightrag/api/README.md`
- **Offline Deployment**: `docs/OfflineDeployment.md`
- **Docker Deployment**: `docs/DockerDeployment.md`
- **RAGAS Evaluation**: `lightrag/evaluation/README_EVALUASTION_RAGAS.md`
- **Workspace Isolation Tests**: `tests/README_WORKSPACE_ISOLATION_TESTS.md`

<citations>
  <document>
      <document_type>RULE</document_type>
      <document_id>/Users/surjitdas/Projects/LightRAG/AGENTS.md</document_id>
  </document>
</citations>
