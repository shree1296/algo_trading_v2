import React from "react";
import { SkeletonCard, SkeletonRow } from "./Skeleton";
import type { WidgetState } from "../types/widget-state";

interface StateOverlayProps {
  /** Current widget state. */
  state: WidgetState;
  /** Optional custom loading UI (defaults to SkeletonCard). */
  loadingFallback?: React.ReactNode;
  /** Optional custom stale UI (defaults to STALE badge + age). */
  staleFallback?: React.ReactNode;
  /** Optional custom disconnected UI (defaults to offline message). */
  disconnectedFallback?: React.ReactNode;
  /** Optional custom error UI (defaults to error message). */
  errorFallback?: React.ReactNode;
  /** Optional custom loading skeleton layout type. */
  skeletonType?: "card" | "row" | "text";
  /** Children are rendered when state is "live". */
  children: React.ReactNode;
}

function formatAge(age: number): string {
  if (age < 1000) return `${age}ms`;
  if (age < 60000) return `${Math.floor(age / 1000)}s`;
  const mins = Math.floor(age / 60000);
  const secs = Math.floor((age % 60000) / 1000);
  return `${mins}m ${secs}s`;
}

/**
 * StateOverlay — renders the correct UI based on widget state.
 *
 * Usage:
 *   <StateOverlay state={widgetState}>
 *     <LiveContent />
 *   </StateOverlay>
 */
const StateOverlay: React.FC<StateOverlayProps> = ({
  state,
  loadingFallback,
  staleFallback,
  disconnectedFallback,
  errorFallback,
  skeletonType = "card",
  children,
}) => {
  switch (state.status) {
    case "loading":
      return (
        <>
          {loadingFallback ?? (
            skeletonType === "row" ? (
              <div style={{ padding: "16px 0" }}>
                <SkeletonRow columns={4} />
                <SkeletonRow columns={4} />
                <SkeletonRow columns={4} />
              </div>
            ) : (
              <SkeletonCard rows={3} columns={2} />
            )
          )}
        </>
      );

    case "live":
      return <>{children}</>;

    case "stale":
      return (
        <div
          style={{
            position: "relative",
            height: "100%",
            display: "flex",
            flexDirection: "column",
          }}
        >
          {/* STALE banner */}
          <div
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              right: 0,
              zIndex: 10,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 8,
              padding: "3px 8px",
              background: "#F59E0B22",
              borderBottom: "1px solid #F59E0B44",
            }}
          >
            <span
              style={{
                color: "#F59E0B",
                fontSize: 8,
                fontWeight: 900,
                textTransform: "uppercase",
                letterSpacing: "0.12em",
              }}
            >
              ⚠ STALE
            </span>
            <span
              style={{
                color: "#94A3B8",
                fontSize: 8,
                fontFamily: "'JetBrains Mono', monospace",
              }}
            >
              Last Update {formatAge(state.age)} ago
            </span>
          </div>
          {staleFallback ?? (
            <div style={{ flex: 1, minHeight: 0, opacity: 0.5, pointerEvents: "none" }}>
              {children}
            </div>
          )}
        </div>
      );

    case "disconnected":
      return (
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            gap: 8,
            padding: 24,
          }}
        >
          {disconnectedFallback ?? (
            <>
              <div
                style={{
                  width: 32,
                  height: 32,
                  borderRadius: "50%",
                  border: "2px solid #EF4444",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <span style={{ color: "#EF4444", fontSize: 16 }}>!</span>
              </div>
              <div
                style={{
                  color: "#EF4444",
                  fontSize: 11,
                  fontWeight: 900,
                  textTransform: "uppercase",
                  letterSpacing: "0.08em",
                }}
              >
                Market Feed Offline
              </div>
              <button
                onClick={() => window.location.reload()}
                style={{
                  background: "#EF444420",
                  color: "#EF4444",
                  border: "1px solid #EF444444",
                  borderRadius: 999,
                  padding: "6px 16px",
                  fontSize: 9,
                  fontWeight: 900,
                  textTransform: "uppercase",
                  letterSpacing: "0.1em",
                  cursor: "pointer",
                }}
              >
                Reconnect...
              </button>
              {state.lastUpdate && (
                <div
                  style={{
                    color: "#64748B",
                    fontSize: 8,
                    fontFamily: "'JetBrains Mono', monospace",
                    marginTop: 4,
                  }}
                >
                  Last update: {new Date(state.lastUpdate).toLocaleTimeString()}
                </div>
              )}
            </>
          )}
        </div>
      );

    case "error":
      return (
        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            gap: 8,
            padding: 24,
          }}
        >
          {errorFallback ?? (
            <>
              <div style={{ color: "#EF4444", fontSize: 14 }}>⚠</div>
              <div
                style={{
                  color: "#EF4444",
                  fontSize: 10,
                  fontWeight: 900,
                  textTransform: "uppercase",
                  letterSpacing: "0.08em",
                }}
              >
                Backend Error
              </div>
              <div
                style={{
                  color: "#94A3B8",
                  fontSize: 9,
                  fontWeight: 700,
                  textAlign: "center",
                  maxWidth: 280,
                }}
              >
                {state.message}
              </div>
            </>
          )}
        </div>
      );
  }
};

export default StateOverlay;
