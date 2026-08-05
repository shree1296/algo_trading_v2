/**
 * Shared Widget Infrastructure — Barrel Export
 *
 * Every dashboard widget uses these components for consistent
 * loading, stale, disconnected, and error state rendering.
 */
export { default as WidgetContainer } from "./WidgetContainer";
export type { WidgetContainerProps } from "./WidgetContainer";

export { default as WidgetBody, DefaultSkeleton, DefaultEmptyState, DefaultErrorState } from "./WidgetBody";
export type { WidgetBodyProps } from "./WidgetBody";

export { default as ConnectionStateOverlay } from "./ConnectionStateOverlay";
export type { ConnectionStateOverlayProps } from "./ConnectionStateOverlay";
