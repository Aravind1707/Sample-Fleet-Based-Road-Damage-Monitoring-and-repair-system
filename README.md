# Fleet-Based Road Damage Monitoring and Repair System

Production-minded full-stack prototype for detecting, prioritizing, and tracking road damage from fleet vehicle telemetry.

## Highlights

- FastAPI backend with authentication, complaint workflows, audit log, PDF export, and route history.
- React + Vite dashboard with map, complaint management, predictions, upload simulation, and audit views.
- Docker Compose stack with PostGIS, backend, frontend, and Nginx reverse proxy.
- Local-first backend defaults for running without Docker on most laptops.
- Optional AI dependencies for YOLO and Torch-based prediction, separated from core requirements.

## Project Structure

- Main app: ai-road-system
- Backend API: ai-road-system/backend
- Frontend app: ai-road-system/frontend
- Deployment manifests: ai-road-system/k8s
- IoT scripts: ai-road-system/iot_module

## Quick Start (Recommended: Docker)

Prerequisites:

- Docker Desktop or Docker Engine + Compose plugin

Run:

1. Open terminal in ai-road-system
2. Start stack:
	docker compose up --build
3. Open app at:
	http://localhost
4. Backend API docs:
	http://localhost:8000/docs

## Quick Start (No Docker, Any PC/Laptop)

Prerequisites:

- Python 3.10+
- Node.js 18+

### 1. Backend

1. Go to ai-road-system
2. Create virtual environment and install:
	python -m venv .venv
	source .venv/bin/activate   (Linux/macOS)
	.venv\\Scripts\\activate      (Windows PowerShell)
	pip install -r requirements.txt
3. Create env file:
	copy .env.example .env
4. Start backend:
	uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

Default local database is SQLite, so PostgreSQL is not required for local development.

### 2. Frontend

1. Open a second terminal in ai-road-system/frontend
2. Install and run:
	npm install
	npm run dev
3. Open:
	http://localhost:5173

Frontend defaults to Vite proxy /api in development. You can override with VITE_API_URL when needed.

## Optional AI Setup

For real YOLO/LSTM inference and training support:

1. Install optional dependencies:
	pip install -r requirements-ai.txt
2. Set model path in .env:
	YOLO_MODEL_PATH=yolov8n.pt

If AI dependencies are not installed, the app still runs with safe fallback prediction/detection behavior.

## Configuration

Use ai-road-system/.env.example as the source of truth for environment variables.

Key variables:

- DATABASE_URL
- CORS_ORIGINS
- JWT_SECRET_KEY
- SMTP_* and ALERT_EMAIL (optional)
- GOV_API_URL (optional)

## Testing

Backend tests:

- cd ai-road-system/backend
- pytest -q

Frontend build check:

- cd ai-road-system/frontend
- npm run build

## Deployment Notes

- Docker setup is available via ai-road-system/docker-compose.yml
- Kubernetes manifests are in ai-road-system/k8s
- Nginx reverse proxy config is in ai-road-system/nginx/nginx.conf

## Security Notes

- Change JWT_SECRET_KEY for non-dev environments.
- Restrict CORS_ORIGINS to known frontend origins in production.
- Configure SMTP and external APIs using environment variables, not hardcoded values.