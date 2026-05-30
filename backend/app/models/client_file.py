from typing import Optional
from sqlalchemy import String, JSON, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
import enum

from app.models.base import BaseModel


class ClientFileLabel(str, enum.Enum):
    """Décision finale sur le dossier."""
    ACCEPTED = "ACCEPTED"
    PENDING = "PENDING"
    REJECTED = "REJECTED"


class ClientFileSource(str, enum.Enum):
    """Origine du dossier : synthétique généré ou réel CRM."""
    SYNTHETIC = "SYNTHETIC"
    REAL = "REAL"


class ClientFile(BaseModel):
    """
    Dossier client évalué pour rachat de crédit.
    
    Stocke à la fois :
    - Les dossiers synthétiques générés pour entraîner les modèles ML
    - Les dossiers réels venant du CRM (à partir du 4 mai)
    
    Le champ `data` contient le JSON complet du dossier (revenus, crédits,
    RDC, etc.) selon le dictionnaire CRM. Cela permet une grande flexibilité
    sans avoir à figer 200+ colonnes.
    """
    __tablename__ = "client_files"

    # Identifiant externe (CRM) si disponible
    client_external_id: Mapped[Optional[str]] = mapped_column(
        String(50), 
        nullable=True, 
        index=True
    )

    # Données complètes du dossier (JSON flexible)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Décision : ACCEPTED / PENDING / REJECTED
    label: Mapped[ClientFileLabel] = mapped_column(
        PG_ENUM(
            ClientFileLabel,
            name="client_file_label",
            create_type=False,  # créé par la migration
        ),
        nullable=False,
        index=True,
    )

    # Texte explicatif du label (motif de la décision)
    label_motif: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Origine : SYNTHETIC ou REAL
    source: Mapped[ClientFileSource] = mapped_column(
        PG_ENUM(
            ClientFileSource,
            name="client_file_source",
            create_type=False,
        ),
        nullable=False,
        index=True,
    )

    # Indique si le dossier a déjà été traité par le moteur
    processed: Mapped[bool] = mapped_column(
        Boolean, 
        nullable=False, 
        default=False
    )

    # Index composite pour les requêtes ML (filter par label + source)
    __table_args__ = (
        Index("ix_client_files_label_source", "label", "source"),
    )