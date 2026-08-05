import { createContext, useState, useCallback, useMemo, type ReactNode } from "react";

export interface MonitoringContextValue {
  refreshPaused: boolean;
  autoScroll: boolean;
  paused: boolean;
  setRefreshPaused: (paused: boolean) => void;
  setAutoScroll: (scroll: boolean) => void;
  setPaused: (paused: boolean) => void;
  logFilter: string;
  logLevel: string;
  logComponent: string;
  setLogFilter: (f: string) => void;
  setLogLevel: (l: string) => void;
  setLogComponent: (c: string) => void;
}

export const MonitoringContext = createContext<MonitoringContextValue | null>(null);

export function MonitoringProvider({ children }: { children: ReactNode }) {
  const [refreshPaused, setRefreshPaused] = useState(false);
  const [autoScroll, setAutoScroll] = useState(true);
  const [paused, setPaused] = useState(false);
  const [logFilter, setLogFilter] = useState("");
  const [logLevel, setLogLevel] = useState("");
  const [logComponent, setLogComponent] = useState("");

  const value = useMemo<MonitoringContextValue>(
    () => ({
      refreshPaused, setRefreshPaused,
      autoScroll, setAutoScroll,
      paused, setPaused,
      logFilter, setLogFilter,
      logLevel, setLogLevel,
      logComponent, setLogComponent,
    }),
    [refreshPaused, autoScroll, paused, logFilter, logLevel, logComponent]
  );

  return <MonitoringContext.Provider value={value}>{children}</MonitoringContext.Provider>;
}
