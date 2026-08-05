import { useEffect, useRef } from "react";

export default function useScannerStream(
  onMessage: (data: any) => void,
) {
  const reconnectTimeoutRef = useRef<number | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let isMounted = true;
    let retryCount = 0;
    const maxRetries = 10;

    const connect = () => {
      if (!isMounted) return;

      const wsHost = window.location.hostname === "127.0.0.1" ? "localhost" : window.location.hostname;
      const protocol = window.location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${protocol}://${wsHost}:8000/api/v1/ws/scanner`);
      wsRef.current = ws;

      ws.onopen = () => {
        retryCount = 0;
        // eslint-disable-next-line no-console
        console.log("Scanner WebSocket Connected");
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          onMessage(data);
        } catch (error) {
          // eslint-disable-next-line no-console
          console.error("Failed to parse scanner websocket message", error);
        }
      };

      ws.onclose = () => {
        // eslint-disable-next-line no-console
        console.log("Scanner WebSocket Closed");
        if (!isMounted) return;
        if (retryCount < maxRetries) {
          const delay = Math.min(1000 * 2 ** retryCount, 5000);
          retryCount += 1;
          reconnectTimeoutRef.current = window.setTimeout(connect, delay);
        }
      };

      ws.onerror = () => {
        // eslint-disable-next-line no-console
        console.warn("Scanner WebSocket Error");
      };
    };

    connect();

    return () => {
      isMounted = false;
      if (reconnectTimeoutRef.current !== null) {
        window.clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [onMessage]);
}

