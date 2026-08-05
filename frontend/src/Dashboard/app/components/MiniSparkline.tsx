'use client';

import React from 'react';
import { BarChart, Bar, ResponsiveContainer, Cell } from 'recharts';

type MiniSparklineProps = {
  data: number[];
  color: string;
};

export default function MiniSparkline({ data, color }: MiniSparklineProps) {
  const chartData = data.map((v, i) => ({ v, id: `bar-${i}` }));
  const max = Math.max(...data);

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={chartData} barSize={4} barGap={1}>
        <Bar dataKey="v" radius={[1, 1, 0, 0]}>
          {chartData.map((entry, index) => (
            <Cell
              key={`cell-spark-${index}`}
              fill={color}
              fillOpacity={entry.v === max ? 1 : 0.45 + (entry.v / max) * 0.4}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}