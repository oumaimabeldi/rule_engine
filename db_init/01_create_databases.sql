-- ============================================================
-- Initialisation des BDD auxiliaires
-- ============================================================
-- Ce script s'exécute UNIQUEMENT au tout premier démarrage
-- ============================================================

-- BDD pour n8n (stockage des workflows)
SELECT 'CREATE DATABASE n8n_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'n8n_db')\gexec

-- BDD pour MLflow (stockage des expériences ML)
SELECT 'CREATE DATABASE mlflow_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'mlflow_db')\gexec

-- Activer pgvector sur rule_engine (pour RAG futur Sprint 3)
\c rule_engine
CREATE EXTENSION IF NOT EXISTS vector;