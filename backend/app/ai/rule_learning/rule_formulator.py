"""
Rule Formulator
===============
Utilise le LLM local Qwen 2.5 (via Ollama) pour formuler
les patterns extraits en règles métier claires en français.

Si Ollama n'est pas disponible, utilise un template de fallback.
"""
import json
import requests
from typing import Optional

from app.ai.rule_learning.pattern_extractor import ExtractedPattern


# URL Ollama (définie dans docker-compose)
OLLAMA_URL   = "http://ollama:11434"
OLLAMA_MODEL = "qwen2.5:3b"

# Timeout pour les appels LLM
LLM_TIMEOUT = 90

class RuleFormulator:
    """
    Formule les patterns en règles métier via LLM ou template.
    """

    def __init__(self, use_llm: bool = True):
        self.use_llm   = use_llm
        self.llm_ready = self._check_ollama() if use_llm else False

    def _check_ollama(self) -> bool:
        """Vérifie qu'Ollama est disponible."""
        try:
            resp = requests.get(
                f"{OLLAMA_URL}/api/tags",
                timeout=5
            )
            models = [
                m["name"] for m in
                resp.json().get("models", [])
            ]
            available = any(OLLAMA_MODEL in m for m in models)
            if available:
                print(f"  ✅ Ollama disponible — modèle {OLLAMA_MODEL}")
            else:
                print(f"  ⚠️  Ollama disponible mais {OLLAMA_MODEL} non chargé")
                print(f"      → Utilisation du template de fallback")
            return available
        except Exception:
            print(f"  ⚠️  Ollama non disponible → template de fallback")
            return False

    def formulate(
        self,
        pattern: ExtractedPattern,
        override_type: str = "POSITIVE",
        context: Optional[str] = None,
    ) -> dict:
        """
        Formule un pattern en règle métier.

        Args:
            pattern       : pattern extrait par le Decision Tree
            override_type : POSITIVE (exception acceptation)
                            ou NEGATIVE (exception rejet)
            context       : raisons écrites par les conseillers

        Returns:
            Dict avec name, description, llm_explanation
        """
        if self.use_llm and self.llm_ready:
            return self._formulate_with_llm(
                pattern, override_type, context
            )
        else:
            return self._formulate_with_template(
                pattern, override_type
            )

    def _formulate_with_llm(
        self,
        pattern: ExtractedPattern,
        override_type: str,
        context: Optional[str],
    ) -> dict:
        """Formule via Qwen 2.5."""

        action = (
            "accepter un dossier normalement rejeté"
            if override_type == "POSITIVE"
            else "rejeter un dossier normalement accepté"
        )

        prompt = f"""Tu es un expert en réglementation bancaire française (HCSF).
Un système d'apprentissage automatique a détecté le pattern suivant
dans les décisions des conseillers en rachat de crédit :

Pattern détecté :
{pattern.description}

Statistiques :
- Confiance : {pattern.confidence:.0%}
- Support   : {pattern.support} dossiers
- Action    : {action}

{f'Raisons données par les conseillers : {context}' if context else ''}

Formule une règle métier claire et concise en français pour ce pattern.
Réponds UNIQUEMENT avec un JSON valide (sans markdown) :
{{
  "name": "Nom court de la règle (max 80 caractères)",
  "description": "Description précise de la règle (max 300 caractères)",
  "llm_explanation": "Explication détaillée pour le conseiller (max 500 caractères)"
}}"""

        try:
            resp = requests.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model":  OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,  # peu créatif = plus précis
                        "num_predict": 300,
                    },
                },
                timeout=LLM_TIMEOUT,
            )
            raw = resp.json().get("response", "")

            # Nettoyer et parser le JSON
            raw = raw.strip()
            if "```" in raw:
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            result = json.loads(raw)

            # Valider les clés
            if all(k in result for k in
                   ["name", "description", "llm_explanation"]):
                return result

        except Exception as e:
            print(f"  ⚠️  Erreur LLM : {e} → fallback template")

        return self._formulate_with_template(pattern, override_type)

    def _formulate_with_template(
        self,
        pattern: ExtractedPattern,
        override_type: str,
    ) -> dict:
        """
        Template de fallback si Ollama n'est pas disponible.
        Génère une règle lisible sans LLM.
        """
        action_short = (
            "Exception acceptation"
            if override_type == "POSITIVE"
            else "Exception rejet"
        )

        confidence_pct = f"{pattern.confidence:.0%}"
        name = (
            f"{action_short} — "
            f"{pattern.description[:50]}..."
            if len(pattern.description) > 50
            else f"{action_short} — {pattern.description}"
        )

        description = (
            f"Règle apprise depuis {pattern.support} retours conseillers. "
            f"Condition : {pattern.description}. "
            f"Confiance : {confidence_pct}."
        )

        llm_explanation = (
            f"Le moteur d'apprentissage a détecté que dans "
            f"{confidence_pct} des cas ({pattern.support} dossiers), "
            f"les conseillers ont {'accepté' if override_type == 'POSITIVE' else 'rejeté'} "
            f"les dossiers vérifiant : {pattern.description}. "
            f"Cette règle couvre {pattern.coverage:.1%} des dossiers."
        )

        return {
            "name":            name[:255],
            "description":     description[:1000],
            "llm_explanation": llm_explanation[:2000],
        }