import React from "react";

interface SkeletonProps {
  /** Width of the skeleton. Default "100%". */
  width?: string | number;
  /** Height of the skeleton. Default "16px". */
  height?: string | number;
  /** Border radius. Default "4px". */
  borderRadius?: string | number;
  /** Additional inline styles. */
  style?: React.CSSProperties;
}

/**
 * Skeleton — single pulsing placeholder block.
 *
 * Mimics loading content with a shimmer animation.
 * Use multiple instances to build skeleton cards, rows, grids.
 */
const Skeleton: React.FC<SkeletonProps> = ({
  width = "100%",
  height = 16,
  borderRadius = 4,
  style,
}) => {
  return (
    <div
      style={{
        width,
        height,
        borderRadius,
        background: "linear-gradient(90deg, #1E293B 25%, #262F3D 50%, #1E293B 75%)",
        backgroundSize: "200% 100%",
        animation: "skeleton-shimmer 1.5s ease-in-out infinite",
        ...style,
      }}
    />
  );
};

/** Skeleton card — mimics a dashboard card with header + grid of metrics. */
export const SkeletonCard: React.FC<{
  rows?: number;
  columns?: number;
  headerHeight?: number;
}> = ({ rows = 4, columns = 2, headerHeight = 14 }) => {
  return (
    <div
      style={{
        background: "#11151C",
        border: "1px solid #262F3D",
        borderRadius: 16,
        padding: 18,
        height: "100%",
        display: "flex",
        flexDirection: "column",
        gap: 12,
      }}
    >
      {/* Header skeleton */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <Skeleton width={120} height={headerHeight} />
        <Skeleton width={60} height={20} borderRadius={999} />
      </div>

      {/* Grid of metric skeletons */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: `repeat(${columns}, 1fr)`,
          gap: 8,
          flex: 1,
          alignContent: "start",
        }}
      >
        {Array.from({ length: rows * columns }).map((_, i) => (
          <div
            key={i}
            style={{
              border: "1px solid #1E293B",
              borderRadius: 8,
              background: "#050A14",
              padding: "8px",
            }}
          >
            <Skeleton width="60%" height={8} style={{ marginBottom: 6 }} />
            <Skeleton width="80%" height={14} />
          </div>
        ))}
      </div>

      {/* Bottom area */}
      {rows > 3 && <Skeleton width="90%" height={40} borderRadius={8} />}
    </div>
  );
};

/** Skeleton row — mimics a table/list row. */
export const SkeletonRow: React.FC<{
  columns?: number;
}> = ({ columns = 4 }) => {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: `repeat(${columns}, 1fr)`,
        gap: 8,
        padding: "10px 8px",
        borderBottom: "1px solid #111827",
      }}
    >
      {Array.from({ length: columns }).map((_, i) => (
        <Skeleton key={i} width="70%" height={10} />
      ))}
    </div>
  );
};

export default React.memo(Skeleton);

