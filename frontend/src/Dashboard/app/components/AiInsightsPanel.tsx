/**
 * AiInsightsPanel — re-export shim.
 *
 * The Dashboard module's `BottomStatusBar.tsx` imports this component from
 * `@/app/components/AiInsightsPanel`. The actual implementation lives in
 * `AIInsights.tsx`. This shim completes the import path without modifying
 * the existing Dashboard file.
 */
export { default } from './AIInsights';
