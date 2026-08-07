# PRODUCTION DASHBOARD REDESIGN — FRONTEND DEAD-CODE CLEANUP

## Status
Approved scope (stabilization phase — delete only provably dead/duplicated code).

## Steps

### Step 1 — Verify zero consumers for each deletion target
- [x] `rg.exe` widget/ → 0 external imports
- [x] `rg.exe` Skeleton/StateOverlay → only dead widget/ dir
- [x] `rg.exe` theme/colors → 0 external consumers
- [x] `rg.exe` useConnectionState → 0 consumers
- [x] `rg.exe` useStaleDetection → 0 consumers
- [x] `rg.exe` widget-state → **KEEP** (ConnectionState used by feed.ts + MarketStreamProvider — production)
- [x] `rg.exe` PollingCacheProvider/usePollingCache → 0 consumers (usePolling has own cache)

### Step 2 — Delete dead shared UI infrastructure
- [x] Delete `shared/components/widget/` (8 files)
- [x] Delete `shared/components/Skeleton.tsx`
- [x] Delete `shared/components/StateOverlay.tsx`
- [x] Delete `shared/theme/colors.ts`
- [x] Delete `shared/hooks/useConnectionState.ts`
- [x] Delete `shared/hooks/useStaleDetection.ts`
- [x] KEEP `shared/types/widget-state.ts` (ConnectionState used by production feed.ts + MarketStreamProvider)

### Step 3 — Remove PollingCacheProvider (duplicate infrastructure)
- [x] Delete `shared/providers/PollingCacheProvider.tsx`
- [x] Update `DashboardProvider.tsx` to remove wrapper

### Step 4 — Verify no regressions
- [x] `rg.exe` zero references to any deleted module
- [x] `npx tsc -b --noEmit` passes (TSC_EXIT:0)
- [x] `npm run build` passes (BUILD_EXIT:0)
