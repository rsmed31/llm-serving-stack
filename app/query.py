#!/usr/bin/env python3
"""Query the ChromaDB-backed RAG index against vLLM.
Usage: python app/query.py "What does the document say about X?"
       python app/query.py   (defaults to a summary prompt)
"""
import sys
sys.path.insert(0, "app")

import chromadb
from config import VLLM_HOST, VLLM_MODEL, VLLM_API_KEY, STORAGE_DIR, EMBED_MODEL

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.openai_like import OpenAILike


def build_engine():
    llm = OpenAILike(
        model=VLLM_MODEL,
        api_base=f"{VLLM_HOST}/v1",
        api_key=VLLM_API_KEY,
        is_chat_model=True,   # must be True — routes to /chat/completions, not /completions
        max_tokens=512,
    )
    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)

    db = chromadb.PersistentClient(path=STORAGE_DIR)
    collection = db.get_or_create_collection("rag")
    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_ctx  = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex.from_vector_store(
        vector_store,
        storage_context=storage_ctx,
        embed_model=embed_model,
    )
    return index.as_query_engine(llm=llm, similarity_top_k=3)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Summarise the document."
    engine = build_engine()
    print(engine.query(question))
