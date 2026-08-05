/**
 * ConnectionStateOverlay — Manages disconnected / stale / reconnecting overlay states.
 *
 * P3.3 — Replaced inline hex colors with shared theme tokens.
 * P3.5 — Replaced inline spacing with spacing tokens.
 */

import React, { type ReactNode } from "react";
import {
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
  COLOR_BADGE_RED_BG,
  COLOR_BADGE_RED_BORDER,
  COLOR_BADGE_YELLOW_BG,
  COLOR_BADGE_YELLOW_BORDER,
  RADIUS_FULL,
  FONT_SIZE_LG,
  FONT_SIZE_SM,
  FONT_SIZE_XS,
  FONT_MONO,
  SPACING_MD,
  SPACING_3XL,
  SPACING_XS,
  SPACING_XXS,
  SPACING_SM,
  SPACING_XL,
} from "../../theme/colors";

type ConnectionState = "connected" | "disconnected" | "reconnecting" | "unavailable";

export interface ConnectionStateOverlayProps {
  state: ConnectionState;
  isStale?: boolean;
  staleAge?: number;
  lastUpdate?: number | null;
  onReconnect?: () => void;
  staleDescription?: string;
  disconnectedDescription?: string;
  children: ReactNode;
}

function formatAge(age: number): string {
  if (age < 1000) return age + "ms";
  if (age < 60000) return Math.floor(age / 1000) + "s";
  const mins = Math.floor(age / 60000);
  const secs = Math.floor((age % 60000) / 1000);
  return mins + "m " + secs + "s";
}

function DisconnectedView(props: { description: string; onReconnect?: () => void; lastUpdate?: number | null }): React.ReactElement {
  return React.createElement('div', {
    style: {
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      gap: SPACING_MD,
      padding: SPACING_3XL,
    },
  },
    React.createElement('div', {
      style: {
        width: 32,
        height: 32,
        borderRadius: '50%',
        border: `2px solid ${COLOR_DANGER}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      },
    },
      React.createElement('span', { style: { color: COLOR_DANGER, fontSize: 16, fontWeight: 900 } }, '!'),
    ),
    React.createElement('div', {
      style: {
        color: COLOR_DANGER,
        fontSize: FONT_SIZE_LG,
        fontWeight: 900,
        textTransform: 'uppercase',
        letterSpacing: '0.08em',
      },
    }, props.description),
    props.onReconnect
      ? React.createElement('button', {
        onClick: props.onReconnect,
        style: {
          background: COLOR_BADGE_RED_BG,
          color: COLOR_DANGER,
          border: `1px solid ${COLOR_BADGE_RED_BORDER}`,
          borderRadius: RADIUS_FULL,
          padding: `${SPACING_SM}px ${SPACING_XL}px`,
          fontSize: FONT_SIZE_SM,
          fontWeight: 900,
          textTransform: 'uppercase',
          letterSpacing: '0.1em',
          cursor: 'pointer',
        },
      }, 'Reconnect...')
      : null,
    props.lastUpdate != null
      ? React.createElement('div', {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontFamily: FONT_MONO,
          marginTop: SPACING_XS,
        },
      }, 'Last update: ' + new Date(props.lastUpdate).toLocaleTimeString())
      : null,
  );
}

function ReconnectingView(): React.ReactElement {
  return React.createElement('div', {
    style: {
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      gap: SPACING_MD,
      padding: SPACING_3XL,
    },
  },
    React.createElement('div', {
      style: {
        width: 32,
        height: 32,
        borderRadius: '50%',
        border: `2px solid ${COLOR_WARNING}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      },
    },
      React.createElement('span', { style: { color: COLOR_WARNING, fontSize: 16, fontWeight: 900 } }, '\u27F3'),
    ),
    React.createElement('div', {
      style: {
        color: COLOR_WARNING,
        fontSize: FONT_SIZE_LG,
        fontWeight: 900,
        textTransform: 'uppercase',
        letterSpacing: '0.08em',
      },
    }, 'Reconnecting...'),
  );
}

function StaleView(props: { age: number; description?: string; children: ReactNode }): React.ReactElement {
  return React.createElement('div', {
    style: {
      position: 'relative',
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
    },
  },
    React.createElement('div', {
      style: {
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        zIndex: 10,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: SPACING_MD,
        padding: `${SPACING_XXS}px ${SPACING_MD}px`,
        background: COLOR_BADGE_YELLOW_BG,
        borderBottom: `1px solid ${COLOR_BADGE_YELLOW_BORDER}`,
      },
    },
      React.createElement('span', {
        style: {
          color: COLOR_WARNING,
          fontSize: FONT_SIZE_XS,
          fontWeight: 900,
          textTransform: 'uppercase',
          letterSpacing: '0.12em',
        },
      }, '\u26A0 STALE'),
      React.createElement('span', {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontFamily: FONT_MONO,
        },
      }, props.description || 'Last Update ' + formatAge(props.age) + ' ago'),
    ),
    React.createElement('div', {
      style: {
        flex: 1,
        minHeight: 0,
        opacity: 0.5,
        pointerEvents: 'none',
      },
    }, props.children),
  );
}

const ConnectionStateOverlay: React.FC<ConnectionStateOverlayProps> = ({
  state,
  isStale = false,
  staleAge = 0,
  lastUpdate,
  onReconnect,
  staleDescription,
  disconnectedDescription,
  children,
}) => {
  if (state === "disconnected" || state === "unavailable") {
    return React.createElement(DisconnectedView, {
      description: disconnectedDescription || "Market Feed Offline",
      onReconnect,
      lastUpdate,
    });
  }
  if (state === "reconnecting") {
    return React.createElement(ReconnectingView, null);
  }
  if (isStale) {
    return React.createElement(StaleView, {
      age: staleAge,
      description: staleDescription,
      children,
    } as any);
  }
  return React.createElement(React.Fragment, null, children);
};

export default React.memo(ConnectionStateOverlay);