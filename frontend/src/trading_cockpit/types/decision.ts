/** Winning edge types for the Winning Edge Panel */

export interface WinningEdge {
  /** Expected value of the trade */
  expectedValue: number | null;
  /** Win percentage */
  winPercent: number | null;
  /** Loss percentage */
  lossPercent: number | null;
  /** Average win amount */
  averageWin: number | null;
  /** Average loss amount */
  averageLoss: number | null;
  /** Kelly criterion percentage */
  kellyPercent: number | null;
  /** Risk score (0-100) */
  riskScore: number | null;
  /** Reward score (0-100) */
  rewardScore: number | null;
  /** Historical edge percentage */
  historicalEdge: number | null;
  /** Today's edge percentage */
  todayEdge: number | null;
  /** Current regime edge percentage */
  regimeEdge: number | null;
  /** Scanner agreement percentage */
  scannerAgreement: number | null;
  /** Brain score (0-100) */
  brainScore: number | null;
}

/** AI Reasoning types — mirrors backend ExplainabilityEngine.get_current_reasoning() */

export interface AIReasoning {
  /** Overall human-readable explanation */
  explanation: string;
  /** Why the probability was computed */
  probability_explanation: string | null;
  /** Confidence explanation */
  confidence_explanation: string | null;
  /** Scanner agreement explanation */
  scanner_explanation: string | null;
  /** Risk view */
  risk_explanation: string | null;
  /** Execution readiness */
  execution_explanation: string | null;
  /** Feature importance map */
  feature_importance: Record<string, unknown> | null;
  /** Prediction trace */
  prediction_trace: Record<string, unknown> | null;
  /** Institutional reason labels */
  reasons: string[];
  /** AI model version */
  model_version: string | null;
  /** Timestamp of the reasoning */
  timestamp: string | null;
  /** Decision state */
  state: string;
  /** Action (BUY_CALL / BUY_PUT / etc.) */
  action: string;
  /** Probability */
  probability: number | null;
  /** Confidence */
  confidence: number | null;
  /** Risk status */
  risk: string;
  /** Rejected-by stage */
  rejected_by: string | null;
  /** Rejection reason */
  rejection_reason: string | null;
}
