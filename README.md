# EcoCache AI 🌱

**Making AI more energy efficient by not generating the same answer twice.**

EcoCache AI is a caching layer between users and an AI model. When a question is repeated, or closely matches an earlier one, it returns the saved answer instead of calling the model again.

## The problem

Every AI request uses computing power, electricity and data-center resources. Many requests repeat ones that have already been answered.

## How it works

```
User prompt
    |
    v
FastAPI backend
    |
    v
L1: exact match?     --- yes ---> saved answer
    | no
    v
L2: similar meaning? --- yes ---> saved answer
    | no
    v
Gemini API ---> save answer ---> return it
```

1. **Exact match:** SQLite, or Redis if configured.
2. **Semantic match:** Sentence Transformers (`all-MiniLM-L6-v2`) compares meanings using cosine similarity.
3. **AI model:** Gemini answers anything not found in the cache.

Cached answers expire after 24 hours by default. Prompts containing numbers should be handled carefully, since similar-looking questions can have different answers.

## Features

- Chat interface with Basic and Professional modes
- Exact and semantic cache hits
- Prompt history and response times
- Adjustable similarity threshold
- Dashboards for estimated energy, water and carbon savings

## Tech stack

- **Frontend:** HTML, JavaScript, Tailwind CSS
- **Backend:** Python, FastAPI
- **Cache:** SQLite, with optional Redis
- **Embeddings:** Sentence Transformers
- **AI model:** Google Gemini API

## Getting started

You need Python 3.10 or newer and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/LazilyAmbitious/ECOcache.git
cd ECOcache
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a file named `.env`:

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.8-flash
CACHE_TTL_SECONDS=86400
# REDIS_URL=redis://localhost:6379/0
```

Start the app:

```bash
python -m uvicorn main:app
```

Open `http://localhost:8000`. The first start downloads the embedding model.

## About the estimates

| Request type | Modeled energy |
|---|---|
| Sent to the AI model | 0.33 Wh |
| Semantic cache hit | 0.004 Wh |
| Exact cache hit | 0.001 Wh |

These are assumed values used for comparison, **not measurements**. Actual savings depend on how often questions repeat.

## Limitations

- No conversation memory: each prompt is handled on its own
- No live information such as weather or news
- Semantic matching can miss rewordings or match the wrong question
- No login or rate limiting, so run it locally only
- New questions are sent to Google's servers

## Future work

- Supabase pgvector for a shared semantic cache
- Better handling of math and time-sensitive questions
- Deployment with authentication