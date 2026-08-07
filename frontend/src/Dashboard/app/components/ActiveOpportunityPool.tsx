/**
 * ActiveOpportunityPool — re-export shim.
 *
 * The production implementation lives in
 * `Dashboard/widgets/OpportunityPool/ActiveOpportunityPool.tsx` (backend-driven
 * via GET /api/v1/opportunities and GET /api/v1/opportunities/summary).
 * This shim keeps the existing layout import path intact.
 */
export { default } from '../../widgets/OpportunityPool/ActiveOpportunityPool';
