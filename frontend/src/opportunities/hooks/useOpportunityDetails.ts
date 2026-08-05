import { useState, useEffect, useCallback } from "react";
import type { OpportunityDetail } from "../types/opportunity";
import {
  getOpportunityDetail,
  getOpportunityRisk,
  getOpportunityTechnical,
  getOpportunityHistory,
  getOpportunityExecution,
} from "../services/opportunityApi";

export interface OpportunityDetailsState {
  detail: OpportunityDetail | null;
  risk: OpportunityDetail['risk'] | null;
  technical: OpportunityDetail['technical'] | null;
  history: OpportunityDetail['history'] | null;
  execution: OpportunityDetail['execution'] | null;
  loading: boolean;
  error: string | null;
}

export function useOpportunityDetails(opportunityId: string | null) {
  const [state, setState] = useState<OpportunityDetailsState>({
    detail: null,
    risk: null,
    technical: null,
    history: null,
    execution: null,
    loading: false,
    error: null,
  });

  const fetchAll = useCallback(async (id: string) => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      const [detail, risk, technical, history, execution] = await Promise.all([
        getOpportunityDetail(id),
        getOpportunityRisk(id),
        getOpportunityTechnical(id),
        getOpportunityHistory(id),
        getOpportunityExecution(id),
      ]);

      setState({
        detail,
        risk,
        technical,
        history,
        execution,
        loading: false,
        error: null,
      });
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      setState((prev) => ({ ...prev, loading: false, error: msg }));
    }
  }, []);

  useEffect(() => {
    if (opportunityId) {
      fetchAll(opportunityId);
    } else {
      setState({ detail: null, risk: null, technical: null, history: null, execution: null, loading: false, error: null });
    }
  }, [opportunityId, fetchAll]);

  return state;
}
