import axios from "axios";
import { API_BASE } from "../../config/api";
import type { WebSocketStatusResponse } from "../types/websocket";

const api = axios.create({ baseURL: API_BASE, timeout: 15000 });

export async function getWebSocketStatus(): Promise<WebSocketStatusResponse> {
  const resp = await api.get("/api/v1/monitoring/projection");
  return resp.data.websocket;
}
