#!/bin/bash
# Sweeps vllm bench serve over multiple request-rate levels.
# Run from the repo root on the same RunPod pod as vLLM.
# Usage: bash bench/run_bench.sh
set -euo pipefail

HOST="${VLLM_HOST:-http://localhost:8001}"
MODEL="${VLLM_MODEL:-hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4}"
API_KEY="${VLLM_API_KEY:-changeme}"
RESULTS="bench/results"
mkdir -p "$RESULTS"

# request-rates to sweep (requests/second)
for RATE in 1 4 8 16 32; do
  echo "--- request-rate=$RATE req/s ---"
  vllm bench serve \
    --backend         openai-chat \
    --model           "$MODEL" \
    --base-url        "$HOST" \
    --endpoint        /v1/chat/completions \
    --tokenizer       "$MODEL" \
    --num-prompts     100 \
    --request-rate    "$RATE" \
    --save-result \
    --result-filename "$RESULTS/bench_r${RATE}.json" \
    --api-key         "$API_KEY"
  echo "saved $RESULTS/bench_r${RATE}.json"
done

echo ""
echo "All sweeps done. Plot with: python bench/plot.py"
