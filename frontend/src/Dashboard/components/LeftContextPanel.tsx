import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'

export const LeftContextPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="context-panel" data-testid="left-context-panel">
      <table className="context-table">
        <tbody>
          {data.context.map((row) => (
            <tr key={row.label}>
              <th scope="row" className="context-key">{row.label}</th>
              <td className="context-val" data-tone={row.tone}>
                {row.badge ? <span className="ctx-badge" data-tone={row.tone}>{row.value}</span> : row.value}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
})
LeftContextPanel.displayName = 'LeftContextPanel'
