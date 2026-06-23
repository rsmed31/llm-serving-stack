#!/usr/bin/env python3
"""Build a ChromaDB-backed vector store from documents in DOCS_DIR.
Usage: python app/ingest.py
"""
import sys
sys.path.insert(0, "app")

import chromadb
from config import DOCS_DIR, STORAGE_DIR, EMBED_MODEL

from llama_index.core import SimpleDirectoryReader, VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)

docs = SimpleDirectoryReader(DOCS_DIR).load_data()
if not docs:
    print(f"No documents found in {DOCS_DIR} — add .txt/.pdf files and re-run.")
    sys.exit(1)

# PersistentClient stores the ChromaDB data on disk at STORAGE_DIR
db = chromadb.PersistentClient(path=STORAGE_DIR)
collection = db.get_or_create_collection("rag")

vector_store = ChromaVectorStore(chroma_collection=collection)
storage_ctx  = StorageContext.from_defaults(vector_store=vector_store)

index = VectorStoreIndex.from_documents(
    docs,
    storage_context=storage_ctx,
    embed_model=embed_model,
)
print(f"Indexed {len(docs)} document(s) → {STORAGE_DIR} (ChromaDB)")
