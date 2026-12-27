# ✦ Cosmic Second Brain OS

Interactive 3D Visual Second Brain with **Universe → Galaxies → Solar Systems → Worlds → Moons**, Unix-inspired **`chown` / `chmod` Sovereignty**, **Complete Knowledge & SDLC Lifecycle**, **AI GraphRAG Copilot**, and **Mission Control Backend**.

![Build & Verify](https://github.com/<YOUR_USERNAME>/cosmic-second-brain/actions/workflows/build.yml/badge.svg)

## Quick Run (Docker or Local)

```bash
# Option 1: Docker
docker build -t cosmic-second-brain .
docker run -p 8000:8000 cosmic-second-brain

# Option 2: Python
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
