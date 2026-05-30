# Système Intelligent de Gestion des Règles

## Vision
Ce projet vise à créer un moteur backend sophistiqué permettant la définition, l'exécution et la maintenance de règles métier dynamiques. Il allie la rigueur d'un moteur de règles déterministe à la puissance de l'IA pour l'assistance à la création et l'optimisation.

## Architecture Technique
*   **Backend** : Python 3.11 + FastAPI + PostgreSQL
*   **Frontend** : React + TailwindCSS
*   **IA** : OpenAI API + LangChain
*   **Moteur de Règles** : Json-Logic

## Installation

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## Quick start (Docker)
Pour lancer l'application complète (backend, DB, frontend) via Docker Compose:

```bash
docker compose up --build

# backend: http://localhost:8000
# frontend: http://localhost:5173
# adminer (db GUI): http://localhost:8090
```

## Initialiser l'admin initial
Le projet fournit un script pour créer le premier compte administrateur : `backend/scripts/create_admin.py`.

- Exécution (dans l'environnement Docker) :
```powershell
docker compose exec backend python scripts/create_admin.py
```
- Comportement :
	- Si `ADMIN_PASSWORD` n'est pas défini dans l'environnement, le script génère un mot de passe temporaire fort et l'affiche UNE seule fois dans le terminal.

docker compose exec backend python scripts/create_admin.py
```



