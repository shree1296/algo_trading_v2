/**
 * CapitalStatusPanel — re-export shim.
 *
 * The Dashboard module's `BottomStatusBar.tsx` imports this component from
 * `@/app/components/CapitalStatusPanel`. The actual implementation lives in
 * `CapitalStatus.tsx`. This shim completes the import path without modifying
 * the existing Dashboard file.
 */
export { default } from './CapitalStatus';
