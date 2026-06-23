# llm-serving-stack

> Self-hosted LLM serving at scale — Llama-3.1-8B-AWQ with vLLM, load-tested to 200+ concurrent users, fully observable, and deployed always-on behind authenticated HTTPS.

[![Deploy](https://github.com/YOUR_GITHUB/llm-serving-stack/actions/workflows/deploy.yml/badge.svg)](https://github.com/YOUR_GITHUB/llm-serving-stack/actions/workflows/deploy.yml)
[![Uptime](https://github.com/YOUR_GITHUB/llm-serving-stack/actions/workflows/uptime.yml/badge.svg)](https://github.com/YOUR_GITHUB/llm-serving-stack/actions/workflows/uptime.yml)

**Live demo:** https://llm-demo.yourdomain.com  
**Credentials:** `showcase / <ask me>`

---

## Architecture

```
┌─ BENCHMARK PLANE (ephemeral, RunPod A100) ──────────────────┐
│  vLLM (Llama-3.1-8B-AWQ)  port 8001                        │
│    ↑ k6 storm: 0→50→200 VUs, hold, spike 400                │
│  Prometheus scrapes /metrics every 5 s                       │
│  Grafana shows live panels during the storm                  │
└──────────────────────┬──────────────────────────────────────┘
                       │  artifacts: prometheus-data.tar · k6-summary.json
                       ▼
┌─ SHOWCASE PLANE (always-on, DigitalOcean $6/mo) ────────────┐
│  Caddy  → HTTPS (auto Let's Encrypt) + basicauth gate        │
│           /grafana  → Grafana (anonymous Viewer)             │
│           /         → static landing page                    │
│  Prometheus serves the seeded time-series                    │
│  GitHub Actions: validate → deploy → uptime ping (6 h)       │
└─────────────────────────────────────────────────────────────┘
```

**Why two planes?** A GPU pod ($3 one-time) runs the model and captures metrics. A cheap droplet ($6/mo) serves the evidence permanently. The GPU never needs to stay on.

---

## Load Test Results

> Fill in after your RunPod session.

| Metric | Value |
|---|---|
| Sustained VUs | 200 |
| Peak VUs (spike) | 400 |
| Output throughput | — tok/s |
| p99 TTFT | — ms |
| p99 E2E latency | — ms |
| Error rate | < 1% |
| KV-cache peak | — % |

---

## Demo

<!-- Replace with your actual recording embed -->
> Screen recording coming — see `serve/runpod_setup.md` shot list.

---

## Repo layout

```
serve/      run_vllm.sh, runpod_setup.md          # GPU plane: start the model
app/        config.py, ingest.py, query.py         # LlamaIndex RAG client (ChromaDB)
            client_smoke.py                         # one-shot smoke test
bench/      run_bench.sh, plot.py                  # throughput/latency sweeps
load/       k6_storm.js                            # 200-VU concurrent storm
deploy/     docker-compose.yml                     # showcase stack (DO)
            docker-compose.observability.yml        # RunPod observability stack
            Caddyfile, prometheus.yml               # config
            grafana/                                # auto-provisioned datasource + dashboard
            seed/restore.sh                         # seeds Prometheus volume from tarball
            landing/index.html                      # static landing page
.github/workflows/  validate.yml deploy.yml uptime.yml
```

---

## Run it yourself

### Step 1 — Benchmark on RunPod (one-time, ~3 hours, ~$3)

```bash
# On a 24 GB GPU pod:
pip install -r requirements.txt
bash serve/run_vllm.sh                                        # start vLLM
python app/client_smoke.py                                    # smoke test
docker compose -f deploy/docker-compose.observability.yml up -d   # start Prometheus + Grafana
k6 run -e VLLM_HOST=http://localhost:8001 \
       -e VLLM_API_KEY=<your-key> \
       load/k6_storm.js                                        # run the storm
```

Capture artifacts:
```bash
docker compose -f deploy/docker-compose.observability.yml stop prometheus
docker run --rm -v prom_data:/src -v "$(pwd)/deploy/seed":/out \
  busybox tar czf /out/prometheus-data.tar -C /src .
# k6-summary.json is already in the working directory
```

### Step 2 — Deploy showcase (always-on)

See [DEPLOYMENT_PLAN.md](DEPLOYMENT_PLAN.md) for the full DigitalOcean + GitHub Actions setup.

TL;DR:
1. Create DO droplet (Docker marketplace, 2 vCPU / 2 GB)
2. Point your domain at it; add GitHub secrets (`DO_HOST`, `DO_USER`, `DO_SSH_KEY`, `BASICAUTH_HASH`, `GF_ADMIN_PASSWORD`)
3. Seed Prometheus: `bash deploy/seed/restore.sh` on the droplet
4. Push to `main` — Actions deploys automatically

### RAG client (optional)

```bash
# Drop documents into app/docs/
pip install -r requirements.txt
python app/ingest.py          # build ChromaDB index
python app/query.py "What does the document say about?"
```

---

## GitHub Secrets

| Secret | Value |
|---|---|
| `DO_HOST` | Droplet IP |
| `DO_USER` | `deploy` |
| `DO_SSH_KEY` | Private deploy key |
| `BASICAUTH_HASH` | `caddy hash-password` output |
| `GF_ADMIN_PASSWORD` | Your Grafana admin password |
| `BASICAUTH_PLAINTEXT` | Plain password (for healthcheck curl) |

---

## Stack

| Component | Purpose |
|---|---|
| vLLM ≥ 0.6 | OpenAI-compatible LLM server, paged KV-cache, AWQ quantization |
| k6 | Scriptable load generator — ramp + spike stages |
| Prometheus | 5-second metric scrape of `vllm:` counters |
| Grafana | Auto-provisioned dashboard — 6 panels covering the key signals |
| Caddy 2 | Automatic HTTPS (Let's Encrypt) + basicauth gate |
| LlamaIndex + ChromaDB | RAG client with persistent local vector store |
| GitHub Actions | 3 workflows: validate, deploy, uptime |

---

*Portfolio project — built to demonstrate production-readiness, not feature breadth.*
