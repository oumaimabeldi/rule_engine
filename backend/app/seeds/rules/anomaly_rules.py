"""
Règles métier de catégorie ANOMALY.

Ces règles détectent des comportements ou incohérences à signaler
au conseiller. Elles ne rejettent pas le dossier, mais créent un
flag dans la table anomaly_flags avec :
- type (RDC, CROSS_CHECK, BEHAVIORAL, FINANCIAL)
- severity (LOW, MEDIUM, HIGH, CRITICAL)
- description

Le ML (Isolation Forest, Sprint 2) ajoutera des anomalies non-supervisées
en complément.

⚠️ TODO : valider les sévérités avec un conseiller métier le [DATE].
"""

ANOMALY_RULES = [
    # ============================================================
    # Anomalies RDC (Relevés De Compte) — comportement bancaire
    # ============================================================
    {
        "code": "ANOM-RDC-01",
        "name": "Rejet de prélèvement ou chèque",
        "description": "Au moins 1 rejet de prélèvement/chèque détecté dans les 3 derniers mois.",
        "category": "ANOMALY",
        "condition": {">=": [{"var": "rdc_payment_rejections_3m"}, 1]},
        "action": {
            "anomaly_flag": {
                "type": "RDC",
                "severity": "HIGH",
                "description": "Rejet(s) de prélèvement ou chèque détecté(s) sur les 3 derniers mois"
            }
        },
        "priority": 600,
    },
    {
        "code": "ANOM-RDC-02",
        "name": "Crédit caché détecté dans RDC",
        "description": "Virements vers organismes de crédit conso (Cetelem, Carrefour, Cofidis, Sofinco...) non déclarés.",
        "category": "ANOMALY",
        "condition": {"==": [{"var": "rdc_undeclared_credit_payments"}, True]},
        "action": {
            "anomaly_flag": {
                "type": "RDC",
                "severity": "CRITICAL",
                "description": "Virements vers organismes de crédit non déclarés dans le dossier"
            }
        },
        "priority": 610,
    },
    {
        "code": "ANOM-RDC-03",
        "name": "Solde négatif prolongé",
        "description": "Solde négatif pendant plus de 5 jours dans un mois (au moins 1 fois sur 3 mois).",
        "category": "ANOMALY",
        "condition": {">": [{"var": "rdc_negative_balance_days_max"}, 5]},
        "action": {
            "anomaly_flag": {
                "type": "RDC",
                "severity": "MEDIUM",
                "description": "Solde négatif prolongé (> 5 jours) détecté"
            }
        },
        "priority": 620,
    },
    {
        "code": "ANOM-RDC-04",
        "name": "Écart loyer déclaré vs constaté",
        "description": "Écart > 15% entre loyer déclaré et virements de loyer constatés sur RDC.",
        "category": "ANOMALY",
        "condition": {">": [{"var": "rdc_rent_discrepancy_pct"}, 15]},
        "action": {
            "anomaly_flag": {
                "type": "RDC",
                "severity": "MEDIUM",
                "description": "Incohérence loyer déclaré vs virements RDC (> 15%)"
            }
        },
        "priority": 630,
    },
    {
        "code": "ANOM-RDC-05",
        "name": "Dépenses > Revenus sur 3 mois",
        "description": (
            "La somme des dépenses dépasse la somme des revenus sur les 3 derniers mois. "
            "Indicateur fort de tension de trésorerie."
        ),
        "category": "ANOMALY",
        "condition": {">": [{"var": "rdc_total_expenses_3m"}, {"var": "rdc_total_income_3m"}]},
        "action": {
            "anomaly_flag": {
                "type": "RDC",
                "severity": "CRITICAL",
                "description": "Dépenses > Revenus sur 3 mois — tension de trésorerie majeure"
            }
        },
        "priority": 640,
    },
    {
        "code": "ANOM-RDC-06",
        "name": "Dépôts cash récurrents",
        "description": "Dépôts en espèces > 500€/mois récurrents — possibles revenus non déclarés.",
        "category": "ANOMALY",
        "condition": {">": [{"var": "rdc_monthly_cash_deposits_avg"}, 500]},
        "action": {
            "anomaly_flag": {
                "type": "RDC",
                "severity": "MEDIUM",
                "description": "Dépôts cash récurrents > 500€/mois — possibles revenus non déclarés"
            }
        },
        "priority": 650,
    },
    {
        "code": "ANOM-RDC-07",
        "name": "Virements vers jeux d'argent",
        "description": "Virements vers Betclic, PMU, Winamax, FDJ, casinos détectés.",
        "category": "ANOMALY",
        "condition": {"==": [{"var": "rdc_gambling_detected"}, True]},
        "action": {
            "anomaly_flag": {
                "type": "BEHAVIORAL",
                "severity": "HIGH",
                "description": "Activité de jeux d'argent détectée — risque d'addiction financière"
            }
        },
        "priority": 660,
    },
    {
        "code": "ANOM-RDC-08",
        "name": "Avance sur salaire détectée",
        "description": "Avance sur salaire (Stairlin, Pay-day...) détectée — risque de cycle d'endettement.",
        "category": "ANOMALY",
        "condition": {"==": [{"var": "rdc_salary_advance_detected"}, True]},
        "action": {
            "anomaly_flag": {
                "type": "BEHAVIORAL",
                "severity": "HIGH",
                "description": "Avance sur salaire détectée — risque de surendettement masqué"
            }
        },
        "priority": 670,
    },
    {
        "code": "ANOM-RDC-09",
        "name": "Frais bancaires élevés récurrents",
        "description": "Frais bancaires > 50€/mois récurrents sur 3 mois — gestion bancaire défaillante.",
        "category": "ANOMALY",
        "condition": {">": [{"var": "rdc_monthly_bank_fees_avg"}, 50]},
        "action": {
            "anomaly_flag": {
                "type": "BEHAVIORAL",
                "severity": "LOW",
                "description": "Frais bancaires élevés récurrents (> 50€/mois)"
            }
        },
        "priority": 680,
    },
    {
        "code": "ANOM-RDC-10",
        "name": "Commissions d'intervention multiples",
        "description": "Plus de 3 commissions d'intervention/mois — découvert systématique.",
        "category": "ANOMALY",
        "condition": {">": [{"var": "rdc_intervention_fees_per_month"}, 3]},
        "action": {
            "anomaly_flag": {
                "type": "BEHAVIORAL",
                "severity": "MEDIUM",
                "description": "Plus de 3 commissions d'intervention/mois — découvert systématique"
            }
        },
        "priority": 690,
    },

    # ============================================================
    # Anomalies cross-check (incohérences entre champs)
    # ============================================================
    {
        "code": "ANOM-CROSS-01",
        "name": "Crédit en retard mais pas de fichage",
        "description": "Le client déclare des crédits en retard mais aucun fichage FCC/FICP — incohérence.",
        "category": "ANOMALY",
        "condition": {
            "and": [
                {">": [{"var": "nb_overdue_credits"}, 0]},
                {"==": [{"var": "banking_records"}, 0]}
            ]
        },
        "action": {
            "anomaly_flag": {
                "type": "CROSS_CHECK",
                "severity": "HIGH",
                "description": "Crédits en retard déclarés mais aucun fichage Banque de France"
            }
        },
        "priority": 700,
    },
    {
        "code": "ANOM-CROSS-02",
        "name": "Avance sur salaire et TAEAP > 30%",
        "description": "Avance sur salaire active ET TAEAP > 30% — surendettement masqué probable.",
        "category": "ANOMALY",
        "condition": {
            "and": [
                {"==": [{"var": "rdc_salary_advance_detected"}, True]},
                {">": [{"var": "taeap"}, 30]}
            ]
        },
        "action": {
            "anomaly_flag": {
                "type": "CROSS_CHECK",
                "severity": "CRITICAL",
                "description": "Avance sur salaire + TAEAP > 30% — surendettement probable"
            }
        },
        "priority": 710,
    },
    {
        "code": "ANOM-CROSS-03",
        "name": "Revenu élevé incohérent avec catégorie socio-pro",
        "description": (
            "Revenus déclarés ≥ 5000€/mois mais catégorie 'ouvrier' ou 'employé' — "
            "incohérence à vérifier."
        ),
        "category": "ANOMALY",
        "condition": {
            "and": [
                {">=": [{"var": "monthly_salary"}, 5000]},
                {"in": [{"var": "professional_category"}, ["OUVRIER", "EMPLOYE"]]}
            ]
        },
        "action": {
            "anomaly_flag": {
                "type": "CROSS_CHECK",
                "severity": "MEDIUM",
                "description": "Revenu élevé incohérent avec catégorie socio-professionnelle déclarée"
            }
        },
        "priority": 720,
    },
    {
        "code": "ANOM-CROSS-04",
        "name": "Crédit immo sans logement déclaré",
        "description": "Crédit immobilier déclaré mais ni loyer ni statut de propriétaire — incohérence statut logement.",
        "category": "ANOMALY",
        "condition": {
            "and": [
                {"==": [{"var": "has_mortgage_credit"}, True]},
                {"==": [{"var": "monthly_rent"}, 0]},
                {"!=": [{"var": "housing_status"}, "OWNER"]}
            ]
        },
        "action": {
            "anomaly_flag": {
                "type": "CROSS_CHECK",
                "severity": "HIGH",
                "description": "Crédit immobilier sans loyer ni statut de propriétaire"
            }
        },
        "priority": 730,
    },
]