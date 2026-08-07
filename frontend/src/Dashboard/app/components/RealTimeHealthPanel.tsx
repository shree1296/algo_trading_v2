/**
 * RealTimeHealthPanel — re-export shim.
 *
 * The production implementation lives in
 * `Dashboard/widgets/RealTimeHealth/RealTimeHealthPanel.tsx` (backend-driven via
 * monitoring health + runtime). This shim keeps the existing layout import path.
 */
export { default } from '../../widgets/RealTimeHealth/RealTimeHealthPanel';
