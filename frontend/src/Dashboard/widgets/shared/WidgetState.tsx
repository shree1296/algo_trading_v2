import React from "react";

interface WidgetStateProps {
  loading: boolean;
  error: string | null;
  hasData: boolean;
  children: React.ReactNode;
}

/**
 * WidgetState — renders a consistent loading / error / N-A / content switch
 * so every widget can fail independently without breaking its neighbors.
 */
export function WidgetState({ loading, error, hasData, children }: WidgetStateProps) {
  if (loading) {
    return (
      <div className="flex items-center justify-center text-2xs text-muted-foreground tracking-widest uppercase py-2">
        Loading...
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center text-2xs text-red-400 tracking-widest uppercase py-2">
        Error loading data
      </div>
    );
  }

  if (!hasData) {
    return (
      <div className="flex items-center justify-center text-2xs text-muted-foreground tracking-widest uppercase py-2">
        N/A
      </div>
    );
  }

  return <>{children}</>;
}
