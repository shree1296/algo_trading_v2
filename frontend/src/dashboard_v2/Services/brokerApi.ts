/**
 * Re-export shim — delegates to consolidated dashboardApi.
 *
 * Keeps backward compatibility for any imports still pointing here.
 */
export {
  getDashboardBrokerStatus as fetchBrokerConnectionStatus,
  type DashboardBrokerConnectionStatus as BrokerConnectionStatus,
} from "./dashboardApi";
