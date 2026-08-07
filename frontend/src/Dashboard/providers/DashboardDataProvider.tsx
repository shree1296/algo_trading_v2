import React, { createContext, useContext, useState, useCallback } from 'react'
import { useDashboard } from '../hooks/useDashboard'
import type { DashboardData, DashboardLoadingStates } from '../types/dashboard.types'

interface DashboardContextValue {
  data: DashboardData
  loading: DashboardLoadingStates
  selectedOpportunityId: string
  selectOpportunity: (id: string) => void
  assetFilter: string
  setAssetFilter: (a: string) => void
}

const DashboardContext = createContext<DashboardContextValue | null>(null)

export const DashboardDataProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { data, loading } = useDashboard()
  const [selectedOpportunityId, setSelected] = useState<string>(data.pool.opportunities[0]?.id ?? '')
  const [assetFilter, setAssetFilter] = useState<string>('All')

  const selectOpportunity = useCallback((id: string) => setSelected(id), [])

  return (
    <DashboardContext.Provider
      value={{ data, loading, selectedOpportunityId, selectOpportunity, assetFilter, setAssetFilter }}
    >
      {children}
    </DashboardContext.Provider>
  )
}

export function useDashboardContext(): DashboardContextValue {
  const ctx = useContext(DashboardContext)
  if (!ctx) throw new Error('useDashboardContext must be used within DashboardDataProvider')
  return ctx
}
