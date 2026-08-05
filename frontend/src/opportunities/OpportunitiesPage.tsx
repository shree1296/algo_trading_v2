import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import OpportunityKPIBar from "./components/KPIBar/OpportunityKPIBar";
import OpportunityFiltersBar from "./components/Filters/OpportunityFiltersBar";
import OpportunityTable from "./components/OpportunityTable/OpportunityTable";
import OpportunityDrawer from "./components/OpportunityDrawer/OpportunityDrawer";
import { useOpportunityFilters } from "./hooks/useOpportunityFilters";

export default function OpportunitiesPage() {
  const { filters, setFilter, resetFilters } = useOpportunityFilters();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSelect = useCallback((id: string | null) => {
    setSelectedId(id);
  }, []);

  const handleCloseDrawer = useCallback(() => {
    setSelectedId(null);
  }, []);

  return (
    <div
      style={{
        height: "100%",
        width: "100%",
        background: "#050A14",
        color: "#F8FAFC",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
          padding: "0 14px",
        }}
      >
        <OpportunityKPIBar />
        <OpportunityFiltersBar
          filters={filters}
          onFilterChange={setFilter}
          onReset={resetFilters}
        />
        <div style={{ flex: 1, display: "flex", gap: 0, overflow: "hidden" }}>
          <div style={{ flex: 1, overflow: "hidden" }}>
            <OpportunityTable
              filters={filters}
              selectedId={selectedId}
              onSelect={handleSelect}
            />
          </div>
          {selectedId && (
            <OpportunityDrawer
              opportunityId={selectedId}
              onClose={handleCloseDrawer}
            />
          )}
        </div>
      </div>
    </div>
  );
}
