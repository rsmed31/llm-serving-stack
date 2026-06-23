#!/usr/bin/env python3
"""Quick smoke test — sends one chat request to vLLM and prints the reply.
Usage: python app/client_smoke.py
"""
import os
import sys
import requests

HOST  = os.getenv("VLLM_HOST",    "http://localhost:8001")
KEY   = os.getenv("VLLM_API_KEY", "changeme")
MODEL = os.getenv("VLLM_MODEL",   "hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4")

resp = requests.post(
    f"{HOST}/v1/chat/completions",
    headers={"Authorization": f"Bearer {KEY}"},
    json={
        "model": MODEL,
        "messages": [{"role": "user", "content": "Reply with exactly: smoke test OK"}],
        "max_tokens": 16,
    },
    timeout=30,
)

if resp.status_code != 200:
    print(f"FAIL: HTTP {resp.status_code}\n{resp.text}", file=sys.stderr)
    sys.exit(1)

content = resp.json()["choices"][0]["message"]["content"]
print(f"OK: {content!r}")
