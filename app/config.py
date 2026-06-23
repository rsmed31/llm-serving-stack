"""Central config — all values come from environment variables."""
import os

VLLM_HOST  = os.getenv("VLLM_HOST",  "http://localhost:8001")
VLLM_MODEL = os.getenv("VLLM_MODEL", "hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4")
VLLM_API_KEY = os.getenv("VLLM_API_KEY", "changeme")

DOCS_DIR    = os.getenv("DOCS_DIR", "app/docs/")
STORAGE_DIR = os.getenv("STORAGE_DIR", "app/storage/")

# CPU-only embedding model — runs fine without a GPU on the RAG client side
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
