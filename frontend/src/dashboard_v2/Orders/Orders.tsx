
import { Theme } from '../Theme/theme';

export default function Orders() {
  return (
    <section>
      <h3 className={Theme.cardTitle}>Orders</h3>
      <div className="mt-3">
        <div className="rounded border border-slate-800 bg-slate-950/20 p-3 text-xs text-slate-400">
          TODO: live orders table (Running / Completed / Rejected / Cancelled)
        </div>
      </div>
    </section>
  );
}

