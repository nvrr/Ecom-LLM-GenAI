# E-commerce AI API

An AI-powered e-commerce backend that combines **hybrid product search,
conversational product discovery, and Retrieval-Augmented Generation
(RAG)** with a conventional commerce foundation.

The goal is simple: let customers search for products the way they
naturally speak, while keeping product availability, pricing, and
business data grounded in the database.

> **Project focus:** Python · FastAPI · PostgreSQL · Elasticsearch ·
> LangChain · LangGraph · Groq · RAG

------------------------------------------------------------------------

## Why this project?

Traditional e-commerce search often depends on exact keywords and rigid
filters. Customers, however, search in natural language:

-   "Samsung S25 navy, 16GB RAM, 512GB storage, around ₹80,000"
-   "Show me phones with at least 256GB storage under ₹50,000"
-   "Compare iPhone 16 and Samsung Galaxy S25"

This project explores how to combine LLM-based query understanding with
lexical and semantic retrieval---without allowing an LLM to become the
source of truth for product prices, stock, or other transactional data.

## Key capabilities

### AI product discovery

-   Natural-language product search using a LangGraph workflow.
-   Structured query understanding with an LLM.
-   Extraction of product intent, brand, category, price range, color,
    size, and product attributes.
-   Conversational question rewriting to make follow-up searches easier
    to interpret.
-   Product comparison intent handling.

### Hybrid search

-   **BM25 retrieval** for keyword and lexical relevance.
-   **Vector retrieval** for semantic similarity using
    sentence-transformer embeddings.
-   **Reciprocal Rank Fusion (RRF)** to combine independent result
    rankings.
-   Elasticsearch as the retrieval index.
-   PostgreSQL hydration to validate candidates against authoritative
    product and variant data.
-   Variant-aware filtering for price, color, size, and stock.
-   Attribute matching that handles differences such as `16GB` and
    `16 GB`.

### Retrieval-Augmented Generation

-   Document ingestion and retrieval for knowledge-grounded responses.
-   Hybrid retrieval combining vector search and PostgreSQL full-text
    search.
-   Reranking to improve retrieved-context relevance.
-   LangGraph orchestration for multi-step RAG execution.
-   PostgreSQL-backed checkpointing for conversation continuity.

### E-commerce foundation

-   Product catalog with categories, variants, attributes, and images.
-   Product lifecycle states such as draft, active, and archived.
-   Cart and order workflows.
-   Authentication and permission-based access control.
-   Payment integration groundwork.

