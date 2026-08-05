import React from 'react';

export function AppLayout({
  Header,
  main,
}: {
  Header: React.ReactNode;
  main: React.ReactNode;
}) {
  return (
    <div className="h-[100vh] w-full bg-[#050A14] text-slate-100 overflow-hidden">
      <div className="h-full w-full flex flex-col overflow-hidden">
        {/* Fixed header (60px) — never grows */}
        <header className="h-[60px] shrink-0 border-b border-[#1E293B] bg-[#050A14] overflow-hidden">
          {Header}
        </header>

        {/* Main fills remaining space — never overflows */}
        <main className="flex-1 min-w-0 min-h-0 overflow-hidden">
          {main}
        </main>
      </div>
    </div>
  );
}

