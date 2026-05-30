// ============================================================
// AUTH — ce que l'API /auth/login retourne
// ============================================================
export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
}

// ============================================================
// RULES — aligné sur le backend
// ============================================================
export type RuleCategory =
  | 'VALIDATION'
  | 'ELIGIBILITY'
  | 'CALCULATION'
  | 'ANOMALY'
  | 'SCORING'

export type RuleStatus =
  | 'Active'
  | 'Inactive'
  | 'Draft'
  | 'Archived'

export interface Rule {
  id: number
  code?: string
  name: string
  description?: string
  condition: Record<string, unknown> | boolean
  action: Record<string, unknown>
  category: RuleCategory
  priority: number
  status: RuleStatus
  version: number
  created_by_id: number
  created_at: string
  updated_at?: string
}

export interface RuleCreate {
  name: string
  description?: string
  condition: Record<string, unknown> | boolean
  action: Record<string, unknown>
  category: RuleCategory
  priority: number
  status: RuleStatus
}

export type RuleUpdate = Partial<RuleCreate>

// ============================================================
// SCORING — ce que l'API /ai/score-by-id retourne
// ============================================================
export interface FeatureContribution {
  feature: string
  value: number
  shap_value: number
}

export interface ScoreResponse {
  client_file_id: number | null
  model_prediction: 'ACCEPTED' | 'PENDING' | 'REJECTED'
  decision: 'SAFE' | 'REVIEW' | 'NOT_SAFE'
  score: number
  category: 'A' | 'B' | 'C' | 'D'
  probabilities: {
    REJECTED: number
    PENDING: number
    ACCEPTED: number
  }
  explanations: {
    top_positive: FeatureContribution[]
    top_negative: FeatureContribution[]
  }
  client_segment: string | null
  client_label_in_db: string | null
  model_version: string
}

// ============================================================
// SUGGESTIONS — ce que l'API /rule-suggestions retourne
// ============================================================
export type SuggestionStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'MODIFIED'

export interface RuleSuggestion {
  id: number
  name: string
  category: RuleCategory
  description?: string
  suggested_logic: Record<string, unknown>
  support: number
  confidence: number
  llm_explanation?: string
  status: SuggestionStatus
  review_comment?: string
  created_at: string
}

// ============================================================
// ADVISOR FEEDBACK
// ============================================================
export type AdvisorDecisionType = 'ACCEPTED' | 'PENDING' | 'REJECTED'
export type OverrideType = 'POSITIVE' | 'NEGATIVE' | 'CONFIRM'

export interface LLMAnalysis {
  is_reliable: boolean
  quality_score: number
  reason_category: string
  mentions_missing_features: string[]
  summary: string
}

export interface AdvisorFeedbackCreate {
  client_file_id: number
  model_score: number
  model_decision: AdvisorDecisionType
  model_top_features?: Array<{ feature: string; value: number; shap_value: number }>
  advisor_decision: AdvisorDecisionType
  advisor_reason: string
  model_version?: string
}

export interface AdvisorFeedback {
  id: number
  client_file_id: number
  advisor_id: number
  model_score: number
  model_decision: AdvisorDecisionType
  advisor_decision: AdvisorDecisionType
  advisor_reason: string
  override_type: OverrideType
  llm_analysis?: LLMAnalysis
  is_reliable: boolean
  model_version?: string
  used_for_training: boolean
  created_at: string
}


// ============================================================
// MLOps & MODEL VERSIONS
// ============================================================
export type ModelVersionStatus = 'PENDING' | 'APPROVED' | 'ARCHIVED' | 'REJECTED'

export interface ModelMetrics {
  accuracy: number
  f1_macro?: number
  precision?: number
  recall?: number
  test_samples?: number
  train_samples?: number
  [key: string]: any
}

export interface ModelVersion {
  id: number
  version: string
  model_type: string
  description?: string
  training_dataset_size?: number
  metrics: ModelMetrics
  hyperparameters?: Record<string, any>
  file_path?: string
  is_active: boolean
  status: ModelVersionStatus
  trained_at: string
  trained_by?: number
  approved_at?: string
  approved_by?: number
  created_at: string
}

export interface MLOpsStatus {
  active_model: {
    version: string
    accuracy: number
    trained_at: string
  } | null
  model_versions: {
    total: number
    pending: number
  }
  rule_suggestions: {
    total: number
    pending: number
  }
  feedbacks: {
    unused_for_training: number
  }
  needs_attention: boolean
}

export interface MLOpsRunRequest {
  description?: string
  run_xgboost: boolean
  run_rule_learning: boolean
  rule_learning_min_confidence?: number
  rule_learning_min_support?: number
}

export interface MLOpsRunResponse {
  started_at: string
  finished_at?: string
  duration_seconds?: number
  overall_status: string
  xgboost?: any
  rule_learning?: any
  errors: string[]
}

// ============================================================
// AI EVALUATION — Pipeline Architecture C
// ============================================================
export interface RuleResult {
  rule_id:     number
  name:        string
  description?: string
  priority?:   number
  result:      boolean | null
}

export interface CalculationResult {
  rule_id:    number
  name:       string
  fields_set: string[]
}

export interface ScoringAdjustment {
  rule_id:     number
  name:        string
  delta:       number
  description?: string
}

export interface AnomalyDetected {
  rule_id:     number
  name:        string
  description?: string
}

export interface ValidationResult {
  passed:  boolean
  details: RuleResult[]
}

export interface CalculationDetails {
  details: CalculationResult[]
}

export interface SHAPExplanations {
  top_positive: FeatureContribution[]
  top_negative: FeatureContribution[]
}

// ─── Réponse complète /ai/evaluate-full ─────────────────
export interface EvaluateFullResponse {
  client_file_id:       number | null
  client_label_in_db:   string | null

  // Décision
  decision_recommended: 'ACCEPTED' | 'PENDING' | 'REJECTED' | null
  score_final:          number
  blocking_reason:      string | null
  pending_reason:       string | null
  stopped_at_step:      string | null

  // XGBoost
  ai_score:           number
  ai_category:        string | null
  ai_decision:        string | null
  model_prediction?:  string
  probabilities?:     {
    ACCEPTED: number
    PENDING:  number
    REJECTED: number
  }
  shap_explanations?: SHAPExplanations

  // Règles
  validation:           ValidationResult
  eligibility:          ValidationResult
  calculation:          CalculationDetails
  anomalies:            AnomalyDetected[]
  scoring_adjustments:  ScoringAdjustment[]
}

// ─── /ai/confirm-decision ────────────────────────────────
export interface ConfirmDecisionResponse {
  status:           string
  client_file_id:   number
  new_label:        string
  feedback_id:      number | null
  message:          string
}