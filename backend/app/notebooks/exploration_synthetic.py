"""
Étape 10E — Exploration des 8 000 dossiers synthétiques.

Usage :
    docker exec -it pfe-oumaima_beldi-backend-1 bash
    PYTHONPATH=/app python app/notebooks/exploration_synthetic.py
"""
import json
import sys
from collections import Counter

import numpy as np
import pandas as pd

from app.core.database import SessionLocal
from app.models.client_file import ClientFile, ClientFileSource, ClientFileLabel

# ============================================================
# CHARGEMENT DES DONNÉES
# ============================================================
print("=" * 65)
print("EXPLORATION — 8 000 dossiers synthétiques")
print("=" * 65)

db = SessionLocal()
rows = db.query(ClientFile).filter(
    ClientFile.source == ClientFileSource.SYNTHETIC
).all()
db.close()

print(f"\n✅ {len(rows)} dossiers chargés depuis la BDD\n")

# Construire le DataFrame
records = []
for r in rows:
    d = dict(r.data)
    d["label"]       = r.label.value if hasattr(r.label, "value") else str(r.label)
    d["label_motif"] = r.label_motif
    records.append(d)

df = pd.DataFrame(records)
print(f"✅ DataFrame : {df.shape[0]} lignes × {df.shape[1]} colonnes\n")


# ============================================================
# 1. DISTRIBUTION DES LABELS
# ============================================================
print("=" * 65)
print("1. DISTRIBUTION DES LABELS")
print("=" * 65)

label_counts = df["label"].value_counts()
total = len(df)
for label, count in label_counts.items():
    bar = "█" * int(count / total * 40)
    print(f"  {label:10} : {count:5d} ({count/total*100:.1f}%)  {bar}")

print()


# ============================================================
# 2. TOP MOTIFS DE REJET
# ============================================================
print("=" * 65)
print("2. TOP MOTIFS DE REJET (REJECTED)")
print("=" * 65)

rejected = df[df["label"].str.contains("REJECTED", na=False)]
motifs   = Counter(rejected["label_motif"].tolist())
for motif, count in motifs.most_common(10):
    print(f"  {count:4d}  {motif}")
print()


# ============================================================
# 3. TOP MOTIFS PENDING
# ============================================================
print("=" * 65)
print("3. TOP MOTIFS PENDING")
print("=" * 65)

pending = df[df["label"].str.contains("PENDING", na=False)]
motifs_p = Counter(pending["label_motif"].tolist())
for motif, count in motifs_p.most_common(10):
    print(f"  {count:4d}  {motif}")
print()


# ============================================================
# 4. DISTRIBUTION DES SEGMENTS
# ============================================================
print("=" * 65)
print("4. DISTRIBUTION DES SEGMENTS CLIENTS")
print("=" * 65)

seg_counts = df["segment"].value_counts()
for seg, count in seg_counts.items():
    bar = "█" * int(count / total * 40)
    print(f"  {seg:22} : {count:5d} ({count/total*100:.1f}%)  {bar}")
print()


# ============================================================
# 5. STATISTIQUES FINANCIÈRES CLÉS
# ============================================================
print("=" * 65)
print("5. STATISTIQUES FINANCIÈRES CLÉS")
print("=" * 65)

cols = ["monthly_salary", "total_household_salary", "taeap", "teav",
        "rav_per_person", "total_outstanding_capital", "monthly_net_gain"]

for col in cols:
    if col in df.columns:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        print(f"\n  {col}")
        print(f"    Moyenne  : {series.mean():>10.1f}")
        print(f"    Médiane  : {series.median():>10.1f}")
        print(f"    Min      : {series.min():>10.1f}")
        print(f"    Max      : {series.max():>10.1f}")
        print(f"    Std      : {series.std():>10.1f}")
print()


# ============================================================
# 6. TAEAP PAR LABEL
# ============================================================
print("=" * 65)
print("6. TAEAP MOYEN PAR LABEL")
print("=" * 65)

