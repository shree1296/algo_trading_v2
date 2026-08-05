import axios from "axios";
import { API_BASE } from "../../config/api";
import type { Opportunity, OpportunitySummary, OpportunityDetail } from "../types/opportunity";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

/** GET /opportunities — backend-ranked list */
export async function getOpportunities(): Promise<Opportunity[]> {
  const resp = await api.get<Opportunity[]>("/api/v1/opportunities");
  return resp.data;
}

/** GET /opportunities/summary */
export async function getOpportunitySummary(): Promise<OpportunitySummary> {
  const resp = await api.get<OpportunitySummary>("/api/v1/opportunities/summary");
  return resp.data;
}

/** GET /opportunities/{id} */
export async function getOpportunityDetail(id: string): Promise<OpportunityDetail> {
  const resp = await api.get<OpportunityDetail>(`/api/v1/opportunities/${id}`);
  return resp.data;
}

/** GET /opportunities/{id}/risk */
export async function getOpportunityRisk(id: string): Promise<OpportunityDetail['risk']> {
  const resp = await api.get<OpportunityDetail['risk']>(`/api/v1/opportunities/${id}/risk`);
  return resp.data;
}

/** GET /opportunities/{id}/technical */
export async function getOpportunityTechnical(id: string): Promise<OpportunityDetail['technical']> {
  const resp = await api.get<OpportunityDetail['technical']>(`/api/v1/opportunities/${id}/technical`);
  return resp.data;
}

/** GET /opportunities/{id}/history */
export async function getOpportunityHistory(id: string): Promise<OpportunityDetail['history']> {
  const resp = await api.get<OpportunityDetail['history']>(`/api/v1/opportunities/${id}/history`);
  return resp.data;
}

/** GET /opportunities/{id}/execution */
export async function getOpportunityExecution(id: string): Promise<OpportunityDetail['execution']> {
  const resp = await api.get<OpportunityDetail['execution']>(`/api/v1/opportunities/${id}/execution`);
  return resp.data;
}
