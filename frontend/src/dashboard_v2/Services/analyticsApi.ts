/**
 * Re-export shim — delegates to consolidated dashboardApi.
 *
 * Keeps backward compatibility for any imports still pointing here.
 */
export { getDashboardAnalytics as getAnalytics } from "./dashboardApi";
