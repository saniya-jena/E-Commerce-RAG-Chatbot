import pypandoc

markdown = r"""# Semantic E-Commerce Chatbot

## 1. Problem Statement

Traditional e-commerce product discovery often depends on keyword matching. This can make it difficult for customers to find relevant products when they describe their needs in natural language or use terms that differ from product titles and descriptions.

Order information is also commonly accessed through separate, structured lookup workflows. Customers may need to navigate multiple screens or provide specific details to retrieve their order history.

The **Semantic E-Commerce Chatbot** addresses these problems through a unified conversational interface that supports two core tasks:

1. **Semantic Product Search:** Understand natural-language product queries and retrieve relevant products using sentence embeddings and similarity-based ranking.
2. **Order Intelligence:** Retrieve a customer's order history and high-priority orders through structured data queries associated with an authenticated customer session.

The application combines semantic retrieval, structured order retrieval, and optional LLM-generated summaries to make product discovery and order lookup more natural and accessible. Product and order cards are populated from backend records; the language model is used to summarize retrieved information rather than invent or replace the underlying records.

---

## 2. Project Overview

The application provides a web-based conversational interface for product discovery and customer order lookup.

A user can enter a natural-language query through a unified search interface. The frontend routes the request to the relevant backend functionality:

- Product-related queries use semantic search powered by Sentence Transformers.
- Order-related queries retrieve records for the authenticated customer.
- High-priority order queries retrieve that customer's high-priority orders.
- Retrieved records can be passed to a locally hosted Qwen3 model through Ollama to generate a concise, context-grounded summary.

The application currently uses CSV files as its data source and NumPy-based similarity calculations over cached product embeddings. It does not require a separate vector database.

---

## 3. Core Features

### 3.1 Semantic Product Search

- Accepts natural-language product queries.
- Generates query embeddings using `all-MiniLM-L6-v2`.
- Compares query embeddings with precomputed product embeddings.
- Uses cosine similarity to rank relevant products.
- Supports category, minimum-rating, and maximum-price filters through the semantic-search API.
- Supports sorting by relevance, price, rating, and product title.
- Displays product title, description, category, price, and rating.
- Caches product embeddings to avoid recomputing them on every search.

### 3.2 Customer Login and Session Management

- Supports customer login using a Customer ID.
- Checks whether the supplied Customer ID exists in the order records.
- Uses browser sessions to associate order requests with the logged-in customer.
- Provides session lookup and logout endpoints.
- Restricts session-based order retrieval to the authenticated customer's records.

**Security note:** A Customer ID is an identifier, not proof of identity. The current Customer ID login flow is suitable as a project demonstration, not as production-grade authentication. A public deployment needs a proper identity-verification mechanism.

### 3.3 Order Intelligence

- Retrieves the authenticated customer's order history.
- Retrieves high-priority orders belonging to the authenticated customer.
- Displays order ID, product, order date, sales, shipping cost, and priority.
- Supports priority filtering in the frontend.
- Uses structured filtering over order records rather than semantic similarity.

### 3.4 LLM-Generated Summaries

- Integrates a locally hosted Qwen3 model through Ollama.
- Sends the user's query and a limited set of retrieved records to the model.
- Generates concise summaries grounded in the supplied records.
- Keeps structured product and order cards independent of the LLM response.
- Handles Ollama unavailability or timeout without discarding retrieved results.

The LLM is an optional summarization layer. It is not the source of product or order data.

---

## 4. System Architecture

```text
                         USER
                           |
                           v
                 React + TypeScript UI
                           |
                    Customer Session
                           |
                           v
                  Unified Search Input
                           |
                           v
                      FastAPI API
                           |
                      Query Routing
                           |
                 +---------+---------+
                 |                   |
                 v                   v
           PRODUCT QUERY         ORDER QUERY
                 |                   |
                 v                   v
        Sentence Transformer    Authenticated Session
                 |                   |
                 v                   v
          Query Embedding       Customer ID
                 |                   |
                 v                   v
        Cosine Similarity       Structured Filtering
                 |                   |
                 v                   v
         Relevant Products      Customer Orders
                 |                   |
                 +---------+---------+
                           |
                           v
                    Retrieved Records
                           |
                           v
                    Ollama / Qwen3
                           |
                           v
                Contextual Text Summary
                           |
                           v
                  React Results Display
```

### Product Retrieval Flow

1. The user submits a natural-language product query.
2. The backend encodes the query using `all-MiniLM-L6-v2`.
3. The query embedding is compared with cached product embeddings.
4. Products are ranked by cosine similarity.
5. Optional filters and sorting are applied.
6. The backend returns the matching product records.
7. The retrieved records may be sent to Ollama for a natural-language summary.

### Order Retrieval Flow

1. The user logs in through the customer session endpoint.
2. The frontend submits an order-related query.
3. The backend identifies the authenticated customer from the session.
4. The backend retrieves that customer's order records.
5. For a high-priority query, the backend filters the customer's records to high-priority orders.
6. Retrieved records may be sent to Ollama for a natural-language summary.
7. The frontend displays the actual order records.

---

## 5. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Frontend language | TypeScript |
| Build tool | Vite |
| Styling | Tailwind CSS |
| Icons | Lucide React |
| HTTP client | Axios |
| Backend | FastAPI |
| Backend language | Python |
| Data processing | Pandas |
| Numerical computation | NumPy |
| Embedding framework | Sentence Transformers |
| Embedding model | `all-MiniLM-L6-v2` |
| Similarity calculation | Cosine similarity |
| Local language model runtime | Ollama |
| Language model | Qwen3:1.7B |
| Configuration | Pydantic Settings |
| Session middleware | Starlette SessionMiddleware |

---

## 6. Repository Structure

```text
E-Commerce-RAG-Chatbot/
│
├── data/
│   ├── raw/
│   │   ├── Product_Information_Dataset.csv
│   │   └── Order_Data_Dataset.csv
│   │
│   └── processed/                 # Generated and gitignored files
│
├── frontend/
│   ├── src/
│   │   ├── api.ts                 # Axios API functions
│   │   ├── main.tsx               # React application and UI logic
│   │   ├── styles.css             # Application styles
│   │   └── types.ts               # Product and order types
│   │
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── .env.example
│
├── scripts/
│   ├── chat.py                    # Command-line chatbot
│   ├── preprocess_data.py         # Dataset preprocessing
│   └── run.py                     # API and batch runner
│
├── src/
│   ├── api/
│   │   ├── endpoints/
│   │   │   ├── assistant.py       # Ollama summary endpoint
│   │   │   ├── orders.py          # Session and order endpoints
│   │   │   └── products.py        # Product retrieval endpoints
│   │   │
│   │   ├── main.py                # FastAPI application
│   │   └── service.py             # Shared data and semantic retrieval
│   │
│   ├── rag/
│   │   ├── assistant.py           # Original RAG assistant
│   │   └── utils.py               # Retrieval and formatting utilities
│   │
│   └── config.py                  # Application settings
│
├── tests/
│   └── test_dtype_safety.py       # Data type and retrieval tests
│
├── .env.example
├── .gitignore
├── requirements.txt
├── setup.py
└── README.md
```

---

## 7. Semantic Retrieval Implementation

The product retrieval service uses a Sentence Transformer model to represent product information and user queries as dense vectors.

### Embedding Generation

Product text is constructed from:

- Product title
- Product description
- Product category

The text is encoded using:

```python
SentenceTransformer("all-MiniLM-L6-v2")
```

Product embeddings are generated in batches and normalized before being stored in a compressed NumPy cache.

### Similarity Calculation

The query is encoded using the same model. Since both the query and product embeddings are normalized, their dot product represents cosine similarity:

\[
\operatorname{similarity}(q,p_i) =
\frac{q \cdot p_i}{\|q\|\|p_i\|}
\]

The products are ranked by similarity, and the highest-ranked records are returned.

### Embedding Cache

The backend reuses the embedding cache when the following values match:

- Product record count
- Source product file modification time
- Embedding model name

Otherwise, the product embeddings are generated again.

---

## 8. API Endpoints

The backend exposes the following API routes.

### General

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Health check |

### Product APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/products/semantic-search` | Embedding-based product retrieval |
| GET | `/products/search` | Text-based product search with filters |
| GET | `/products/category/{category}` | Retrieve products by category |
| GET | `/products/top-rated` | Retrieve top-rated products |
| GET | `/products/recommendations/{product_id}` | Retrieve same-category recommendations |

### Order and Session APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/orders/session/login` | Start a customer session |
| GET | `/orders/session` | Retrieve the current customer session |
| POST | `/orders/session/logout` | End the customer session |
| GET | `/orders/me` | Retrieve the authenticated customer's orders |
| GET | `/orders/me/priority` | Retrieve the authenticated customer's high-priority orders |
| GET | `/orders/customer/{customer_id}` | Retrieve orders using the protected access-token route |
| GET | `/orders/priority/{priority}` | Retrieve priority orders using the protected access-token route |

### Assistant API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/assistant/summary` | Generate a context-grounded summary using Ollama |

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

---

## 9. Installation and Setup

### Prerequisites

- Python version compatible with the pinned dependencies.
- Node.js and npm.
- Ollama installed locally.
- Qwen3 model downloaded through Ollama.
- Required product and order CSV files in `data/raw/`.

### Step 1: Clone the Repository

```bash
git clone https://github.com/saniya-jena/E-Commerce-RAG-Chatbot.git

cd E-Commerce-RAG-Chatbot
```

### Step 2: Create a Virtual Environment

Windows PowerShell:

```powershell
py -3.14 -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Backend Dependencies

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

Verify the installation:

```powershell
pip check
```

### Step 4: Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the values in `.env`:

```env
ORDER_ACCESS_TOKEN=your-long-random-secret
SESSION_SECRET=your-long-random-session-secret

CORS_ORIGINS=http://localhost:5173

OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:1.7b
OLLAMA_TIMEOUT_SECONDS=15
```

Use strong, unique secrets. Do not commit `.env` to GitHub.

### Step 5: Download the Embedding Model

The backend loads the embedding model in local-only mode. Download it into the local model cache before starting the API:

```powershell
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
```

### Step 6: Start the Backend

```powershell
uvicorn src.api.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Step 7: Install Frontend Dependencies

Open another terminal:

```powershell
cd frontend

npm install
```

### Step 8: Configure the Frontend

The frontend uses the following environment variable:

```env
VITE_API_URL=http://localhost:8000
```

The example configuration is available in `frontend/.env.example`.

### Step 9: Start the Frontend

```powershell
npm run dev
```

Frontend URL:

`http://localhost:5173`

### Step 10: Start Ollama

Check whether the model is installed:

```powershell
ollama list
```

If Ollama is not running:

```powershell
ollama serve
```

Download the configured model if needed:

```powershell
ollama pull qwen3:1.7b
```

The application can still return retrieved product and order records if Ollama is unavailable. Only the generated summary will be omitted.

---

## 10. Testing

Run the available backend tests:

```powershell
python -m unittest discover -s tests -v
```

Run Python compilation checks:

```powershell
python -m compileall src scripts
```

Check installed dependencies:

```powershell
pip check
```

Build the frontend:

```powershell
cd frontend

npm run build
```

### Functional Test Checklist

- [ ] Valid customer login
- [ ] Invalid customer ID handling
- [ ] Session retrieval
- [ ] Customer logout
- [ ] Natural-language product search
- [ ] Semantic product ranking
- [ ] Product filtering
- [ ] Product sorting
- [ ] Customer-specific order retrieval
- [ ] High-priority order retrieval
- [ ] Order priority filtering
- [ ] Product summary generation
- [ ] Order summary generation
- [ ] Empty-result handling
- [ ] Ollama unavailable fallback
- [ ] Frontend production build

---

## 11. Security Considerations

- Environment secrets must remain outside version control.
- `SESSION_SECRET` should be a strong random value.
- `ORDER_ACCESS_TOKEN` should be configured for the protected legacy order routes.
- Customer-specific order endpoints should derive customer identity from the authenticated session.
- Customer ID-only login is not sufficient authentication for a production application.
- CORS should allow only trusted frontend origins.
- Production deployment should use HTTPS and secure session-cookie settings.
- Dataset redistribution permissions should be checked before publishing or redistributing the raw CSV files.

---

## 12. Current Scope and Limitations

The current application focuses on two primary capabilities:

1. Semantic product discovery.
2. Customer order intelligence.

The current implementation uses:

- CSV-based data storage.
- Sentence Transformer embeddings.
- NumPy similarity calculations.
- Local Ollama inference for optional summaries.
- Keyword-based frontend intent routing between product and order requests.

The application does not currently implement a dedicated ML intent classifier, a separate vector database, production-grade identity verification, or a persistent multi-turn conversational memory system.

---

## 13. Future Improvements

Potential areas for further development include:

- More robust intent classification.
- Retrieval evaluation using Precision@K, Recall@K, and Mean Reciprocal Rank.
- Evaluation of generated summaries for relevance and faithfulness.
- Persistent conversational context.
- More scalable vector retrieval for larger catalogs.
- Expanded automated API, authentication, and integration tests.
- Secure cloud deployment.

---

## 14. Author

**Saniya Jena**

GitHub: [@saniya-jena](https://github.com/saniya-jena)

Repository: [Semantic E-Commerce Chatbot](https://github.com/saniya-jena/E-Commerce-RAG-Chatbot)
"""

output_path = "/mnt/data/README.md"
pypandoc.convert_text(markdown, "md", format="md", outputfile=output_path, extra_args=["--standalone"])
print(f"Created: {output_path}")
