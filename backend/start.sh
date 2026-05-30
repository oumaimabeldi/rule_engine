#!/bin/bash
set -e

echo "🚀 Stating application..."

# Attende que la base de données soit prête
echo "⏳ Waiting fo database..."
sleep 3

# Exécute les migrations Alembic
echo "📊 Running database migations..."
alembic upgade head

# Démarer l'application
echo "✅ Stating FastAPI server..."
exec uvicon app.main:app --host 0.0.0.0 --port 8000 --reload
