"""
Règles métier de catégorie ELIGIBILITY.

Ces règles vérifient si le client est éligible au rachat de crédit
APRES avoir passé les contrôles VALIDATION.

Convention :
- condition retourne True  → la règle PASSE (dossier OK)
- condition retourne False → la règle ÉCHOUE (dossier rejeté)
"""

ELIGIBILITY_RULES = [
    # ============================================================
    # Statut professionnel & ancienneté
    # ============================================================
    {
        "code": "ELIG-01",
        "name": "Contrat de travail actif",
        "description": "Le contrat de travail doit être actif (CDI, CDD, Indépendant, Fonctionnaire, Retraité).",
        "category": "ELIGIBILITY",
        "condition": {
            "in": [
                {"var": "employment_contract"},
                ["CDI", "CDD", "INDEPENDANT", "FONCTIONNAIRE", "RETRAITE"]
            ]
        },
        "action": {"reject": "Contrat de travail non éligible"},
        "priority": 200,
    },
    {
        "code": "ELIG-10",
        "name": "Ancienneté CDI minimum 6 mois",
        "description": "Pour un CDI, l'ancienneté doit être d'au moins 6 mois (fin période d'essai).",
        "category": "ELIGIBILITY",
        "condition": {
            "or": [
                {"!=": [{"var": "employment_contract"}, "CDI"]},
                {">=": [{"var": "tenure_months"}, 6]}
            ]
        },
        "action": {"reject": "Ancienneté CDI insuffisante (< 6 mois)"},
        "priority": 210,
    },
    {
        "code": "ELIG-11",
        "name": "Indépendant : 24 mois d'activité",
        "description": "Pour un indépendant, l'activité doit dater d'au moins 24 mois (2 bilans requis).",
        "category": "ELIGIBILITY",
        "condition": {
            "or": [
                {"!=": [{"var": "employment_contract"}, "INDEPENDANT"]},
                {">=": [{"var": "tenure_months"}, 24]}
            ]
        },
        "action": {"reject": "Activité indépendante trop récente (< 24 mois)"},
        "priority": 220,
    },

    # ============================================================
    # Fichage bancaire & incidents
    # ============================================================
    {
        "code": "ELIG-02",
        "name": "Pas de fichage FCC/FICP",
        "description": "Le client ne doit pas être fiché à la Banque de France (FCC ou FICP).",
        "category": "ELIGIBILITY",
        "condition": {"==": [{"var": "banking_records"}, 0]},
        "action": {"reject": "Fichage Banque de France actif"},
        "priority": 230,
    },
    {
        "code": "ELIG-12",
        "name": "Pas d'interdiction bancaire",
        "description": "Le client ne doit pas avoir d'interdiction bancaire active.",
        "category": "ELIGIBILITY",
        "condition": {"==": [{"var": "banking_suspension"}, False]},
        "action": {"reject": "Interdiction bancaire active"},
        "priority": 240,
    },
    {
        "code": "ELIG-13",
        "name": "Pas de surendettement",
        "description": "Le client ne doit pas avoir de dossier de surendettement actif.",
        "category": "ELIGIBILITY",
        "condition": {"==": [{"var": "excessive_debt_file"}, False]},
        "action": {"reject": "Dossier de surendettement actif"},
        "priority": 250,
    },
    {
        "code": "ELIG-14",
        "name": "Maximum 2 incidents RDC sur 3 mois",
        "description": "Le nombre d'incidents bancaires sur les 3 derniers mois ne doit pas dépasser 2.",
        "category": "ELIGIBILITY",
        "condition": {"<=": [{"var": "nb_incidents_3m"}, 2]},
        "action": {"reject": "Trop d'incidents bancaires récents (> 2 sur 3 mois)"},
        "priority": 260,
    },
    {
        "code": "ELIG-08",
        "name": "Pas de saisie huissier",
        "description": "Aucune saisie huissier active ne doit être en cours.",
        "category": "ELIGIBILITY",
        "condition": {"==": [{"var": "overdue_bailiff"}, False]},
        "action": {"reject": "Saisie huissier active"},
        "priority": 270,
    },
    {
        "code": "ELIG-07",
        "name": "Pas de crédit litigieux",
        "description": "Aucun crédit en litige juridique ne doit être à racheter (sauf revue manuelle).",
        "category": "ELIGIBILITY",
        "condition": {"==": [{"var": "disputed_loans"}, False]},
        "action": {"reject": "Crédit en litige juridique"},
        "priority": 280,
    },

    # ============================================================
    # Capacité financière (utilise les champs calculés)
    # ============================================================
    {
        "code": "ELIG-03",
        "name": "TAEAP ≤ 35% (HCSF)",
        "description": "Le taux d'endettement après rachat ne doit pas dépasser 35% (norme HCSF).",
        "category": "ELIGIBILITY",
        "condition": {"<=": [{"var": "taeap"}, 35]},
        "action": {"reject": "TAEAP supérieur à 35% (norme HCSF)"},
        "priority": 290,
    },
    {
        "code": "ELIG-04",
        "name": "Reste à vivre minimum",
        "description": "Le RAV (reste à vivre par personne du foyer) doit être au moins de 700€/personne.",
        "category": "ELIGIBILITY",
        "condition": {">=": [{"var": "rav_per_person"}, 700]},
        "action": {"reject": "Reste à vivre par personne insuffisant (< 700€)"},
        "priority": 300,
    },
    {
        "code": "ELIG-15",
        "name": "Capital total ≤ 20× revenus annuels",
        "description": "Le capital total à racheter ne doit pas dépasser 20 fois les revenus annuels nets.",
        "category": "ELIGIBILITY",
        "condition": {
            "<=": [
                {"var": "total_outstanding_capital"},
                {"*": [{"var": "monthly_salary"}, 240]}
            ]
        },
        "action": {"reject": "Capital total disproportionné par rapport aux revenus"},
        "priority": 310,
    },

    # ============================================================
    # Périmètre métier
    # ============================================================
    {
        "code": "ELIG-05",
        "name": "Au moins un crédit éligible",
        "description": "Au moins un crédit dans le dossier doit être éligible au rachat (consumer ou mortgage).",
        "category": "ELIGIBILITY",
        "condition": {">=": [{"var": "eligible_credits_count"}, 1]},
        "action": {"reject": "Aucun crédit éligible dans le dossier"},
        "priority": 320,
    },
    {
        "code": "ELIG-06",
        "name": "Part immobilière ≥ 60% si immo inclus",
        "description": "Si le rachat inclut un crédit immobilier, la part immo doit représenter au moins 60% du total.",
        "category": "ELIGIBILITY",
        "condition": {
            "or": [
                {"==": [{"var": "has_mortgage_credit"}, False]},
                {">=": [{"var": "mortgage_ratio"}, 0.6]}
            ]
        },
        "action": {"reject": "Part immobilière insuffisante (< 60% du total)"},
        "priority": 330,
    },

    # ============================================================
    # Cas particulier — divorce/maternité
    # ============================================================
    {
        "code": "ELIG-09",
        "name": "Pas de divorce ou maternité en cours",
        "description": (
            "Si divorce en cours ou congé maternité, le dossier ne peut pas être validé "
            "automatiquement (cas atypique nécessitant revue manuelle). "
            "Pour la démo, ces cas sont rejetés et redirigés vers un conseiller."
        ),
        "category": "ELIGIBILITY",
        "condition": {
            "and": [
                {"==": [{"var": "divorce_in_progress"}, False]},
                {"==": [{"var": "on_maternity_leave"}, False]}
            ]
        },
        "action": {"reject": "Cas particulier (divorce/maternité) - revue conseiller requise"},
        "priority": 340,
    },
]