import { createContext, useState, useCallback, useMemo, type ReactNode } from "react";

export interface OptionAnalyticsContextValue {
  instrument: string;
  expiry: string;
  setInstrument: (inst: string) => void;
  setExpiry: (exp: string) => void;
  availableInstruments: string[];
  availableExpiries: string[];
}

export const OptionAnalyticsContext = createContext<OptionAnalyticsContextValue | null>(null);

const DEFAULT_INSTRUMENTS = ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"];
const DEFAULT_EXPIRIES = ["nearest", "current", "next", "far"];

export function OptionAnalyticsProvider({ children }: { children: ReactNode }) {
  const [instrument, setInstrumentState] = useState("NIFTY");
  const [expiry, setExpiryState] = useState("nearest");
  const [availableInstruments] = useState(DEFAULT_INSTRUMENTS);
  const [availableExpiries] = useState(DEFAULT_EXPIRIES);

  const setInstrument = useCallback((inst: string) => {
    setInstrumentState(inst);
  }, []);

  const setExpiry = useCallback((exp: string) => {
    setExpiryState(exp);
  }, []);

  const value = useMemo<OptionAnalyticsContextValue>(
    () => ({ instrument, expiry, setInstrument, setExpiry, availableInstruments, availableExpiries }),
    [instrument, expiry, setInstrument, setExpiry, availableInstruments, availableExpiries]
  );

  return <OptionAnalyticsContext.Provider value={value}>{children}</OptionAnalyticsContext.Provider>;
}
