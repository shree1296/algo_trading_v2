import { usePolling } from "./usePolling";
import { getEventBus } from "../services/monitoringApi";

const DEFAULT = {
  status: "", timestamp: "", publishedEvents: 0, consumedEvents: 0, queueDepth: 0,
  averageDelayMs: null, droppedEvents: 0, slowConsumers: 0, fastestConsumer: "N/A",
  lastEvent: null, lastEventTimestamp: null, registeredEvents: [], subscriberCount: 0, queueHealthy: true,
};

export function useEventBus() {
  return usePolling(getEventBus, 1000, DEFAULT);
}
