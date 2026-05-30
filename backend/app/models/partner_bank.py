from typing import Optional
from sqlalchemy import String, JSON, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class PartnerBank(BaseModel):
    """
    Banque partenaire pour le rachat de crédit.
    
    Stocke les critères d'éligibilité de chaque banque (BNP, CFCAL, etc.)
    sous forme de JSON Logic, ce qui permet d'évaluer un dossier contre
    les critères sans coder de logique spécifique par banque.
    
    Exemple de eligibility_rules :
        {"and": [
            {"<=": [{"var": "taeap"}, 33]},
            {">=": [{"var": "cdi_years"}, 2]},
            {"==": [{"var": "banking_records"}, 0]}
        ]}
    """
    __tablename__ = "partner_banks"

    # Code court unique (ex: "BNP", "CFCAL", "CREATIS")
    code: Mapped[str] = mapped_column(
        String(20), 
        nullable=False, 
        unique=True, 
        index=True
    )

    # Nom complet officiel
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Description du profil (ex: "EXIGEANT - clients premium")
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Critères d'éligibilité en JSON Logic
    eligibility_rules: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Types de crédits acceptés (ex: ["consumer", "mortgage"])
    accepted_credit_types: Mapped[list] = mapped_column(JSON, nullable=False)

    # Plage de montants acceptés
    min_amount: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_amount: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Plage de durées acceptées (en mois)
    min_duration_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_duration_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Score de priorité (plus c'est haut, plus on privilégie cette banque)
    priority_score: Mapped[int] = mapped_column(
        Integer, 
        nullable=False, 
        default=50
    )

    # Permet de désactiver une banque sans la supprimer
    is_active: Mapped[bool] = mapped_column(
        Boolean, 
        nullable=False, 
        default=True
    )