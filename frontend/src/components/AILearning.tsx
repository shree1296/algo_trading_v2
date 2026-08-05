import { useState, useCallback } from 'react';
import axios from 'axios';
import { API_BASE } from '../config/api';
import { usePolling } from '../dashboard_v2/Hooks/usePolling';

import { 
  Brain, 
  Activity, 
  ShieldCheck, 
  Clock, 
  CheckCircle2, 
  AlertTriangle, 
  ChevronRight,
  BarChart3,
  History,
  Zap
} from 'lucide-react';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  BarChart, 
  Bar,
  Cell
} from 'recharts';

interface AILearningData {
  version: string;
  learning_confidence: number;
  learning_quality: {
    score: number;
    dataset_coverage: number;
    pattern_stability: number;
    regime_coverage: number;
    outcome_confidence: number;
  };
  live_progress: {
    current_phase: string;
    status: string;
    progress_pct: number;
    eta_minutes: number;
    phases?: Record<string, { observed: number; coverage_pct: number }>;
    last_cycle_stats?: {
      date: string;
      dataset_growth: number;
      patterns_promoted: number;
      accuracy: number;
    };
  };
  report: {
    total_records: number;
    regime_accuracy: Record<string, number>;
    overall_accuracy: number;
  };
  suggestions: Array<{
    type: string;
    message: string;
    expected_winrate_improvement: number;
  }>;
  learning_curve: Array<{
    timestamp: string;
    cumulative_accuracy: number;
  }>;
  status?: string;
}

