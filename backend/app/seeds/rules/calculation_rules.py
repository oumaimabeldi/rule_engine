"""
Règles métier de catégorie CALCULATION.

Format JSON Logic standard :
- condition : True → on applique toujours
- action    : {"set": {"nom_champ": <expression JSON Logic>}}

Utilisation de {"var": ["champ", 0]} pour les champs optionnels
qui peuvent être NULL (rent_if_tenant si propriétaire, etc.)
"""

CALCULATION_RULES = [
    # ============================================================
    # 1) Montant Total Racheté
    # ============================================================
    {
        "code": "CALC-10",
        "name": "Montant Total Racheté",
        "description": "Total racheté = CRD + trésorerie + frais garantie + IRA",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "total_amount_to_buyback": {
                    "+": [
                        {"var": ["total_outstanding_capital", 0]},
                        {"var": ["cash_request", 0]},
                        {"var": ["warranty_fees", 0]},
                        {"var": ["ira_fees", 0]}
                    ]
                }
            }
        },
        "priority": 600,
    },

    # ============================================================
    # 2) Mensualité rachat HORS assurance
    # ============================================================
    {
        "code": "CALC-03",
        "name": "Mensualité rachat HORS assurance",
        "description": "Approximation : capital × (taux_mensuel + 1/durée)",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "consolidation_payment_excl_insurance": {
                    "*": [
                        {"var": ["total_amount_to_buyback", 0]},
                        {
                            "+": [
                                {"/": [{"var": ["annual_rate", 0.03]}, 12]},
                                {"/": [1, {"var": ["loan_duration_months", 84]}]}
                            ]
                        }
                    ]
                }
            }
        },
        "priority": 580,
    },

    # ============================================================
    # 3) Prime assurance mensuelle
    # ============================================================
    {
        "code": "CALC-04",
        "name": "Prime assurance emprunteur mensuelle",
        "description": "Prime = capital × 0.30% / 12",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "monthly_insurance_premium": {
                    "/": [
                        {"*": [{"var": ["total_amount_to_buyback", 0]}, 0.0030]},
                        12
                    ]
                }
            }
        },
        "priority": 560,
    },

    # ============================================================
    # 4) Mensualité TTC (HT + assurance)
    # ============================================================
    {
        "code": "CALC-05",
        "name": "Mensualité rachat AVEC assurance (TTC)",
        "description": "Mensualité totale = mensualité HT + prime assurance",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "consolidation_payment_with_insurance": {
                    "+": [
                        {"var": ["consolidation_payment_excl_insurance", 0]},
                        {"var": ["monthly_insurance_premium", 0]}
                    ]
                }
            }
        },
        "priority": 540,
    },

    # ============================================================
    # 5) TEAV — Taux d'Endettement AVANT rachat
    # ============================================================
    {
        "code": "CALC-01",
        "name": "TEAV — Taux d'Endettement Avant rachat",
        "description": "TEAV = (mensualités + pensions + loyer) / revenus × 100",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "teav": {
                    "*": [
                        {
                            "/": [
                                {
                                    "+": [
                                        {"var": ["sum_current_payments_with_insurance", 0]},
                                        {"var": ["alimony_paid", 0]},
                                        {"var": ["rent_if_tenant", 0]}
                                    ]
                                },
                                {"var": ["monthly_salary", 1]}
                            ]
                        },
                        100
                    ]
                }
            }
        },
        "priority": 520,
    },

    # ============================================================
    # 6) TAEAP — Taux d'Endettement APRÈS rachat
    # ============================================================
    {
        "code": "CALC-02",
        "name": "TAEAP — Taux d'Endettement Après rachat",
        "description": "TAEAP = (mensualité rachat TTC + pensions + loyer) / revenus × 100",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "taeap": {
                    "*": [
                        {
                            "/": [
                                {
                                    "+": [
                                        {"var": ["consolidation_payment_with_insurance", 0]},
                                        {"var": ["alimony_paid", 0]},
                                        {"var": ["rent_if_tenant", 0]}
                                    ]
                                },
                                {"var": ["monthly_salary", 1]}
                            ]
                        },
                        100
                    ]
                }
            }
        },
        "priority": 500,
    },

    # ============================================================
    # 7) RAV — Reste À Vivre du foyer
    # ============================================================
    {
        "code": "CALC-06",
        "name": "RAV — Reste À Vivre du foyer",
        "description": "RAV = revenus − mensualité − pensions − loyer − charges courantes",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "rav": {
                    "-": [
                        {"var": ["monthly_salary", 0]},
                        {
                            "+": [
                                {"var": ["consolidation_payment_with_insurance", 0]},
                                {"var": ["alimony_paid", 0]},
                                {"var": ["rent_if_tenant", 0]},
                                {"var": ["household_expenses", 0]}
                            ]
                        }
                    ]
                }
            }
        },
        "priority": 480,
    },

    # ============================================================
    # 8) RAV par personne
    # ============================================================
    {
        "code": "CALC-07",
        "name": "RAV par personne du foyer",
        "description": "RAV par personne = RAV / taille foyer",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "rav_per_person": {
                    "/": [
                        {"var": ["rav", 0]},
                        {"var": ["household_size", 1]}
                    ]
                }
            }
        },
        "priority": 460,
    },

    # ============================================================
    # 9) Gain Brut mensuel
    # ============================================================
    {
        "code": "CALC-08",
        "name": "Gain Brut mensuel",
        "description": "Gain mensuel = mensualités actuelles TTC − mensualité rachat TTC",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "monthly_net_gain": {
                    "-": [
                        {"var": ["sum_current_payments_with_insurance", 0]},
                        {"var": ["consolidation_payment_with_insurance", 0]}
                    ]
                }
            }
        },
        "priority": 440,
    },

    # ============================================================
    # 10) Gain Annuel
    # ============================================================
    {
        "code": "CALC-09",
        "name": "Gain Annuel",
        "description": "Gain Annuel = Gain mensuel × 12",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "annual_net_gain": {
                    "*": [
                        {"var": ["monthly_net_gain", 0]},
                        12
                    ]
                }
            }
        },
        "priority": 420,
    },

    # ============================================================
    # 11) Coût Total du Crédit Rachat
    # ============================================================
    {
        "code": "CALC-11",
        "name": "Coût Total du Crédit Rachat",
        "description": "Coût Total = (mensualité TTC × durée) − montant emprunté",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "total_loan_cost": {
                    "-": [
                        {
                            "*": [
                                {"var": ["consolidation_payment_with_insurance", 0]},
                                {"var": ["loan_duration_months", 0]}
                            ]
                        },
                        {"var": ["total_amount_to_buyback", 0]}
                    ]
                }
            }
        },
        "priority": 400,
    },

    # ============================================================
    # 12) Âge à la fin du prêt
    # ============================================================
    {
        "code": "CALC-12",
        "name": "Âge à la fin du prêt",
        "description": "Âge en fin de prêt = âge actuel + durée_mois / 12",
        "category": "CALCULATION",
        "condition": True,
        "action": {
            "set": {
                "age_at_end_of_loan": {
                    "+": [
                        {"var": ["age", 30]},
                        {"/": [{"var": ["loan_duration_months", 0]}, 12]}
                    ]
                }
            }
        },
        "priority": 380,
    },
]