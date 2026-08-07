/**
 * PipelineStatus — re-export shim.
 *
 * The production implementation lives in
 * `Dashboard/widgets/TradingObjective/PipelineStatus.tsx` (backend-driven via
 * GET /api/v1/current-decision). This shim keeps the existing layout path.
 */
export { default } from '../../widgets/TradingObjective/PipelineStatus';
