# ✦ Cosmic Second Brain OS

![Build, Lint, Test & Publish](https://github.com/Pathak195195/cosmic-second-brain/actions/workflows/build.yml/badge.svg)
![DevSecOps Security](https://github.com/Pathak195195/cosmic-second-brain/actions/workflows/security.yml/badge.svg)

A sovereign, spatial, AI-native **Visual Second Brain & Full-Stack Operations Universe** built with **FastAPI**, **Three.js (WebGL)**, **GraphRAG**, **Unix-style `chown`/`chmod` Sovereignty**, **Docker**, **PostgreSQL (`pgvector`)**, **Redis**, **Kubernetes**, and **Terraform**.

---

## Core Architecture

* **3D Interactive Cosmic Hierarchy:** `Universe → Galaxies → Solar Systems → Worlds → Moons` rendered in interactive 3D WebGL with semantic zoom and typed relationship beams.
* **`chown` & `chmod` Sovereignty Engine:** Granular ownership & access control (`700` Private, `750` Group/Team, `755` Shared, `777` Open) enforced at the API & graph query layer.
* **Multi-Layer Classifications:** Combines **PARA** (`project`, `area`, `resource`, `archive`), **Entity Schemas** (`concept`, `architecture`, `code_module`, `experiment`, `dataset`, `runbook`), and **Typed Graph Edges** (`orbits`, `supports`, `depends_on`, `derived_from`, `contradicts`).
* **Complete Knowledge & SDLC Cycle:** End-to-end state board (`capture → distill → connect → develop → deployed → archived`).
* **AI Interactive Copilot & Auto-Linker:** Built-in TF-IDF GraphRAG engine (works offline with zero API keys, and automatically upgrades to OpenAI when `OPENAI_API_KEY` is configured).
* **Mission Control (Backend Management Universe):** Live system health, DB telemetry, ownership/lifecycle breakdowns, real-time audit stream, and 1-click Sovereign JSON export.

---

## Quick Start

### 1. Run Locally (Python)
```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Open **`http://127.0.0.1:8000`** *(API Swagger Docs: `/docs`)*

### 2. Run with Docker (or Pull from GHCR)
```bash
# Build locally
docker build -t cosmic-second-brain .
docker run -p 8000:8000 cosmic-second-brain

# Or pull automated CI image
docker pull ghcr.io/pathak195195/cosmic-second-brain:latest
docker run -p 8000:8000 ghcr.io/pathak195195/cosmic-second-brain:latest
```

### 3. Full Production Stack (API + `pgvector` + Redis)
```bash
docker compose up -d --build
```

### 4. Kubernetes & Terraform Deployment
```bash
# Kubernetes manifests
kubectl apply -f k8s/deployment.yaml

# Or Terraform IaC
cd infra && terraform init && terraform apply
```

---

## Key API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/universe` | Fetch visible nodes & edges filtered by `X-User-Id` & `chmod` |
| `POST` | `/api/nodes` | Create Universe / Galaxy / System / World / Moon |
| `POST` | `/api/nodes/{id}/chown` | Transfer `owner_id`, `group_name`, and `chmod` |
| `POST` | `/api/nodes/{id}/lifecycle` | Transition node along the Complete Cycle |
| `POST` | `/api/ai/auto-classify` | AI classification + Galaxy placement + auto-linking |
| `POST` | `/api/ai/copilot` | GraphRAG query across accessible universe |
| `GET` | `/api/system/status` | Mission Control live health & breakdowns |
| `GET` | `/api/system/export` | Download Sovereign JSON backup |

---

## DevSecOps Pipelines
* **CI/CD (`build.yml`):** Pylint quality gate, Pytest RBAC/AI suite, live Docker `/api/system/status` health verification, and automated GHCR container publishing.
* **Security (`security.yml`):** CodeQL SAST (Python + JavaScript), Bandit security scan, and PR Dependency Review.