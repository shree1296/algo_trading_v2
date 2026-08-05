import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  BarChart3,
  PieChart,
  BrainCircuit,
  FlaskConical,
  ShieldCheck,
  Wifi,
  WifiOff,
  Server,
  Clock,
} from 'lucide-react';
import axios from 'axios';
import { API_BASE } from '../config/api';

const Sidebar: React.FC = () => {
  const [backendReachable, setBackendReachable] = useState(false);
  const [backendVersion, setBackendVersion] = useState('--');
  const [feedConnected, setFeedConnected] = useState(false);
  const [refreshTime, setRefreshTime] = useState<string>(new Date().toLocaleTimeString('en-IN', { hour12: false }));

  // Periodic health check (read-only GET)
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const resp = await axios.get(`${API_BASE}/api/v1/system/health`);
        const d = resp.data;
        setBackendReachable(true);
        setBackendVersion(String(d.version ?? d.build ?? '--'));
        setFeedConnected(Boolean(d.ws_connected ?? false));
      } catch {
        setBackendReachable(false);
      }
      setRefreshTime(new Date().toLocaleTimeString('en-IN', { hour12: false }));
    };

    checkHealth();
    const interval = setInterval(checkHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  const navItems = [
    { name: 'Trading Cockpit', path: '/', icon: <LayoutDashboard size={16} /> },
    { name: 'Option Analytics', path: '/option-analytics', icon: <BarChart3 size={16} /> },
    { name: 'Portfolio', path: '/portfolio', icon: <PieChart size={16} /> },
    { name: 'AI Learning', path: '/ai-learning', icon: <BrainCircuit size={16} /> },
    { name: 'Backtesting', path: '/backtesting', icon: <FlaskConical size={16} /> },
    { name: 'System Monitor', path: '/monitoring', icon: <Server size={16} /> },
  ];

  return (
    <div className="w-56 h-screen flex-shrink-0 bg-slate-50 border-r border-slate-200 flex flex-col text-slate-700 font-sans shadow-sm overflow-hidden pr-1">
      {/* Header */}
      <div className="p-3 border-b border-slate-200">
        <div className="flex items-center gap-2 text-emerald-500 mb-0.5">
          <ShieldCheck size={16} />
          <h1 className="text-sm font-bold tracking-tight text-slate-900 whitespace-nowrap">ALGO TRADING V2</h1>
        </div>
        <p className="text-[8px] text-slate-500 uppercase tracking-widest font-semibold">Institutional Grade Terminal</p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-3 px-2 space-y-0.5 overflow-y-auto">
        {navItems.map((item) => (
          <NavLink
            key={item.name}
            to={item.path}
            className={({ isActive }: { isActive: boolean }) => `
              flex items-center gap-3 px-3 py-2 rounded-lg transition-all duration-200
              ${isActive 
                ? 'bg-emerald-50 text-emerald-600 border border-emerald-200 shadow-sm' 
                : 'hover:bg-slate-200 hover:text-slate-900'}
            `}
          >
            {item.icon}
            <span className="font-medium text-sm">{item.name}</span>
          </NavLink>
        ))}
      </nav>

      {/* Bottom Section */}
      <div className="p-3 border-t border-slate-200 space-y-3 bg-white">
        
        {/* Status Section */}
        <div className="space-y-2">
          <div className="flex items-center justify-between px-1">
            <span className="text-[10px] text-slate-500 uppercase font-bold flex items-center gap-1">
              <Server size={10} />
              Backend
            </span>
            <div className="flex items-center gap-1.5">
              <div className={`h-1.5 w-1.5 rounded-full ${backendReachable ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500'}`} />
              <span className={`text-[10px] font-bold uppercase ${backendReachable ? 'text-emerald-500' : 'text-rose-500'}`}>
                {backendReachable ? 'Connected' : 'Down'}
              </span>
            </div>
          </div>

          <div className="flex items-center justify-between px-1">
            <span className="text-[10px] text-slate-500 uppercase font-bold flex items-center gap-1">
              <Wifi size={10} />
              Feed
            </span>
            <div className="flex items-center gap-1.5">
              {feedConnected ? <Wifi size={12} className="text-emerald-500" /> : <WifiOff size={12} className="text-amber-500" />}
              <span className={`text-[10px] font-bold uppercase ${feedConnected ? 'text-emerald-500' : 'text-amber-500'}`}>
                {feedConnected ? 'Live' : 'Disconnected'}
              </span>
            </div>
          </div>

          <div className="flex items-center justify-between px-1">
            <span className="text-[10px] text-slate-500 uppercase font-bold flex items-center gap-1">
              <Clock size={10} />
              Refresh
            </span>
            <span className="text-[10px] font-mono text-slate-400">{refreshTime}</span>
          </div>

          <div className="flex items-center justify-between px-1">
            <span className="text-[10px] text-slate-500 uppercase font-bold flex items-center gap-1">
              <Server size={10} />
              Build
            </span>
            <span className="text-[10px] font-mono font-bold text-slate-600">{backendVersion}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Sidebar;