df["taeap_num"] = pd.to_numeric(df["taeap"], errors="coerce")
for label in ["ACCEPTED", "PENDING", "REJECTED"]:
    subset = df[df["label"].str.contains(label, na=False)]["taeap_num"]
    if len(subset) > 0:
        print(f"  {label:10} : moy={subset.mean():.1f}%  "
              f"med={subset.median():.1f}%  "
              f"min={subset.min():.1f}%  "
              f"max={subset.max():.1f}%")
print()


# ============================================================
# 7. RAV PAR LABEL
# ============================================================
print("=" * 65)
print("7. RAV/PERSONNE MOYEN PAR LABEL")
print("=" * 65)

df["rav_num"] = pd.to_numeric(df["rav_per_person"], errors="coerce")
for label in ["ACCEPTED", "PENDING", "REJECTED"]:
    subset = df[df["label"].str.contains(label, na=False)]["rav_num"]
    if len(subset) > 0:
        print(f"  {label:10} : moy={subset.mean():.0f}€  "
              f"med={subset.median():.0f}€  "
              f"min={subset.min():.0f}€  "
              f"max={subset.max():.0f}€")
print()


# ============================================================
# 8. CO-EMPRUNTEUR
# ============================================================
print("=" * 65)
print("8. CO-EMPRUNTEUR")
print("=" * 65)

cob_total = df["has_coborrower"].sum()
print(f"  Avec co-emprunteur    : {cob_total:5d} ({cob_total/total*100:.1f}%)")
print(f"  Sans co-emprunteur    : {total-cob_total:5d} ({(total-cob_total)/total*100:.1f}%)")

# Taux d'acceptation avec/sans co-emprunteur
with_cob    = df[df["has_coborrower"] == True]
without_cob = df[df["has_coborrower"] == False]

acc_with    = with_cob["label"].str.contains("ACCEPTED", na=False).sum()
acc_without = without_cob["label"].str.contains("ACCEPTED", na=False).sum()

if len(with_cob) > 0:
    print(f"\n  Taux ACCEPTED avec co-emprunteur    : "
          f"{acc_with/len(with_cob)*100:.1f}%")
if len(without_cob) > 0:
    print(f"  Taux ACCEPTED sans co-emprunteur    : "
          f"{acc_without/len(without_cob)*100:.1f}%")
print()


# ============================================================
# 9. DISTRIBUTION DES CONTRATS
# ============================================================
print("=" * 65)
print("9. DISTRIBUTION DES CONTRATS DE TRAVAIL")
print("=" * 65)

contracts = df["employment_contract"].value_counts()
for contract, count in contracts.items():
    bar = "█" * int(count / total * 40)
    print(f"  {contract:15} : {count:5d} ({count/total*100:.1f}%)  {bar}")
print()


# ============================================================
# 10. DISTRIBUTION DU LOGEMENT
# ============================================================
print("=" * 65)
print("10. DISTRIBUTION DU STATUT LOGEMENT")
print("=" * 65)

housing = df["housing_status"].value_counts()
for status, count in housing.items():
    bar = "█" * int(count / total * 40)
    print(f"  {status:10} : {count:5d} ({count/total*100:.1f}%)  {bar}")
print()


# ============================================================
# 11. BANQUES PRINCIPALES
# ============================================================
print("=" * 65)
print("11. TOP 10 BANQUES PRINCIPALES")
print("=" * 65)

banks = df["main_bank"].value_counts().head(10)
for bank, count in banks.items():
    print(f"  {bank:25} : {count:4d} ({count/total*100:.1f}%)")
print()


# ============================================================
# 12. QUALITÉ DES DONNÉES
# ============================================================
print("=" * 65)
print("12. QUALITÉ DES DONNÉES")
print("=" * 65)

key_cols = ["age", "monthly_salary", "taeap", "rav_per_person",
            "total_outstanding_capital", "has_coborrower",
            "current_credits_count", "nb_bank_accounts"]

for col in key_cols:
    if col in df.columns:
        nulls = df[col].isnull().sum()
        print(f"  {col:35} : {nulls} valeurs nulles")
print()

print("=" * 65)
print("EXPLORATION TERMINÉE ✅")
print("=" * 65)