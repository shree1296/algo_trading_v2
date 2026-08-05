export interface CalibrationPoint {
  predictedConfidence: number;
  actualSuccess: number;
  calibrationError: number;
  overconfidence: boolean;
  underconfidence: boolean;
}

export interface ConfidenceCalibrationResponse {
  calibration: CalibrationPoint[];
  overallCalibrationError: number;
  overconfidenceBias: number;
  underconfidenceBias: number;
  updatedAt: string;
}
