"""
AI Evaluation Service — Architecture C Hybride
===============================================
Orchestre le pipeline complet d'evaluation d'un dossier client :

  1. VALIDATION rules    → bloque si donnees techniquement invalides
  2. CALCULATION rules   → enrichit le dossier (RAV, TAEAP, etc.)
  3. ELIGIBILITY rules   → bloque (REJECTED) ou bascule en PENDING
                           selon le type d'action (reject / flag_pending)
  4. XGBoost + SHAP      → score 0-100 + explications
  5. ANOMALY rules       → detecte incoherences (warnings)
  6. SCORING rules       → ajuste le score (bonus/malus)
  7. Decision finale     → recommandation IA
"""
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.rule import Rule, RuleCategory, RuleStatus
from app.services.rule_loader import RuleLoader
from app.services.ai_scoring_service import ai_scoring_service
from app.utils.json_logic import execute_rule


# ============================================================
# CONSTANTES DECISION
# ============================================================
SCORE_THRESHOLDS = {
    "ACCEPTED_MIN":  60,    # score >= 60 → ACCEPTED
    "PENDING_MIN":   40,    # 40 <= score < 60 → PENDING
    # < 40 → REJECTED
}


class AIEvaluationService:
    """Orchestrateur du pipeline d'evaluation hybride."""

    def __init__(self, db: Session):
        self.db          = db
        self.rule_loader = RuleLoader(db)

    # ========================================================
    # MÉTHODE PRINCIPALE
    # ========================================================
    def evaluate(
        self,
        client_data:    Dict[str, Any],
        client_file_id: Optional[int] = None,
        label_in_db:    Optional[str] = None,
    ) -> Dict:
        """
        Evalue un dossier client avec le pipeline complet.
        """
        enriched_data = dict(client_data)
        result = {
            "client_file_id":       client_file_id,
            "client_label_in_db":   label_in_db,
            "decision_recommended": None,
            "score_final":          0,
            "ai_score":             0,
            "ai_category":          None,
            "ai_decision":          None,
            "scoring_adjustments":  [],
            "validation":           {"passed": True, "details": []},
            "eligibility":          {"passed": True, "details": []},
            "calculation":          {"details": []},
            "anomalies":            [],
            "shap_explanations":    None,
            "blocking_reason":      None,
            "pending_reason":       None,
            "stopped_at_step":      None,
        }

        # ─── ÉTAPE 1 — VALIDATION ─────────────────────────
        valid, val_details = self._run_rules_category(
            enriched_data,
            RuleCategory.VALIDATION,
            stop_on_fail=True,
        )
        result["validation"] = {
            "passed":  valid,
            "details": val_details,
        }

        if not valid:
            failed_names = [d["name"] for d in val_details if d["result"] is False]
            result["decision_recommended"] = "REJECTED"
            result["blocking_reason"] = (
                f"Validation échouée : {', '.join(failed_names)}"
            )
            result["stopped_at_step"] = "VALIDATION"
            return result

        # ─── ÉTAPE 2 — CALCULATION (enrichit data) ────────
        calc_details = self._run_calculations(enriched_data)
        result["calculation"]["details"] = calc_details

        # ─── ÉTAPE 3 — ELIGIBILITY (avec support flag_pending) ──
        eligible, elig_details, pending_reasons, hard_fails = self._run_eligibility(
            enriched_data
        )
        result["eligibility"] = {
            "passed":  eligible,
            "details": elig_details,
        }

        # 3a) Si une règle a un hard reject → REJECTED immédiat
        if hard_fails:
            result["decision_recommended"] = "REJECTED"
            result["blocking_reason"] = (
                f"Non-conforme HCSF : {', '.join(hard_fails[:3])}"
            )
            result["stopped_at_step"] = "ELIGIBILITY"
            return result

        # 3b) Si une règle a déclenché flag_pending → on stocke le motif
        # On continue le pipeline pour calculer un score
        force_pending = bool(pending_reasons)
        if force_pending:
            result["pending_reason"] = " | ".join(pending_reasons[:2])

        # ─── ÉTAPE 4 — XGBoost + SHAP ─────────────────────
        ai_result = ai_scoring_service.score_file(
            client_data    = enriched_data,
            client_file_id = client_file_id,
            label_in_db    = label_in_db,
        )
        result["ai_score"]           = ai_result["score"]
        result["ai_category"]        = ai_result["category"]
        result["ai_decision"]        = ai_result["decision"]
        result["shap_explanations"]  = ai_result["explanations"]
        result["model_prediction"]   = ai_result["model_prediction"]
        result["probabilities"]      = ai_result["probabilities"]

        # ─── ÉTAPE 5 — ANOMALY (warnings, ne bloquent pas) ──
        _, anom_details = self._run_rules_category(
            enriched_data,
            RuleCategory.ANOMALY,
            stop_on_fail=False,
        )
        result["anomalies"] = [
            {
                "rule_id":     a["rule_id"],
                "name":        a["name"],
                "description": a.get("description", ""),
            }
            for a in anom_details if a["result"] is True
        ]

        # ─── ÉTAPE 6 — SCORING (ajuste le score) ──────────
        score_final, adjustments = self._apply_scoring_rules(
            enriched_data,
            base_score=ai_result["score"],
        )
        result["score_final"]         = score_final
        result["scoring_adjustments"] = adjustments

        # ─── ÉTAPE 7 — Décision finale ────────────────────
        if force_pending:
            # Cas particulier (divorce/maternité) → PENDING obligatoire
            result["decision_recommended"] = "PENDING"
            result["stopped_at_step"] = "ELIGIBILITY_PENDING"
        else:
            result["decision_recommended"] = self._final_decision(
                score_final = score_final,
                n_anomalies = len(result["anomalies"]),
            )

        return result

    # ========================================================
    # HELPER : ELIGIBILITY — distingue reject / flag_pending
    # ========================================================
    def _run_eligibility(
        self,
        data: Dict,
    ) -> Tuple[bool, List[Dict], List[str], List[str]]:
        """
        Exécute les règles ELIGIBILITY en distinguant 2 types d'échec :
          - action.reject       → hard fail (REJECTED)
          - action.flag_pending → soft fail (PENDING / revue manuelle)

        Retourne :
            (all_passed, details, pending_reasons, hard_fails)
        """
        rules = self.db.query(Rule).filter(
            Rule.category == RuleCategory.ELIGIBILITY,
            Rule.status   == RuleStatus.ACTIVE,
        ).order_by(Rule.priority.desc()).all()

        all_passed      = True
        details         = []
        pending_reasons = []
        hard_fails      = []

        for rule in rules:
            try:
                res = execute_rule(rule.condition, data)
            except Exception as exc:
                print(f"  [WARN] Eligibility {rule.id} ({rule.name}) : {exc}")
                res = None

            details.append({
                "rule_id":     rule.id,
                "name":        rule.name,
                "description": rule.description,
                "priority":    rule.priority,
                "result":      res,
            })

            # Si la règle échoue (res is False), on regarde le type d'action
            if res is False:
                all_passed = False
                action = rule.action or {}

                if "flag_pending" in action:
                    # Soft fail : on bascule en PENDING (revue manuelle)
                    pending_reasons.append(action.get("flag_pending") or rule.name)
                else:
                    # Hard fail : REJECTED immédiat
                    hard_fails.append(rule.name)

        return all_passed, details, pending_reasons, hard_fails

    # ========================================================
    # HELPER : Executer toutes les regles d'une categorie
    # (utilisé pour VALIDATION et ANOMALY)
    # ========================================================
    def _run_rules_category(
        self,
        data:         Dict,
        category:     RuleCategory,
        stop_on_fail: bool = False,
    ) -> Tuple[bool, List[Dict]]:
        """
        Execute toutes les regles ACTIVE d'une categorie.
        """
        rules = self.db.query(Rule).filter(
            Rule.category == category,
            Rule.status   == RuleStatus.ACTIVE,
        ).order_by(Rule.priority.desc()).all()

        all_passed = True
        details    = []

        for rule in rules:
            try:
                res = execute_rule(rule.condition, data)
            except Exception as exc:
                print(f"  [WARN] Regle {rule.id} ({rule.name}) : {exc}")
                res = None

            details.append({
                "rule_id":     rule.id,
                "name":        rule.name,
                "description": rule.description,
                "priority":    rule.priority,
                "result":      res,
            })

            if res is False:
                all_passed = False
                if stop_on_fail:
                    break

        return all_passed, details

    # ========================================================
    # HELPER : CALCULATION — Enrichir le dossier
    # ========================================================
    def _run_calculations(self, data: Dict) -> List[Dict]:
        """
        Execute les regles CALCULATION pour enrichir le dossier.
        """
        rules = self.db.query(Rule).filter(
            Rule.category == RuleCategory.CALCULATION,
            Rule.status   == RuleStatus.ACTIVE,
        ).order_by(Rule.priority.desc()).all()

        details = []
        for rule in rules:
            try:
                if execute_rule(rule.condition, data):
                    action = rule.action or {}
                    set_obj = action.get("set", {})

                    for field, value_expr in set_obj.items():
                        try:
                            value = execute_rule(value_expr, data)
                        except Exception:
                            value = value_expr
                        data[field] = value

                    details.append({
                        "rule_id":    rule.id,
                        "name":       rule.name,
                        "fields_set": list(set_obj.keys()),
                    })
            except Exception as exc:
                print(f"  [WARN] Calc {rule.id} ({rule.name}) : {exc}")

        return details

    # ========================================================
    # HELPER : SCORING — Ajustement bonus/malus
    # ========================================================
    def _apply_scoring_rules(
        self,
        data:       Dict,
        base_score: float,
    ) -> Tuple[float, List[Dict]]:
        """
        Applique les regles SCORING pour ajuster le score IA.
        """
        rules = self.db.query(Rule).filter(
            Rule.category == RuleCategory.SCORING,
            Rule.status   == RuleStatus.ACTIVE,
        ).order_by(Rule.priority.desc()).all()

        score        = base_score
        adjustments  = []

        for rule in rules:
            try:
                if execute_rule(rule.condition, data):
                    action = rule.action or {}
                    bonus  = action.get("bonus", 0)
                    malus  = action.get("malus", 0)
                    delta  = bonus - malus

                    if delta != 0:
                        score += delta
                        adjustments.append({
                            "rule_id":     rule.id,
                            "name":        rule.name,
                            "delta":       delta,
                            "description": rule.description,
                        })
            except Exception as exc:
                print(f"  [WARN] Scoring {rule.id} ({rule.name}) : {exc}")

        score = max(0, min(100, score))
        return round(score, 2), adjustments

    # ========================================================
    # HELPER : Decision finale
    # ========================================================
    @staticmethod
    def _final_decision(score_final: float, n_anomalies: int) -> str:
        """
        Convertit le score final en decision recommandee.
        """
        if score_final >= SCORE_THRESHOLDS["ACCEPTED_MIN"]:
            decision = "ACCEPTED"
        elif score_final >= SCORE_THRESHOLDS["PENDING_MIN"]:
            decision = "PENDING"
        else:
            decision = "REJECTED"

        # Degradation si trop d'anomalies
        if n_anomalies >= 3:
            if decision == "ACCEPTED":
                decision = "PENDING"
            elif decision == "PENDING":
                decision = "REJECTED"

        return decision