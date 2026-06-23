# PROJECT_PLAN.md — one-day execution

Goal: a public, professional portfolio piece proving you can build, load-test,
observe, and **deploy + maintain** a production-shaped LLM serving system —
with the monitoring/eval interface live behind auth.

## The two-plane architecture (read first)

vLLM needs a CUDA GPU. A cheap always-on droplet does not have one. So the
system is split into two planes — and saying *why* in an interview is itself a
signal of production maturity:

```
 ┌─ BENCHMARK PLANE (ephemeral, GPU, RunPod) ──────────────┐
 │  vLLM (Llama-3.1-8B-AWQ)  +  Prometheus  +  k6 storm     │
 │  Run once → capture artifacts → tear down (~$3)          │
 └──────────────┬──────────────────────────────────────────┘
                │ export: prometheus-data.tar, k6-summary.json, screen-recording
                ▼
 ┌─ SHOWCASE PLANE (always-on, no GPU, DigitalOcean) ──────┐
 │  Caddy (HTTPS + auth)                                    │
 │    → Grafana (dashboards over the captured data)         │
 │    → Prometheus (seeded with the tarball)                │
 │    → static landing page (architecture, eval results)    │
 │  Deployed + maintained by GitHub Actions                 │
 └──────────────────────────────────────────────────────────┘
```

The GPU never needs to stay running. The **evidence** lives on, behind a login
you can share with a recruiter.

## Scope: minimum vs stretch

If you run out of time, ship the **minimum** — it already proves the claim.

| | Minimum (must ship) | Stretch (if time allows) |
|---|---|---|
| Benchmark | k6 storm run, screen recording, k6 summary | FP8-KV comparison run |
| Observability | Grafana screenshots during load | live Grafana on DO over seeded data |
| Deploy | repo public w/ README + embedded video | DO droplet, CI/CD, auth, HTTPS |
| Eval | RAG faithfulness/relevancy table in README | eval panel in Grafana |

The minimum is achievable in ~3 hours. The full plan is ~8.

## Hour-by-hour (≈8h)

### Phase 0 — prep (0:30)
- [ ] Repo public on GitHub. Branch `main` protected (PRs only — looks pro).
- [ ] Buy/point a subdomain at DO (e.g. `llm-demo.yourdomain.com`). DNS A record → droplet IP (do this early; DNS propagates while you work).
- [ ] Create DO droplet: basic, 2 vCPU / 2–4 GB, Docker marketplace image. No GPU.
- [ ] Generate a deploy SSH keypair; add public key to droplet, private key to GitHub secrets.

### Phase A — capture on RunPod (2:00, mostly unattended)
- [ ] Spin up 24 GB GPU pod; `pip install`; `bash serve/run_vllm.sh` (weights download unattended — go do Phase 0 DNS while it pulls).
- [ ] `docker compose -f deploy/docker-compose.observability.yml up -d` (Prometheus + Grafana).
- [ ] Confirm Grafana shows live panels (`num_requests_running`, `kv_cache_usage_perc`).
- [ ] **Start screen recording** of the Grafana dashboard.
- [ ] Run `k6 run load/k6_storm.js` — ramp to 200+ VUs. Watch `num_requests_waiting` climb (the "users in the queue" panel) and throughput plateau.
- [ ] Stop recording. Export: `prometheus-data.tar` (the Prometheus volume), `k6-summary.json`, the recording.
- [ ] Run the RAG eval pass once; save `eval-results.json`.
- [ ] **Stop the pod.** GPU spend ends here.

### Phase B — always-on showcase on DO (2:30)
- [ ] On droplet: `deploy/` directory with `docker-compose.yml` (Caddy + Grafana + Prometheus + landing).
- [ ] Restore `prometheus-data.tar` into the Prometheus volume so dashboards render the real test window.
- [ ] Caddyfile: automatic HTTPS + `basicauth` gate (see DEPLOYMENT_PLAN.md auth section).
- [ ] Grafana: anonymous **Viewer** org access on, admin account locked → one login (Caddy) gets recruiters a read-only dashboard, no second prompt.
- [ ] Set Grafana dashboard default time range to the test window.
- [ ] Landing page shows: architecture diagram, eval results table, k6 headline numbers, link to repo + embedded video.
- [ ] Verify `https://llm-demo.yourdomain.com` loads, padlock present, auth prompts, dashboard renders.

### Phase C — CI/CD (2:00)
- [ ] `.github/workflows/validate.yml` (on PR): `docker compose config`, `caddy validate`, `jq` the dashboard JSON. Fast, shows rigor.
- [ ] `.github/workflows/deploy.yml` (on push to main): rsync `deploy/` to droplet, `docker compose up -d`, curl healthcheck.
- [ ] `.github/workflows/uptime.yml` (cron, every 6h): curl the public URL; fail = notification. This is the "maintain" half.
- [ ] Add all secrets (table in DEPLOYMENT_PLAN.md). Push a trivial change; confirm the pipeline deploys it.

### Phase D — polish & ship (1:00)
- [ ] README: hero GIF (trim the recording to 30–60s), one-line summary, results table, "Run it yourself", live-demo link + creds, architecture diagram.
- [ ] Pin the repo on your GitHub profile. Add the live link to your CV/portfolio.

## What to capture for the video (shot list)
1. (3s) Title card: "Self-hosted LLM serving — load test under 200 concurrent users."
2. (10s) Split view: `k6` terminal ramping VUs ↑ on one side, Grafana on the other.
3. (15s) Zoom Grafana: `num_requests_running` saturating, `num_requests_waiting` rising (the queue), `kv_cache_usage_perc` filling, token throughput plateauing.
4. (10s) k6 summary table: total requests, p95/p99 latency, error rate.
5. (5s) Cut to the live DO URL + padlock — "and it's deployed, observable, and authenticated."

Keep it under 90s. Upload unlisted to YouTube or as a repo asset; embed in README.
