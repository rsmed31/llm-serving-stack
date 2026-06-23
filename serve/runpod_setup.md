# RunPod Setup — Benchmark Plane

One-time guide for spinning up the GPU pod and running the capture session.
Budget: ~$3 total (24 GB GPU, 3–4 hours).

## 1. Create the pod

- **Template:** RunPod PyTorch 2.x (has CUDA + pip)
- **GPU:** A100 40 GB SXM or RTX 4090 (any 24 GB+ GPU)
- **Disk:** 30 GB container + 20 GB volume (weights are ~8 GB AWQ)
- **Ports exposed:** 8001 (vLLM), 3000 (Grafana)

## 2. Install dependencies

```bash
pip install vllm>=0.6.0 requests
# Docker is pre-installed on RunPod PyTorch pods
```

## 3. Set secrets in the pod env

Add these in the RunPod "Environment Variables" panel before starting:
- `VLLM_API_KEY` — any random string (e.g., `sk-runpod-test`)
- `VLLM_MODEL` — `hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4` (default)

## 4. Start vLLM

```bash
git clone https://github.com/YOUR_GITHUB/llm-serving-stack
cd llm-serving-stack
bash serve/run_vllm.sh
# weights download: ~5 min unattended — go do DigitalOcean DNS while it pulls
```

Smoke test (new terminal):
```bash
python app/client_smoke.py
# Expected: OK: 'smoke test OK'
```

## 5. Start Prometheus + Grafana

```bash
docker compose -f deploy/docker-compose.observability.yml up -d
# Grafana: http://<pod-public-ip>:3000  (anonymous Admin, no login)
```

Open Grafana → dashboards → **vLLM Load Test** — confirm panels show live data.

## 6. Start screen recording, then run the storm

```bash
k6 run \
  -e VLLM_HOST=http://localhost:8001 \
  -e VLLM_API_KEY=$VLLM_API_KEY \
  load/k6_storm.js
```

Watch in Grafana:
- `num_requests_waiting` climbs at 200+ VUs — that's the GPU queue filling
- `kv_cache_usage_perc` rises toward saturation
- `generation_tokens_total` throughput plateaus

## 7. Capture artifacts

```bash
# k6-summary.json is written automatically by handleSummary()

# stop prometheus first so the data dir is consistent
docker compose -f deploy/docker-compose.observability.yml stop prometheus

# tar the data volume
docker run --rm \
  -v prom_data:/src \
  -v "$(pwd)/deploy/seed":/out \
  busybox tar czf /out/prometheus-data.tar -C /src .

echo "Artifacts ready:"
ls -lh deploy/seed/prometheus-data.tar k6-summary.json
```

## 8. Stop the pod

**Stop the pod now** — GPU billing ends immediately.

Copy artifacts off the pod if needed (rsync or the RunPod file browser).

## 9. Seed the showcase plane

```bash
# On the DigitalOcean droplet:
bash deploy/seed/restore.sh
docker compose -f deploy/docker-compose.yml up -d
```
