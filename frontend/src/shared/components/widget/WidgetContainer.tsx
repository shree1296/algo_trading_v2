/**
 * ===============================================================
 * WidgetContainer — Wraps every dashboard widget
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Provides consistent title, subtitle, refresh, latency, connection
 * badge, and timestamp for all widgets across the platform.
 *
 * P3.3 — Replaced inline hex colors with shared theme tokens.
 * P3.4 — Replaced dynamic color generation with theme constants.
 * P3.5 — Replaced inline spacing with spacing tokens.
 *
 * ===============================================================
 */

import React, { type ReactNode } from "react";
import type { ConnectionState } from "../../types/widget-state";
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
  COLOR_TEXT_WHITE,
  COLOR_CARD_BG,
  COLOR_CARD_BORDER,
  COLOR_BADGE_GREEN_BG,
  COLOR_BADGE_GREEN_BORDER,
  COLOR_BADGE_RED_BG,
  COLOR_BADGE_RED_BORDER,
  COLOR_BADGE_YELLOW_BG,
  COLOR_BADGE_YELLOW_BORDER,
  RADIUS_XL,
  RADIUS_FULL,
  SPACING_2XL,
  SPACING_MD,
  SPACING_XS,
  SPACING_XXS,
  SPACING_SM,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  FONT_MONO,
} from "../../theme/colors";

export interface WidgetContainerProps {
  title: string;
  subtitle?: string;
  latency?: number | null;
  lastUpdated?: number | null;
  connectionState?: ConnectionState;
  showConnectionBadge?: boolean;
  action?: ReactNode;
  children: ReactNode;
  style?: React.CSSProperties;
}

function ConnectionBadge(props: { state: ConnectionState }): React.ReactElement {
  const labels: Record<string, { label: string; color: string; bg: string; border: string }> = {
    connected: { label: "LIVE", color: COLOR_SUCCESS, bg: COLOR_BADGE_GREEN_BG, border: `1px solid ${COLOR_BADGE_GREEN_BORDER}` },
    reconnecting: { label: "RECONNECT", color: COLOR_WARNING, bg: COLOR_BADGE_YELLOW_BG, border: `1px solid ${COLOR_BADGE_YELLOW_BORDER}` },
    disconnected: { label: "OFFLINE", color: COLOR_DANGER, bg: COLOR_BADGE_RED_BG, border: `1px solid ${COLOR_BADGE_RED_BORDER}` },
    unavailable: { label: "OFFLINE", color: COLOR_DANGER, bg: COLOR_BADGE_RED_BG, border: `1px solid ${COLOR_BADGE_RED_BORDER}` },
  };
  const cfg = labels[props.state] || labels.connected;
  return React.createElement('span', {
    style: {
      background: cfg.bg,
      color: cfg.color,
      border: cfg.border,
      borderRadius: RADIUS_FULL,
      padding: `${SPACING_XXS}px ${SPACING_MD}px`,
      fontSize: FONT_SIZE_SM,
      fontWeight: 900,
      textTransform: 'uppercase',
      letterSpacing: '0.12em',
      lineHeight: 1.4,
      whiteSpace: 'nowrap',
    },
  }, cfg.label);
}

function LatencyBadge(props: { latency: number }): React.ReactElement {
  const color =
    props.latency < 30
      ? COLOR_SUCCESS
      : props.latency < 100
        ? COLOR_WARNING
        : COLOR_DANGER;

  const borderColor =
    props.latency < 30
      ? COLOR_BADGE_GREEN_BORDER
      : props.latency < 100
        ? COLOR_BADGE_YELLOW_BORDER
        : COLOR_BADGE_RED_BORDER;

  return React.createElement('span', {
    style: {
      color,
      border: `1px solid ${borderColor}`,
      borderRadius: RADIUS_FULL,
      padding: `${SPACING_XXS}px ${SPACING_SM}px`,
      fontSize: FONT_SIZE_XS,
      fontWeight: 900,
      fontFamily: FONT_MONO,
      whiteSpace: 'nowrap',
    },
  }, props.latency + 'ms');
}

function LastUpdated(props: { timestamp: number }): React.ReactElement {
  return React.createElement('span', {
    style: {
      color: COLOR_MUTED,
      fontSize: FONT_SIZE_XS,
      fontFamily: FONT_MONO,
      whiteSpace: 'nowrap',
    },
  }, new Date(props.timestamp).toLocaleTimeString());
}

const WidgetContainer: React.FC<WidgetContainerProps> = ({
  title,
  subtitle,
  latency,
  lastUpdated,
  connectionState = "connected",
  showConnectionBadge = true,
  action,
  children,
  style,
}) => {
  return React.createElement('section', {
    style: {
      background: COLOR_CARD_BG,
      border: `1px solid ${COLOR_CARD_BORDER}`,
      borderRadius: RADIUS_XL,
      padding: SPACING_2XL,
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
      ...style,
    },
  },
    React.createElement('header', {
      style: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: SPACING_MD,
        flexShrink: 0,
        gap: SPACING_MD,
      },
    },
      React.createElement('div', {
        style: {
          display: 'flex',
          flexDirection: 'column',
          gap: SPACING_XS,
          minWidth: 0,
        },
      },
        React.createElement('div', {
          style: {
            color: COLOR_TEXT_WHITE,
            fontSize: FONT_SIZE_MD,
            fontWeight: 900,
            textTransform: 'uppercase',
            letterSpacing: '1px',
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
          },
        }, title),
        subtitle
          ? React.createElement('div', {
            style: {
              color: COLOR_MUTED,
              fontSize: FONT_SIZE_XS,
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.06em',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
            },
          }, subtitle)
          : null,
      ),
      React.createElement('div', {
        style: {
          display: 'flex',
          alignItems: 'center',
          gap: SPACING_MD,
          flexShrink: 0,
        },
      },
        lastUpdated != null ? React.createElement(LastUpdated, { timestamp: lastUpdated }) : null,
        latency != null ? React.createElement(LatencyBadge, { latency }) : null,
        showConnectionBadge ? React.createElement(ConnectionBadge, { state: connectionState }) : null,
        action,
      ),
    ),
    children,
  );
};

export default React.memo(WidgetContainer);