> Features evolve as the project develops. See [Implementation
> status](#implementation-status) for the current scope.

------------------------------------------------------------------------

## Architecture

``` mermaid
flowchart TD
    A[Customer query] --> B[FastAPI]
    B --> C[LangGraph Product Assistant]
    C --> D[LLM query understanding]
    D --> E[Search query and filters]
    E --> F[Elasticsearch]
    F --> G[BM25 retrieval]
    F --> H[Vector retrieval]
    G --> I[RRF fusion]
    H --> I
    I --> J[Candidate product IDs]
    J --> K[PostgreSQL hydration]
    K --> L[Validate price, stock, variants and attributes]
    L --> M[Ranked product response]
```

### Important design decision: retrieval is not the source of truth

Elasticsearch helps find relevant product candidates. It does not own
live product information.

The application retrieves candidate product IDs from Elasticsearch, then
loads and validates the actual product records from PostgreSQL. This
keeps price, inventory, product status, and variant filters grounded in
the transactional database.

------------------------------------------------------------------------

## Technology stack

  ------------------------------------------------------------------------------------------
  Area                    Technology                                 Responsibility
  ----------------------- ------------------------------------------ -----------------------
  API                     FastAPI                                    HTTP APIs and
                                                                     application lifecycle

  Language                Python                                     Backend implementation

  Relational database     PostgreSQL                                 Products, variants,
                                                                     orders, users, and
                                                                     application data

  ORM and migrations      SQLAlchemy, Alembic                        Database access and
                                                                     schema evolution

  Search engine           Elasticsearch                              BM25 and vector
                                                                     retrieval

  Embeddings              `sentence-transformers/all-MiniLM-L6-v2`   Product query and
                                                                     document embeddings

  Ranking fusion          Ranx                                       Reciprocal Rank Fusion

  LLM provider            Groq                                       Query understanding and
                                                                     response generation

  LLM orchestration       LangChain                                  Prompting and
                                                                     structured model output

  Agent orchestration     LangGraph                                  Stateful, multi-step AI
                                                                     workflows

  RAG vector storage      PostgreSQL with pgvector                   Document embeddings and
                                                                     retrieval

  Checkpointing           LangGraph PostgreSQL checkpointing         Persisting graph state
  ------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## Product search workflow

A typical product-search request moves through these stages:

1.  **Understand the request** --- identify the user's intent and
    extract structured filters.
2.  **Prepare the search query** --- rewrite conversational input where
    needed.
3.  **Retrieve candidates** --- run BM25 and vector retrieval against
    Elasticsearch.
4.  **Fuse rankings** --- combine retrieval results using RRF.
5.  **Hydrate candidates** --- fetch the actual product records from
    PostgreSQL.
6.  **Apply authoritative filters** --- validate product status, brand,
    category, price, stock, variant, and attribute constraints.
7.  **Return results** --- format product information for the API
    response.

This separation makes it possible to improve search relevance without
moving business rules into the search index or the LLM.

## Example

**Customer query**

``` text
Samsung Galaxy S25 navy, 16GB RAM, 512GB storage,
around ₹80,000
```

**Structured understanding (illustrative)**

``` json
{
  "intent": "product_search",
  "filters": {
    "keyword": "Galaxy S25",
    "brand": "Samsung",
    "min_price": 64000,
    "max_price": 96000,
    "color": "navy",
    "attributes": [
      {"name": "RAM", "value": "16GB"},
      {"name": "Storage", "value": "512GB"}
    ],
    "in_stock_only": true
  }
}
```

The price range shown here illustrates a configurable ±20%
interpretation for an approximate price. Exact-price and boundary
expressions such as "below" or "above" are handled as different intents.

------------------------------------------------------------------------

## API examples

### Product Assistant

``` http
POST /product-assistant/search
Content-Type: application/json
```

Example request body (confirm the request schema in the API code):

``` json
{
  "question": "Samsung Galaxy S25 navy, 16GB RAM, 512GB storage around 80000"
}
```

### Document RAG

``` http
POST /rag/chat
Content-Type: application/json
```

Example request body (confirm the request schema in the API code):

``` json
{
  "question": "What does the uploaded document say about the warranty?"
}
```

Interactive API documentation is available through FastAPI's `/docs`
endpoint when the application is running.

------------------------------------------------------------------------

## Getting started

### Prerequisites

-   Python (use the version configured for this project)
-   PostgreSQL
-   Elasticsearch
-   Docker (recommended for running Elasticsearch locally)
-   Groq API key

### 1. Clone the repository

``` bash
git clone <your-repository-url>
cd ecom-ai-backend
```

### 2. Create and activate a virtual environment

Windows PowerShell:

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Linux or macOS:

``` bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

``` bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using the variable names expected by the
application settings.

Typical configuration includes:

``` env
DATABASE_URL=
GROQ_API_KEY=
LLM_MODEL=
ELASTICSEARCH_URL=http://localhost:9200
ELASTICSEARCH_USERNAME=
ELASTICSEARCH_PASSWORD=
```

Add any additional variables required by your local configuration. Never
commit API keys, passwords, tokens, or production credentials.

### 5. Start infrastructure

Start PostgreSQL and Elasticsearch. For local development, Elasticsearch
can be run through Docker. Configure the URL and credentials to match
your local instance.

### 6. Apply database migrations

``` bash
alembic upgrade head
```

### 7. Run the API

Use the application's configured ASGI entry point. For example, if the
entry point is `app.main:app`:

``` bash
uvicorn app.main:app --reload
```

Open:

``` text
http://localhost:8000/docs
```

> Setup commands and environment variable names should be checked
> against the current repository configuration before publishing this
> README.

------------------------------------------------------------------------

## Implementation status

The project is under active development. The following reflects the
implemented direction and known working components; it is not a claim
that every production concern is complete.

  -----------------------------------------------------------------------
  Area                                Status
  ----------------------------------- -----------------------------------
  FastAPI backend foundation          Implemented

  PostgreSQL product catalog and      Implemented
  relational models                   

  Product indexing into Elasticsearch Implemented and tested with sample
                                      catalog data

  BM25 product retrieval              Implemented

  Vector product retrieval            Implemented

  RRF hybrid ranking                  Implemented

  PostgreSQL product hydration and    Implemented; actively being refined
  variant filtering                   

  LangGraph product-search workflow   Implemented; actively being refined

  Structured LLM query understanding  Implemented

  Document RAG workflow               Implemented

  PostgreSQL-backed graph             Implemented
  checkpointing                       

  Brand typo correction and           Planned
  catalog-aware normalization         

  Automated integration and relevance Ongoing
  evaluation                          

  Production deployment and           Planned
  observability                       
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## Engineering principles

-   **Database as source of truth:** Search indexes and LLM outputs do
    not replace transactional data.
-   **Separation of concerns:** API, agent orchestration, retrieval,
    database access, and response formatting have distinct
    responsibilities.
-   **Hybrid retrieval:** Combine lexical matching with semantic
    similarity rather than relying on either alone.
-   **Structured LLM output:** Convert natural-language requests into
    validated application schemas.
-   **Deterministic business rules:** Prices, inventory, permissions,
    and order state are enforced by application and database logic.
-   **Incremental development:** Build and test each workflow stage
    before adding more complexity.

## Roadmap

-   Catalog-aware spelling correction for brands, categories, and
    product models.
-   Search relevance evaluation with representative queries and expected
    results.
-   Better handling of synonyms, aliases, and ambiguous product
    requests.
-   Product indexing lifecycle improvements when catalog records change.
-   Streaming responses and clearer agent execution status.
-   Automated tests for retrieval, filtering, ranking, and agent
    workflows.
-   Deployment, monitoring, and production hardening.

## Repository structure

A simplified view of the backend:

``` text
app/
├── core/                   # Shared infrastructure and clients
├── config/                 # Application configuration
├── modules/
│   ├── ai/
│   │   └── agents/         # LangGraph AI workflows
│   ├── products/           # Product catalog domain
│   ├── search/
│   │   └── products/       # Indexing, embeddings and retrieval
│   ├── rag/                # Document RAG workflow
│   ├── cart/               # Cart workflows
│   ├── orders/             # Order workflows
│   └── ...
└── main.py                 # FastAPI application entry point
```

The tree is intentionally simplified; actual modules may differ as
development continues.

------------------------------------------------------------------------

## Project goals

This project is a practical exploration of how modern AI capabilities
can fit into a maintainable e-commerce backend:

-   Natural-language interfaces over structured product catalogs.
-   Hybrid information retrieval and ranking.
-   Stateful agent workflows.
-   RAG for document-grounded answers.
-   Clear boundaries between probabilistic AI components and
    deterministic business logic.

## License

Add a license before making the repository public. Until then, no reuse
or redistribution permissions are implied.
