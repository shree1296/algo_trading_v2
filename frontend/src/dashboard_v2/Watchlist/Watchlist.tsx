
import { Theme } from '../Theme/theme';

export default function Watchlist() {
  return (
    <section>
      <h3 className={Theme.cardTitle}>Live Watchlist</h3>
      <div className="mt-3 space-y-2">
        {[0, 1, 2].map((i) => (
          <div key={i} className="rounded border border-slate-800 bg-slate-950/20 p-3">
            <div className="flex items-center justify-between">
              <div className="text-sm font-bold text-slate-100">Symbol TBD</div>
              <div className={Theme.badgeYellow}>WAIT</div>
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-[10px] uppercase tracking-widest text-slate-400 font-semibold">
              <div>Probability: —</div>
              <div>Institutional: —</div>
              <div>Gamma: —</div>
              <div>PCR: —</div>
              <div>Risk: LOW</div>
              <div>Regime: —</div>
            </div>
            <div className="mt-2 text-xs text-slate-400">Action TODO</div>
          </div>
        ))}
      </div>
    </section>
  );
}

