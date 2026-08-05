import React from 'react';
import IndexCardsRow from '../IndexCardsRow';

/**
 * KPIBar — Market overview at the top of Trading Cockpit.
 *
 * Renders IndexCardsRow (NIFTY, BANKNIFTY, SENSEX, FINNIFTY).
 * Market Summary is rendered separately in the TradingCockpit layout.
 */
const KPIBar: React.FC = () => {
  return (
    <section>
      <IndexCardsRow />
    </section>
  );
};

export default React.memo(KPIBar);
