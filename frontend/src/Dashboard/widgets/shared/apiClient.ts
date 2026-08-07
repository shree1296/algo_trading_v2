import axios from "axios";
import { API_BASE } from "../../../config/api";

/**
 * Shared axios instance for Dashboard widget API calls.
 * Base URL comes from the host app config (VITE_API_URL or localhost:8000).
 */
export const dashboardApiClient = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});