const AILearningDashboard = () => {
  const [activeTab, setActiveTab] = useState('progress');

  const fetchData = useCallback(async (): Promise<AILearningData> => {
    const response = await axios.get(`${API_BASE}/debug/ai-learning-page`);
    const json = response.data;
    if (json.status === 'success') {
      return json as AILearningData;
    }
    throw new Error(json.message ?? 'Unable to load AI learning data');
  }, []);

  const { data, isLoading: loading } = usePolling<AILearningData>(fetchData, {
    cacheKey: 'ai-learning-dashboard',
    errorMessage: 'Failed to load AI learning data',
  });


  if (loading || !data) {
    return (
      <div className="flex items-center justify-center h-screen bg-white text-slate-900">
        <div className="animate-spin mr-3"><Activity size={24} /></div>
        <span className="text-lg font-medium">Initializing Learning Intelligence...</span>
      </div>
    );
  }

  const defaultReport = {
    total_records: 0,
    regime_accuracy: {},
    overall_accuracy: 0,
  };

  const defaultLearningQuality = {
    score: 0,
    dataset_coverage: 0,
    pattern_stability: 0,
    regime_coverage: 0,
    outcome_confidence: 0,
  };

  const defaultLiveProgress = {
    current_phase: 'Initializing',
    status: 'INITIALIZING',
    progress_pct: 0,
    eta_minutes: 0,
    phases: {},
    last_cycle_stats: {
      date: '-',
      dataset_growth: 0,
      patterns_promoted: 0,
      accuracy: 0,
    },
  };

  const live_progress = data.live_progress ?? defaultLiveProgress;
  const report = data.report ?? defaultReport;
  const learning_quality = data.learning_quality ?? defaultLearningQuality;
  const suggestions = data.suggestions ?? [];
  const learning_curve = data.learning_curve ?? [];

  return (
    <div className="p-6 bg-white min-h-screen text-slate-700 font-sans">
      {/* Header Section */}
      <div className="flex justify-between items-end mb-8">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-3">
            <Brain className="text-indigo-400" size={32} />
            AI Learning Center
          </h1>
          <p className="text-slate-400 mt-1">Institutional Pattern Discovery & Model Calibration • {data.version}</p>
        </div>
        <div className="flex gap-4">
          <div className="bg-slate-50 border border-slate-200 p-3 rounded-lg text-center min-w-[120px]">
            <div className="text-xs text-slate-500 uppercase font-semibold">Learning Quality</div>
            <div className="text-2xl font-bold text-indigo-400">{learning_quality?.score || 0}%</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-3 rounded-lg text-center min-w-[120px]">
            <div className="text-xs text-slate-500 uppercase font-semibold">AI Confidence</div>
            <div className="text-2xl font-bold text-emerald-400">{data.learning_confidence || 0}%</div>
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-1 bg-slate-100 p-1 rounded-xl mb-6 w-fit border border-slate-200">
        {[
          { id: 'progress', label: 'Learning Progress', icon: Clock },
          { id: 'patterns', label: 'Pattern Library', icon: ShieldCheck },
          { id: 'regime', label: 'Regime Analytics', icon: BarChart3 },
          { id: 'evolution', label: 'Model Evolution', icon: History },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-6 py-2.5 rounded-lg font-medium transition-all ${
              activeTab === tab.id 
                ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-500/20' 
                : 'text-slate-500 hover:text-slate-900 hover:bg-slate-200'
            }`}
          >
            <tab.icon size={18} />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="grid grid-cols-12 gap-6">
        
        {/* Main Content Area */}
        <div className="col-span-12 lg:col-span-8 space-y-6">
          
          {activeTab === 'progress' && (
            <div className="space-y-6">
              <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
                <div className="flex justify-between items-start mb-6">
                  <div>
                    <h3 className="text-xl font-bold text-slate-900">Live Cycle Status</h3>
                    <p className="text-slate-400">{live_progress.current_phase}</p>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                    live_progress.status === 'RUNNING' ? 'bg-indigo-500/20 text-indigo-400 animate-pulse' : 'bg-emerald-500/20 text-emerald-400'
                  }`}>
                    {live_progress.status}
                  </span>
                </div>

                <div className="space-y-4">
                  <div className="h-4 bg-slate-100 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-indigo-500 transition-all duration-1000 ease-out"
                      style={{ width: `${live_progress.progress_pct}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-sm font-medium">
                    <span className="text-indigo-400">{live_progress.progress_pct}% Complete</span>
                    <span className="text-slate-500">ETA: {live_progress.eta_minutes} Minutes Remaining</span>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
                  <h4 className="text-slate-500 text-xs font-bold uppercase mb-4">Market Coverage (Shadow Observations)</h4>
                  <div className="flex items-end gap-4">
                    <div className="text-4xl font-bold text-slate-900">
                      {live_progress.phases?.["Prediction Collection"]?.observed || 0}
                    </div>
                    <div className="text-emerald-500 text-sm font-medium mb-1 flex items-center">
                      <ChevronRight size={16} /> {live_progress.phases?.["Prediction Collection"]?.coverage_pct || 0}% Coverage
                    </div>
                  </div>
                  <p className="text-slate-500 text-sm mt-2">Options observed vs signals generated today.</p>
                </div>
                <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
                  <h4 className="text-slate-500 text-xs font-bold uppercase mb-4">Total Dataset Growth</h4>
                  <div className="text-4xl font-bold text-slate-900">
                    {(report.total_records ?? 0).toLocaleString()}
                  </div>
                  <p className="text-slate-500 text-sm mt-2">Validated feature vectors in MASTER_DATASET.</p>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'patterns' && (
            <div className="space-y-6">
              <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
                <h3 className="text-xl font-bold text-slate-900 mb-6">Promoted Pattern Suggestions</h3>
                <div className="space-y-4">
                  {suggestions.map((suggestion, idx) => (
                    <div key={idx} className="flex gap-4 p-4 rounded-xl bg-slate-50 border border-slate-100 hover:border-indigo-500/50 transition-colors">
                      <div className={`p-2 rounded-lg h-fit ${
                        suggestion.type === 'CRITICAL' ? 'bg-red-500/20 text-red-400' :
                        suggestion.type === 'OPTIMIZE' ? 'bg-indigo-500/20 text-indigo-400' : 'bg-blue-500/20 text-blue-400'
                      }`}>
                        <Zap size={20} />
                      </div>
                      <div className="flex-1">
                        <div className="flex justify-between items-start">
                          <span className="text-xs font-bold uppercase tracking-widest text-slate-500">{suggestion.type}</span>
                          <span className="text-xs font-bold text-emerald-400">+{suggestion.expected_winrate_improvement}% Winrate Impact</span>
                        </div>
                        <p className="text-slate-700 font-medium mt-1">{suggestion.message}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'regime' && (
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
              <h3 className="text-xl font-bold text-slate-900 mb-8 flex items-center gap-2">
                <BarChart3 className="text-indigo-400" size={20} />
                Winrate by Market Regime
              </h3>
              <div className="h-[400px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={Object.entries(report.regime_accuracy).map(([name, value]) => ({ name, value }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis 
                      dataKey="name" 
                      axisLine={false} 
                      tickLine={false} 
                      tick={{ fill: '#94a3b8', fontSize: 12 }}
                    />
                    <YAxis 
                      axisLine={false} 
                      tickLine={false} 
                      tick={{ fill: '#94a3b8', fontSize: 12 }}
                      domain={[0, 100]}
                    />
                    <Tooltip 
                      cursor={{ fill: '#f8fafc' }}
                      contentStyle={{ backgroundColor: '#ffffff', border: '1px solid #e2e8f0', borderRadius: '8px' }}
                    />
                    <Bar dataKey="value" radius={[4, 4, 0, 0]} barSize={40}>
                      {Object.entries(report.regime_accuracy).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={Number(entry[1]) > 90 ? '#10b981' : '#6366f1'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {activeTab === 'evolution' && (
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
              <h3 className="text-xl font-bold text-slate-900 mb-8">Learning Curve (Stability Analysis)</h3>
              <div className="h-[400px]">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={learning_curve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis 
                      dataKey="timestamp" 
                      hide 
                    />
                    <YAxis 
                      axisLine={false} 
                      tickLine={false} 
                      tick={{ fill: '#94a3b8', fontSize: 12 }}
                      domain={[0, 100]}
                    />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#ffffff', border: '1px solid #e2e8f0', borderRadius: '8px' }}
                    />
                    <Line 
                      type="monotone" 
                      dataKey="cumulative_accuracy" 
                      stroke="#6366f1" 
                      strokeWidth={3} 
                      dot={false}
                      activeDot={{ r: 6, fill: '#6366f1', strokeWidth: 0 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-6 flex justify-between items-center p-4 bg-slate-50 border border-slate-100 rounded-xl">
                <span className="text-slate-400 font-medium">Model Version History</span>
                <div className="flex gap-4">
                  <span className="text-slate-500 text-sm">v4.1: 88.2%</span>
                  <ChevronRight size={16} className="text-slate-700" />
                  <span className="text-slate-500 text-sm">v4.2: 90.7%</span>
                  <ChevronRight size={16} className="text-slate-700" />
                  <span className="text-indigo-400 font-bold">v4.3: {(report.overall_accuracy ?? 0)}%</span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar / Quality Panel */}
        <div className="col-span-12 lg:col-span-4 space-y-6">
          
          {/* Learning Quality Scorecard */}
          <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
            <h3 className="text-lg font-bold text-slate-900 mb-6 flex items-center gap-2">
              <Zap size={18} className="text-indigo-400" />
              Learning Quality Scorecard
            </h3>
            <div className="space-y-6">
              {[
                { label: 'Dataset Coverage', value: learning_quality?.dataset_coverage, color: 'bg-indigo-500' },
                { label: 'Pattern Stability', value: learning_quality?.pattern_stability, color: 'bg-blue-500' },
                { label: 'Regime Coverage', value: learning_quality?.regime_coverage, color: 'bg-emerald-500' },
                { label: 'Outcome Confidence', value: learning_quality?.outcome_confidence, color: 'bg-purple-500' },
              ].map((metric) => (
                <div key={metric.label} className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-400 font-medium">{metric.label}</span>
                    <span className="text-slate-900 font-bold">{metric.value}%</span>
                  </div>
                  <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div 
                      className={`h-full ${metric.color} transition-all duration-700`}
                      style={{ width: `${metric.value}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
            
            <div className="mt-8 p-4 bg-slate-50 border border-slate-100 rounded-xl">
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle size={16} className="text-amber-400" />
                <span className="text-amber-400 text-xs font-bold uppercase">Learning Health Note</span>
              </div>
              <p className="text-slate-400 text-xs leading-relaxed">
                Today's learning confidence is <strong>{data.learning_confidence}%</strong>. 
                Regime coverage is strong, but pattern stability in HIGH_VOLATILITY clusters is currently weak. 
                Model v4.3 promoted <strong>{live_progress.last_cycle_stats?.patterns_promoted || 0}</strong> new patterns.
              </p>
            </div>
          </div>

          {/* Status Certificate (Last Cycle) */}
          {live_progress.status === 'COMPLETED' && (
            <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-2xl p-6 relative overflow-hidden">
              <div className="absolute top-0 right-0 p-4">
                <ShieldCheck size={48} className="text-emerald-500/10" />
              </div>
              <div className="relative z-10">
                <div className="flex items-center gap-2 text-emerald-400 mb-4">
                  <CheckCircle2 size={20} />
                  <span className="font-bold uppercase tracking-wider text-sm">Cycle Certified</span>
                </div>
                <h4 className="text-xl font-bold text-slate-900 mb-1">Learning Cycle Complete</h4>
                <p className="text-slate-400 text-sm mb-6">{live_progress.last_cycle_stats?.date}</p>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <div className="text-xs text-slate-500 uppercase font-semibold">Learned</div>
                    <div className="text-slate-900 font-bold">+{live_progress.last_cycle_stats?.dataset_growth} Rows</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-500 uppercase font-semibold">Promoted</div>
                    <div className="text-slate-900 font-bold">{live_progress.last_cycle_stats?.patterns_promoted} Patterns</div>
                  </div>
                  <div className="col-span-2 pt-4 border-t border-emerald-500/10">
                    <div className="text-xs text-slate-500 uppercase font-semibold">Expected Accuracy Tomorrow</div>
                    <div className="text-2xl font-black text-emerald-400">{live_progress.last_cycle_stats?.accuracy}%</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Quick Stats Grid */}
          <div className="grid grid-cols-2 gap-4">
             <div className="bg-white border border-slate-200 rounded-2xl p-4 text-center shadow-sm">
               <div className="text-xs text-slate-500 uppercase font-bold mb-1">Session Wins</div>
               <div className="text-2xl font-bold text-emerald-400">{(report.total_records ?? 0) > 0 ? Math.round((report.total_records ?? 0) * ((report.overall_accuracy ?? 0)/100)) : 0}</div>
             </div>
             <div className="bg-white border border-slate-200 rounded-2xl p-4 text-center shadow-sm">
               <div className="text-xs text-slate-500 uppercase font-bold mb-1">Session Loss</div>
               <div className="text-2xl font-bold text-red-400">{(report.total_records ?? 0) > 0 ? Math.round((report.total_records ?? 0) * (1 - ((report.overall_accuracy ?? 0)/100))) : 0}</div>
             </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AILearningDashboard;