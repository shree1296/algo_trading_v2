import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE } from '../config/api';
import { 
  Wallet, 
  Activity, 
  Target, 
  Percent, 
  Brain, 
  Award 
} from 'lucide-react';

interface Stats {
  available_capital: number;
  scanner_signals: number;
  ready_signals: number;
  average_winrate: number;
  ai_learning_score: number;
  best_winrate: number;
}

const KPICards: React.FC = () => {
  const [stats, setStats] = useState<Stats>({
    available_capital: 0,
    scanner_signals: 0,
    ready_signals: 0,
    average_winrate: 0,
    ai_learning_score: 0,
    best_winrate: 0
  });
  const [isInitialLoad, setIsInitialLoad] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const response = await axios.get(`${API_BASE}/debug/dashboard`);
        const d = response?.data?.data ?? response?.data ?? {};

        // Map to dashboard schema
        // Note: dashboard does not currently expose winrate/best/learning score, so keep them null-ish.
        // UI renders 0 while backend exposes explicit fields later.
        setStats({
          available_capital: Number(d?.capital?.available ?? 0) || 0,
          scanner_signals: Number(d?.scanner?.scanned ?? 0) || 0,
          ready_signals: Number((d?.predictions?.waiting ?? 0) as number) || 0,
          average_winrate: Number((d?.learning?.accuracy ?? 0) as number) || 0,
          ai_learning_score: Number(d?.learning?.accuracy ?? 0) || 0,
          best_winrate: Number((d?.learning?.accuracy ?? 0) as number) || 0,
        });
        setError(null);
        if (isInitialLoad) setIsInitialLoad(false);
      } catch (error) {
        console.error("Error fetching KPI stats:", error);
        setError('Unable to load dashboard metrics');
        if (isInitialLoad) setIsInitialLoad(false);
      }
    };

    fetchStats();
    const interval = setInterval(fetchStats, 2000);
    return () => clearInterval(interval);
  }, [isInitialLoad]);

  const cards = [
    { 
      label: 'Available Capital', 
      value: isInitialLoad ? 'Loading...' : error ? '—' : `₹${(stats.available_capital || 0).toLocaleString()}`, 
      color: 'text-blue-600', 
      bg: 'bg-blue-50', 
      border: 'border-blue-100',
      icon: <Wallet size={18} /> 
    },
    { 
      label: 'Scanner Signals', 
      value: isInitialLoad ? 'Loading...' : error ? '—' : stats.scanner_signals, 
      color: 'text-cyan-600', 
      bg: 'bg-cyan-50', 
      border: 'border-cyan-100',
      icon: <Activity size={18} /> 
    },
    { 
      label: 'Ready Signals', 
      value: isInitialLoad ? 'Loading...' : error ? '—' : stats.ready_signals, 
      color: 'text-emerald-600', 
      bg: 'bg-emerald-50', 
      border: 'border-emerald-100',
      icon: <Target size={18} /> 
    },
    { 
      label: 'Average Win Rate', 
      value: isInitialLoad ? 'Loading...' : error ? '—' : `${stats.average_winrate}%`, 
      color: 'text-emerald-600', 
      bg: 'bg-emerald-50', 
      border: 'border-emerald-100',
      icon: <Percent size={18} /> 
    },
    { 
      label: 'AI Learning Score', 
      value: isInitialLoad ? 'Loading...' : error ? '—' : stats.ai_learning_score, 
      color: 'text-slate-600', 
      bg: 'bg-slate-50', 
      border: 'border-slate-200',
      icon: <Brain size={18} /> 
    },
    { 
      label: 'Best Win Rate', 
      value: isInitialLoad ? 'Loading...' : error ? '—' : `${stats.best_winrate}%`, 
      color: 'text-emerald-600', 
      bg: 'bg-emerald-50', 
      border: 'border-emerald-100',
      icon: <Award size={18} /> 
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
      {cards.map((card, index) => (
        <div key={index} className={`${card.bg} ${card.border} border p-5 rounded-lg flex flex-col justify-between transition-all hover:shadow-md duration-300 group shadow-sm`}>
          <div className="flex justify-between items-center mb-4">
            <div className={`p-2 rounded-md ${card.bg} border ${card.border}`}>{card.icon}</div>
            <div className={`h-1.5 w-1.5 rounded-full ${card.color.replace('text', 'bg')} animate-pulse shadow-[0_0_8px_rgba(16,185,129,0.5)]`} />
          </div>
          <div>
            <p className="text-[10px] uppercase tracking-[0.15em] font-bold text-slate-500 mb-1">{card.label}</p>
            <h2 className={`text-2xl font-black tracking-tighter ${card.color}`}>{card.value}</h2>
          </div>
        </div>
      ))}
    </div>
  );
};

export default KPICards;