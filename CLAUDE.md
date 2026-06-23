# CLAUDE.md

Instructions for Claude Code building this repo. Read PROJECT_PLAN.md and
DEPLOYMENT_PLAN.md for the full picture; this file is the operational contract.

## What this project is

A self-hosted LLM serving system, load-tested and observable, with the
monitoring/eval interface deployed always-on behind auth. It exists as a
portfolio proof of "production-ready." Build it to be **runnable and
reproducible**, not feature-rich.

## Two planes — never conflate them

- **Benchmark plane (RunPod, GPU, ephemeral):** vLLM + Prometheus + Grafana + k6.
  Brought up by hand, run once, captured, torn down.
- **Showcase plane (DigitalOcean, no GPU, always-on):** Caddy + Grafana +
  Prometheus (seeded) + landing page. Deployed by GitHub Actions.

vLLM is **never** deployed to DigitalOcean. If a task implies running the model
on the droplet, stop — that's wrong, the droplet has no GPU.

## Repo layout

```
serve/      run_vllm.sh, runpod_setup.md            # GPU plane: model server
app/        config.py, ingest.py, query.py, ...      # LlamaIndex RAG client
bench/      run_bench.sh, plot.py                     # vllm bench serve sweeps
load/       k6_storm.js                               # concurrent-user storm
deploy/     docker-compose.yml, Caddyfile,            # SHOWCASE plane
            prometheus.yml, grafana/, seed/, landing/
.github/workflows/  validate.yml deploy.yml uptime.yml
```

## Build order (so it works in one day)
1. Confirm `serve/run_vllm.sh` boots and `app/client_smoke.py` gets a reply.
2. `load/k6_storm.js`: ramp stages 0→50→200, hold, spike 400, ramp down; POST `/v1/chat/completions` with Bearer `VLLM_API_KEY`; `max_tokens` ~128; checks on HTTP 200 + non-empty `choices`; `handleSummary` writes `k6-summary.json`.
3. Observability compose for RunPod: Prometheus scrapes vLLM `/metrics`; Grafana auto-provisions datasource + dashboard.
4. `deploy/` showcase stack per DEPLOYMENT_PLAN.md (Caddy auth + HTTPS, Grafana anonymous Viewer, Prometheus seeded from `deploy/seed/prometheus-data.tar`, static landing).
5. The three workflows. Validate must pass before deploy is wired.

## Hard facts — get these right (verified, don't "fix")

- **vLLM CLI is `vllm serve <model>`**; benchmarking is `vllm bench serve` (NOT the old `benchmarks/benchmark_serving.py`).
- **Metric names use the `vllm:` prefix with a colon**, e.g. `vllm:num_requests_running`, `vllm:num_requests_waiting`, `vllm:kv_cache_usage_perc`, `vllm:e2e_request_latency_seconds_bucket`, `vllm:time_to_first_token_seconds_bucket`, `vllm:generation_tokens_total`.
- **It is `vllm:kv_cache_usage_perc` on the V1 engine, NOT `gpu_cache_usage_perc`.** The old name is the single most common broken-dashboard cause.
- **LlamaIndex chat model must use `OpenAILike` with `is_chat_model=True`.** The `OpenAI` class rejects non-GPT names; omitting `is_chat_model` routes to `/completions` → 404.
- vLLM chat server runs on **port 8001** here; `/metrics` is on the same port.
- Grafana behind a sub-path needs `GF_SERVER_SERVE_FROM_SUB_PATH=true` and `GF_SERVER_ROOT_URL` set, or panels 404.
- Caddy basic-auth hash via `caddy hash-password`; never commit plaintext passwords.

## Commands

```bash
# GPU plane (RunPod)
bash serve/run_vllm.sh
python app/client_smoke.py
docker compose -f deploy/docker-compose.observability.yml up -d
k6 run load/k6_storm.js

# capture
tar czf prometheus-data.tar -C <prom_volume> .   # → deploy/seed/

# showcase plane (DO) — what CI runs
docker compose -f deploy/docker-compose.yml config -q   # validate
docker compose -f deploy/docker-compose.yml up -d        # deploy
```

## Conventions
- Public images only in the showcase stack — no image builds in CI.
- Every secret comes from env / GitHub secrets, never a committed file.
- Config over code: prefer a compose env var or provisioning file to a script.
- Keep each file small and commented; comments explain the *why* (this is a portfolio repo — reviewers read it).
- Markdown docs stay skimmable.

## Definition of done
- [ ] `k6 run load/k6_storm.js` drives 200+ VUs and writes `k6-summary.json`.
- [ ] Grafana shows running/waiting requests, KV-cache %, throughput, p99 latency live during the storm.
- [ ] `https://<domain>/grafana` loads over HTTPS, prompts for the shared credential, then shows a read-only dashboard over the seeded data.
- [ ] Push to `main` auto-deploys; `uptime.yml` is green.
- [ ] README has the embedded video, results table, live link + creds, and architecture diagram.

## Do NOT
- Do not deploy vLLM to the droplet (no GPU).
- Do not commit secrets or plaintext passwords.
- Do not expose Grafana/Prometheus ports directly — only via Caddy.
- Do not invent metric names — use the verified list above.
- Do not add scope. Hit "definition of done", then stop.
