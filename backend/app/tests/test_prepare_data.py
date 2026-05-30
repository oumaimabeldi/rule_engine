"""
Étape 1A — Préparer les données pour XGBoost.
Extrait les 8000 dossiers de la BDD et les convertit en DataFrame.

Usage :
    PYTHONPATH=/app python app/tests/test_prepare_data.py
"""
import pandas as pd
from app.core.database import SessionLocal
from app.models.client_file import ClientFile, ClientFileSource

db = SessionLocal()
rows = db.query(ClientFile).filter(
    ClientFile.source == ClientFileSource.SYNTHETIC
).all()
db.close()

print(f"Dossiers chargés : {len(rows)}")

# Construire DataFrame
records = []
for r in rows:
    d = dict(r.data)
    # Label : 0=REJECTED, 1=PENDING, 2=ACCEPTED
    label_map = {"ACCEPTED": 2, "PENDING": 1, "REJECTED": 0}
    label_str = r.label.value if hasattr(r.label, "value") else str(r.label)
    label_str = label_str.replace("ClientFileLabel.", "")
    d["label"] = label_map.get(label_str, 0)
    d["label_str"] = label_str
    records.append(d)

df = pd.DataFrame(records)
print(f"Shape DataFrame : {df.shape}")
print(f"\nDistribution labels :")
print(df["label_str"].value_counts())
print(f"\nColonnes numériques disponibles :")
num_cols = df.select_dtypes(include=["float64", "int64"]).columns.tolist()
print(f"  {len(num_cols)} colonnes numériques")
print(f"  Exemples : {num_cols[:10]}")