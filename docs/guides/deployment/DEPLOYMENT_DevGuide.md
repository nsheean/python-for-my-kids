````markdown
# BIMv3 Developer Deployment Guide – v1.3.6

**Scope:** Local development workflow for BIMv3 using Docker, DevContainers, and VS Code Remote Containers.  
**Audience:** Developers and contributors working on BIMv3 services, APIs, and models.  
**Status:** Authoritative for v1.3.6. Superseded steps will be logged in `CHANGELOG.md`.

---

## Overview

This guide describes the local development setup for the **BIMv3 Adaptive AI Framework**.  
It covers environment configuration, container orchestration, and workflows for running and debugging BIMv3 modules.

Goals:
- Fast, reproducible local builds
- Containerized service execution (API, JupyterLab, TensorBoard)
- Safe environment separation for experimentation
- Developer integration with VS Code DevContainers

---

## Prerequisites

Install the following:

- [Docker](https://docs.docker.com/) v24+
- [Docker Compose](https://docs.docker.com/compose/) v2.18+
- [Python](https://www.python.org/) 3.11+
- [Node.js](https://nodejs.org/) (frontend)
- [Visual Studio Code](https://code.visualstudio.com/) with **Remote - Containers** extension

---

## Step 1: Clone the Repository

```bash
git clone https://github.com/username/BIMv3.git
cd BIMv3
````

---

## Step 2: Configure Environment Variables

```bash
cd config
cp .env.example .env.dev
```

Edit `.env.dev` to set local ports and environment:

```env
PYTHON_ENV=development
API_PORT=8501
JUPYTER_PORT=8888
TENSORBOARD_PORT=6006
```

---

## Step 3: Build and Run Containers

```bash
cd docker
docker-compose up --build
```

Stop all services and remove volumes:

```bash
docker-compose down --volumes --remove-orphans
```

---

## Step 4: Open in VS Code DevContainer

1. Open project root in **VS Code**
2. Press `Ctrl+Shift+P` → `Remote-Containers: Reopen in Container`
3. VS Code rebuilds and attaches to the DevContainer

---

## Step 5: Run Core Services

From inside the container (`bimv3_app`):

* **API Server**

  ```bash
  python scripts/api/serve_model.py
  ```

* **JupyterLab**

  ```bash
  jupyter lab --ip 0.0.0.0 --port 8888 --allow-root
  ```

* **TensorBoard**

  ```bash
  tensorboard --logdir=logs --port 6006
  ```

From host:

```bash
docker exec -it bimv3_app bash
```

---

## Step 6: Post-Deployment Checks

* **Security cleanup**

  ```bash
  python scripts/security/clean_sensitive_artifacts.py
  ```

* **Log monitoring**

  ```bash
  tail -f logs/security.log
  ```

* **Active containers**

  ```bash
  docker ps
  ```

---

## Notes

* Always verify `config/.env.dev` matches your intended environment.
* Use `docker-compose logs -f` for live container logs.
* Frontend services are in `/app` and can be enabled as needed.
* API schemas: validated against `config/state_vector_input_schema.json` and SHACL where applicable.

---

**End of `DEVELOPMENT_DevGuide.md`**

```
```
