# Azure Container Apps deployment preparation

This project is prepared for Azure Container Apps Consumption and Azure Static Web Apps. No Azure resources are created by this repository.

## Prerequisites

Install Azure CLI, Docker, GitHub CLI (optional), and Ollama locally. Sign in with `az login`. Replace every `<placeholder>` below.

## Cost-aware architecture

- Static Web Apps Free hosts `frontend/dist`.
- FastAPI uses one public Consumption Container App, `min-replicas 0`, `max-replicas 1`, HTTP scaling.
- Ollama uses a separate **internal-only** Consumption Container App on port `11434`, `min-replicas 0`, `max-replicas 1`.
- Both apps share one Container Apps environment. Ollama is never public.

Zero replicas stop compute billing, but registry storage, Log Analytics ingestion/retention, storage, networking, and any exceeded Container Apps free grant can still cost money. Check current Azure pricing/free grants before deployment.

## Build and registry

```powershell
az group create -n <resource-group> -l <region>
az acr create -g <resource-group> -n <registry> --sku Basic
az acr build -r <registry> -t ecommerce-api:latest .
az containerapp env create -g <resource-group> -n <environment> -l <region>
```

The Docker image embeds `all-MiniLM-L6-v2`; it includes the two required raw CSV files. Embeddings are generated into `/app/runtime-cache` on first replica start. For persistent embeddings, mount Azure Files only after assessing its separate storage/transaction cost.

## Ollama

Deploy `ollama/ollama` with internal ingress, target port `11434`, scale `0..1`, and HTTP scaling. Pull `qwen3:1.7b` into a persistent Azure Files mount at `/root/.ollama`; without a mount it downloads on each cold start. Azure Files is not free by default. Verify the deployed revision can call its internal FQDN before using it as `OLLAMA_URL`.

Internal HTTP scale-from-zero behavior must be validated in your subscription/region: issue a request from FastAPI after Ollama reaches zero and observe revision activation. If it does not wake reliably, the cheapest reliable alternative is accepting summary cold starts only after manually warming the private endpoint; do **not** keep a replica permanently running if cost is the priority. Product and order retrieval remain usable while Ollama is unavailable.

```powershell
az containerapp create -g <resource-group> -n <ollama-app> --environment <environment> --image ollama/ollama --target-port 11434 --ingress internal --min-replicas 0 --max-replicas 1 --scale-rule-name http --scale-rule-type http --scale-rule-http-concurrency 1
# Use a temporary revision/job or an approved internal invocation to run: ollama pull qwen3:1.7b
```

## FastAPI

Set secrets with `az containerapp secret set` (never environment files): `session-secret`, optionally `order-access-token`. Set env vars: `SESSION_SECRET=secretref:session-secret`, `DEBUG=false`, `CORS_ORIGINS=https://<static-app>.azurestaticapps.net`, `OLLAMA_URL=http://<internal-ollama-fqdn>:11434`, `OLLAMA_MODEL=qwen3:1.7b`, `OLLAMA_TIMEOUT_SECONDS=60`. Configure external HTTPS ingress on port 8000, HTTP scaling `0..1`, and probes: liveness `/health/live`, readiness `/health/ready`. Do not probe Ollama from backend readiness.

```powershell
az containerapp create -g <resource-group> -n <api-app> --environment <environment> --image <registry>.azurecr.io/ecommerce-api:latest --target-port 8000 --ingress external --min-replicas 0 --max-replicas 1 --registry-server <registry>.azurecr.io --secrets session-secret=<strong-random-secret> --env-vars DEBUG=false CORS_ORIGINS=https://<static-app>.azurestaticapps.net OLLAMA_URL=http://<internal-ollama-fqdn>:11434 OLLAMA_MODEL=qwen3:1.7b OLLAMA_TIMEOUT_SECONDS=60 SESSION_SECRET=secretref:session-secret
```

## Static Web Apps

Connect the GitHub repository in Azure Portal or GitHub Actions. Set app location `frontend`, API location blank, output location `dist`. At build time set `VITE_API_URL=https://<backend-fqdn>`; never put secrets in `VITE_*`. The committed `staticwebapp.config.json` provides SPA fallback.

## Test and cleanup

Test `/health/live`, `/health/ready`, login, product search, orders, priority filter, and optional summary. Confirm browser cookies are Secure/SameSite=None and CORS uses only the exact static-app origin. Set Cost Management budget alerts, inspect replica counts/logging charges, then delete the resource group with `az group delete -n <resource-group> --yes` when finished.

## Security limitation

Customer ID login is only a demo identity mechanism, not production-grade authentication. It must not protect real customer data without real identity verification and authorization.
