'use client';

import React, { useState, useEffect } from 'react';

// Backend integration point: replace with WebSocket feed for real-time session data
const SESSION_CLOSE_HOUR = 15;
const SESSION_CLOSE_MIN = 30;

function padTwo(n: number): string {
  return n.toString().padStart(2, '0');
}

function formatTime(date: Date): string {
  return `${padTwo(date.getHours())}:${padTwo(date.getMinutes())}:${padTwo(date.getSeconds())}`;
}

function getTimeToClose(now: Date): string {
  const closeTime = new Date(now);
  closeTime.setHours(SESSION_CLOSE_HOUR, SESSION_CLOSE_MIN, 0, 0);
  
  let diff = closeTime.getTime() - now.getTime();
  if (diff < 0) diff = 0;
  
  const h = Math.floor(diff / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  const s = Math.floor((diff % 60000) / 1000);
  
  return `${padTwo(h)}:${padTwo(m)}:${padTwo(s)}`;
}

export default function SessionClock() {
  const [sessionTime, setSessionTime] = useState('--:--:--');
  const [timeToClose, setTimeToClose] = useState('--:--:--');
  const [lastUpdated, setLastUpdated] = useState('--:--:--');

  useEffect(() => {
    const tick = () => {
      const now = new Date();
      setSessionTime(formatTime(now));
      setTimeToClose(getTimeToClose(now));
      setLastUpdated(formatTime(now));
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  const rows = [
    { id: 'sess-time', label: 'SESSION TIME', value: sessionTime },
    { id: 'sess-close', label: 'TIME TO CLOSE', value: timeToClose },
    { id: 'sess-updated', label: 'LAST UPDATED', value: lastUpdated },
  ];

return (
    <div className="space-y-1.5 border-t border-border pt-1.5">
      {rows.map((row) => (
        <div key={row.id} className="flex items-center justify-between">
          <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
            {row.label}
          </span>
          <span className="text-xs font-700 font-mono-nums text-foreground">{row.value}</span>
        </div>
      ))}
    </div>
  );
}