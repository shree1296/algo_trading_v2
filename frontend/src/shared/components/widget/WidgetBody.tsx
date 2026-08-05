/**
 * ===============================================================
 * WidgetBody — Handles loading / empty / error / content states
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Every widget uses this to consistently render its four content states:
 *
 *   loading    → skeleton placeholder
 *   empty      → "No data" / custom empty state
 *   error      → error message with optional retry
 *   has data   → actual widget content
 *
 * P3.3 — Replaced inline hex colors with shared theme tokens.
 * P3.4 — Replaced hardcoded skeleton gradient with theme constants.
 *
 * ===============================================================
 */

import React, { type ReactNode } from "react";
import {
  COLOR_DANGER,
  COLOR_MUTED,
  COLOR_PANEL,
  COLOR_BORDER,
  COLOR_BADGE_RED_BG,
  COLOR_BADGE_RED_BORDER,
  COLOR_SKELETON_DARK,
  COLOR_SKELETON_LIGHT,
  RADIUS_MD,
  RADIUS_FULL,
  FONT_SIZE_LG,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  SPACING_MD,
  SPACING_3XL,
} from "../../theme/colors";

export interface WidgetBodyProps {
  /** Whether data is currently loading (shows skeleton). */
  loading: boolean;
  /** Whether data is empty (no results, no positions, etc.). */
  empty?: boolean;
  /** Error message if fetch failed. */
  error?: string | null;
  /** Custom skeleton UI to show during loading. */
  skeleton?: ReactNode;
  /** Custom empty state UI when data is absent. */
  emptyState?: ReactNode;
  /** Custom error UI when fetch fails. */
  errorFallback?: ReactNode;
  /** Callback for retry action. */
  onRetry?: () => void;
  /** Label for retry button. */
  retryLabel?: string;
  /** Children rendered when none of the above states match. */
  children: ReactNode;
}

/** Default skeleton with 6 metric blocks in a 2-column grid. */
export const DefaultSkeleton: React.FC = () => (
  <div
    style={{
      display: "grid",
      gridTemplateColumns: "1fr 1fr",
      gap: 6,
      flex: 1,
      alignContent: "start",
    }}
  >
    {Array.from({ length: 6 }).map((_, i) => {
      const skeletonGradient = `linear-gradient(
        90deg,
        ${COLOR_SKELETON_DARK} 25%,
        ${COLOR_SKELETON_LIGHT} 50%,
        ${COLOR_SKELETON_DARK} 75%
      )`;
      return (
        <div
          key={i}
          style={{
            border: `1px solid ${COLOR_BORDER}`,
            borderRadius: RADIUS_MD,
            background: COLOR_PANEL,
            padding: "6px 8px",
          }}
        >
          <div
            style={{
              width: "60%",
              height: 8,
              borderRadius: 4,
              background: skeletonGradient,
              backgroundSize: "200% 100%",
              animation: "skeleton-shimmer 1.5s ease-in-out infinite",
              marginBottom: 6,
            }}
          />
          <div
            style={{
              width: "80%",
              height: 14,
              borderRadius: 4,
              background: skeletonGradient,
              backgroundSize: "200% 100%",
              animation: "skeleton-shimmer 1.5s ease-in-out infinite",
            }}
          />
        </div>
      );
    })}
  </div>
);

/** Default empty state. */
export const DefaultEmptyState: React.FC<{ message?: string }> = ({
  message = "No data",
}) => (
  <div
    style={{
      flex: 1,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      color: COLOR_MUTED,
      fontSize: FONT_SIZE_LG,
      fontWeight: 700,
      textTransform: "uppercase",
      letterSpacing: "0.08em",
    }}
  >
    {message}
  </div>
);

/** Default error state. */
export const DefaultErrorState: React.FC<{
  message?: string;
  onRetry?: () => void;
  retryLabel?: string;
}> = ({ message = "Backend Error", onRetry, retryLabel = "Retry" }) => (
  <div
    style={{
      flex: 1,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      gap: SPACING_MD,
      padding: SPACING_3XL,
    }}
  >
    <div style={{ color: COLOR_DANGER, fontSize: 14 }}>⚠</div>
    <div
      style={{
        color: COLOR_DANGER,
        fontSize: FONT_SIZE_SM,
        fontWeight: 900,
        textTransform: "uppercase",
        letterSpacing: "0.08em",
      }}
    >
      {message}
    </div>
    {onRetry && (
      <button
        onClick={onRetry}
        style={{
          background: COLOR_BADGE_RED_BG,
          color: COLOR_DANGER,
          border: `1px solid ${COLOR_BADGE_RED_BORDER}`,
          borderRadius: RADIUS_FULL,
          padding: "6px 16px",
          fontSize: FONT_SIZE_SM,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.1em",
          cursor: "pointer",
        }}
      >
        {retryLabel}
      </button>
    )}
  </div>
);

const WidgetBody: React.FC<WidgetBodyProps> = ({
  loading,
  empty = false,
  error,
  skeleton,
  emptyState,
  errorFallback,
  onRetry,
  retryLabel,
  children,
}) => {
  if (loading) {
    return <>{skeleton || <DefaultSkeleton />}</>;
  }

  if (error) {
    return (
      <>
        {errorFallback || (
          <DefaultErrorState message={error} onRetry={onRetry} retryLabel={retryLabel} />
        )}
      </>
    );
  }

  if (empty) {
    return <>{emptyState || <DefaultEmptyState />}</>;
  }

  return <>{children}</>;
};

export default React.memo(WidgetBody);