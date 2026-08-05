import { useEffect, useRef } from "react";

export type SseMessage = {
  event_type?: string;
  payload?: any;
  rows?: any[];
  [key: string]: any;
};

export default function useScannerSseStream(onMessage: (data: SseMessage) => void) {
  const pollIntervalRef = useRef<number | null>(null);

  useEffect(() => {
    let isMounted = true;

    const host = window.location.hostname === "127.0.0.1" ? "localhost" : window.location.hostname;
    const protocol = window.location.protocol === "https:" ? "https" : "http";
    const url = `${protocol}://${host}:8000/debug/scanner`;

    const poll = async () => {
      try {
        const resp = await fetch(url, { method: "GET" });
        if (!resp.ok) return;
        const json = await resp.json();
        if (!isMounted) return;
        onMessage(json as any);
      } catch (err) {
        // eslint-disable-next-line no-console
        console.warn("Scanner poll error", err);
      }
    };

    // Initial poll + periodic polling.
    poll();
    pollIntervalRef.current = window.setInterval(poll, 2000);

    return () => {
      isMounted = false;
      if (pollIntervalRef.current !== null) {
        window.clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    };
  }, [onMessage]);
}


