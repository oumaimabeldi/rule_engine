"""
Feedback LLM Analyzer
=====================
Utilise Qwen 2.5 (Ollama) pour analyser le texte des feedbacks conseillers.

Objectifs :
  1. Détecter les feedbacks NON FIABLES (trop court, vague, hors sujet)
  2. Identifier des FEATURES MANQUANTES (patrimoine, garant...)
  3. Catégoriser la raison (patrimoine / stabilite / anomalie / autre)
  4. Résumer le feedback en 1 phrase

Si Ollama n'est pas disponible, fallback heuristique simple.
"""
import json
import requests
from typing import Dict, List, Optional


OLLAMA_URL   = "http://ollama:11434"
OLLAMA_MODEL = "qwen2.5:3b"
LLM_TIMEOUT  = 30


class FeedbackLLMAnalyzer:
    """Analyse les retours conseillers via LLM."""

    def __init__(self):
        self.llm_ready = self._check_ollama()

    def _check_ollama(self) -> bool:
        """Vérifie qu'Ollama est disponible."""
        try:
            resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
            models = [m["name"] for m in resp.json().get("models", [])]
            available = any(OLLAMA_MODEL in m for m in models)
            if available:
                print(f"  Ollama OK : modele {OLLAMA_MODEL}")
            return available
        except Exception:
            print(f"  Ollama indisponible -> fallback heuristique")
            return False

    # ========================================================
    # MÉTHODE PRINCIPALE
    # ========================================================
    def analyze(
        self,
        advisor_reason:     str,
        advisor_decision:   str,
        model_decision:     str,
        model_top_features: Optional[List[Dict]] = None,
    ) -> Dict:
        """
        Analyse complète d'un feedback conseiller.

        Returns:
            Dict avec is_reliable, quality_score, reason_category,
            mentions_missing_features, summary
        """
        if self.llm_ready:
            return self._analyze_with_llm(
                advisor_reason,
                advisor_decision,
                model_decision,
                model_top_features,
            )
        else:
            return self._analyze_with_heuristic(advisor_reason)

    # ========================================================
    # ANALYSE LLM (Qwen 2.5)
    # ========================================================
    def _analyze_with_llm(
        self,
        advisor_reason:     str,
        advisor_decision:   str,
        model_decision:     str,
        model_top_features: Optional[List[Dict]] = None,
    ) -> Dict:
        """Appelle Qwen 2.5 pour analyser le texte."""

        # Construire le contexte pour le LLM
        features_str = ""
        if model_top_features:
            features_str = "\n".join([
                f"  - {f.get('feature', '?')}: {f.get('value', '?')}"
                for f in model_top_features[:5]
            ])

        prompt = prompt = f"""Tu es un expert en rachat de credit et regroupement de credits 
en France (regulation HCSF, ACPR, code de la consommation).

Tu analyses les decisions des conseillers de Bourse des Credits sur des
dossiers de rachat de credit (regroupement de credits conso et/ou immo).
Tu connais :
  - Les regles HCSF (TAEAP <= 35%, RAV >= 700€/personne)
  - Les criteres de stabilite professionnelle (CDI, fonctionnaire, retraite)
  - Les anomalies bancaires (incidents, suspension, credit cache RDC)
  - L'importance du co-emprunteur dans le couple emprunteur

Un conseiller vient de donner son avis sur un dossier de rachat de credit.
Analyse ce feedback et reponds en JSON strict.

DECISION DU MODELE IA : {model_decision}
DECISION DU CONSEILLER : {advisor_decision}

TOP FEATURES du modele :
{features_str if features_str else "  (non disponibles)"}

RAISON ECRITE par le conseiller :
"{advisor_reason}"

Analyse ce texte selon ces criteres :

1. is_reliable (bool) : le texte est-il pertinent et detaille ?
   - true si : >= 30 caracteres, mentionne des criteres metier concrets
   - false si : trop court, vague ("a voir", "ok"), hors sujet

2. quality_score (float 0-1) : qualite globale du feedback
   - 1.0 : tres detaille, citations chiffrees, justification claire
   - 0.5 : moyen, mention generale sans details
   - 0.1 : pauvre

3. reason_category : une seule valeur parmi
   - "patrimoine"  : mention de biens, epargne, heritage
   - "stabilite"   : mention d'emploi stable, fonctionnaire, anciennete
   - "anomalie"    : mention d'irregularite, fraude, credit cache
   - "co_emprunteur" : mention conjoint, garant familial
   - "personnel"   : connaissance personnelle du client (BIAIS !)
   - "autre"       : si rien ne correspond

4. mentions_missing_features : liste des notions evoquees mais ABSENTES
   du modele. Exemples : "property_value", "garant_familial",
   "heritage", "savings_account". Liste vide si rien d'absent.

5. summary : une seule phrase de 100-200 caracteres resumant la raison.

REPONDS UNIQUEMENT en JSON, sans markdown :
{{
  "is_reliable": true,
  "quality_score": 0.85,
  "reason_category": "patrimoine",
  "mentions_missing_features": ["property_value"],
  "summary": "..."
}}"""

        try:
            resp = requests.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model":  OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,
                        "num_predict": 400,
                    },
                },
                timeout=LLM_TIMEOUT,
            )
            raw = resp.json().get("response", "").strip()

            # Nettoyer le JSON (enlever markdown éventuel)
            if "```" in raw:
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()

            result = json.loads(raw)

            # Valider les clés
            required = [
                "is_reliable", "quality_score", "reason_category",
                "mentions_missing_features", "summary",
            ]
            if all(k in result for k in required):
                # Normaliser les types
                result["is_reliable"]   = bool(result["is_reliable"])
                result["quality_score"] = float(result["quality_score"])
                result["reason_category"] = str(result["reason_category"])
                if not isinstance(result["mentions_missing_features"], list):
                    result["mentions_missing_features"] = []
                result["summary"] = str(result["summary"])[:200]
                return result

        except Exception as e:
            print(f"  Erreur LLM : {e} -> fallback heuristique")

        return self._analyze_with_heuristic(advisor_reason)

    # ========================================================
    # FALLBACK HEURISTIQUE (sans LLM)
    # ========================================================
    def _analyze_with_heuristic(self, advisor_reason: str) -> Dict:
        """
        Analyse simple sans LLM (fallback si Ollama down).
        Utilise des règles basées sur la longueur et des mots-clés.
        """
        text = advisor_reason.lower()
        length = len(advisor_reason.strip())

        # Détection mots-clés
        keywords_patrimoine = [
            "patrimoine", "bien immobilier", "epargne", "heritage",
            "compte epargne", "assurance vie", "proprietaire"
        ]
        keywords_stabilite = [
            "fonctionnaire", "cdi", "stable", "anciennete",
            "carriere", "titulaire", "permanent"
        ]
        keywords_anomalie = [
            "credit cache", "anomalie", "fraude", "incident",
            "irregularite", "suspect", "rdc"
        ]
        keywords_coemprunteur = [
            "conjoint", "co-emprunteur", "garant", "famille",
            "epoux", "compagnon"
        ]
        keywords_personnel = [
            "je connais", "personnellement", "ami", "mon client",
            "mon dossier"
        ]

        # Compter occurrences
        scores = {
            "patrimoine":   sum(1 for k in keywords_patrimoine if k in text),
            "stabilite":    sum(1 for k in keywords_stabilite if k in text),
            "anomalie":     sum(1 for k in keywords_anomalie if k in text),
            "co_emprunteur": sum(1 for k in keywords_coemprunteur if k in text),
            "personnel":    sum(1 for k in keywords_personnel if k in text),
        }

        max_cat = max(scores, key=scores.get)
        reason_category = max_cat if scores[max_cat] > 0 else "autre"

        # is_reliable
        is_reliable = length >= 30 and sum(scores.values()) > 0

        # quality_score
        quality_score = min(1.0, (length / 200) * 0.5 + (sum(scores.values()) / 5) * 0.5)

        # mentions_missing_features (très basique)
        missing = []
        if "patrimoine" in text or "bien immobilier" in text:
            missing.append("property_value")
        if "garant" in text or "famille" in text:
            missing.append("garant_familial")
        if "heritage" in text:
            missing.append("inheritance_value")

        return {
            "is_reliable":   bool(is_reliable),
            "quality_score": round(float(quality_score), 2),
            "reason_category": reason_category,
            "mentions_missing_features": missing,
            "summary": (advisor_reason[:197] + "...") if length > 200 else advisor_reason,
        }


# Instance globale
feedback_llm_analyzer = FeedbackLLMAnalyzer()