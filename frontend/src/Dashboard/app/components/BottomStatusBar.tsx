import React from 'react';
import CapitalStatusPanel from '@/app/components/CapitalStatusPanel';
import AiInsightsPanel from '@/app/components/AiInsightsPanel';
import RealTimeHealthPanel from '@/app/components/RealTimeHealthPanel';
import SessionInfoPanel from '@/app/components/SessionInfoPanel';

export default function BottomPanels() {
  return (
<div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-2">
      <CapitalStatusPanel />
      <AiInsightsPanel />
      <RealTimeHealthPanel />
      <SessionInfoPanel />
    </div>
  );
}