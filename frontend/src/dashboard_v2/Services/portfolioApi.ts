/**
 * Re-export shim — delegates to consolidated dashboardApi.
 *
 * Keeps backward compatibility for any imports still pointing here.
 */
export { getDashboardPortfolio as fetchPortfolio } from "./dashboardApi";

