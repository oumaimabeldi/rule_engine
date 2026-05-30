from typing import Optional
from sqlalchemy import String, JSON, Integer, Float, Boolean, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class AgentTrace(BaseModel):
    """
    Trace d'exécution de l'agent LLM pour un dossier.
    
    Enregistre tout le raisonnement de l'agent :
    - Quels nœuds (tools) ont été appelés et dans quel ordre
    - Combien de tokens consommés
    - Décision finale et justification
    - Si escalade humaine déclenchée et pourquoi
    
    Utile pour :
    - Audit : justifier chaque décision automatique
    - Debug : retracer un raisonnement erroné
    - Analyse : comprendre les patterns d'escalade
    - Démo : montrer au jury comment l'agent raisonne
    """
    __tablename__ = "agent_traces"

    # Lien vers le dossier traité
    client_file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("client_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Version de l'agent qui a tourné (ex: "agent-v1.0", "agent-v1.2-with-rag")
    agent_version: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # Liste des nœuds appelés (avec leur durée et résultat)
    nodes_called: Mapped[list] = mapped_column(JSON, nullable=False)

    # Liste des tools utilisés (rules_engine, ml_scoring, anomaly, bank_matching, rag)
    tools_used: Mapped[list] = mapped_column(JSON, nullable=False)

    # Nombre d'appels au LLM (≥ 1 par exécution)
    llm_calls_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Tokens consommés (pour cost tracking et optimisation)
    total_tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Décision finale (ACCEPTED, PENDING, REJECTED)
    final_decision: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)

    # Justification en langage naturel (générée par le LLM)
    reasoning: Mapped[Optional[str]] = mapped_column(String(3000), nullable=True)

    # Confiance globale de l'agent dans sa décision (0-1)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Indique si l'agent a escaladé au conseiller humain
    escalated_to_human: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )

    # Raison de l'escalade (si applicable)
    escalation_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Durée totale d'exécution en millisecondes
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)

    # Message d'erreur si l'exécution a échoué
    error: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)

    # Métadonnées additionnelles
    trace_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Index composite : "traces escaladées par version" (pour analyse)
    __table_args__ = (
        Index(
            "ix_agent_traces_version_escalated",
            "agent_version", "escalated_to_human",
        ),
    )