#!/bin/bash
# Starts vLLM on port 8001.
# Run on a RunPod pod with at least 24 GB GPU VRAM.
# Usage: bash serve/run_vllm.sh
set -euo pipefail

MODEL="${VLLM_MODEL:-hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4}"
API_KEY="${VLLM_API_KEY:-changeme}"
PORT=8001

echo "==> Starting vLLM"
echo "    model   : $MODEL"
echo "    port    : $PORT"
echo "    weights download will take a few minutes on first run"

vllm serve "$MODEL" \
  --host 0.0.0.0 \
  --port "$PORT" \
  --api-key "$API_KEY" \
  --max-model-len 4096 \
  --dtype auto \
  --uvicorn-log-level info
