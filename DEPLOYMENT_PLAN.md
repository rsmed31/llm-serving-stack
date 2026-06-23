# DEPLOYMENT_PLAN.md — DigitalOcean + GitHub Actions + auth

Covers only the **showcase plane** (always-on, no GPU). The benchmark plane is
ephemeral on RunPod and is not deployed — it only produces artifacts.

## What gets deployed

A single droplet running one `docker compose` stack:

| Service | Image (public, no build) | Role |
|---|---|---|
| caddy | `caddy:2` | HTTPS (Let's Encrypt) + auth gate + reverse proxy |
| grafana | `grafana/grafana:latest` | dashboards over the seeded data |
| prometheus | `prom/prometheus:latest` | serves the captured time-series |
| landing | `caddy:2` (static) or fold into caddy | architecture + eval results page |

No custom images → nothing to build or push → CI/CD is just "ship config + restart."
This keeps the whole thing inside a one-day budget.

## Droplet provisioning (once, ~15 min)
1. DO → Create Droplet → Docker marketplace image, basic 2 vCPU / 2–4 GB, region near you.
2. Add your deploy SSH **public** key during creation.
3. `ssh root@<ip>`, create an unprivileged `deploy` user in the `docker` group; disable root SSH and password auth (`/etc/ssh/sshd_config`). Small hardening, real talking point.
4. DNS: A record `llm-demo.yourdomain.com → <ip>`. Caddy needs this resolving before it can issue a cert.
5. `mkdir -p /home/deploy/app` — CI/CD rsyncs into here.

## Authentication design (the part you asked for)

Defense in depth, but one login for visitors:

```
visitor → HTTPS (Caddy, auto cert)
        → basicauth gate  ← single shared credential you give recruiters
        → Grafana (anonymous Viewer org)  ← read-only, no second prompt
        → admin path locked to your account only
```

**Caddyfile** (reference — Claude Code finalizes it):
```caddyfile
llm-demo.yourdomain.com {
    encode gzip
    basicauth {
        # value injected at deploy from the BASICAUTH_HASH secret
        showcase {env.BASICAUTH_HASH}
    }
    handle_path /grafana* {
        reverse_proxy grafana:3000
    }
    handle {
        root * /srv/landing
        file_server
    }
}
```
- Generate the hash once: `docker run --rm caddy:2 caddy hash-password --plaintext '<your-password>'` → store as GitHub secret `BASICAUTH_HASH`.
- Grafana env: `GF_AUTH_ANONYMOUS_ENABLED=true`, `GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer`, `GF_SERVER_ROOT_URL=https://llm-demo.yourdomain.com/grafana`, `GF_SERVER_SERVE_FROM_SUB_PATH=true`, and a strong `GF_SECURITY_ADMIN_PASSWORD` (secret) for *your* edit access at `/grafana/login`.

Net effect: you share `llm-demo.yourdomain.com` + `showcase / <password>`. Visitors land on a read-only dashboard. They can explore, not break. You alone can edit via the Grafana admin login. That's a clean, defensible auth story.

> Alternative if you'd rather have zero-friction *public* viewing: drop the
> Caddy basicauth and rely on Grafana anonymous Viewer alone. You asked for
> auth, so the gate above is the default.

## Seeding the dashboard with real data

The dashboard must render the load test even though the GPU is gone:
1. On RunPod after the storm: `docker compose stop prometheus`, then tar the data dir: `tar czf prometheus-data.tar -C <prometheus_volume> .`.
2. Commit it to the repo under `deploy/seed/` (it's small for a short test) **or** scp it to the droplet out-of-band if you prefer not to version it.
3. On the droplet, the Prometheus volume is restored from `deploy/seed/prometheus-data.tar` on first `up`.
4. Set the Grafana dashboard default time range to the test window so it opens on the interesting data.

Fallback if seeding misbehaves: serve the screen recording + panel screenshots on the landing page. Either way the evidence is live.

## CI/CD — three workflows

**`validate.yml`** — on pull_request:
```yaml
on: [pull_request]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker compose -f deploy/docker-compose.yml config -q
      - run: docker run --rm -v "$PWD/deploy:/d" caddy:2 caddy validate --config /d/Caddyfile --adapter caddyfile
      - run: jq -e . deploy/grafana/dashboards/*.json > /dev/null
```

**`deploy.yml`** — on push to main:
```yaml
on:
  push: { branches: [main] }
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: rsync deploy/ to droplet
        uses: burnett01/rsync-deployments@7.0.1
        with:
          switches: -avzr --delete
          path: deploy/
          remote_path: /home/deploy/app/
          remote_host: ${{ secrets.DO_HOST }}
          remote_user: ${{ secrets.DO_USER }}
          remote_key: ${{ secrets.DO_SSH_KEY }}
      - name: restart stack
        uses: appleboy/ssh-action@v1.0.3
        with:
          host: ${{ secrets.DO_HOST }}
          username: ${{ secrets.DO_USER }}
          key: ${{ secrets.DO_SSH_KEY }}
          envs: BASICAUTH_HASH,GF_ADMIN_PW
          script: |
            cd /home/deploy/app
            BASICAUTH_HASH='${{ secrets.BASICAUTH_HASH }}' \
            GF_ADMIN_PW='${{ secrets.GF_ADMIN_PASSWORD }}' \
            docker compose up -d --remove-orphans
      - name: healthcheck
        run: sleep 15 && curl -fsSL -o /dev/null https://llm-demo.yourdomain.com/grafana/api/health
```

**`uptime.yml`** — the "maintain" half, on a schedule:
```yaml
on:
  schedule: [{ cron: "0 */6 * * *" }]
jobs:
  ping:
    runs-on: ubuntu-latest
    steps:
      - run: curl -fsSL -o /dev/null https://llm-demo.yourdomain.com/grafana/api/health
      # failure surfaces in the Actions tab; add a Slack/email step if you want push alerts
```

## GitHub secrets

| Secret | Purpose |
|---|---|
| `DO_HOST` | droplet IP |
| `DO_USER` | `deploy` |
| `DO_SSH_KEY` | deploy private key |
| `BASICAUTH_HASH` | bcrypt hash from `caddy hash-password` |
| `GF_ADMIN_PASSWORD` | your Grafana edit login |

## Maintenance runbook (short)
- **Update images:** bump tags in compose, open PR → validate → merge → auto-deploy.
- **Down?** `uptime.yml` fails. SSH in, `docker compose ps`, `docker compose logs caddy grafana`. Most common: cert issuance (DNS/firewall 80,443) or a bad config that `validate` should have caught.
- **Rotate the shared password:** regenerate hash, update `BASICAUTH_HASH` secret, re-run deploy.
- **Cost:** droplet ~$6–12/mo. Stop it when the job hunt ends. RunPod GPU only billed during the one capture session (~$3).

## Firewall
DO Cloud Firewall: inbound 22 (your IP only ideally), 80, 443. Nothing else. Grafana/Prometheus are never exposed directly — only through Caddy.
