from typing import Optional
from sqlalchemy import String, JSON, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
import enum

from app.models.base import BaseModel


class AnomalyType(str, enum.Enum):
    """Catégorie d'anomalie détectée."""
    RDC = "RDC"                  # Anomalie sur les relevés bancaires
    CROSS_CHECK = "CROSS_CHECK"  # Incohérence entre champs
    BEHAVIORAL = "BEHAVIORAL"    # Comportement bancaire à risque
    FINANCIAL = "FINANCIAL"      # Anomalie financière (RAV négatif, etc.)


class AnomalySeverity(str, enum.Enum):
    """Niveau de gravité de l'anomalie."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AnomalyFlag(BaseModel):
    """
    Anomalie détectée sur un dossier client.
    
    Sources possibles :
    - Isolation Forest (Sprint 2) : anomalies non supervisées
    - Règles métier (Sprint 0) : violations explicites des règles ANOM-*
    - Cross-checks (Sprint 0) : incohérences entre champs
    
    Un même dossier peut avoir plusieurs flags. Le conseiller voit
    la liste et décide quoi faire (rejet, demande complément, etc.).
    """
    __tablename__ = "anomaly_flags"

    # Lien vers le dossier concerné
    client_file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("client_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Catégorie d'anomalie
    anomaly_type: Mapped[AnomalyType] = mapped_column(
        PG_ENUM(AnomalyType, name="anomaly_type", create_type=False),
        nullable=False,
        index=True,
    )

    # Code de l'anomalie (ex: "ANOM-RDC-05" pour la règle "dépenses > revenus")
    anomaly_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # Sévérité
    severity: Mapped[AnomalySeverity] = mapped_column(
        PG_ENUM(AnomalySeverity, name="anomaly_severity", create_type=False),
        nullable=False,
        index=True,
    )

    # Description en langage naturel
    description: Mapped[str] = mapped_column(String(500), nullable=False)

    # Valeur problématique détectée (pour debug et rapport conseiller)
    detected_value: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Métadonnées techniques (modèle utilisé, score d'anomalie, etc.)
    detection_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Index composite pour : "anomalies critiques d'un dossier"
    __table_args__ = (
        Index(
            "ix_anomaly_flags_file_severity",
            "client_file_id", "severity",
        ),
    )