import { Routes, Route, Navigate } from 'react-router-dom';
import DashboardV2 from './DashboardV2';

export default function DashboardV2Routes() {
  return (
    <Routes>
      <Route path="/dashboard-v2" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/scanner" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/probability" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/orders" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/portfolio" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/analytics" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/learning" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/settings" element={<DashboardV2 />} />
      <Route path="/dashboard-v2/support" element={<DashboardV2 />} />
      <Route path="*" element={<Navigate to="/dashboard-v2" replace />} />
    </Routes>
  );
}

