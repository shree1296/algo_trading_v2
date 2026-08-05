import React from 'react';

export default function DashboardCard({
  title,
  subtitle,
  status,
  loading = false,
  error,
  children,
}: {
  title?: string;
  subtitle?: string;
  status?: 'green' | 'yellow' | 'red' | 'neutral';
  loading?: boolean;
  error?: string | null;
  children: React.ReactNode;
}) {
  const statusRing =
    status === 'green'
      ? 'border-emerald-500/40'
      : status === 'yellow'
        ? 'border-amber-500/40'
        : status === 'red'
          ? 'border-rose-500/40'
          : 'border-slate-800/70';

  return (
    <section className={`rounded-xl border ${statusRing} bg-slate-900/30 shadow-sm`}> 
      {(title || subtitle) && (
        <header className="px-4 py-3 border-b border-slate-800/70">
          {title && (
            <div className="flex items-center gap-2">
              <h3 className="text-xs font-extrabold uppercase tracking-widest text-slate-200">
                {title}
              </h3>
              {status && status !== 'neutral' && (
                <span className="text-[10px] font-bold uppercase tracking-widest text-slate-300 bg-slate-800/60 px-2 py-0.5 rounded-full">
                  {status.toUpperCase()}
                </span>
              )}
            </div>
          )}
          {subtitle && (
            <p className="text-[11px] text-slate-400 mt-1">{subtitle}</p>
          )}
        </header>
      )}
      <div className="p-4">
        {loading ? (
          <div className="text-[12px] text-slate-400">Loading…</div>
        ) : error ? (
          <div className="text-[12px] text-rose-300">
            Unavailable: {error}
          </div>
        ) : (
          children
        )}
      </div>
    </section>
  );
}

