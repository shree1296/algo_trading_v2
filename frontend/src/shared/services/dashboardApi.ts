import axios from "axios";
import { API_BASE } from "../../config/api";
import type { MarketStatusPayload } from "../types/dashboard";
import type { DashboardBrokerConnectionStatus } from "../types/broker";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
});

export async function getDashboardHeader(): Promise<MarketStatusPayload> {
  const resp = await api.get("/api/v1/dashboard/header");
  return resp.data;
}

export async function getDashboardBrokerStatus(): Promise<DashboardBrokerConnectionStatus> {
  const resp = await api.get<DashboardBrokerConnectionStatus>(
    "/api/v1/broker/connection-status"
  );
  return resp.data;
}
