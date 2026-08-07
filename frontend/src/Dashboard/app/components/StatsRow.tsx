/**
 * StatsRow — re-export shim.
 *
 * The production implementation lives in
 * `Dashboard/widgets/StatsRow/StatsRow.tsx` (backend-driven via scanner status,
 * scanner candidates, and opportunity summary). This shim keeps the existing
 * layout import path intact.
 */
export { default } from '../../widgets/StatsRow/StatsRow';
