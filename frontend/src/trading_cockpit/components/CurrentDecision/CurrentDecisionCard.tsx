import React from 'react';
import DashboardV2CurrentDecisionCard from '../../../dashboard_v2/components/CurrentDecisionCard';

/**
 * CurrentDecisionCard — Hero widget showing the current trade recommendation.
 *
 * Answers: Should I trade? YES / NO / WAIT / BUY CALL / BUY PUT
 *
 * Reuses the existing Dashboard V2 CurrentDecisionCard component
 * without modification. Single responsibility: current decision.
 */
const CurrentDecisionCard: React.FC = () => {
  return <DashboardV2CurrentDecisionCard />;
};

export default React.memo(CurrentDecisionCard);

