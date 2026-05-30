from typing import Optional
from sqlalchemy import String, JSON, Boolean, Integer, Float, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class BankEvaluation(BaseModel):
    """
    Résultat de l'évaluation d'un dossier contre une banque partenaire.
    
    Pour chaque ClientFile, on évalue les critères de chaque PartnerBank
    et on stocke ici le résultat (éligible ou non, score, règles échouées).
    
    Cela permet :
    - De savoir quelles banques accepteraient ce dossier
    - De ranker les banques par compatibilité
    - De récolter de la donnée pour entraîner un futur modèle de bank matching
    """
    __tablename__ = "bank_evaluations"

    # Liens vers le dossier et la banque
    client_file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("client_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    bank_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partner_banks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # La banque accepte-t-elle ce dossier ?
    is_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)

    # Score de compatibilité 0-100 (plus c'est haut, mieux ce dossier matche cette banque)
    compatibility_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Liste des codes de règles qui ont échoué (si is_eligible = false)
    failed_rules: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Métadonnées : durée évaluation, version moteur, etc.
    evaluation_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Index composite pour les requêtes du genre "toutes les banques éligibles pour ce dossier"
    __table_args__ = (
        Index(
            "ix_bank_evaluations_file_eligible",
            "client_file_id", "is_eligible",
        ),
    )