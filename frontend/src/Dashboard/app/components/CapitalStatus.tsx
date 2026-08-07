/**
 * CapitalStatusPanel — re-export shim.
 *
 * The production implementation lives in
 * `Dashboard/widgets/CapitalStatus/CapitalStatusPanel.tsx` (backend-driven via
 * GET /api/v2/portfolio/capital). This shim keeps the existing layout import
 * path intact.
 */
export { default } from '../../widgets/CapitalStatus/CapitalStatusPanel';
