import React from 'react';
import KPICards from './KPICards';
import OrdersTable from './OrdersTable';
import LiveScanner from './LiveScanner';
import NiftyCard from './NiftyCard';
import BankNiftyCard from './BankNiftyCard';

const Dashboard: React.FC = () => {
  return (
    <div className="flex flex-col gap-8 p-8 bg-white">
      {/* Step 2: KPI Section */}
      <KPICards />
      
      {/* Step 3: Orders Section */}
      <OrdersTable />
      
      {/* Step 4: Live Scanner */}
      <LiveScanner />
      
      {/* Steps 5-8: Index Analytics & Option Chains */}
      <div className="grid grid-cols-1 2xl:grid-cols-2 gap-6">
        <NiftyCard />
        <BankNiftyCard />
      </div>
    </div>
  );
};

export default Dashboard;