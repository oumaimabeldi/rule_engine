"""
Règles métier de catégorie SCORING.

Ces règles définissent les AXES DE NOTATION d'un dossier client.

Chaque règle évalue un critère (stabilité pro, endettement, comportement,
gain client, RAV, anomalies) et assigne une catégorie A/B/C/D.

Le score global est calculé par pondération de ces 6 axes (SCORE-07).
Les modèles ML (XGBoost, Sprint 1) apprendront la même chose mais
de manière statistique sur les vrais dossiers étiquetés.

⚠️ TODO : valider pondérations et seuils avec un conseiller métier le [DATE].
"""

SCORING_RULES = [
    # ============================================================
    # Axes de notation (6 axes)
    # ============================================================
    {
        "code": "SCORE-01",
        "name": "Axe Stabilité Professionnelle",
        "description": (
            "A: CDI > 2 ans / B: CDI 6-24 mois ou Fonctionnaire / "
            "C: CDD ou Indépendant 24+ mois / D: Indépendant < 24 mois ou autre"
        ),
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "score_axis": "professional_stability",
            "rules": [
                {
                    "category": "A",
                    "condition": {
                        "and": [
                            {"==": [{"var": "employment_contract"}, "CDI"]},
                            {">=": [{"var": "tenure_months"}, 24]}
                        ]
                    }
                },
                {
                    "category": "B",
                    "condition": {
                        "or": [
                            {"and": [
                                {"==": [{"var": "employment_contract"}, "CDI"]},
                                {">=": [{"var": "tenure_months"}, 6]},
                                {"<": [{"var": "tenure_months"}, 24]}
                            ]},
                            {"==": [{"var": "employment_contract"}, "FONCTIONNAIRE"]}
                        ]
                    }
                },
                {
                    "category": "C",
                    "condition": {
                        "or": [
                            {"==": [{"var": "employment_contract"}, "CDD"]},
                            {"and": [
                                {"==": [{"var": "employment_contract"}, "INDEPENDANT"]},
                                {">=": [{"var": "tenure_months"}, 24]}
                            ]}
                        ]
                    }
                },
                {"category": "D", "condition": {"always_apply": True}}
            ]
        },
        "priority": 800,
    },
    {
        "code": "SCORE-02",
        "name": "Axe Endettement (TAEAP)",
        "description": "A: <25% / B: 25-30% / C: 30-33% / D: 33-35% / Refus: >35%",
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "score_axis": "debt_ratio",
            "rules": [
                {"category": "A", "condition": {"<": [{"var": "taeap"}, 25]}},
                {"category": "B", "condition": {"<": [{"var": "taeap"}, 30]}},
                {"category": "C", "condition": {"<": [{"var": "taeap"}, 33]}},
                {"category": "D", "condition": {"<=": [{"var": "taeap"}, 35]}}
            ]
        },
        "priority": 810,
    },
    {
        "code": "SCORE-03",
        "name": "Axe Comportement Bancaire",
        "description": "A: 0 incident / B: 1 / C: 2 / D: 3+ sur 3 mois",
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "score_axis": "banking_behavior",
            "rules": [
                {"category": "A", "condition": {"==": [{"var": "nb_incidents_3m"}, 0]}},
                {"category": "B", "condition": {"==": [{"var": "nb_incidents_3m"}, 1]}},
                {"category": "C", "condition": {"==": [{"var": "nb_incidents_3m"}, 2]}},
                {"category": "D", "condition": {"always_apply": True}}
            ]
        },
        "priority": 820,
    },
    {
        "code": "SCORE-04",
        "name": "Axe Gain Client mensuel",
        "description": "A: >200€ / B: 100-200€ / C: 50-100€ / D: <50€",
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "score_axis": "client_gain",
            "rules": [
                {"category": "A", "condition": {">": [{"var": "monthly_net_gain"}, 200]}},
                {"category": "B", "condition": {">": [{"var": "monthly_net_gain"}, 100]}},
                {"category": "C", "condition": {">": [{"var": "monthly_net_gain"}, 50]}},
                {"category": "D", "condition": {"always_apply": True}}
            ]
        },
        "priority": 830,
    },
    {
        "code": "SCORE-05",
        "name": "Axe Reste À Vivre par personne",
        "description": "A: >2000€ / B: 1500-2000€ / C: 1000-1500€ / D: 700-1000€",
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "score_axis": "rav",
            "rules": [
                {"category": "A", "condition": {">": [{"var": "rav_per_person"}, 2000]}},
                {"category": "B", "condition": {">": [{"var": "rav_per_person"}, 1500]}},
                {"category": "C", "condition": {">": [{"var": "rav_per_person"}, 1000]}},
                {"category": "D", "condition": {">=": [{"var": "rav_per_person"}, 700]}}
            ]
        },
        "priority": 840,
    },
    {
        "code": "SCORE-06",
        "name": "Axe Anomalies RDC",
        "description": "A: 0 anomalie / B: 1-2 / C: 3-4 / D: 5+",
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "score_axis": "rdc_anomalies",
            "rules": [
                {"category": "A", "condition": {"==": [{"var": "anomaly_flags_count"}, 0]}},
                {"category": "B", "condition": {"<=": [{"var": "anomaly_flags_count"}, 2]}},
                {"category": "C", "condition": {"<=": [{"var": "anomaly_flags_count"}, 4]}},
                {"category": "D", "condition": {"always_apply": True}}
            ]
        },
        "priority": 850,
    },

    # ============================================================
    # Pondération globale (avec axe Anomalies inclus)
    # ============================================================
    {
        "code": "SCORE-07",
        "name": "Pondération Globale du Score",
        "description": (
            "Score final pondéré : Endettement 30% + Comportement 20% + RAV 20% "
            "+ Stabilité Pro 15% + Anomalies 10% + Gain 5%. "
            "Score 0-100 puis catégorie A/B/C/D."
        ),
        "category": "SCORING",
        "condition": {"always_apply": True},
        "action": {
            "calculate": "global_score",
            "weights": {
                "debt_ratio": 0.30,
                "banking_behavior": 0.20,
                "rav": 0.20,
                "professional_stability": 0.15,
                "rdc_anomalies": 0.10,
                "client_gain": 0.05
            },
            "thresholds": {
                "A": 80,
                "B": 60,
                "C": 40,
                "D": 0
            }
        },
        "priority": 900,
    },
]