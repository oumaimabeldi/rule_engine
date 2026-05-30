"""
Règles métier de catégorie VALIDATION.

Ces règles vérifient la cohérence et la complétude des données
du dossier client AVANT toute évaluation d'éligibilité.

Si une règle VALIDATION échoue, le dossier est rejeté avec un motif
"données incomplètes ou incohérentes".

Les règles complexes (cohérence ±10%, calculs d'âge depuis DOB,
sommes croisées) supposent que des champs dérivés sont calculés
en amont par le générateur de dossiers ou le pré-processing CRM.
"""

VALIDATION_RULES = [
    # ============================================================
    # Vérifications d'identité
    # ============================================================
    {
        "code": "VAL-ID-01",
        "name": "Pièce d'identité valide",
        "description": "La pièce d'identité doit être en cours de validité (date d'expiration future).",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "id_valid"}, True]},
        "action": {"reject": "Pièce d'identité expirée ou manquante"},
        "priority": 10,
    },
    {
        "code": "VAL-ID-02",
        "name": "Contrat de travail renseigné",
        "description": "Le type de contrat de travail doit être présent dans le dossier.",
        "category": "VALIDATION",
        "condition": {"!=": [{"var": "employment_contract"}, None]},
        "action": {"reject": "Type de contrat de travail manquant"},
        "priority": 20,
    },
    {
        "code": "VAL-ID-03",
        "name": "Âge minimum 18 ans",
        "description": "Le client doit être majeur à la date de soumission du dossier.",
        "category": "VALIDATION",
        "condition": {">=": [{"var": "age"}, 18]},
        "action": {"reject": "Client mineur"},
        "priority": 30,
    },
    {
        "code": "VAL-ID-04",
        "name": "Âge maximum à fin de prêt",
        "description": "L'âge à la fin du remboursement ne doit pas dépasser 75 ans.",
        "category": "VALIDATION",
        "condition": {"<=": [{"var": "age_at_end_of_loan"}, 75]},
        "action": {"reject": "Âge en fin de prêt dépasse 75 ans"},
        "priority": 40,
    },
    {
        "code": "VAL-ID-05",
        "name": "Adresse complète",
        "description": "L'adresse, le code postal et la ville doivent être renseignés.",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "address_complete"}, True]},
        "action": {"reject": "Adresse incomplète"},
        "priority": 50,
    },
    {
        "code": "VAL-ID-06",
        "name": "Pays France",
        "description": "Périmètre actuel : seuls les dossiers en France sont traités.",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "country"}, "France"]},
        "action": {"reject": "Hors périmètre géographique (France uniquement)"},
        "priority": 60,
    },

    # ============================================================
    # Vérifications RDC (Relevés De Compte)
    # ============================================================
    {
        "code": "VAL-RDC-01",
        "name": "Trois RDC consécutifs",
        "description": "Le dossier doit contenir 3 relevés de compte sur 3 mois consécutifs.",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "rdc_count"}, 3]},
        "action": {"reject": "RDC manquants ou non consécutifs (3 mois requis)"},
        "priority": 70,
    },
    {
        "code": "VAL-RDC-02",
        "name": "Cohérence salaire RDC vs déclaré",
        "description": "Le salaire dans les RDC doit être cohérent avec le salaire déclaré (écart ≤ 10%).",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "salary_rdc_consistent"}, True]},
        "action": {"reject": "Incohérence entre salaire déclaré et virements RDC"},
        "priority": 80,
    },

    # ============================================================
    # Vérifications tableau d'amortissement
    # ============================================================
    {
        "code": "VAL-TA-01",
        "name": "Tableau d'amortissement par crédit",
        "description": "Chaque crédit à racheter doit avoir son tableau d'amortissement fourni.",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "all_credits_have_amortization"}, True]},
        "action": {"reject": "Tableau d'amortissement manquant pour un ou plusieurs crédits"},
        "priority": 90,
    },
    {
        "code": "VAL-TA-02",
        "name": "Cohérence CRD avec amortissement",
        "description": "Le capital restant dû déclaré doit correspondre au tableau d'amortissement (±1%).",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "crd_consistent_with_amortization"}, True]},
        "action": {"reject": "CRD déclaré incohérent avec le tableau d'amortissement"},
        "priority": 100,
    },
    {
        "code": "VAL-TA-03",
        "name": "Somme CRD = montant transmis",
        "description": "La somme des capitaux restants dûs doit correspondre au montant transmis à la banque.",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "total_crd_matches_transmitted"}, True]},
        "action": {"reject": "Somme des CRD différente du montant transmis à la banque"},
        "priority": 110,
    },

    # ============================================================
    # Vérifications revenus
    # ============================================================
    {
        "code": "VAL-REV-01",
        "name": "Cohérence salaire bulletin",
        "description": "Le salaire déclaré doit correspondre au bulletin de paie (±5%).",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "salary_payslip_consistent"}, True]},
        "action": {"reject": "Salaire déclaré incohérent avec le bulletin de paie"},
        "priority": 120,
    },
    {
        "code": "VAL-REV-02",
        "name": "Nombre de mois cohérent avec contrat",
        "description": "nb_months doit être cohérent avec le type de contrat (CDI=12, CDD=durée restante).",
        "category": "VALIDATION",
        "condition": {"==": [{"var": "nb_months_consistent"}, True]},
        "action": {"reject": "Nombre de mois de salaire incohérent avec le contrat"},
        "priority": 130,
    },
    {
        "code": "VAL-REV-03",
        "name": "Salaire minimum SMIC",
        "description": "Le salaire mensuel net doit être au moins égal au SMIC (1426€ en 2025).",
        "category": "VALIDATION",
        "condition": {">=": [{"var": "monthly_salary"}, 1426]},
        "action": {"reject": "Salaire inférieur au SMIC"},
        "priority": 140,
    },

    # ============================================================
    # Vérifications crédits
    # ============================================================
    {
        "code": "VAL-CRD-01",
        "name": "Au moins un crédit à racheter",
        "description": "Le dossier doit contenir au moins un crédit en cours à racheter.",
        "category": "VALIDATION",
        "condition": {">=": [{"var": "current_credits_count"}, 1]},
        "action": {"reject": "Aucun crédit à racheter dans le dossier"},
        "priority": 150,
    },
    {
        "code": "VAL-CRD-02",
        "name": "Capital total racheté minimum",
        "description": "Le capital total à racheter doit être au moins de 5000€.",
        "category": "VALIDATION",
        "condition": {">=": [{"var": "total_outstanding_capital"}, 5000]},
        "action": {"reject": "Montant total à racheter inférieur à 5000€ (seuil métier)"},
        "priority": 160,
    },
]