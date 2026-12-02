# UrbanNest Step 3 — Property Knowledge Base + RAG

Builds two separate knowledge layers:
- SQLite: exact structured facts (projects, units, pricing history).
- Qdrant Local: semantic search over text extracted from PDF brochures.

## Install
`pip install -r requirements.txt`

## Build
`python main.py build --data-dir path/to/UrbanNest_Synthetic_Data`

## Search brochure content
`python main.py search --query "What amenities are available at UrbanNest Heights?"`

## Exact project facts
`python main.py property --project "UrbanNest Heights"`

The first build downloads `sentence-transformers/all-MiniLM-L6-v2`; embeddings run locally after download.

Important: prices and availability must come from SQLite, never vector similarity. Brochure retrieval is for descriptive content only. The data is fictional/synthetic. No dialer or telephony code is included.
